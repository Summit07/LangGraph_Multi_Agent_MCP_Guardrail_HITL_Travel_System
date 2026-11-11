import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq

from backend.config import GROQ_API_KEY, GROQ_FALLBACK_MODELS, GROQ_MODEL

logger = logging.getLogger("Travel_Agent.llm")


def truncate_text(value: Any, max_chars: int = 2000) -> str:
    """Convert any value to a trimmed string bounded by max_chars."""
    text = (value if isinstance(value, str) else str(value or "")).strip()
    if max_chars <= 0 or len(text) <= max_chars:
        return text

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


def build_groq_llm(
    model: str | None = None,
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> ChatGroq:
    """Create a configured ChatGroq instance with token-safe defaults."""
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Please add it to your .env file.")

    target_model = model or GROQ_MODEL
    kwargs: dict[str, Any] = {
        "model": target_model,
        "api_key": GROQ_API_KEY,
    }
    if temperature is not None:
        kwargs["temperature"] = temperature
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens
    if target_model.startswith("openai/gpt-oss"):
        # Reduce hidden reasoning tokens on 8,000 TPM on-demand tier
        kwargs["reasoning_effort"] = "low"

    return ChatGroq(**kwargs)


def _limit_error_flags(exc: Exception) -> tuple[bool, bool]:
    """Identify whether an exception is a Groq 413 payload limit or 429 TPM rate limit."""
    status_code = getattr(exc, "status_code", None)
    msg = str(exc).lower()
    is_too_large = status_code == 413 or "413" in msg or "request too large" in msg or "reduce your message size" in msg
    is_rate_limit = status_code == 429 or "429" in msg or "rate_limit_exceeded" in msg or "tokens per minute" in msg
    return is_too_large, is_rate_limit


def _compact_messages(messages: list[Any], max_human_chars: int = 3200) -> list[Any]:
    """Return a copy of messages with oversized human prompts trimmed."""
    compacted: list[Any] = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            compacted.append(HumanMessage(content=truncate_text(msg.content, max_human_chars)))
        elif isinstance(msg, str):
            compacted.append(truncate_text(msg, max_human_chars))
        else:
            compacted.append(msg)
    return compacted


def invoke_groq_messages(
    messages: list[Any],
    *,
    model: str | None = None,
    max_tokens: int = 1200,
    temperature: float | None = None,
    run_name: str | None = None,
):
    """Invoke ChatGroq with automatic prompt compaction (413) and model fallback (413/429)."""
    primary = model or GROQ_MODEL
    candidates = [primary] + [m for m in GROQ_FALLBACK_MODELS if m != primary]
    config = {"run_name": run_name} if run_name else None
    active_messages = messages
    last_error: Exception | None = None

    for idx, candidate in enumerate(candidates):
        llm = build_groq_llm(candidate, temperature=temperature, max_tokens=max_tokens)
        try:
            return llm.invoke(active_messages, config=config)
        except Exception as exc:
            last_error = exc
            is_too_large, is_rate_limit = _limit_error_flags(exc)
            if not (is_too_large or is_rate_limit):
                raise

            # If primary hit 413 payload limit, compact the prompt and retry primary once
            if idx == 0 and is_too_large:
                logger.warning(
                    "Groq 413 request-too-large on '%s'. Compacting prompt and retrying.",
                    candidate,
                )
                active_messages = _compact_messages(messages, max_human_chars=2800)
                retry_llm = build_groq_llm(
                    candidate,
                    temperature=temperature,
                    max_tokens=min(max_tokens, 750),
                )
                try:
                    return retry_llm.invoke(active_messages, config=config)
                except Exception as retry_exc:
                    last_error = retry_exc
                    is_too_large, is_rate_limit = _limit_error_flags(retry_exc)
                    if not (is_too_large or is_rate_limit):
                        raise

            if idx + 1 < len(candidates):
                logger.warning(
                    "Groq limit hit on '%s' (%s). Falling back to '%s'.",
                    candidate,
                    "413 payload too large" if is_too_large else "429 TPM rate limit",
                    candidates[idx + 1],
                )

    if last_error:
        raise last_error
    raise RuntimeError("No Groq models configured for invocation.")
