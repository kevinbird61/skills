#!/usr/bin/env python3
"""Handbook-style HTML report generator (standard library only).

  handbook_report.py extract <page.html> <project>  # existing page -> editable parts
  handbook_report.py build   <project> <out.html>   # parts or report.json -> one offline HTML
  handbook_report.py verify  <page.html>            # extract + build, compare bytes

A project with skeleton.html is re-joined as is. Otherwise report.json is
rendered with one of the layouts: handbook, guide, reference.
"""
import hashlib
import json
import re
import sys
import tempfile
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
MARK = "@@PART:{}@@"
MARK_RE = re.compile(r"@@PART:([^@]+)@@")
PARTS = [("css", re.compile(r"(<style>)(.*?)(</style>)", re.S)),
         ("js", re.compile(r"(<script>)(.*?)(</script>)", re.S)),
         ("html", re.compile(r"(<section\b[^>]*>)(.*?)(</section>)", re.S))]
TONES = {"info", "ok", "warn", "err", "violet"}


def read(p):
    return Path(p).read_bytes().decode("utf-8")


def write(p, s):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(s.encode("utf-8"))


def fail(msg):
    raise SystemExit(msg)


# ---- existing page <-> parts ----
def extract(src, project):
    project, html = Path(project), read(src)
    if project.exists() and any(project.iterdir()):
        fail(f"refusing to overwrite non-empty directory: {project}")
    if "@@PART:" in html:
        fail("input already contains part markers")
    for ext, rx in PARTS:
        n = 0

        def repl(m):
            nonlocal n
            n += 1
            rel = f"parts/{n:02d}.{ext}"
            write(project / rel, m[2])
            return m[1] + MARK.format(rel) + m[3]
        html = rx.sub(repl, html)
    write(project / "skeleton.html", html)


def join(project):
    html = read(project / "skeleton.html")
    while MARK_RE.search(html):
        html = MARK_RE.sub(lambda m: read(project / m[1]), html)
    return html


# ---- report.json -> page ----
def attr(v):
    return escape(str(v), quote=True)


def inline(v):
    """Escape, then allow `code` and **strong**."""
    s = escape(str(v), quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


def tone(b):
    t = b.get("tone", "info")
    return t if t in TONES else fail(f"unknown tone: {t}")


def ul(items):
    return "<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"


def table(b):
    cols = b["columns"]
    for i, r in enumerate(b["rows"], 1):
        if len(r) != len(cols):
            fail(f"table row {i} has {len(r)} cells, header has {len(cols)}")
    cell = lambda c: "<td>未驗證</td>" if c is None else f"<td>{inline(c)}</td>"
    return ('<div class="table-wrap"><table class="doc-tbl"><thead><tr>'
            + "".join(f"<th>{inline(c)}</th>" for c in cols) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(map(cell, r)) + "</tr>" for r in b["rows"]) + "</tbody></table></div>")


def callout(b, layout):
    if layout == "guide":
        return f'<div class="callout {tone(b)}"><div class="callout-title">{inline(b["title"])}</div>{inline(b["text"])}</div>'
    return f'<div class="admonition {tone(b)}"><div class="adm-title">{inline(b["title"])}</div>{inline(b["text"])}</div>'


def code(b, layout):
    body = escape(b["code"], quote=False)
    if layout == "guide":
        return (f'<div class="code-wrap"><div class="code-bar"><span>{inline(b.get("title", ""))}</span>'
                f'<button class="copy-btn">複製</button></div><pre><code>{body}</code></pre></div>')
    return f'<pre class="st-code">{body}</pre>'


def cards(b):
    return '<div class="cmp-grid">' + "".join(
        f'<div class="cmp-card"><h4>{inline(c["title"])}</h4>{ul(c["items"])}</div>' for c in b["cards"]) + "</div>"


def stages(b):
    return '<div class="script-stage-grid">' + "".join(
        f'<div class="script-stage"><pre class="st-code">{escape(s["code"], quote=False)}</pre>'
        f'<div class="st-explain"><h4>{inline(s["title"])}</h4>{ul(s["items"])}</div></div>' for s in b["stages"]) + "</div>"


