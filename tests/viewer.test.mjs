import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { runInNewContext } from 'node:vm';

const html = await readFile(new URL('../simple_image_viewer.html', import.meta.url), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const raw = 'https://raw.githubusercontent.com/Ruthlessa/1/main';
const mirror = 'https://cdn.jsdelivr.net/gh/Ruthlessa/1@main';

function gallery({ random = () => 0, storage = new Map() } = {}) {
  const images = [];
  const timers = [];
  let now = 0;
  const alerts = [];
  const elements = new Map();
  for (const id of ['view-btn', 'folder-btn', 'search-btn', 'image-number', 'image-container', 'retry-btn']) {
    const listeners = new Map();
    elements.set(id, {
      innerHTML: '',
      focused: false,
      focus() { this.focused = true; },
      addEventListener(event, fn) { listeners.set(event, fn); },
      click() { (this.onclick ?? listeners.get('click'))(); },
    });
  }
  runInNewContext(script, {
    document: { getElementById: id => elements.get(id), addEventListener() {} },
    Image: class {
      constructor() { images.push(this); }
      naturalWidth = 0;
    },
    Math: Object.assign(Object.create(Math), { random }),
    localStorage: {
      getItem: key => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, value),
    },
    alert: message => alerts.push(message),
    setTimeout: (callback, delay) => timers.push({ callback, due: now + delay }),
  }, { timeout: 1000 });

  const input = elements.get('image-number');
  return {
    images, alerts, input, storage,
    container: elements.get('image-container'),
    retry: () => elements.get('retry-btn').click(),
    random: () => elements.get('view-btn').click(),
    search(value) {
      input.value = value;
      elements.get('search-btn').click();
    },
    nextTimer() {
      timers.sort((a, b) => a.due - b.due);
      assert.ok(timers.length, 'Expected a scheduled retry or timeout');
      const { due, callback } = timers.shift();
      now = due;
      callback();
    },
  };
}

test('a search at a folder boundary falls back to the mirror for the same ID', () => {
  const viewer = gallery();
  viewer.search('751');
  const primary = viewer.images.at(-1);
  assert.equal(primary.src, raw + '/images2/751.jpg');

  primary.onerror();
  viewer.nextTimer();
  const fallback = viewer.images.at(-1);
  assert.equal(fallback.src, mirror + '/images2/751.jpg');

  fallback.onload();
  assert.ok(viewer.container.innerHTML.includes(fallback.src));
  assert.deepEqual(JSON.parse(viewer.storage.get('viewedImages')), [751]);
  assert.deepEqual(JSON.parse(viewer.storage.get('imageCache')), [[751, fallback.src]]);
});

test('a stalled primary request also tries the mirror', () => {
  const viewer = gallery();
  viewer.search('750');
  assert.equal(viewer.images.at(-1).src, raw + '/images1/750.jpg');
  viewer.nextTimer(); // Primary request times out without an onerror event.
  viewer.nextTimer(); // Retry starts.
  assert.equal(viewer.images.at(-1).src, mirror + '/images1/750.jpg');
});

test('invalid search bounds report an error without starting another image load', () => {
  const viewer = gallery();
  const max = Number(html.match(/id="image-number"[^>]* max="(\d+)"/)[1]);
  for (const value of ['', '0', String(max + 1)]) {
    viewer.input.focused = false;
    viewer.search(value);
    assert.equal(viewer.input.focused, true);
  }
  assert.equal(viewer.alerts.length, 3);
  assert.equal(viewer.images.length, 1, 'Only the initial preload should run');
});

test('random mode changes the image after both URLs fail', () => {
  // Start on image 1, then select a different image after both hosts fail.
  let picks = 0;
  const changing = gallery({ random: () => picks++ < 3 ? 0 : 0.5 });
  changing.random();
  const first = changing.images.at(-1);
  assert.equal(first.src, raw + '/images1/1.jpg');
  first.onerror();
  changing.nextTimer();
  const fallback = changing.images.at(-1);
  assert.equal(fallback.src, mirror + '/images1/1.jpg');

  fallback.onerror();
  changing.nextTimer();
  const replacement = new URL(changing.images.at(-1).src);
  assert.equal(replacement.origin, new URL(raw).origin);
  assert.ok(!replacement.pathname.endsWith('/1.jpg'));
});

test('exhausting both hosts offers links and Retry starts the original search again', () => {
  const viewer = gallery();
  viewer.search('1501');
  const primary = raw + '/images3/1501.jpg';
  const fallback = mirror + '/images3/1501.jpg';
  for (let attempt = 0; attempt < 20 && !viewer.container.innerHTML.includes('Retry'); attempt++) {
    const image = viewer.images.at(-1);
    assert.equal(image.src, attempt % 2 === 0 ? primary : fallback);
    image.onerror();
    if (!viewer.container.innerHTML.includes('Retry')) viewer.nextTimer();
  }
  assert.match(viewer.container.innerHTML, /1501\.jpg unavailable/);
  for (const url of [primary, fallback]) {
    assert.ok(viewer.container.innerHTML.includes('href="' + url + '"'));
  }
  assert.equal(viewer.storage.has('viewedImages'), false);

  const previous = viewer.images.at(-1);
  viewer.retry();
  const retried = viewer.images.at(-1);
  assert.notEqual(retried, previous);
  assert.equal(retried.src, primary);
  retried.onload();
  assert.deepEqual(JSON.parse(viewer.storage.get('viewedImages')), [1501]);
});
