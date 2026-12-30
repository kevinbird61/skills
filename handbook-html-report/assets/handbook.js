
(function() {
  const htmlEl = document.documentElement;
  const btnTheme = document.getElementById('btn-theme');
  const btnDeck = document.getElementById('btn-deck');
  const btnPrev = document.getElementById('btn-prev');
  const btnNext = document.getElementById('btn-next');
  const pagerLabel = document.getElementById('pager-label');
  const sections = Array.from(document.querySelectorAll('section.doc-section'));
  const navLinks = Array.from(document.querySelectorAll('.nav-link'));
  const tocLinks = Array.from(document.querySelectorAll('.toc-link'));
  let curIdx = 0;

  /* 1. Light / Dark Theme Toggle */
  function toggleTheme() {
    const next = htmlEl.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    htmlEl.setAttribute('data-theme', next);
    btnTheme.textContent = next === 'dark' ? '☼ 切換淺色 (T)' : '◐ 切換深/淺色 (T)';
  }
  btnTheme.addEventListener('click', toggleTheme);

  /* 2. Interactive 5-Layer Architecture Stepper */
  const svgArch = document.querySelector('.arch-interactive');
  const layerGroups = svgArch ? Array.from(svgArch.querySelectorAll('.layer-grp')) : [];
  const stepBtns = Array.from(document.querySelectorAll('.step-btn'));

  function selectStep(stepNum) {
    if (!svgArch || stepNum > layerGroups.length) return;
    stepBtns.forEach(b => b.classList.toggle('active', Number(b.dataset.step) === stepNum));
    if (stepNum === 0) {
      svgArch.classList.remove('dimmed');
      layerGroups.forEach(g => g.classList.remove('hl'));
    } else {
      svgArch.classList.add('dimmed');
      layerGroups.forEach(g => {
        g.classList.toggle('hl', Number(g.dataset.layer) === stepNum);
      });
    }
  }
  stepBtns.forEach(b => {
    b.addEventListener('click', () => selectStep(Number(b.dataset.step)));
  });

  /* 3. Section Navigation & Scrollspy */
  function setActiveSection(idx, scrollIntoViewFlag) {
    curIdx = (idx + sections.length) % sections.length;
    sections.forEach((s, i) => s.classList.toggle('deck-active', i === curIdx));
    navLinks.forEach((a, i) => a.classList.toggle('active', i === curIdx));
    tocLinks.forEach((a, i) => a.classList.toggle('active', i === curIdx));
    pagerLabel.textContent = String(curIdx + 1).padStart(2, '0') + ' / ' + String(sections.length).padStart(2, '0');
    if (scrollIntoViewFlag && !document.body.classList.contains('deck')) {
      sections[curIdx].scrollIntoView({ behavior: 'smooth', block: 'start' });
    } else if (document.body.classList.contains('deck')) {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
  }

  function syncScrollSpy() {
    if (document.body.classList.contains('deck')) return;
    let found = 0;
    sections.forEach((s, i) => {
      const rect = s.getBoundingClientRect();
      if (rect.top <= 180) found = i;
    });
    curIdx = found;
    navLinks.forEach((a, i) => a.classList.toggle('active', i === curIdx));
    tocLinks.forEach((a, i) => a.classList.toggle('active', i === curIdx));
    pagerLabel.textContent = String(curIdx + 1).padStart(2, '0') + ' / ' + String(sections.length).padStart(2, '0');
  }
  window.addEventListener('scroll', syncScrollSpy, { passive: true });

  /* 4. Deck Mode Toggle */
  function toggleDeck() {
    const on = document.body.classList.toggle('deck');
    btnDeck.classList.toggle('active', on);
    btnDeck.textContent = on ? '✕ 結束簡報 (Esc)' : '▣ 簡報模式 (F)';
    setActiveSection(curIdx, false);
  }
  btnDeck.addEventListener('click', toggleDeck);
  btnPrev.addEventListener('click', () => setActiveSection(curIdx - 1, true));
  btnNext.addEventListener('click', () => setActiveSection(curIdx + 1, true));

  /* 5. Keyboard Shortcuts */
  document.addEventListener('keydown', (e) => {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    if (e.key === 't' || e.key === 'T') {
      e.preventDefault();
      toggleTheme();
    } else if (e.key === 'f' || e.key === 'F') {
      e.preventDefault();
      toggleDeck();
    } else if (e.key === 'Escape' && document.body.classList.contains('deck')) {
      e.preventDefault();
      toggleDeck();
    } else if (e.key === 'ArrowRight' || e.key === 'PageDown') {
      e.preventDefault();
      setActiveSection(curIdx + 1, true);
    } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
      e.preventDefault();
      setActiveSection(curIdx - 1, true);
    } else if (e.key >= '0' && e.key <= '9') {
      selectStep(Number(e.key));
    }
  });
})();