def layers(b):
    """Clickable layer diagram; number keys 1..9 select, 0 resets."""
    ls = b["layers"]
    if len(ls) > 9:
        fail("layers supports at most 9 entries")
    svg = f'<svg class="arch-interactive" viewBox="0 0 680 {len(ls) * 92}" width="100%" role="img">'
    btn = ('<button class="step-btn active" data-step="0"><div class="st-top"><span>顯示全貌</span>'
           '<span class="badge b-info">0</span></div></button>')
    for i, l in enumerate(ls, 1):
        y = (i - 1) * 92 + 8
        svg += (f'<g class="layer-grp" data-layer="{i}"><rect x="12" y="{y}" width="656" height="74" rx="8" '
                f'fill="var(--svg-box)" stroke="var(--accent)" stroke-width="1.5"/>'
                f'<text x="28" y="{y + 31}" fill="var(--svg-text)" font-size="15" font-weight="700">{escape(l["name"])}</text>'
                f'<text x="28" y="{y + 55}" fill="var(--svg-sub)" font-size="12">{escape(l.get("note", ""))}</text></g>')
        btn += (f'<button class="step-btn" data-step="{i}"><div class="st-top"><span>{inline(l["name"])}</span>'
                f'<span class="badge b-info">{i}</span></div><div class="st-desc">{inline(l["desc"])}</div></button>')
    return f'<div class="explainer-box"><div class="exp-canvas">{svg}</svg></div><div class="exp-steps">{btn}</div></div>'


def tabs(b, layout):
    bar = "".join(f'<button class="tab-btn{" active" if i == 0 else ""}" data-tab="{i}">{inline(t["name"])}</button>'
                  for i, t in enumerate(b["tabs"]))
    return f'<div class="tabs"><div class="tab-bar">{bar}</div>' + "".join(
        f'<div class="tab-panel{" active" if i == 0 else ""}" data-panel="{i}">{blocks(t["blocks"], layout)}</div>'
        for i, t in enumerate(b["tabs"])) + "</div>"


def checklist(b):
    return '<ul class="chk-list">' + "".join(
        f'<li><input type="checkbox"><span>{inline(i)}</span></li>' for i in b["items"]) + "</ul>"


ANY = {"text": lambda b, _: f'<div class="prose"><p>{inline(b["text"])}</p></div>',
       "heading": lambda b, _: f'<h3 class="sub-title">{inline(b["text"])}</h3>',
       "list": lambda b, _: f'<div class="prose">{ul(b["items"])}</div>',
       "table": lambda b, _: table(b), "callout": callout, "code": code,
       "raw": lambda b, _: b["html"]}
ONLY = {"handbook": {"cards": lambda b, _: cards(b), "stages": lambda b, _: stages(b), "layers": lambda b, _: layers(b)},
        "guide": {"tabs": tabs, "checklist": lambda b, _: checklist(b)}}


def blocks(bs, layout):
    known, out = {**ANY, **ONLY[layout]}, ""
    for b in bs:
        if b.get("type") not in known:
            fail(f"block {b.get('type')!r} is not available in layout {layout!r}")
        out += known[b["type"]](b, layout)
    return out


def links(c, cls):
    return "".join(f'<a class="{cls}" href="{attr(l["href"])}">{inline(l["label"])}</a>' for l in c.get("links", []))


def metrics(c):
    if not c.get("metrics"):
        return ""
    return '<div class="meta-strip">' + "".join(
        f'<div class="meta-item"><div class="m-lbl">{inline(m["label"])}</div><div class="m-val">'
        f'{"未驗證" if m["value"] is None else inline(m["value"])}</div><div class="m-sub">{inline(m.get("note", ""))}</div></div>'
        for m in c.get("metrics", [])) + "</div>"


def grouped(c):
    """Yield (group title or None, index, section); a title appears when it changes."""
    last = None
    for i, s in enumerate(c["sections"], 1):
        g = s.get("group")
        yield (g if g != last else None), i, s
        last = g


