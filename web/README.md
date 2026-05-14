# rag-notes 前端（Vue 3 + Vite + TypeScript）

## 开发

1. 启动后端（仓库根目录）：

   ```bash
   uvicorn src.api.server:app --reload --host 127.0.0.1 --port 8000
   ```

2. 启动前端：

   ```bash
   cd web && npm install && npm run dev
   ```

浏览器访问 Vite 提示的地址（默认 `http://127.0.0.1:5173`）。请求会发到同源 `/api/*`，由 Vite 代理到 `http://127.0.0.1:8000`（路径会去掉 `/api` 前缀）。

## 生产构建

```bash
cd web && npm run build
```

静态文件在 `web/dist/`。若 API 不在同源 `/api` 下，构建时设置 `VITE_API_BASE`，例如：

```bash
VITE_API_BASE=https://api.example.com npm run build
```

后端已配置常见 Vite 端口的 CORS；若使用自定义域名或端口，请在 `src/api/server.py` 的 `CORSMiddleware` 中补充 `allow_origins`。
