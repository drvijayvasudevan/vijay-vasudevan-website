/* ═══════════════════════════════════════════════════════════
   Vijay Vasudevan — shared site script
   1. Phone menu (button turns into an X while open)
   2. Research topic filters
   3. Field Notes filter buttons: tell screen readers which is on
   4. Homepage: show the 4 newest Field Notes from blog.html
   5. Gentle fade-ins (skipped if the visitor prefers less motion)
   ═══════════════════════════════════════════════════════════ */

document.documentElement.classList.add('js');

document.addEventListener('DOMContentLoaded', () => {

  /* ── 1. Phone menu ──────────────────────────────────────── */
  const menuBtn = document.querySelector('.menu-btn');
  const nav = document.getElementById('site-menu');

  if (menuBtn && nav) {
    const label = menuBtn.querySelector('.menu-label');
    const setOpen = (open) => {
      nav.classList.toggle('is-open', open);
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (label) label.textContent = open ? 'Close' : 'Menu';
    };
    menuBtn.addEventListener('click', () => {
      setOpen(menuBtn.getAttribute('aria-expanded') !== 'true');
    });
    // Escape closes the menu and returns focus to the button
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && menuBtn.getAttribute('aria-expanded') === 'true') {
        setOpen(false);
        menuBtn.focus();
      }
    });
    // Tapping outside the header closes it
    document.addEventListener('click', (e) => {
      if (!e.target.closest('.site-header')) setOpen(false);
    });
  }

  /* ── 2. Research topic filters ──────────────────────────── */
  const pills = document.querySelectorAll('.filter-pill[data-topic]');
  const pubs = document.querySelectorAll('.pub[data-topic]');
  const status = document.getElementById('filter-status');

  pills.forEach((pill) => {
    pill.addEventListener('click', () => {
      const topic = pill.dataset.topic;
      pills.forEach((p) => p.setAttribute('aria-pressed', p === pill ? 'true' : 'false'));
      let shown = 0;
      pubs.forEach((pub) => {
        const match = topic === 'all' || pub.dataset.topic === topic;
        pub.hidden = !match;
        if (match) shown += 1;
      });
      if (status) {
        status.textContent = `Showing ${shown} publication${shown === 1 ? '' : 's'}` +
          (topic === 'all' ? '' : ` on ${pill.textContent.trim()}`) + '.';
      }
    });
  });

  /* ── 3. Field Notes filter buttons (built by build_blog.py) ─ */
  const filterBtns = document.querySelectorAll('.filter-btn[data-tag]');
  if (filterBtns.length) {
    const sync = () => filterBtns.forEach((b) =>
      b.setAttribute('aria-pressed', b.classList.contains('active') ? 'true' : 'false'));
    sync();
    filterBtns.forEach((b) => b.addEventListener('click', () => setTimeout(sync, 0)));

    // Tags on each card can also filter: make them keyboard-usable
    document.querySelectorAll('.blog-tag[data-filter-tag]').forEach((tag) => {
      tag.setAttribute('role', 'button');
      tag.setAttribute('tabindex', '0');
      tag.setAttribute('aria-label', `Show notes tagged ${tag.textContent.trim()}`);
      tag.addEventListener('click', () => setTimeout(sync, 0));
      tag.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); tag.click(); }
      });
    });
  }

  /* ── 4. Homepage: newest Field Notes ────────────────────── */
  const latest = document.getElementById('latest-notes');
  if (latest && window.fetch && window.DOMParser) {
    fetch('blog.html')
      .then((r) => (r.ok ? r.text() : Promise.reject()))
      .then((html) => {
        const doc = new DOMParser().parseFromString(html, 'text/html');
        const cards = [...doc.querySelectorAll('.blog-card')].slice(0, 4);
        if (!cards.length) return;
        latest.innerHTML = '';
        cards.forEach((card) => {
          const link = card.querySelector('h3 a');
          const date = card.querySelector('.blog-date');
          if (!link) return;
          const li = document.createElement('li');
          const a = document.createElement('a');
          a.href = link.getAttribute('href');
          a.textContent = link.textContent.trim();
          li.appendChild(a);
          if (date) {
            const meta = document.createElement('span');
            meta.className = 'note-meta';
            meta.textContent = date.textContent.trim();
            li.appendChild(meta);
          }
          latest.appendChild(li);
        });
      })
      .catch(() => { /* keep the list already in the page */ });
  }

  /* ── 5. Fade-ins ────────────────────────────────────────── */
  const fades = document.querySelectorAll('.fade-in');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) {
    fades.forEach((el) => el.classList.add('visible'));
  } else {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add('visible'); io.unobserve(e.target); }
      });
    }, { threshold: 0.05 });
    fades.forEach((el) => io.observe(el));
  }
});
