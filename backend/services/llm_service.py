import json
import logging
import math
from functools import lru_cache
from typing import Any

from langchain_core.callbacks import (
    AsyncCallbackManagerForLLMRun,
    CallbackManagerForLLMRun,
)
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatResult
from langchain_groq import ChatGroq
from pydantic import Field

from backend.config import (
    GROQ_API_KEY,
    GROQ_FALLBACK_MODELS,
    GROQ_MODEL,
    GROQ_TPM_LIMIT,
)

logger = logging.getLogger("Travel_Agent.llm")

_TOKEN_SAFETY_BUFFER = 250
_DEFAULT_COMPLETION_RESERVE = 1024
_TRIM_MARKER = "\n\n... [middle context trimmed by 8,000 TPM guardrail] ...\n\n"


@lru_cache(maxsize=1)
def _get_token_encoder():
    """Load cl100k_base offline tiktoken encoder if cached; return None otherwise."""
    try:
        import tiktoken

        return tiktoken.get_encoding("cl100k_base")
    except Exception as exc:
        logger.debug("Tiktoken unavailable (%s); falling back to char estimator.", exc)
        return None


def count_tokens(text: str) -> int:
    """Estimate token count for text using cl100k_base or conservative char fallback."""
    if not text:
        return 0
    encoder = _get_token_encoder()
    if encoder is not None:
        return len(encoder.encode(text, disallowed_special=()))
    return math.ceil(len(text) / 3.2)


def _message_text(message: Any) -> str:
    """Extract string text from a LangChain BaseMessage, dict, tuple, or string."""
    if isinstance(message, BaseMessage):
        content = message.content
        if isinstance(content, list):
            parts = [
                str(block.get("text", block)) if isinstance(block, dict) else str(block)
                for block in content
            ]
            return "\n".join(parts)
        return str(content or "")
    if isinstance(message, tuple) and len(message) >= 2:
        return str(message[1] or "")
    if isinstance(message, dict):
        return str(message.get("content", ""))
    return str(message or "")


def _replace_message_content(message: Any, new_content: str) -> Any:
    """Return a copy of message with updated text content while preserving metadata."""
    if isinstance(message, BaseMessage):
        return message.model_copy(update={"content": new_content})
    if isinstance(message, tuple) and len(message) >= 2:
        return (message[0], new_content, *message[2:])
    if isinstance(message, dict):
        return {**message, "content": new_content}
    return new_content


def count_messages_tokens(messages: list[Any]) -> int:
    """Estimate total chat completion input tokens including per-message framing overhead."""
    if not messages:
        return 0
    return sum(count_tokens(_message_text(msg)) + 4 for msg in messages) + 3


def trim_text_to_tokens(text: str, max_tokens: int) -> str:
    """Trim text to <= max_tokens while preserving opening instructions and trailing context."""
    if not text or max_tokens <= 0:
        return "" if max_tokens <= 0 else text
    if count_tokens(text) <= max_tokens:
        return text

    marker_tokens = count_tokens(_TRIM_MARKER)
    usable_tokens = max_tokens - marker_tokens
    if usable_tokens <= 16:
        # Budget too small for head+tail marker; slice conservatively from head
        encoder = _get_token_encoder()
        if encoder is not None:
            encoded = encoder.encode(text, disallowed_special=())
            return encoder.decode(encoded[:max_tokens]).strip()
        return text[: max(1, int(max_tokens * 3.0))].strip()

    head_budget = max(1, int(usable_tokens * 0.45))
    tail_budget = max(1, usable_tokens - head_budget)

    encoder = _get_token_encoder()
    if encoder is not None:
        encoded = encoder.encode(text, disallowed_special=())
        head_text = encoder.decode(encoded[:head_budget]).rstrip()
        tail_text = encoder.decode(encoded[-tail_budget:]).lstrip()
        trimmed = f"{head_text}{_TRIM_MARKER}{tail_text}"

        # Tighten slightly if BPE re-merge or whitespace crosses max_tokens
        while count_tokens(trimmed) > max_tokens and (head_budget > 4 or tail_budget > 4):
            head_budget = max(1, int(head_budget * 0.9))
            tail_budget = max(1, int(tail_budget * 0.9))
            head_text = encoder.decode(encoded[:head_budget]).rstrip()
            tail_text = encoder.decode(encoded[-tail_budget:]).lstrip()
            trimmed = f"{head_text}{_TRIM_MARKER}{tail_text}"
        return trimmed

    total_chars = max(32, int(usable_tokens * 3.0))
    head_chars = int(total_chars * 0.45)
    tail_chars = max(1, total_chars - head_chars)
    trimmed = f"{text[:head_chars].rstrip()}{_TRIM_MARKER}{text[-tail_chars:].lstrip()}"
    while count_tokens(trimmed) > max_tokens and total_chars > 32:
        total_chars = int(total_chars * 0.85)
        head_chars = int(total_chars * 0.45)
        tail_chars = max(1, total_chars - head_chars)
        trimmed = f"{text[:head_chars].rstrip()}{_TRIM_MARKER}{text[-tail_chars:].lstrip()}"
    return trimmed


