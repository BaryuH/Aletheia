export default function ({ parentElement, data }) {
  const find = (selector) => parentElement.querySelector(selector);
  const viewer = find('.viewer');
  const frame = find('.frame');
  const slider = find('input');
  const first = find('.first'), split = find('.split'), last = find('.last');
  const expand = find('.expand');
  const paired = Boolean(data.left);
  frame.style.setProperty('--ratio', data.ratio);
  frame.style.setProperty('--width', `calc(max(320px, 55vh) * ${data.ratio})`);
  function photo(src, label) {
    const image = new Image();
    image.alt = `${data.alt} · ${label}`;
    image.src = src;
    return image;
  }
  const photos = find('.photos');
  photos.replaceChildren(photo(data.right, data.after));
  for (const item of [first, split, last, slider, find('.legend')]) item.hidden = !paired;
  if (paired) {
    photos.append(photo(data.left, data.before));
    first.textContent = find('.legend span:first-child').textContent = data.before;
    last.textContent = find('.legend span:last-child').textContent = data.after;
    slider.setAttribute('aria-label', `So sánh ${data.before} và ${data.after}`);
  }
  function show(value) {
    slider.value = value;
    frame.style.setProperty('--cut', `${value}%`);
    slider.setAttribute('aria-valuetext', `${data.before}: ${value}%, ${data.after}: ${100 - value}%`);
    find('.seam').hidden = value === 0 || value === 100;
    find('.legend span:first-child').style.visibility = value < 24 ? 'hidden' : 'visible';
    find('.legend span:last-child').style.visibility = value > 76 ? 'hidden' : 'visible';
    first.setAttribute('aria-pressed', value === 100);
    split.setAttribute('aria-pressed', value > 0 && value < 100);
    last.setAttribute('aria-pressed', value === 0);
  }
  slider.oninput = () => show(slider.valueAsNumber);
  first.onclick = () => show(100);
  split.onclick = () => show(data.position || 50);
  last.onclick = () => show(0);
  show(paired ? data.position : 0);
  expand.hidden = !document.fullscreenEnabled;
  expand.onclick = () => document.fullscreenElement ? document.exitFullscreen() : viewer.requestFullscreen();
  viewer.onfullscreenchange = () => {
    expand.title = document.fullscreenElement ? 'Thu nhỏ ảnh' : 'Phóng to ảnh';
    expand.setAttribute('aria-label', expand.title);
  };
}