def handbook(c):
    n, nav, toc, body = len(c["sections"]), "", "", ""
    for g, i, s in grouped(c):
        if g:
            nav += ("</ul>" if nav else "") + f'<div class="nav-group-title">{inline(g)}</div><ul class="nav-list">'
        elif not nav:
            nav = '<ul class="nav-list">'
        on = " active" if i == 1 else ""
        nav += f'<li><a href="#sec-{i}" class="nav-link{on}"><span class="nav-num">{i:02d}</span> {inline(s["title"])}</a></li>'
        toc += f'<li><a href="#sec-{i}" class="toc-link{on}">{i:02d}. {inline(s["title"])}</a></li>'
        src = f'<span class="cite">{inline(s["source"])}</span>' if s.get("source") else ""
        body += (f'<section class="doc-section{" deck-active" if i == 1 else ""}" id="sec-{i}"><div class="sec-header">'
                 f'<h2><span class="sec-idx">{i:02d}</span> {inline(s["title"])}</h2>{src}</div>{blocks(s["blocks"], "handbook")}</section>')
    return (f'<header class="top-nav"><div class="nav-inner"><div class="brand"><span class="brand-mark">{inline(c["brand"])}</span>'
            f'<span>{inline(c["title"])}</span><span class="brand-sub">{inline(c.get("revision", ""))}</span></div>'
            f'<div class="nav-controls">{links(c, "ctrl-btn")}<button class="ctrl-btn" id="btn-theme">◐ 切換深/淺色 (T)</button>'
            '<button class="ctrl-btn" id="btn-deck">▣ 簡報模式 (F)</button></div></div></header>'
            f'<div class="doc-shell"><aside class="left-nav">{nav}</ul></aside><main class="doc-main"><div class="doc-masthead">'
            f'<div class="eyebrow">{inline(c.get("kicker", ""))}</div><h1>{inline(c["heading"])}</h1>'
            f'<p class="lead-prose">{inline(c.get("lead", ""))}</p>{metrics(c)}</div>{body}</main>'
            f'<aside class="right-toc"><div class="nav-group-title">On This Page</div><ul class="toc-list">{toc}</ul></aside></div>'
            f'<div id="deck-footer"><button id="btn-prev">◀</button><span id="pager-label">01 / {n:02d}</span>'
            '<button id="btn-next">▶</button></div>')


def guide(c):
    nav, toc, body = "", "", ""
    for g, i, s in grouped(c):
        on = " active" if i == 1 else ""
        nav += (f'<div class="side-group">{inline(g)}</div>' if g else "") + \
            f'<a class="side-link{on}" href="#sec-{i}">{i:02d}. {inline(s["title"])}</a>'
        toc += f'<a href="#sec-{i}">{i:02d}. {inline(s["title"])}</a>'
        body += (f'<section id="sec-{i}"><h2><span class="sec-num">{i:02d}</span>{inline(s["title"])}</h2>'
                 f'{blocks(s["blocks"], "guide")}</section>')
    flow = "".join(
        f'<a class="flow-card" href="#sec-{int(f["section"])}"><div class="flow-step">STEP {i}</div>'
        f'<div class="flow-title">{inline(f["title"])}</div><div class="flow-desc">{inline(f["desc"])}</div></a>'
        for i, f in enumerate(c.get("flow", []), 1))
    return (f'<header class="topbar"><div class="brand"><span>{inline(c["brand"])}</span><span class="brand-badge">'
            f'{inline(c.get("revision", ""))}</span></div><div class="topbar-right">{links(c, "nav-pill")}'
            '<button class="theme-btn" id="themeBtn">切換深色 (T)</button></div></header>'
            f'<div class="shell"><aside class="sidebar">{nav}</aside><main class="article"><div class="hero">'
            f'<div class="hero-kicker">{inline(c.get("kicker", ""))}</div><h1>{inline(c["heading"])}</h1>'
            f'<p>{inline(c.get("lead", ""))}</p></div>' + (f'<div class="flow-grid">{flow}</div>' if flow else "")
            + f'{body}</main><aside class="toc"><div class="toc-title">On This Page</div>{toc}</aside></div>')


