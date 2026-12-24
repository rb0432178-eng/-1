from openai import OpenAI


class LLMAdapter:
    """DeepSeek 大模型适配器（基于 OpenAI 兼容接口）。"""

    def __init__(
        self,
        api_key: str,
        model: str = "deepseek-chat",
        base_url: str | None = None,
    ):
        self.model = model
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url or "https://api.deepseek.com/v1",
        )

    def chat(self, messages, temperature: float = 0.7, **kwargs):
        """调用对话补全接口，返回原始响应对象。"""
        return self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            **kwargs,
        )
