import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const raw = 'https://raw.githubusercontent.com/Ruthlessa/1/main';
const source = await readFile(new URL('../deploy/worker.js', import.meta.url));
const moduleUrl = 'data:text/javascript;base64,' + source.toString('base64');
let instance = 0;

async function worker(t, upstream) {
  t.mock.method(globalThis, 'fetch', upstream);
  // Load as an ES module and give each test a fresh Worker cache.
  const { default: handler } = await import(moduleUrl + '#' + ++instance);
  return path => handler.fetch(new Request('https://gallery.example' + path));
}

test('root and index share the cached HTML response', async t => {
  const request = await worker(t, (url, options) => {
    assert.equal(url, raw + '/simple_image_viewer.html');
    assert.equal(options.cf.cacheTtl, 300);
    return new Response('<h1>Gallery</h1>');
  });

  for (const [path, cache] of [['/', 'MISS'], ['/index.html', 'HIT']]) {
    const response = await request(path);
    assert.equal(response.status, 200);
    assert.equal(response.headers.get('Content-Type'), 'text/html; charset=UTF-8');
    assert.equal(response.headers.get('Cache-Control'), 'max-age=300');
    assert.equal(response.headers.get('X-Cache'), cache);
    assert.equal(await response.text(), '<h1>Gallery</h1>');
  }
  assert.equal(fetch.mock.callCount(), 1);
});

test('proxies image bytes and caches separately for each image path', async t => {
  const images = new Map([
    [raw + '/images1/1.jpg', { bytes: [255, 216, 255], type: 'image/pjpeg' }],
    [raw + '/images12/1.jpg', { bytes: [0, 128, 255] }],
  ]);
  const request = await worker(t, (url, options) => {
    assert.equal(options.cf.cacheTtl, 3600);
    assert.ok(images.has(url), 'Unexpected upstream URL: ' + url);
    const { bytes, type } = images.get(url);
    return new Response(Uint8Array.from(bytes), {
      headers: type ? { 'Content-Type': type } : {},
    });
  });

  for (const [path, hit, bytes, type] of [
    ['/images1/1.jpg', 'MISS', [255, 216, 255], 'image/pjpeg'],
    ['/images12/1.jpg', 'MISS', [0, 128, 255], 'image/jpeg'],
    ['/images1/1.jpg?reload=1', 'HIT', [255, 216, 255], 'image/pjpeg'],
  ]) {
    const response = await request(path);
    assert.equal(response.status, 200);
    assert.equal(response.headers.get('X-Cache'), hit);
    assert.equal(response.headers.get('Content-Type'), type);
    assert.equal(response.headers.get('Cache-Control'), 'max-age=86400');
    assert.deepEqual([...new Uint8Array(await response.arrayBuffer())], bytes);
  }
  assert.equal(fetch.mock.callCount(), 2);
});

test('upstream failures return 502 and do not poison the image cache', async t => {
  let attempts = 0;
  const request = await worker(t, url => {
    if (url.endsWith('.html')) throw new Error('upstream disconnected');
    if (++attempts === 1) return new Response(null, { status: 503 });
    return new Response(Uint8Array.of(255));
  });

  const html = await request('/');
  assert.equal(html.status, 502);
  assert.match(await html.text(), /Failed to load viewer/);

  const failure = await request('/images2/751.jpg');
  assert.equal(failure.status, 502);
  assert.match(await failure.text(), /HTTP 503/);

  const recovered = await request('/images2/751.jpg');
  assert.equal(recovered.status, 200);
  assert.equal(recovered.headers.get('X-Cache'), 'MISS');
  assert.equal(attempts, 2);
});

test('unmatched paths return 404 without fetching upstream', async t => {
  const request = await worker(t, () => assert.fail('Unexpected upstream request'));
  for (const path of ['/other', '/images/1.jpg', '/images1/1.png']) {
    const response = await request(path);
    assert.equal(response.status, 404);
    assert.equal(await response.text(), 'Not found');
  }
  assert.equal(fetch.mock.callCount(), 0);
});
