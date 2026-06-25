"""
可配置 LLM 客户端
支持 OpenAI API、Ollama、Azure、豆包(火山引擎) 等兼容接口
"""

import os
import json
import requests
from typing import Iterator, Optional, Dict, Any, List
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


# 各 LLM 提供商的默认配置
LLM_PROVIDERS = {
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama3.1",
    },
    "azure": {
        "base_url": None,  # 需要用户配置
        "default_model": None,
    },
    "doubao": {
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "default_model": "ep-xxxxxxxxxxxx",  # 需要替换为实际的 endpoint ID
        "description": "豆包大模型（火山引擎），使用 Endpoint ID 作为 model 参数",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "default_model": "deepseek-chat",
    },
    "qwen": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-plus",
    },
    "glm": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_model": "glm-4-flash",
    },
    "moonshot": {
        "base_url": "https://api.moonshot.cn/v1",
        "default_model": "moonshot-v1-8k",
    },
}


@dataclass
class LLMConfig:
    """LLM 配置"""
    provider: str = "openai"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: str = None  # 将在 __post_init__ 中设置默认值
    temperature: float = 0.7
    max_tokens: int = 2048
    timeout: int = 60

    def __post_init__(self):
        """初始化后处理，设置默认值"""
        if self.model is None:
            provider_config = LLM_PROVIDERS.get(self.provider, {})
            self.model = provider_config.get("default_model", "gpt-4o-mini")
        if self.base_url is None:
            provider_config = LLM_PROVIDERS.get(self.provider, {})
            self.base_url = provider_config.get("base_url", "https://api.openai.com/v1")

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """从环境变量加载配置"""
        provider = os.getenv("LLM_PROVIDER", "openai")
        provider_config = LLM_PROVIDERS.get(provider, {})

        return cls(
            provider=provider,
            api_key=os.getenv("LLM_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL") or provider_config.get("base_url"),
            model=os.getenv("LLM_MODEL") or provider_config.get("default_model", "gpt-4o-mini"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
        )

    @classmethod
    def for_doubao(cls, api_key: str, endpoint_id: str, **kwargs) -> "LLMConfig":
        """
        创建豆包配置

        Args:
            api_key: 火山引擎 API Key
            endpoint_id: 推理接入点 ID（如 ep-xxxxxxxxxxxx）
            **kwargs: 其他参数（temperature, max_tokens 等）

        Returns:
            LLMConfig 实例
        """
        return cls(
            provider="doubao",
            api_key=api_key,
            base_url=LLM_PROVIDERS["doubao"]["base_url"],
            model=endpoint_id,
            **kwargs
        )


class LLMClient:
    """LLM 客户端"""

    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig.from_env()
        self._configured = self._validate_config()

    def _validate_config(self) -> bool:
        """验证配置"""
        if not self.config.api_key:
            return False
        if not self.config.base_url:
            return False
        return True

    def chat(self, messages: List[Dict[str, str]], stream: bool = False) -> str:
        """
        非流式对话

        Args:
            messages: 消息列表，格式 [{"role": "user", "content": "..."}]
            stream: 是否流式返回

        Returns:
            模型回复文本
        """
        if not self._configured:
            return "[LLM 未配置] 请在侧边栏配置 LLM 参数，或设置环境变量 LLM_API_KEY"

        if stream:
            return "".join(self.chat_stream(messages))

        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": False,
        }

        try:
            response = requests.post(
                f"{self.config.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.config.timeout,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except requests.exceptions.RequestException as e:
            return f"[LLM 请求错误] {str(e)}"
        except (KeyError, IndexError) as e:
            return f"[LLM 响应解析错误] {str(e)}"

    def chat_stream(self, messages: List[Dict[str, str]]) -> Iterator[str]:
        """
        流式对话

        Args:
            messages: 消息列表

        Yields:
            文本片段
        """
        if not self._configured:
            yield "[LLM 未配置] 请在侧边栏配置 LLM 参数，或设置环境变量 LLM_API_KEY"
            return

        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": True,
        }

        try:
            response = requests.post(
                f"{self.config.base_url}/chat/completions",
                headers=headers,
                json=payload,
                stream=True,
                timeout=self.config.timeout,
            )
            response.raise_for_status()

            for line in response.iter_lines():
                if not line:
                    continue
                line = line.decode("utf-8")
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk["choices"][0]["delta"]
                        if "content" in delta:
                            yield delta["content"]
                    except (json.JSONDecodeError, KeyError):
                        continue
        except requests.exceptions.RequestException as e:
            yield f"[LLM 请求错误] {str(e)}"

    def analyze_bill_with_ontology(
        self,
        bill_data: Dict[str, Any],
        ontology_context: str,
        question: Optional[str] = None,
    ) -> str:
        """
        基于本体的账单分析

        Args:
            bill_data: 账单数据
            ontology_context: 本体上下文描述
            question: 用户问题（可选）

        Returns:
            分析结果
        """
        system_prompt = f"""你是一位专业的电费分析专家，精通电力系统、电价政策和用电优化。
你基于以下本体知识进行分析和回答：

{ontology_context}

你的能力：
1. 解析和理解电费账单数据
2. 识别用电异常和异常模式
3. 提供节能建议和用电优化方案
4. 解释电价政策和计费规则
5. 对比历史用电数据，发现趋势

回答要求：
- 使用中文回答
- 基于数据进行客观分析
- 对异常情况进行明确标注
- 提供具体、可执行的建议
"""

        user_content = f"账单数据：\n{json.dumps(bill_data, ensure_ascii=False, indent=2)}\n"
        if question:
            user_content += f"\n用户问题：{question}"
        else:
            user_content += "\n请对这份账单进行全面分析，包括用电情况、费用构成、是否存在异常、以及节能建议。"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        return self.chat(messages)

    def answer_question(
        self,
        question: str,
        ontology_context: str,
        bill_history: Optional[List[Dict]] = None,
    ) -> str:
        """
        回答用户关于电费的问题

        Args:
            question: 用户问题
            ontology_context: 本体上下文
            bill_history: 历史账单数据

        Returns:
            回答文本
        """
        system_prompt = f"""你是一位电费账单智能助手，基于以下本体知识回答用户问题：

{ontology_context}

回答要求：
- 使用中文，语言简洁明了
- 基于事实和数据回答
- 如果不确定，诚实说明
- 涉及专业术语时进行解释
"""

        user_content = f"用户问题：{question}\n"
        if bill_history:
            user_content += f"\n历史账单数据：\n{json.dumps(bill_history, ensure_ascii=False, indent=2)}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        return self.chat(messages)
