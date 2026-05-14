# rag_notes

本项目是一个面向本地 Markdown 笔记目录的 RAG（Retrieval-Augmented Generation）系统，支持增量索引、向量检索与带引用回答。

技术栈：

- LangChain
- Qdrant
- 讯飞开放平台 Embedding
- 阿里云百炼（DashScope LLM，OpenAI 兼容模式）

## 功能概览

- 增量索引：基于 `sha256 + sqlite` 检测新增/修改/删除文件
- 结构化分块：Markdown 标题切分 + 递归切分
- 向量存储：Qdrant Collection + Payload 索引
- 问答链路：向量检索 + 简易重排 + LLM 生成
- 引用输出：返回 `path#heading` 级别来源信息
- 接口方式：CLI + FastAPI

## 目录结构

```text
rag_notes/
├── README.md
├── design.md
├── config.yaml
├── .env.example
├── pyproject.toml
├── src/
│   ├── ingest/
│   ├── embeddings/
│   ├── store/
│   ├── retrieve/
│   ├── chain/
│   ├── api/
│   └── cli.py
└── tests/
```

## 环境要求

- Python >= 3.10
- Qdrant（本地或远程可访问）
- 讯飞 Embedding 鉴权参数（环境变量 `XFYUN_APPID`、`XFYUN_API_KEY`、`XFYUN_API_SECRET`）
- DashScope API Key（环境变量 `DASHSCOPE_API_KEY`，用于 LLM）

## 快速开始

### 1) 安装依赖

```bash
pip install -e .
```

### 2) 配置环境变量

复制示例文件并填写密钥：

```bash
cp .env.example .env
```

`.env` 示例：

```env
XFYUN_APPID=xxxxxxxx
XFYUN_API_KEY=xxxxxxxx
XFYUN_API_SECRET=xxxxxxxx
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxx
QDRANT_URL=http://localhost:6333
```

### 3) 调整配置

编辑 `config.yaml`，重点关注：

- `notes_dir`: 你的 Markdown 笔记目录
- `qdrant.url`: Qdrant 地址
- `qdrant.collection`: 集合名
- `embedding.provider`: 默认 `xfyun`
- `embedding.model`: 默认 `spark-embedding`
- `llm.model`: 默认 `qwen-plus`

### 4) 建立索引

```bash
 ./.venv/bin/rag index
 
rag index
```

首次会全量索引，后续会做增量更新。

### 5) 提问

```bash
rag ask "总结一下我笔记里关于 RAG 的关键流程"
```

输出为 JSON，包含：

- `answer`: 回答内容
- `citations`: 引用片段（`path`、`heading`、`snippet`）

## 启动 API 服务

```bash
uvicorn src.api.server:app --reload
```

默认接口：

- `GET /health`: 健康检查
- `POST /reindex`: 触发索引
- `GET /ask?q=...`: 问答

## 配置说明

`config.yaml` 中关键字段：

- `state_db`: 索引状态数据库（sqlite）路径
- `splitter.chunk_size/chunk_overlap`: 分块参数
- `retriever.top_k`: 召回数
- `retriever.rerank_top_n`: 返回候选数
- `embedding.dimensions`: 向量维度（需与 Qdrant 一致）

## 常见问题

- Q: 报错 `XFYUN_APPID/XFYUN_API_KEY/XFYUN_API_SECRET is not set`
  - A: 检查 `.env` 是否存在，且当前 shell 已加载环境变量

- Q: Qdrant 连接失败
  - A: 检查 `qdrant.url` 是否可访问，确认 Qdrant 已启动

- Q: 修改 embedding 模型后检索异常
  - A: 维度可能不一致，请重建 collection 后重新索引

## 当前实现说明

当前版本为 MVP，已覆盖核心链路。后续可扩展：

- 接入真实 reranker（如 `bge-reranker-v2-m3`）
- Multi-Query 检索改写
- Parent Document 扩展
- Hybrid Search（dense + sparse）
- Web 前端（Streamlit/Next.js）

## 安全建议

- 不要把 API Key 硬编码进代码
- `.env` 应加入 `.gitignore`
- 生产环境建议为 API Key 配置用量告警


# 终端 1：后端
uvicorn src.api.server:app --reload --host 127.0.0.1 --port 8000

# 终端 2：前端
cd web && npm install && npm run dev