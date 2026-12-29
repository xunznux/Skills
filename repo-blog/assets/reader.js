// 页面、目录和锚点始终由 HTML 提供。增强功能只使用随书生成的 pages。
(() => {
  const root = document.documentElement;
  const one = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const theme = one('button.theme');
  const focus = one('button.focus');
  const menus = all('details.mobile-book, details.mobile-outline');
  const dialog = one('dialog.search');
  const input = dialog.querySelector('input[type=search]');
  const results = dialog.querySelector('.results');
  const bar = one('.progress');
  root.classList.add('js');

  function label(button, active, title) {
    button.setAttribute('aria-pressed', String(active));
    button.setAttribute('aria-label', title);
    button.title = title;
  }

  const themeKey = 'repo-blog:theme';
  const local = location.protocol === 'file:';
  let saved;
  try { saved = localStorage.getItem(themeKey); } catch {}
  function setTheme(value) {
    const light = value === 'light';
    root.dataset.theme = light ? 'light' : 'dark';
    label(theme, light, light ? '切换到深色模式' : '切换到浅色模式');
    try { localStorage.setItem(themeKey, root.dataset.theme); } catch {}
  }
  const requested = local && new URLSearchParams(location.search).get('theme');
  setTheme(requested || saved);
  let carryTheme = requested || saved === 'light';
  theme.onclick = () => {
    carryTheme = true;
    setTheme(root.dataset.theme === 'dark' ? 'light' : 'dark');
  };

  // 某些浏览器把每个 file: 页面放入不同存储区。仅在打开同书页面时携带选择。
  if (local) document.addEventListener('click', event => {
    if (!carryTheme) return;
    const a = event.target.closest('a[href]');
    if (!a || !/^[a-z][a-z0-9-]*\.html(#|$)/.test(a.getAttribute('href'))) return;
    const href = a.getAttribute('href');
    a.search = '?theme=' + root.dataset.theme;
    setTimeout(() => a.setAttribute('href', href), 0);
  });

  function revealCurrent(book = one('.book')) {
    const current = book.querySelector('a[aria-current]');
    if (!current || !book.clientHeight) return;
    const box = book.getBoundingClientRect(), item = current.getBoundingClientRect();
    if (item.top < box.top || item.bottom > box.bottom)
      book.scrollTop += item.top - box.top - book.clientHeight / 3;
  }
  focus.onclick = () => {
    const reading = document.body.classList.toggle('focused');
    const title = reading ? '退出沉浸' : '沉浸阅读';
    label(focus, reading, title);
    focus.querySelector('span').textContent = title;
    if (!reading) revealCurrent();
    track();
  };
  label(focus, false, '沉浸阅读');

  function closeMenus(except) {
    for (const menu of menus) if (menu !== except) menu.open = false;
  }
  for (const menu of menus) menu.ontoggle = () => {
    if (menu.open) {
      closeMenus(menu);
      revealCurrent(menu.querySelector('div'));
    }
  };
  document.addEventListener('click', event => {
    const keep = menus.find(menu => menu.contains(event.target));
    closeMenus(event.target.closest('a') ? null : keep);
  });

  function choose(link) {
    results.querySelector('[aria-current]')?.removeAttribute('aria-current');
    if (!link) return;
    link.setAttribute('aria-current', 'true');
    link.scrollIntoView({block: 'nearest'});
  }
  function search() {
    const term = input.value.trim().toLowerCase();
    const hits = [], other = [];
    for (const [slug, title, full] of pages) {
      const text = full.startsWith(title) ? full.slice(title.length).trim() : full;
      const match = title.toLowerCase().includes(term);
      const at = text.toLowerCase().indexOf(term);
      if (!match && at < 0) continue;
      const start = Math.max(0, at - 24), end = start + 90;
      const link = document.createElement('a');
      const head = document.createElement('strong');
      const info = document.createElement('span');
      link.href = slug + '.html';
      head.textContent = title;
      info.textContent = (start ? '…' : '') + text.slice(start, end) + (text.length > end ? '…' : '');
      link.append(head, info);
      (match ? hits : other).push(link);
    }
    results.replaceChildren(...hits, ...other);
    if (!results.firstChild) results.textContent = '没有找到相关内容，试试其他关键词。';
    choose(results.firstElementChild);
  }
  function openSearch() {
    closeMenus();
    if (!dialog.open) dialog.showModal();
    input.focus();
    input.select();
    search();
  }
  all('.search-open').forEach(button => button.onclick = openSearch);
  dialog.querySelector('.close-search').onclick = () => dialog.close();
  input.oninput = event => { if (!event.isComposing) search(); };
  input.oncompositionend = search;
  document.addEventListener('keydown', event => {
    if (event.isComposing || event.keyCode === 229) return;
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      openSearch();
    } else if (event.key === 'Escape') {
      if (dialog.open) dialog.close();
      else closeMenus();
    } else if (dialog.open && event.target === input) {
      const current = results.querySelector('[aria-current]');
      if (!current) return;
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        choose(event.key === 'ArrowDown'
          ? current.nextElementSibling || results.firstElementChild
          : current.previousElementSibling || results.lastElementChild);
      } else if (event.key === 'Enter') {
        event.preventDefault();
        current.click();
      }
    }
  });

  const outline = all('.outline a[href^="#"]').map(link =>
    [link, document.getElementById(decodeURIComponent(link.hash.slice(1)))])
    .filter(([, heading]) => heading);
  const linked = new Set(outline.map(([, heading]) => heading));
  const headings = all('article [id]').filter(heading => linked.has(heading));
  let previous;
  function track() {
    const max = root.scrollHeight - innerHeight;
    const position = max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 1;
    if (bar) bar.style.transform = 'scaleX(' + position + ')';
    if (!headings.length) return;
    const edge = parseFloat(getComputedStyle(headings[0]).scrollMarginTop) + 8;
    let active = headings[0];
    for (const heading of headings) {
      if (heading.getBoundingClientRect().top > edge) break;
      active = heading;
    }
    if (scrollY >= max - 1) {
      const target = one('article :target');
      if (linked.has(target) && target.getBoundingClientRect().top >= edge - 10) active = target;
      else if (max > 0) active = headings.at(-1);
    }
    if (active === previous) return;
    previous = active;
    for (const [link, heading] of outline) {
      if (heading === active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    revealCurrent(one('.local'));
  }
  window.addEventListener('scroll', track, {passive: true});
  window.addEventListener('hashchange', track);
  window.addEventListener('resize', () => { revealCurrent(); track(); });
  window.addEventListener('load', track);
  revealCurrent();
  const tab = one('.tabs .active');
  if (tab) {
    const tabs = one('.tabs');
    const box = tabs.getBoundingClientRect(), item = tab.getBoundingClientRect();
    if (item.right > box.right) tabs.scrollLeft += item.left - box.left - box.width / 3;
  }
  if (!/Mac|iPhone|iPad/.test(navigator.platform)) one('kbd').textContent = 'Ctrl K';
  track();
})();
