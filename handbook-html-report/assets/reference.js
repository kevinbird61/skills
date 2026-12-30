
(function() {
  const htmlEl = document.documentElement;
  const btnTheme = document.getElementById('btn-theme');
  btnTheme.addEventListener('click', () => {
    const next = htmlEl.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    htmlEl.setAttribute('data-theme', next);
  });

  document.addEventListener('keydown', (e) => {
    if (e.target.tagName !== 'INPUT' && (e.key === 't' || e.key === 'T')) btnTheme.click();
  });

  const qInput = document.getElementById('q-input');
  const catBtns = Array.from(document.querySelectorAll('.flt-btn[data-cat]'));
  const grpBtns = Array.from(document.querySelectorAll('.grp-btn'));
  const rows = Array.from(document.querySelectorAll('.cmd-row'));
  const matchCount = document.getElementById('match-count');

  let curCat = 'all';
  let curGrp = 'all';

  function applyFilter() {
    const q = qInput.value.trim().toLowerCase();
    let shown = 0;
    rows.forEach(r => {
      const matchCat = (curCat === 'all' || r.dataset.cat === curCat);
      const matchGrp = (curGrp === 'all' || r.dataset.group === curGrp);
      const matchQ = (!q || r.dataset.search.includes(q));
      const vis = matchCat && matchGrp && matchQ;
      r.style.display = vis ? '' : 'none';
      if (vis) shown++;
    });
    matchCount.textContent = '顯示 ' + shown + ' 筆';
  }

  qInput.addEventListener('input', applyFilter);
  catBtns.forEach(b => {
    b.addEventListener('click', () => {
      catBtns.forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      curCat = b.dataset.cat;
      applyFilter();
    });
  });
  grpBtns.forEach(b => {
    b.addEventListener('click', () => {
      grpBtns.forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      curGrp = b.dataset.grp;
      applyFilter();
    });
  });
})();
