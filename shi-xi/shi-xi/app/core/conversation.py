from threading import Lock


class ConversationManager:
    """按 session_id 在内存中保存多轮对话历史。

    max_history 表示保留的“对话轮数”（1 轮 = user + assistant 两条消息）。
    """

    def __init__(self, max_history: int = 3):
        self.max_history = max_history
        self._sessions: dict[str, list[dict[str, str]]] = {}
        self._lock = Lock()

    @staticmethod
    def _key(session_id: str | None) -> str:
        return session_id or "default"

    def add_message(self, session_id: str | None, role: str, content: str):
        """追加一条消息，超出 max_history 轮时丢弃最早的消息。"""
        key = self._key(session_id)
        with self._lock:
            messages = self._sessions.setdefault(key, [])
            messages.append({"role": role, "content": content})
            limit = self.max_history * 2
            if len(messages) > limit:
                del messages[: len(messages) - limit]

    def get_history(self, session_id: str | None) -> list[dict[str, str]]:
        """返回指定会话的历史消息副本（不含 system prompt）。"""
        key = self._key(session_id)
        with self._lock:
            return [dict(m) for m in self._sessions.get(key, [])]

    def clear_session(self, session_id: str | None):
        """清空指定会话的历史。"""
        key = self._key(session_id)
        with self._lock:
            self._sessions.pop(key, None)
