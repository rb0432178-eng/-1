# app/main.py

import json
import os
import sys
import uuid
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

# 项目根目录加入 sys.path：既支持 `python app/main.py`，
# 也支持在项目根目录执行 `uvicorn app.main:app --reload`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Windows 控制台（GBK）打印 emoji 时会抛 UnicodeEncodeError，这里替换掉无法编码的字符
if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")
if sys.stderr is not None and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(errors="replace")

from app.core.conversation import ConversationManager
from app.services.langchain_service import LangChainChatService

# 加载项目根目录 .env
load_dotenv(dotenv_path=ROOT_DIR / ".env")

# 创建 FastAPI 应用
app = FastAPI(
    title="智能客服系统",
    description="Day03：LangChain + 流式输出 + Streamlit 最小界面",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 读取 DeepSeek 配置（兼容 BASE_URL 和 DEEPSEEK_BASE_URL）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = (
    os.getenv("DEEPSEEK_BASE_URL")
    or os.getenv("BASE_URL")
    or "https://api.deepseek.com/v1"
)
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL") or "deepseek-chat"

# 对话历史管理器：按 session_id 隔离，最多保留 3 轮
conversation_manager = ConversationManager(max_history=3)

langchain_service: LangChainChatService | None = None
if DEEPSEEK_API_KEY:
    # LangChain 对话服务：内部负责取历史、调模型、保存历史
    langchain_service = LangChainChatService(
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        model=DEEPSEEK_MODEL,
        conversation_manager=conversation_manager,
    )
else:
    print("未设置 DEEPSEEK_API_KEY，请在 .env 中配置")


class ChatRequest(BaseModel):
    """对话请求体"""

    message: str = Field(..., min_length=1, max_length=1000, description="用户消息")
    session_id: str | None = Field(None, description="会话ID，可选")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")


class ExtractRequest(BaseModel):
    """结构化抽取请求体"""

    text: str = Field(..., min_length=1, max_length=1000, description="待抽取文本")


def success_response(data=None, msg="success"):
    """统一成功响应：code=0"""
    return {"code": 0, "msg": msg, "data": data}


def error_response(code: int, msg: str, data=None):
    """统一错误响应：code 非 0"""
    return {"code": code, "msg": msg, "data": data}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Pydantic 参数校验失败 → 400 统一结构"""
    errors = [
        {"field": ".".join(str(x) for x in e["loc"]), "msg": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=400,
        content=error_response(400, "请求参数校验失败", errors),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    """主动抛出的 HTTPException → 统一结构"""
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(exc.status_code, str(exc.detail)),
    )


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    """未知异常 → 500 统一结构"""
    return JSONResponse(
        status_code=500,
        content=error_response(500, f"服务器内部错误: {exc}"),
    )


@app.get("/")
def root():
    return success_response(data={
        "service": "智能客服系统",
        "version": "3.0.0",
        "status": "running",
    })


@app.get("/health")
def health():
    return success_response(data={"status": "healthy"})


@app.post("/api/chat")
def chat_api(request: ChatRequest):
    """
    同步对话接口。
    路由只负责：取 session_id、调 service、返回统一响应。
    历史会话由 LangChainChatService 内部的 ConversationManager 维护。
    """
    if langchain_service is None:
        raise HTTPException(
            status_code=500,
            detail="LangChain 服务未初始化，请检查 DEEPSEEK_API_KEY",
        )

    # 没传 session_id 就自动生成，前端应保存返回值并复用
    session_id = request.session_id or str(uuid.uuid4())

    try:
        # 业务逻辑全部在 service 里
        reply = langchain_service.chat(
            session_id=session_id,
            message=request.message,
            temperature=request.temperature,
        )
        return success_response(data={
            "reply": reply,
            "session_id": session_id,
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话服务异常: {e}") from e


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest):
    """
    流式对话接口：SSE 逐块返回。
    chain.stream() 在 LangChainChatService.stream_chat 内部调用。
    """
    if langchain_service is None:
        raise HTTPException(
            status_code=500,
            detail="LangChain 服务未初始化",
        )

    session_id = request.session_id or str(uuid.uuid4())

    def generate():
        try:
            # 逐块拿到字符串
            for chunk in langchain_service.stream_chat(
                session_id=session_id,
                message=request.message,
                temperature=request.temperature,
            ):
                # SSE 格式：data: {...}\n\n
                # ensure_ascii=False 避免中文变成 \u5c0f
                payload = {"content": chunk, "done": False}
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            # 结束标记
            done_payload = {
                "content": "[DONE]",
                "done": True,
                "session_id": session_id,
            }
            yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"

        except Exception as e:
            # 流式异常也通过 SSE 返回，前端能显示
            err_payload = {
                "content": f"流式对话异常: {e}",
                "done": True,
                "session_id": session_id,
            }
            yield f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/extract")
def extract_api(request: ExtractRequest):
    """结构化字段抽取接口：把用户文本抽取成工单字段"""
    if langchain_service is None:
        raise HTTPException(
            status_code=500,
            detail="LangChain 服务未初始化",
        )

    try:
        ticket = langchain_service.extract(request.text)
        return success_response(data=ticket.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"结构化抽取异常: {e}") from e


@app.post("/api/chat/reset")
def reset_chat(session_id: str = "default"):
    """清空指定 session 的对话历史"""
    conversation_manager.clear_session(session_id)
    return success_response(
        data={"session_id": session_id},
        msg="会话历史已重置",
    )


if __name__ == "__main__":
    if langchain_service is None:
        print("请先在 .env 中配置 DEEPSEEK_API_KEY")
    else:
        print("DeepSeek + LangChain 配置成功")
        print("启动：uvicorn app.main:app --reload（或在 PyCharm 中直接运行本文件）")
        uvicorn.run(app, host="127.0.0.1", port=8000)
