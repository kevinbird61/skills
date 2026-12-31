"""用座標畫流程圖：輸出 SVG 與 PNG，並在瀏覽器內量測版面。

需要 Python 3.9+、playwright 與 Chromium。用法見 ../SKILL.md 與 ../examples/two_layer.py。
"""
import shutil
from html import escape
from pathlib import Path

INK, MUTE, LINE = "#1f2937", "#475569", "#64748b"
HOT, HOT_BG, HOT_PANEL = "#c2410c", "#ffedd5", "#fff7ed"
BLUE, BLUE_BG = "#1d4ed8", "#e0ecff"
FONTS = "'DejaVu Sans','Noto Sans CJK TC','Microsoft JhengHei','Droid Sans Fallback',sans-serif"

PROBE = """([W, H]) => {
 const bad = [], box = e => e.getBBox();
 const T = [...document.querySelectorAll('text')].map(e => ({e, s: e.textContent, b: box(e)}));
 const N = [...document.querySelectorAll('rect.node')].map(e => ({id: e.id, b: box(e)}));
 const wires = [...document.querySelectorAll('path.wire')];
 let boxed = 0, samples = 0;
 for (const {e, s, b} of T) {
  if (b.x < 4 || b.y < 0 || b.x + b.width > W - 4 || b.y + b.height > H) bad.push('canvas: ' + s);
  if (!e.dataset.box) continue;
  boxed++;
  const r = box(document.getElementById(e.dataset.box));
  if (b.x < r.x + 6 || b.x + b.width > r.x + r.width - 6 || b.y < r.y + 2 || b.y + b.height > r.y + r.height - 2)
   bad.push('box: ' + s);
 }
 const hit = (a, b, dy) => Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x) > 1
  && Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y) > dy;
 for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++)
  if (hit(T[i].b, T[j].b, 4)) bad.push('overlap: ' + T[i].s + ' / ' + T[j].s);
 for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++)
  if (hit(N[i].b, N[j].b, 1)) bad.push('nodes: ' + N[i].id + ' / ' + N[j].id);
 const inside = (q, b, m) => q.x > b.x + m && q.x < b.x + b.width - m && q.y > b.y + m && q.y < b.y + b.height - m;
 for (const p of wires) {
  const L = p.getTotalLength(), found = new Set();
  for (let d = 0; d <= L; d += 1.5) {
   samples++;
   const q = p.getPointAtLength(d);
   for (const t of T) if (inside(q, t.b, 2)) found.add('wire: ' + t.s);
   for (const n of N) if (inside(q, n.b, 3)) found.add('wire-node: ' + n.id);
  }
  bad.push(...found);
 }
 return {texts: T.length, nodes: N.length, boxed, wires: wires.length, samples, bad};
}"""


def _attr(name, val):
    return f' {name}="{escape(str(val))}"' if val else ""


class Figure:
    def __init__(self, width, height):
        self.w, self.h = width, height
        self.items, self.colors, self.ids = [], [], set()

    def text(self, x, y, s, size=20, fill=INK, bold=False, anchor="middle", box=""):
        self.items.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
            f'{_attr("font-weight", 700 if bold else "")}{_attr("data-box", box)}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill="#fff", stroke=INK, sw=2, dash="", rx=10, bid="", cls=""):
        if bid:
            if bid in self.ids:
                raise ValueError(f"重複的方框 id：{bid}")
            self.ids.add(bid)
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{sw}"{_attr("stroke-dasharray", dash)}{_attr("id", bid)}{_attr("class", cls)}/>')

    def node(self, bid, x, y, w, h, title, sub="", color=INK, hot=False, **style):
        """一個標題加一行說明；hot=True 是全圖唯一的重點樣式。"""
        if hot:
            style = {"fill": HOT_BG, "stroke": HOT, "sw": 5, **style}
            color = HOT
        self.rect(x, y, w, h, bid=bid, cls="node", **style)
        cx, cy = x + w / 2, y + h / 2
        self.text(cx, cy - 6 if sub else cy + 8, title, 22, color, True, box=bid)
        if sub:
            self.text(cx, cy + 23, sub, 18, MUTE, box=bid)

    def group(self, x, y, w, h, label):
        """虛線分區，例如不同階段或不同負責方。"""
        self.rect(x, y, w, h, "#f8fafc", "#94a3b8", 2, "8 6")
        self.text(x + 20, y + 30, label, 20, MUTE, True, "start")

    def arrow(self, d, color=LINE, sw=2.5, both=False, dash=""):
        """d 是 SVG path，例如 'M100 50 H200 V80'；終點停在目標方框外約 6px。"""
        if color not in self.colors:
            self.colors.append(color)
        m = f"url(#arrow{self.colors.index(color)})"
        self.items.append(
            f'<path class="wire" d="{escape(d)}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'marker-end="{m}"{_attr("marker-start", m if both else "")}{_attr("stroke-dasharray", dash)}/>')

    def zoom(self, src, panel, title):
        """從上層方框 src 展開到下層面板 panel；兩者都是 (x, y, w, h)。"""
        sx, sy, sw, sh = src
        px, py, pw, ph = panel
        self.items.append(f'<polygon points="{sx},{sy + sh + 3} {sx + sw},{sy + sh + 3} {px + pw},{py} {px},{py}" '
                          f'fill="{HOT_BG}" opacity="0.6"/>')
        self.rect(px, py, pw, ph, HOT_PANEL, HOT, 4, rx=14)
        self.text(px + 28, py + 42, title, 25, HOT, True, "start")

    def svg(self):
        marks = "".join(
            f'<marker id="arrow{i}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="16" markerHeight="16" '
            f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
            for i, c in enumerate(self.colors))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" font-family="{FONTS}"><defs>{marks}</defs>'
                f'<rect width="{self.w}" height="{self.h}" fill="#fff"/>{"".join(self.items)}</svg>')

    def save(self, stem, scale=2):
        """寫出 stem.svg 與 stem.png，回傳量測結果；bad 不為空代表版面有問題。"""
        from playwright.sync_api import sync_playwright
        stem, svg = Path(stem), self.svg()
        with sync_playwright() as p:
            browser = _launch(p)
            try:
                page = browser.new_page(viewport={"width": self.w, "height": self.h}, device_scale_factor=scale)
                page.set_content(f'<body style="margin:0">{svg}</body>')
                result = page.evaluate(PROBE, [self.w, self.h])
                png = page.screenshot()
            finally:
                browser.close()
        if not (result["boxed"] and result["samples"]):
            result["bad"].append("empty: 沒有量到方框文字或連線")
        stem.with_suffix(".svg").write_text(svg, encoding="utf-8")
        stem.with_suffix(".png").write_bytes(png)
        return result


def _launch(p):
    try:
        return p.chromium.launch()
    except Exception:
        for name in ("chromium", "chromium-browser", "google-chrome"):
            path = shutil.which(name)
            if path:
                return p.chromium.launch(executable_path=path)
        raise