def reference(c):
    cats, groups, rows = c["categories"], {g["id"]: g for g in c["groups"]}, ""
    for e in c["entries"]:
        if e["group"] not in groups or e["category"] not in cats:
            fail(f"entry {e['name']!r} has an unknown group or category")
        hay = " ".join(str(e.get(k, "")) for k in ("name", "syntax", "usage", "detail", "source")).lower()
        cat = cats[e["category"]]
        rows += (f'<tr class="cmd-row" data-group="{attr(e["group"])}" data-cat="{attr(e["category"])}" data-search="{attr(hay)}">'
                 f'<td><strong><code>{escape(e["name"])}</code></strong></td><td><code>{escape(e["group"])}</code></td>'
                 f'<td><span class="badge b-{tone(cat)}">{inline(cat["label"])}</span></td><td>{inline(e.get("source", ""))}</td>'
                 f'<td><div class="cmd-syn">語法：<code>{escape(e["syntax"])}</code></div>'
                 f'<div class="cmd-ctx">{inline(e["usage"])}</div><div class="cmd-mech">{inline(e.get("detail", ""))}</div></td></tr>')
    count = lambda k, v: sum(e[k] == v for e in c["entries"])
    total = len(c["entries"])
    summary = table({"columns": ["群組", "數量", "說明"],
                     "rows": [[f"`{g}`", count("group", g), v["desc"]] for g, v in groups.items()]})
    cat_btn = f'<button class="flt-btn active" data-cat="all">全部 ({total})</button>' + "".join(
        f'<button class="flt-btn" data-cat="{attr(k)}">{inline(v["label"])} ({count("category", k)})</button>' for k, v in cats.items())
    grp_btn = '<button class="flt-btn grp-btn active" data-grp="all">所有群組</button>' + "".join(
        f'<button class="flt-btn grp-btn" data-grp="{attr(g)}">{escape(g)}</button>' for g in groups)
    return (f'<header class="top-nav"><div class="nav-inner"><div class="brand"><span class="brand-mark">{inline(c["brand"])}</span>'
            f'<span>{inline(c["title"])}</span></div><div>{links(c, "ctrl-btn")}'
            '<button class="ctrl-btn" id="btn-theme">◐ 切換深/淺色 (T)</button></div></div></header>'
            f'<div class="container"><div class="masthead"><h1>{inline(c["heading"])}</h1><p>{inline(c.get("lead", ""))}</p>{metrics(c)}</div>'
            f'<div class="card"><h2>01. 群組統計</h2>{summary}</div><div class="card"><h2>02. 查詢</h2>'
            f'<div class="filter-bar"><input type="text" id="q-input" class="search-input" placeholder="搜尋名稱、語法或用途">{cat_btn}</div>'
            f'<div class="filter-bar">{grp_btn}<span id="match-count">顯示 {total} 筆</span></div>'
            '<div class="table-wrap"><table class="doc-tbl"><thead><tr><th>名稱</th><th>群組</th><th>分類</th><th>來源</th>'
            f'<th>語法與用途</th></tr></thead><tbody>{rows}</tbody></table></div></div></div>')


LAYOUTS = {"handbook": handbook, "guide": guide, "reference": reference}


def build(project):
    project = Path(project)
    if (project / "skeleton.html").exists():
        return join(project)
    c = json.loads(read(project / "report.json"))
    name = c.get("layout")
    if name not in LAYOUTS:
        fail(f"layout must be one of {sorted(LAYOUTS)}")
    return ('<!DOCTYPE html>\n<html lang="zh-Hant-TW" data-theme="light">\n<head>\n<meta charset="UTF-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            f'<title>{escape(c["title"])}</title>\n<style>{read(ASSETS / (name + ".css"))}</style>\n</head>\n<body>\n'
            f'{LAYOUTS[name](c)}\n<script>{read(ASSETS / (name + ".js"))}</script>\n</body>\n</html>\n')


def verify(src):
    with tempfile.TemporaryDirectory() as tmp:
        extract(src, Path(tmp) / "p")
        got = build(Path(tmp) / "p").encode("utf-8")
    want = Path(src).read_bytes()
    print(hashlib.sha256(want).hexdigest(), "IDENTICAL" if got == want else "DIFFERENT")
    return 0 if got == want else 1


def main(a):
    if len(a) == 4 and a[1] == "extract":
        extract(a[2], a[3])
    elif len(a) == 4 and a[1] == "build":
        write(a[3], build(a[2]))
    elif len(a) == 3 and a[1] == "verify":
        return verify(a[2])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
