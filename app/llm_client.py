from functools import lru_cache

from openai import OpenAI

from app.config import settings


class LLMUnavailable(RuntimeError):
    pass


@lru_cache
def get_client() -> OpenAI:
    return OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        timeout=settings.llm_request_timeout_seconds,
        max_retries=1,
    )


def ask_llm(messages: list[dict[str, str]], temperature: float = 0.1, max_tokens: int | None = None) -> str:
    try:
        response = get_client().chat.completions.create(
            model=settings.llm_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens or settings.max_answer_tokens,
        )
    except Exception as exc:
        raise LLMUnavailable("Lokalny backend LLM jest niedostępny") from exc
    return response.choices[0].message.content or ""
