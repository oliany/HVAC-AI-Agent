"""LLM 配置 —— 支持 OpenAI 兼容接口（OpenAI / DeepSeek / Qwen / Ollama 等）"""
import os


class LLMConfig:
    def __init__(
        self,
        api_key: str = "",
        base_url: str = "",
        model: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
        timeout: int = 60,
    ):
        # 优先级：参数 > 环境变量 > 默认值
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "")
        self.base_url = base_url or os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
        self.model = model or os.environ.get("LLM_MODEL", "gpt-4o-mini")
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def to_dict(self) -> dict:
        return {
            "api_key": "***" if self.api_key else "(未设置)",
            "base_url": self.base_url,
            "model": self.model,
        }
