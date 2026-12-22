"""Open-core starter prompt builders with an optional private extension hook.

To plug in proprietary prompts and domain rules without modifying the public
framework, set ``VERAXUS_PRIVATE_PROMPTS_MODULE`` to an importable module path
that exposes compatible builder functions.
"""

from __future__ import annotations

import importlib
import os
import re
from typing import Any, Dict, List, Optional

from server.llm.history import format_history_block
from server.llm.query_state import extract_query_state, rewrite_followup_query

_SQL_TABLE_RE = re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?([A-Za-z0-9_]+)[`\"\]]?", re.IGNORECASE)
_HEADER_TABLE_RE = re.compile(r"^\s*(?:Table|Bảng)\s*[:\-]\s*[`\"\[]?([A-Za-z0-9_]+)[`\"\]]?", re.IGNORECASE | re.MULTILINE)


def get_dialect_hints(dialect: str, lang: str = "vi") -> str:
    """Return concise dialect syntax hints for read-only SQL generation."""
    d = (dialect or "SQLite").strip()
    if lang == "vi":
        return f"- SQL dialect: {d}. Chỉ sinh câu lệnh SELECT hoặc WITH (read-only)."
    return f"- SQL dialect: {d}. Generate read-only SELECT or WITH queries only."


def get_db_specific_rules(schema_context: str, user_query: str = "") -> str:
    """Return generic schema-grounding rules for the open-core distribution."""
    return (
        "- Use only tables and columns explicitly listed in the schema context.\n"
        "- Assign distinct aliases to every joined table and avoid SELECT *.\n"
        "- Guard divisions against zero using NULLIF(denominator, 0)."
    )


def get_compact_db_rules(schema_context: str, user_query: str = "") -> str:
    """Return compact generic rules suitable for cache-friendly system prompts."""
    return get_db_specific_rules(schema_context, user_query)


def get_targeted_hint(user_query: str, schema_context: str = "", dialect: str = "") -> str:
    """Return optional targeted hints (no-op in open-core starter distribution)."""
    return ""


def extract_tables_from_schema(schema_context: str) -> set[str]:
    """Extract table names declared in common DDL or text schema summaries."""
    text = schema_context or ""
    found = {m.group(1).lower() for m in _SQL_TABLE_RE.finditer(text)}
    found.update(m.group(1).lower() for m in _HEADER_TABLE_RE.finditer(text))
    return found


def validate_hint_against_schema(hint: str, schema_context: str) -> str:
    """Return hint unchanged when empty or valid; proprietary validation lives in private core."""
    return hint or ""


def _build_system_prompt(
    *,
    schema_context: str,
    dialect: str,
    lang: str = "vi",
    few_shots: Optional[List[Dict[str, Any]]] = None,
    compact: bool = True,
    user_query: str = "",
) -> str:
    """Construct the static cache-friendly system prompt for SQL generation."""
    rules = get_compact_db_rules(schema_context, user_query) if compact else get_db_specific_rules(schema_context, user_query)
    dialect_hint = get_dialect_hints(dialect, lang)
    if lang == "vi":
        header = (
            "Bạn là trợ lý phân tích dữ liệu SQL read-only. "
            "Trả về DUY NHẤT một câu lệnh SELECT hoặc WITH hợp lệ (không giải thích, không markdown thừa). "
            "Nếu dữ liệu trong schema không đủ để trả lời, trả về: UNANSWERABLE: <lý do ngắn gọn>."
        )
    else:
        header = (
            "You are a read-only SQL analytics assistant. "
            "Return ONLY a single valid SELECT or WITH statement with no extra commentary. "
            "If the schema cannot answer the question, return: UNANSWERABLE: <brief reason>."
        )
    parts = [header, dialect_hint, rules, f"SCHEMA:\n{schema_context}"]
    if few_shots:
        from server.llm.few_shot_selector import format_few_shots_for_prompt

        fs_block = format_few_shots_for_prompt(few_shots, dialect=dialect, lang=lang)
        if fs_block:
            parts.append(fs_block)
    return "\n\n".join(p for p in parts if p)


def build_sql_prompt_parts(
    schema_context: str,
    dialect: str,
    user_query: str,
    lang: str = "vi",
    compact: bool = True,
    chat_history: Optional[List[Dict[str, Any]]] = None,
    few_shots: Optional[List[Dict[str, Any]]] = None,
) -> tuple[str, str]:
    """Return ``(system_prompt, user_prompt)`` with a query-invariant system_prompt."""
    system_prompt = _build_system_prompt(
        schema_context=schema_context,
        dialect=dialect,
        lang=lang,
        few_shots=few_shots,
        compact=compact,
        user_query="",
    )
    user_sections: List[str] = []
    q_state = extract_query_state(chat_history)
    effective_query, state_block = rewrite_followup_query(user_query, q_state, lang=lang)
    if state_block:
        user_sections.append(state_block)
    history_block = format_history_block(chat_history, lang=lang)
    if history_block:
        user_sections.append(history_block)
    targeted = get_targeted_hint(effective_query, schema_context=schema_context, dialect=dialect)
    if targeted and targeted.strip():
        user_sections.append(targeted.strip())
    if lang == "en":
        user_sections.append(f'User Query: "{effective_query}"\nSQL Query:')
    else:
        user_sections.append(f'Câu hỏi của người dùng: "{effective_query}"\nCâu lệnh SQL:')
    return system_prompt, "\n\n".join(user_sections)


def _load_private_hook() -> Any:
    module_name = os.getenv("VERAXUS_PRIVATE_PROMPTS_MODULE", "").strip()
    if not module_name:
        return None
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return None


_PRIVATE_MOD = _load_private_hook()
if _PRIVATE_MOD is not None:
    for _name in (
        "get_dialect_hints",
        "get_db_specific_rules",
        "get_compact_db_rules",
        "get_targeted_hint",
        "extract_tables_from_schema",
        "validate_hint_against_schema",
        "_build_system_prompt",
        "build_sql_prompt_parts",
    ):
        if hasattr(_PRIVATE_MOD, _name):
            globals()[_name] = getattr(_PRIVATE_MOD, _name)
