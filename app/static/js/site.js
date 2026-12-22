const toggle = document.querySelector('#toggle');
toggle?.addEventListener('click', () => {
  const open = toggle.getAttribute('aria-expanded') !== 'true';
  toggle.setAttribute('aria-expanded', open);
  toggle.textContent = open ? 'Закрыть' : 'Меню';
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && toggle?.getAttribute('aria-expanded') === 'true') {
    toggle.click();
    toggle.focus();
  }
});
const dialog = document.querySelector('dialog');
document.querySelectorAll('[data-zoom]').forEach(b => b.onclick = () => dialog.showModal());
document.querySelector('#close')?.addEventListener('click', () => dialog.close());
dialog?.querySelector('img').addEventListener('click', e => e.target.classList.toggle('zoom'));
if (dialog) {
  if (location.hash === '#view') dialog.showModal();
  dialog.addEventListener('close', () => {
    dialog.querySelector('img').classList.remove('zoom');
    if (location.hash === '#view') history.replaceState(null, '', location.pathname + location.search);
  });
}

const filters = document.querySelector('.filters');
filters?.querySelectorAll('select').forEach(el => el.onchange = () => filters.requestSubmit());
document.querySelectorAll('input[required]:not([type=password]),textarea[required]').forEach(el => {
  el.addEventListener('input', () => el.setCustomValidity(!el.value.trim() ? 'Заполните поле' : ''));
});
const upload = document.querySelector('input[type=file]');
if (upload) {
  upload.accept = '.doc,.docx,.xls,.xlsx,.odt,.pdf';
  upload.onchange = () => {
    const file = upload.files[0];
    upload.setCustomValidity(file && (file.size > 10485760 || !/\.(docx?|xlsx?|odt|pdf)$/i.test(file.name)) ? 'Проверьте размер и формат файла' : '');
    upload.reportValidity();
  };
}
const thread = document.querySelector('#thread');
if (thread) {
  thread.scrollTop = thread.scrollHeight;
  setInterval(async () => {
    if (document.hidden) return;
    try {
      const r = await fetch('?partial=1');
      if (r.redirected) return location.reload();
      if (!r.ok) return;
      const html = await r.text();
      if (thread.innerHTML.trim() !== html.trim()) {
        thread.innerHTML = html;
        thread.scrollTop = thread.scrollHeight;
      }
    } catch { thread.setAttribute('aria-label','Ожидание соединения'); }
  }, 3000);
}

const slides = Array.from(document.querySelectorAll('.slide'));
const paintingLinks = document.querySelectorAll('.controls .spread a');
paintingLinks.forEach((link, index) => {
  link.setAttribute('aria-keyshortcuts', index ? 'ArrowRight' : 'ArrowLeft');
});
document.addEventListener('keydown', event => {
  if (!['ArrowLeft', 'ArrowRight'].includes(event.key) || event.defaultPrevented ||
      event.ctrlKey || event.altKey || event.metaKey || event.shiftKey || event.isComposing ||
      event.target.isContentEditable || event.target.closest('input, textarea, select') ||
      toggle?.getAttribute('aria-expanded') === 'true') return;
  const forward = event.key === 'ArrowRight';
  const link = paintingLinks[forward ? 1 : 0];
  if (!link && slides.length < 2) return;
  event.preventDefault();
  if (event.repeat) return;
  if (link) {
    location.assign(link.href + (dialog?.open ? '#view' : ''));
  } else {
    document.querySelector(forward ? '[data-step="1"]' : '[data-step="-1"]').click();
  }
});
if (slides.length > 1) {
  let index = 0;
  const controls = document.querySelector('.switch');
  controls.hidden = false;
  controls.addEventListener('click', event => {
    const button = event.target.closest('[data-step]');
    if (!button) return;
    slides[index].classList.remove('current');
    index = (index + Number(button.dataset.step) + slides.length) % slides.length;
    const slide = slides[index];
    slide.classList.add('current');
    document.querySelector('.enter a').href = slide.dataset.link;
    document.querySelector('#position').textContent = String(index + 1).padStart(2, '0');
    document.querySelector('#caption').textContent = slide.dataset.caption;
  });
}

const issue = document.querySelector('.issue');
if (issue && issue.querySelector('.pages')) {
  const articles = [...issue.querySelectorAll('.canvas')];
  let index = 0;
  let page = 0;
  const current = () => articles[index];
  function paginate() {
    const text = current().querySelector('.pages');
    const bar = current().querySelector('.page-nav');
    bar.hidden = true;
    if (!text.clientWidth) return;
    if (text.scrollWidth > text.clientWidth + 1) bar.hidden = false;
    const total = Math.round(text.scrollWidth / text.clientWidth);
    page = Math.max(0, Math.min(page, total - 1));
    text.scrollLeft = page * text.getBoundingClientRect().width;
    bar.querySelector('span').textContent = (page + 1) + ' / ' + total;
    bar.querySelector('[data-page="-1"]').disabled = page === 0;
    bar.querySelector('[data-page="1"]').disabled = page === total - 1;
  }
  function showArticle(step) {
    current().hidden = true;
    index = (index + step + articles.length) % articles.length;
    current().hidden = false;
    page = 0;
    if (articles.length > 1) {
      issue.querySelector('.issue-nav').hidden = false;
      issue.querySelector('#issue-number').textContent = (index + 1) + ' / ' + articles.length;
    }
    paginate();
  }
  issue.addEventListener('click', event => {
    const { issue:step, page:delta } = event.target.dataset;
    if (step) showArticle(Number(step));
    if (delta) {
      page += Number(delta);
      paginate();
    }
  });
  document.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
        toggle?.getAttribute('aria-expanded') === 'true') return;
    if (!['ArrowLeft','ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    const step = event.key === 'ArrowRight' ? 1 : -1;
    if (current().querySelector('.page-nav').hidden && articles.length > 1) showArticle(step);
    else {
      page += step;
      paginate();
    }
  });
  showArticle(0);
  document.fonts.ready.then(paginate);
  new ResizeObserver(paginate).observe(issue);
}
