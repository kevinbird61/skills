
(function() {
  /* Theme toggle (Light-First default + T hotkey) */
  var root = document.documentElement;
  var btn = document.getElementById('themeBtn');
  function applyTheme(t) {
    root.setAttribute('data-theme', t);
    btn.textContent = (t === 'dark') ? '切換淺色 (T)' : '切換深色 (T)';
  }
  btn.addEventListener('click', function() {
    applyTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  });
  document.addEventListener('keydown', function(e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    if (e.key === 't' || e.key === 'T') {
      applyTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
    }
  });

  /* Copy buttons on all code blocks */
  document.querySelectorAll('.code-wrap').forEach(function(wrap) {
    var b = wrap.querySelector('.copy-btn');
    var pre = wrap.querySelector('pre');
    if (!b || !pre) return;
    b.addEventListener('click', function() {
      var text = pre.innerText;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function() {
          b.textContent = '已複製';
          b.classList.add('copied');
          setTimeout(function() { b.textContent = '複製'; b.classList.remove('copied'); }, 1400);
        });
      }
    });
  });

  /* Topology example tabs */
  document.querySelectorAll('.tabs').forEach(function(group) {
    var btns = group.querySelectorAll('.tab-btn');
    var panels = group.querySelectorAll('.tab-panel');
    btns.forEach(function(tb) {
      tb.addEventListener('click', function() {
        var key = tb.getAttribute('data-tab');
        btns.forEach(function(x) { x.classList.toggle('active', x === tb); });
        panels.forEach(function(p) { p.classList.toggle('active', p.getAttribute('data-panel') === key); });
      });
    });
  });

  /* Interactive checklist */
  document.querySelectorAll('.chk-list li').forEach(function(li) {
    var cb = li.querySelector('input[type="checkbox"]');
    li.addEventListener('click', function(e) {
      if (e.target !== cb) cb.checked = !cb.checked;
      li.classList.toggle('done', cb.checked);
    });
  });

  /* Scrollspy for left sidebar & right TOC */
  var secs = Array.prototype.slice.call(document.querySelectorAll('main section[id]'));
  var sideLinks = document.querySelectorAll('.side-link');
  var tocLinks = document.querySelectorAll('.toc a');
  function onScroll() {
    var y = window.scrollY + 110;
    var current = secs[0] ? secs[0].id : '';
    for (var i = 0; i < secs.length; i++) {
      if (secs[i].offsetTop <= y) current = secs[i].id;
    }
    sideLinks.forEach(function(a) { a.classList.toggle('active', a.getAttribute('href') === '#' + current); });
    tocLinks.forEach(function(a) { a.classList.toggle('active', a.getAttribute('href') === '#' + current); });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
})();
