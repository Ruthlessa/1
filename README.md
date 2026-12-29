# 影像随机画廊 · dmoe.cc 自动收录

从 [dmoe.cc/random.php](https://www.dmoe.cc/random.php) 定时拉取随机图，MD5 去重，自动按文件夹滚动存储，并自动生成图片查看器 HTML。

## 仓库结构

```
├── images1/ images2/ images3/ …   # 图片目录，每目录上限 ~900MB 自动开新目录
├── .image_hashes/hashes.md5       # MD5 指纹库，去重用
├── scripts/
│   ├── fetch_images.sh            # 拉取脚本（curl + MD5 去重）
│   └── generate_viewer.py          # 整页重写 simple_image_viewer.html
├── deploy/
│   ├── worker.js                   # Cloudflare Worker（代理 HTML + 图片）
│   ├── wrangler.toml
│   └── package.json
├── .github/workflows/fetch-images.yml   # 定时拉取 workflow
├── simple_image_viewer.html       # 由 generate_viewer.py 自动生成，请勿手改
├── wrangler.jsonc
└── README.md
```

## 自动流程（GitHub Actions）

每 12 小时（UTC cron `0 */12 * * *`）自动跑：

1. `scripts/fetch_images.sh` 拉新图（默认 10 张，最多尝试 60 次）
2. `scripts/generate_viewer.py` 整页重写查看器 HTML
3. `git rebase origin/main` + `git push`

也可在 GitHub 页面手动 `Run workflow`，并指定：
- `batch_size`：本次要拉多少张新图（默认 10）
- `max_tries`：最多下载尝试次数（默认 60）

## 手动使用

```bash
# 拉 20 张新图
./scripts/fetch_images.sh 20 120

# 重新生成查看器 HTML
python3 scripts/generate_viewer.py
```

环境变量：
- `PER_DIR_LIMIT_MB=900` —— 单文件夹容量上限，超过自动开 `imagesN+1/`
- `ADDED_LIMIT_MB=0` —— 增量大小限制（0 表示不限制）

## 查看器特性

- 随机一张 / 检索指定编号 / 浏览全部
- 双 CDN 兜底：`raw.githubusercontent.com` → `cdn.jsdelivr.net`
- 加载失败自动换图，报错板带 Retry 按钮
- 画廊风格设计（Fraunces 衬线 + IBM Plex Mono）

## 部署（Cloudflare Workers）

```bash
cd deploy
npm install
npx wrangler deploy
```

Worker 会代理 `simple_image_viewer.html` 和 `/images*/…jpg` 请求。