def truncate_text(value: Any, max_chars: int = 2000, *, preserve_tail: bool = False) -> str:
    """Convert any value to a trimmed string bounded by max_chars."""
    text = (value if isinstance(value, str) else str(value or "")).strip()
    if max_chars <= 0 or len(text) <= max_chars:
        return text

    if preserve_tail:
        marker = "\n... [middle truncated] ...\n"
        usable = max(max_chars - len(marker), 0)
        head = int(usable * 0.45)
        tail = max(usable - head, 0)
        return f"{text[:head].rstrip()}{marker}{text[-tail:].lstrip()}"

    suffix = "\n... [truncated]"
    keep = max(max_chars - len(suffix), 0)
    return f"{text[:keep].rstrip()}{suffix}"


def extract_mcp_text(raw: Any) -> str:
    """Unwrap LangChain MCP content blocks, dicts, or primitives into plain text."""
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw.strip()
    if isinstance(raw, list):
        parts: list[str] = []
        for item in raw:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "\n".join(p for p in parts if p).strip()
    if isinstance(raw, dict):
        return json.dumps(raw, ensure_ascii=False)
    return str(raw).strip()


def format_tavily_hotels(raw: Any, max_items: int = 5, max_chars: int = 2000) -> str:
    """Compact raw Tavily MCP search results into concise hotel highlights."""
    text = extract_mcp_text(raw)
    if not text:
        return ""

    entries: list[dict[str, Any]] | None = None
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and isinstance(parsed.get("results"), list):
            entries = parsed["results"]
        elif isinstance(parsed, list):
            entries = parsed
    except (json.JSONDecodeError, TypeError):
        entries = None

    if entries is None:
        compact_lines = [line.strip() for line in text.splitlines() if line.strip()]
        return truncate_text("\n".join(compact_lines), max_chars)

    lines: list[str] = []
    for item in entries[:max_items]:
        if not isinstance(item, dict):
            lines.append(f"- {truncate_text(item, 240)}")
            continue
        title = str(item.get("title") or item.get("name") or "Accommodation").strip()
        url = str(item.get("url") or "").strip()
        snippet = truncate_text(
            item.get("content") or item.get("snippet") or item.get("description") or "",
            260,
        ).replace("\n", " ")
        header = f"- **{title}** ({url})" if url else f"- **{title}**"
        lines.append(f"{header}: {snippet}" if snippet else header)

    return truncate_text("\n".join(lines), max_chars)


def _is_system_msg(message: Any) -> bool:
    if isinstance(message, SystemMessage):
        return True
    if isinstance(message, tuple) and message and str(message[0]).lower() == "system":
        return True
    if isinstance(message, dict) and str(message.get("role", "")).lower() == "system":
        return True
    return False


