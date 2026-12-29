// Cloudflare Worker: 代理图片查看器与图片请求
// - /            -> 返回 simple_image_viewer.html（从 raw.githubusercontent 拉取）
// - /images*/... -> 代理对应图片，绕过浏览器端的 CORS/CDN 限制

const REPO = 'Ruthlessa/1';
const BRANCH = 'main';
const RAW_BASE = `https://raw.githubusercontent.com/${REPO}/${BRANCH}`;

// 轻量内存缓存（Worker 冷启动后短时间内有效）
const htmlCache = new Map();
const MAX_CACHE = 50;

async function fetchText(url) {
  const r = await fetch(url, { cf: { cacheTtl: 300 } });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.text();
}

async function fetchBytes(url) {
  const r = await fetch(url, { cf: { cacheTtl: 3600 } });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return { body: await r.arrayBuffer(), type: r.headers.get('content-type') || 'image/jpeg' };
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const path = url.pathname;

    // 1) 首页：返回 HTML
    if (path === '/' || path === '/index.html') {
      try {
        const cacheKey = 'html';
        if (htmlCache.has(cacheKey)) {
          return new Response(htmlCache.get(cacheKey), {
            headers: { 'Content-Type': 'text/html; charset=UTF-8', 'Cache-Control': 'max-age=300', 'X-Cache': 'HIT' },
          });
        }
        const html = await fetchText(`${RAW_BASE}/simple_image_viewer.html`);
        if (htmlCache.size >= MAX_CACHE) htmlCache.clear();
        htmlCache.set(cacheKey, html);
        return new Response(html, {
          headers: { 'Content-Type': 'text/html; charset=UTF-8', 'Cache-Control': 'max-age=300', 'X-Cache': 'MISS' },
        });
      } catch (e) {
        return new Response(`Failed to load viewer: ${e.message}`, { status: 502 });
      }
    }

    // 2) 图片代理：/images1/1.jpg, /images3/1525.jpg ...
    if (/^\/images\d+\/.+\.jpg$/.test(path)) {
      try {
        const cacheKey = path;
        if (htmlCache.has(cacheKey)) {
          const c = htmlCache.get(cacheKey);
          return new Response(c.body, {
            headers: { 'Content-Type': c.type, 'Cache-Control': 'max-age=86400', 'X-Cache': 'HIT' },
          });
        }
        const { body, type } = await fetchBytes(`${RAW_BASE}${path}`);
        if (htmlCache.size >= MAX_CACHE) htmlCache.clear();
        htmlCache.set(cacheKey, { body, type });
        return new Response(body, {
          headers: { 'Content-Type': type, 'Cache-Control': 'max-age=86400', 'X-Cache': 'MISS' },
        });
      } catch (e) {
        return new Response(`Image fetch failed: ${e.message}`, { status: 502 });
      }
    }

    // 3) 其他
    return new Response('Not found', {
      status: 404,
      headers: { 'Content-Type': 'text/plain' },
    });
  },
};
