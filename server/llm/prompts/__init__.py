"""Open-core starter prompt interface for Veraxus.

Proprietary SME domain rules, production system prompts, and curated few-shot
corpora are maintained in a separate private repository (shared under DD/NDA).
Set ``VERAXUS_PRIVATE_PROMPTS_MODULE`` to load private implementations at runtime.
"""

from __future__ import annotations

import importlib
import os
from typing import Any, List

from server.llm.prompts.prompt_parts import (
    _build_system_prompt,
    build_sql_prompt_parts,
    extract_tables_from_schema,
    get_compact_db_rules,
    get_db_specific_rules,
    get_dialect_hints,
    get_targeted_hint,
    validate_hint_against_schema,
)


def build_sql_prompt(schema_context: str, dialect: str, user_query: str, lang: str = "vi") -> str:
    """Build a single combined prompt string for SQL generation."""
    system_prompt, user_prompt = build_sql_prompt_parts(
        schema_context=schema_context,
        dialect=dialect,
        user_query=user_query,
        lang=lang,
    )
    return f"{system_prompt}\n\n{user_prompt}"


def build_fix_prompt(
    schema_context: str,
    dialect: str,
    user_query: str,
    sql_query: str,
    reason_or_error: str,
    lang: str = "vi",
) -> str:
    """Build a minimal SQL self-repair prompt from execution or validation feedback."""
    if lang == "vi":
        return (
            f"Hãy sửa câu lệnh {dialect} SELECT/WITH sau để trả lời đúng câu hỏi.\n"
            f"Chỉ trả về SQL hợp lệ, không giải thích.\n\n"
            f"SCHEMA:\n{schema_context}\n\n"
            f"CÂU HỎI: {user_query}\n"
            f"SQL LỖI:\n{sql_query}\n"
            f"LỖI / GHI CHÚ: {reason_or_error}"
        )
    return (
        f"Fix the following {dialect} read-only SELECT/WITH query.\n"
        f"Return ONLY valid SQL with no explanation.\n\n"
        f"SCHEMA:\n{schema_context}\n\n"
        f"USER QUERY: {user_query}\n"
        f"FAILED SQL:\n{sql_query}\n"
        f"ERROR / NOTE: {reason_or_error}"
    )


def build_self_check_prompt(
    schema_context: str,
    user_query: str,
    sql_query: str,
    sample_str: str,
    lang: str = "vi",
) -> str:
    """Build a lightweight SQL semantic verification prompt."""
    return (
        f"Verify whether this SQL correctly answers the user query.\n"
        f"Reply PASS if valid, or a brief reason if wrong.\n\n"
        f"SCHEMA:\n{schema_context}\n"
        f"QUERY: {user_query}\n"
        f"SQL:\n{sql_query}\n"
        f"SAMPLE ROWS:\n{sample_str}"
    )


def build_anomaly_prompt(user_query: str, x_col: str, y_col: str, points: list, lang: str = "vi") -> str:
    """Build a concise anomaly explanation prompt."""
    if lang == "vi":
        return (
            f"Giải thích ngắn gọn các điểm bất thường giữa `{x_col}` và `{y_col}` cho câu hỏi: {user_query}.\n"
            f"Điểm dữ liệu: {points}\n"
            f"Chỉ dựa trên số liệu được cung cấp, trả lời bằng tiếng Việt."
        )
    return (
        f"Briefly explain the anomalies between `{x_col}` and `{y_col}` for: {user_query}.\n"
        f"Points: {points}\n"
        f"Ground every claim strictly in the provided data."
    )


def build_auto_insight_prompt(
    user_query: str,
    df_summary_str: str,
    anomalies_info: dict,
    lang: str = "vi",
) -> str:
    """Build a starter executive insight prompt strictly grounded in query output."""
    if lang == "vi":
        return (
            f"Tóm tắt nhận định kinh doanh ngắn gọn bằng tiếng Việt cho câu hỏi: {user_query}.\n"
            f"Chỉ sử dụng số liệu từ bảng tóm tắt sau, không bịa thêm:\n{df_summary_str}\n"
            f"Thông tin bất thường: {anomalies_info}"
        )
    return (
        f"Summarize concise business insights in English for: {user_query}.\n"
        f"Use only values present in the summary below:\n{df_summary_str}\n"
        f"Anomaly context: {anomalies_info}"
    )


def build_followup_prompt(
    user_query: str,
    schema_context: str,
    df_sample_str: str,
    lang: str = "vi",
) -> str:
    """Build a starter follow-up question prompt grounded in available schema."""
    if lang == "vi":
        return (
            f"Đề xuất 3 câu hỏi phân tích tiếp theo (mỗi câu 1 dòng) chỉ dựa trên schema hiện có.\n"
            f"Câu hỏi trước: {user_query}\nSCHEMA:\n{schema_context}\nMẪU DỮ LIỆU:\n{df_sample_str}"
        )
    return (
        f"Suggest 3 concise follow-up analytics questions (one per line) grounded in the schema.\n"
        f"Previous query: {user_query}\nSCHEMA:\n{schema_context}\nSAMPLE:\n{df_sample_str}"
    )


# Safe open-core no-op stubs for domain-specific helpers maintained in the private core.
def parse_top_bottom_extremes(user_query: str) -> tuple[bool, int, int]:
    """Stub returning no dual-extreme override in the open-core starter distribution."""
    return (False, 0, 0)


def parse_threshold_query_info(q_low: str) -> Any:
    """Stub returning None in the open-core starter distribution."""
    return None


def build_chocolates_dual_extreme_sql(user_query: str, dialect: str = "MySQL") -> str | None:
    """Stub returning None in the open-core starter distribution."""
    return None


def match_chocolates_specific_product(text: str) -> Any:
    """Stub returning None in the open-core starter distribution."""
    return None


def match_chocolates_specific_person(text: str) -> Any:
    """Stub returning None in the open-core starter distribution."""
    return None


def match_chocolates_specific_team(text: str) -> Any:
    """Stub returning None in the open-core starter distribution."""
    return None


def match_chocolates_specific_country(text: str) -> Any:
    """Stub returning None in the open-core starter distribution."""
    return None


_EXPORT_NAMES: List[str] = [
    "build_sql_prompt",
    "build_sql_prompt_parts",
    "build_fix_prompt",
    "build_self_check_prompt",
    "build_anomaly_prompt",
    "build_auto_insight_prompt",
    "build_followup_prompt",
    "get_dialect_hints",
    "get_db_specific_rules",
    "get_compact_db_rules",
    "get_targeted_hint",
    "extract_tables_from_schema",
    "validate_hint_against_schema",
    "parse_top_bottom_extremes",
    "parse_threshold_query_info",
    "build_chocolates_dual_extreme_sql",
    "match_chocolates_specific_product",
    "match_chocolates_specific_person",
    "match_chocolates_specific_team",
    "match_chocolates_specific_country",
    "_build_system_prompt",
]

_PRIVATE_MODULE_NAME = os.getenv("VERAXUS_PRIVATE_PROMPTS_MODULE", "").strip()
if _PRIVATE_MODULE_NAME:
    try:
        _private_mod = importlib.import_module(_PRIVATE_MODULE_NAME)
        for _sym in _EXPORT_NAMES:
            if hasattr(_private_mod, _sym):
                globals()[_sym] = getattr(_private_mod, _sym)
    except ImportError:
        pass

__all__ = _EXPORT_NAMES