def apply_tpm_context_guardrail(
    messages: list[Any],
    *,
    tpm_limit: int = GROQ_TPM_LIMIT,
    max_tokens: int | None = None,
) -> tuple[list[Any], int | None]:
    """
    Pre-flight TPM guardrail check.
    Trims intermediate history first and then head+tail trims oversized message bodies
    if a single prompt would exceed the model's TPM budget (default 8,000 tokens).
    """
    if not messages:
        return list(messages), max_tokens

    safety_buffer = min(_TOKEN_SAFETY_BUFFER, max(64, tpm_limit // 20))
    completion_reserve = (
        min(max_tokens, int(tpm_limit * 0.45))
        if max_tokens is not None
        else min(_DEFAULT_COMPLETION_RESERVE, int(tpm_limit * 0.25))
    )
    max_prompt_tokens = max(512, tpm_limit - completion_reserve - safety_buffer)

    initial_tokens = count_messages_tokens(messages)
    if initial_tokens <= max_prompt_tokens:
        effective_max = max_tokens
        if max_tokens is not None:
            effective_max = min(max_tokens, max(256, tpm_limit - initial_tokens - safety_buffer))
        return list(messages), effective_max

    logger.warning(
        "[TPM Guardrail] Single prompt estimated at %d tokens (prompt budget=%d, tpm_limit=%d). "
        "Trimming context length while preserving key instructions.",
        initial_tokens,
        max_prompt_tokens,
        tpm_limit,
    )

    working = list(messages)

    # Stage 1: Drop oldest intermediate messages while preserving SystemMessage(s) and latest turn
    while len(working) > 2 and count_messages_tokens(working) > max_prompt_tokens:
        drop_idx = next(
            (i for i in range(len(working) - 1) if not _is_system_msg(working[i])),
            0,
        )
        working.pop(drop_idx)

    # Stage 2: Budget system messages (<= 35%) and proportionally trim remaining messages (head+tail)
    if count_messages_tokens(working) > max_prompt_tokens:
        sys_cap = max(128, int(max_prompt_tokens * 0.30))
        for i, msg in enumerate(working):
            if _is_system_msg(msg):
                text = _message_text(msg)
                if count_tokens(text) > sys_cap:
                    working[i] = _replace_message_content(msg, trim_text_to_tokens(text, sys_cap))

        non_sys_indices = [i for i, msg in enumerate(working) if not _is_system_msg(msg)]
        if non_sys_indices:
            sys_tokens = sum(
                count_tokens(_message_text(working[i])) + 4
                for i in range(len(working))
                if _is_system_msg(working[i])
            )
            framing = len(non_sys_indices) * 4 + 3
            remaining_budget = max(256, max_prompt_tokens - sys_tokens - framing)

            non_sys_counts = [
                max(1, count_tokens(_message_text(working[i])))
                for i in non_sys_indices
            ]
            total_non_sys = max(1, sum(non_sys_counts))

            for idx, msg_tokens in zip(non_sys_indices, non_sys_counts):
                share = max(128, int(remaining_budget * (msg_tokens / total_non_sys)))
                text = _message_text(working[idx])
                if count_tokens(text) > share:
                    working[idx] = _replace_message_content(
                        working[idx],
                        trim_text_to_tokens(text, share),
                    )

            # Final hard check in case rounding or BPE edges leave it slightly above budget
            last_idx = non_sys_indices[-1]
            while count_messages_tokens(working) > max_prompt_tokens:
                excess = count_messages_tokens(working) - max_prompt_tokens
                last_text = _message_text(working[last_idx])
                last_tok = count_tokens(last_text)
                next_cap = max(64, last_tok - excess - 16)
                if next_cap >= last_tok:
                    break
                working[last_idx] = _replace_message_content(
                    working[last_idx],
                    trim_text_to_tokens(last_text, next_cap),
                )

    final_tokens = count_messages_tokens(working)
    effective_max = max_tokens
    if max_tokens is not None:
        effective_max = min(max_tokens, max(256, tpm_limit - final_tokens - safety_buffer))

    logger.info(
        "[TPM Guardrail] Context trimmed cleanly: %d -> %d prompt tokens (max_tokens=%s).",
        initial_tokens,
        final_tokens,
        effective_max,
    )
    return working, effective_max


def _limit_error_flags(exc: Exception) -> tuple[bool, bool]:
    """Identify whether an exception is a Groq 413 payload limit or 429 TPM rate limit."""
    status_code = getattr(exc, "status_code", None)
    msg = str(exc).lower()
    is_too_large = (
        status_code == 413
        or "413" in msg
        or "request too large" in msg
        or "reduce your message size" in msg
    )
    is_rate_limit = (
        status_code == 429
        or "429" in msg
        or "rate_limit_exceeded" in msg
        or "tokens per minute" in msg
    )
    return is_too_large, is_rate_limit


class GuardedChatGroq(ChatGroq):
    """ChatGroq subclass enforcing pre-flight TPM context trimming and limit fallback."""

    tpm_limit: int = GROQ_TPM_LIMIT
    fallback_models: list[str] = Field(default_factory=lambda: list(GROQ_FALLBACK_MODELS))

    def _prepare_call(
        self,
        messages: list[BaseMessage],
        kwargs: dict[str, Any],
        budget_limit: int | None = None,
    ) -> tuple[list[BaseMessage], dict[str, Any]]:
        limit = budget_limit or self.tpm_limit
        requested_max = kwargs.get("max_tokens", self.max_tokens)
        guarded_msgs, effective_max = apply_tpm_context_guardrail(
            messages,
            tpm_limit=limit,
            max_tokens=requested_max,
        )
        call_kwargs = dict(kwargs)
        if effective_max is not None and effective_max != self.max_tokens:
            call_kwargs["max_tokens"] = effective_max
        return guarded_msgs, call_kwargs

    def _build_fallback_client(
        self,
        model_name: str,
        max_tokens: int | None,
    ) -> ChatGroq:
        kwargs: dict[str, Any] = {
            "model": model_name,
            "api_key": self.groq_api_key,
            "temperature": self.temperature,
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        if model_name.startswith("openai/gpt-oss"):
            kwargs["reasoning_effort"] = "low"
        return ChatGroq(**kwargs)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        guarded_msgs, call_kwargs = self._prepare_call(messages, kwargs)
        try:
            return super()._generate(guarded_msgs, stop=stop, run_manager=run_manager, **call_kwargs)
        except Exception as exc:
            is_too_large, is_rate_limit = _limit_error_flags(exc)
            if not (is_too_large or is_rate_limit):
                raise

            last_error: Exception = exc
            if is_too_large:
                tight_limit = max(2048, int(self.tpm_limit * 0.6))
                logger.warning(
                    "Groq 413 on '%s'; applying tighter TPM trim (%d) and retrying.",
                    self.model_name,
                    tight_limit,
                )
                guarded_msgs, call_kwargs = self._prepare_call(messages, kwargs, budget_limit=tight_limit)
                try:
                    return super()._generate(guarded_msgs, stop=stop, run_manager=run_manager, **call_kwargs)
                except Exception as retry_exc:
                    last_error = retry_exc
                    is_too_large, is_rate_limit = _limit_error_flags(retry_exc)
                    if not (is_too_large or is_rate_limit):
                        raise

            fallback_max = call_kwargs.get("max_tokens", self.max_tokens)
            fb_kwargs = {k: v for k, v in call_kwargs.items() if k != "max_tokens"}
            for candidate in self.fallback_models:
                if candidate == self.model_name:
                    continue
                logger.warning(
                    "Groq limit hit on '%s' (%s). Falling back to '%s'.",
                    self.model_name,
                    "413 payload too large" if is_too_large else "429 TPM rate limit",
                    candidate,
                )
                try:
                    client = self._build_fallback_client(candidate, fallback_max)
                    return client._generate(guarded_msgs, stop=stop, run_manager=run_manager, **fb_kwargs)
                except Exception as fb_exc:
                    last_error = fb_exc
                    fb_large, fb_rate = _limit_error_flags(fb_exc)
                    if not (fb_large or fb_rate):
                        raise

            raise last_error

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        guarded_msgs, call_kwargs = self._prepare_call(messages, kwargs)
        try:
            return await super()._agenerate(guarded_msgs, stop=stop, run_manager=run_manager, **call_kwargs)
        except Exception as exc:
            is_too_large, is_rate_limit = _limit_error_flags(exc)
            if not (is_too_large or is_rate_limit):
                raise

            last_error: Exception = exc
            if is_too_large:
                tight_limit = max(2048, int(self.tpm_limit * 0.6))
                logger.warning(
                    "Groq 413 async on '%s'; applying tighter TPM trim (%d) and retrying.",
                    self.model_name,
                    tight_limit,
                )
                guarded_msgs, call_kwargs = self._prepare_call(messages, kwargs, budget_limit=tight_limit)
                try:
                    return await super()._agenerate(
                        guarded_msgs,
                        stop=stop,
                        run_manager=run_manager,
                        **call_kwargs,
                    )
                except Exception as retry_exc:
                    last_error = retry_exc
                    is_too_large, is_rate_limit = _limit_error_flags(retry_exc)
                    if not (is_too_large or is_rate_limit):
                        raise

            fallback_max = call_kwargs.get("max_tokens", self.max_tokens)
            fb_kwargs = {k: v for k, v in call_kwargs.items() if k != "max_tokens"}
            for candidate in self.fallback_models:
                if candidate == self.model_name:
                    continue
                logger.warning(
                    "Groq async limit hit on '%s' (%s). Falling back to '%s'.",
                    self.model_name,
                    "413 payload too large" if is_too_large else "429 TPM rate limit",
                    candidate,
                )
                try:
                    client = self._build_fallback_client(candidate, fallback_max)
                    return await client._agenerate(guarded_msgs, stop=stop, run_manager=run_manager, **fb_kwargs)
                except Exception as fb_exc:
                    last_error = fb_exc
                    fb_large, fb_rate = _limit_error_flags(fb_exc)
                    if not (fb_large or fb_rate):
                        raise

            raise last_error


def build_groq_llm(
    model: str | None = None,
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
    tpm_limit: int = GROQ_TPM_LIMIT,
) -> GuardedChatGroq:
    """Create a TPM-guarded ChatGroq instance."""
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Please add it to your .env file.")

    target_model = model or GROQ_MODEL
    kwargs: dict[str, Any] = {
        "model": target_model,
        "api_key": GROQ_API_KEY,
        "tpm_limit": tpm_limit,
    }
    if temperature is not None:
        kwargs["temperature"] = temperature
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens
    if target_model.startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = "low"

    return GuardedChatGroq(**kwargs)


def invoke_groq_messages(
    messages: list[Any],
    *,
    model: str | None = None,
    max_tokens: int = 1200,
    temperature: float | None = None,
    run_name: str | None = None,
):
    """Invoke a TPM-guarded Groq LLM with automatic context trimming and fallback."""
    llm = build_groq_llm(model=model, temperature=temperature, max_tokens=max_tokens)
    config = {"run_name": run_name} if run_name else None
    return llm.invoke(messages, config=config)
