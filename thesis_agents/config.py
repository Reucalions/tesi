# Model configuration is separate from agents and domain tools. The caller may load .env; this
# module only reads environment variables and constructs the requested CAMEL backend without running
# inference.
import math
import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ModelSettings:
    # frozen=True prevents accidental reassignment during a run. repr=False hides the key in the
    # object representation but does not encrypt it; the credential remains in memory.
    model: str
    api_key: str = field(repr=False)
    base_url: str | None = None
    timeout: float = 120
    temperature: float | None = None
    max_tokens: int | None = None
    context_tokens: int | None = None

    @classmethod
    def from_env(cls) -> "ModelSettings":
        # The model name must be explicit. Credentials prefer the project variable, with
        # OPENAI_API_KEY accepted for configuration compatibility.
        model = os.getenv("LLM_MODEL", "").strip()
        key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY", "")
        if not model or not key:
            raise ValueError(
                "Configura LLM_MODEL e LLM_API_KEY nel file .env. "
                "Per verificare solo i tool senza LLM: python main.py --mode fixtures"
            )
        timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "120"))
        # This timeout applies to backend requests. Workforce and ChatAgent also have their own
        # limits, configured by the orchestration module.
        if not 0 < timeout <= 600:
            raise ValueError("LLM_TIMEOUT_SECONDS deve essere compreso tra 0 e 600")
        value = os.getenv("LLM_TEMPERATURE", "").strip()
        temperature = float(value) if value else None
        if temperature is not None and (
            not math.isfinite(temperature) or not 0 <= temperature <= 2
        ):
            raise ValueError("LLM_TEMPERATURE deve essere compresa tra 0 e 2")
        raw_max_tokens = os.getenv("LLM_MAX_TOKENS", "").strip()
        try:
            max_tokens = int(raw_max_tokens) if raw_max_tokens else None
        except ValueError as exc:
            raise ValueError("LLM_MAX_TOKENS deve essere un intero positivo") from exc
        if max_tokens is not None and max_tokens <= 0:
            raise ValueError("LLM_MAX_TOKENS deve essere un intero positivo")
        raw_context = os.getenv("LLM_CONTEXT_TOKENS", "").strip()
        try:
            context_tokens = int(raw_context) if raw_context else None
        except ValueError as exc:
            raise ValueError("LLM_CONTEXT_TOKENS deve essere un intero positivo") from exc
        base_url = os.getenv("LLM_BASE_URL") or None
        if context_tokens is not None:
            if not base_url or max_tokens is None or context_tokens <= max_tokens + 1024:
                raise ValueError(
                    "LLM_CONTEXT_TOKENS richiede LLM_BASE_URL, LLM_MAX_TOKENS e spazio "
                    "maggiore della risposta più 1024 token di margine"
                )
        return cls(model, key, base_url, timeout, temperature, max_tokens, context_tokens)

    def create_backend(self):
        # A local import keeps configuration loading independent of the SDK until a backend is
        # actually constructed.
        from camel.models import ModelFactory

        model_config = {}
        if self.temperature is not None:
            model_config["temperature"] = self.temperature
        # Limit every response, including tool requests. Truncated output must still satisfy the
        # contracts; this limit neither completes nor repairs JSON.
        if self.max_tokens is not None:
            model_config["max_tokens"] = self.max_tokens
        if self.context_tokens is not None:
            from thesis_agents.orchestration.bounded_model import BoundedCompatibleModel

            return BoundedCompatibleModel(
                model_type=self.model,
                api_key=self.api_key,
                url=self.base_url,
                model_config_dict=model_config,
                timeout=self.timeout,
                max_retries=1,
                context_tokens=self.context_tokens,
            )
        return ModelFactory.create(
            # An explicit URL selects the compatible backend, including local servers. Otherwise,
            # use CAMEL's OpenAI backend.
            model_platform="openai-compatible-model" if self.base_url else "openai",
            model_type=self.model,
            api_key=self.api_key,
            url=self.base_url,
            # Omit temperature unless explicitly configured: some providers or models do not support
            # it. For Ollama, include it in the HTTP payload instead of relying on the
            # OpenAI-compatible endpoint default.
            model_config_dict=model_config,
            timeout=self.timeout,
            max_retries=1,
        )
