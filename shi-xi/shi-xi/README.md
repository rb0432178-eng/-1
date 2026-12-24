# 🎃 万圣节重生系统（智能客服系统）

基于 **FastAPI + LangChain + DeepSeek + Streamlit** 的智能客服项目，支持多轮对话、流式输出、工单结构化抽取，以及万圣节主题前端界面。

## 功能

- 多轮对话：按 `session_id` 隔离并保存最近 3 轮历史
- 同步对话接口与 SSE 流式对话接口
- 工单字段抽取：`intent`、`emotion`、`order_id`
- Streamlit 万圣节主题聊天界面
- 统一响应格式与参数校验、异常处理

## 目录结构

```text
.
├── app/
│   ├── main.py                 # FastAPI 入口
│   ├── core/
│   │   └── conversation.py     # 会话历史管理
│   ├── prompts/
│   │   └── system_prompts.py   # 系统提示词
│   └── services/
│       ├── langchain_service.py # LangChain 对话与抽取服务
│       └── llm.py              # OpenAI 兼容模型适配器
├── frontend/
│   ├── streamlit_app.py        # Streamlit 前端
│   └── assets/
│       └── background.jpg      # 页面背景图
├── .env.example                # 环境变量模板
├── .gitignore
├── requirements.txt
└── README.md
```

## 快速开始

需要 Python 3.10 及以上版本。

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

复制环境变量模板并填写自己的 DeepSeek API Key：

```powershell
Copy-Item .env.example .env
```

`.env` 示例：

```dotenv
DEEPSEEK_API_KEY=你的_API_Key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat
```

## 启动

在项目根目录启动后端：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

也可以直接运行后端入口：

```powershell
.\.venv\Scripts\python.exe app\main.py
```

新开一个终端，在项目根目录启动前端：

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend\streamlit_app.py
```

打开浏览器访问前端：<http://localhost:8501>

后端接口文档：<http://127.0.0.1:8000/docs>

## 接口说明

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查 |
| POST | `/api/chat` | 同步多轮对话 |
| POST | `/api/chat/stream` | SSE 流式对话 |
| POST | `/api/extract` | 抽取工单字段 |
| POST | `/api/chat/reset?session_id=xxx` | 重置指定会话历史 |

同步对话请求示例：

```json
{
  "message": "帮我查一下订单 ORD001",
  "session_id": "demo-001",
  "temperature": 0.7
}
```

## 安全提醒

- `.env` 已被 `.gitignore` 忽略，**不要将真实 API Key 提交到 GitHub**；
- 只提交 `.env.example` 模板文件；
- 如果怀疑 Key 已泄露，请到 DeepSeek 控制台作废并重新生成；
- 不要提交 `.venv/`、`.idea/`、日志文件或本地运行状态目录。
