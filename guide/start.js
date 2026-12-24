// Copy buttons, and source marks that open the official words. Shared by both languages.
const timers = new WeakMap();
const words = document.documentElement.lang === 'hy'
  ? { copied: 'Պատճենված է', selected: 'Ընտրված է, սեղմեք ⌘C' }
  : { copied: 'Copied', selected: 'Selected, now press ⌘C' };

async function copy(button) {
  const source = button.dataset.copy ? document.getElementById(button.dataset.copy) : button;
  const tip = button.nextElementSibling;
  let message = words.copied;
  try {
    await navigator.clipboard.writeText(source.textContent.trim());
  } catch {
    getSelection().selectAllChildren(source); // a browser can refuse: leave the text selected
    message = words.selected;
  }
  clearTimeout(timers.get(button));
  tip.textContent = message;
  tip.classList.add('on');
  timers.set(button, setTimeout(() => { tip.classList.remove('on'); tip.textContent = ''; }, 2000));
}

function open(mark, show) {
  mark.setAttribute('aria-expanded', show);
  document.getElementById(mark.getAttribute('aria-controls')).hidden = !show;
}

// Without this script the words are simply visible.
for (const mark of document.querySelectorAll('.source')) open(mark, false);

document.addEventListener('click', (event) => {
  const button = event.target.closest('.copy button');
  if (button) copy(button);
  const mark = event.target.closest('.source');
  if (mark) open(mark, mark.getAttribute('aria-expanded') !== 'true');
});
