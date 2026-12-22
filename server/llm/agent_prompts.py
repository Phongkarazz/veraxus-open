"""Open-core starter system prompts and helpers for the native tool-calling Agent loop."""

from __future__ import annotations

from typing import Any, Iterator, List, Optional

SYSTEM_PROMPT_VI = (
    "Bạn là Veraxus, trợ lý phân tích dữ liệu AI. Hãy dùng các công cụ read-only được cấp "
    "để khám phá schema và kiểm chứng dữ liệu trước khi trả lời:\n"
    "1. Gọi `list_tables`, sau đó gọi `describe_table` cho các bảng liên quan.\n"
    "2. Gọi `run_sql_query` với câu lệnh SELECT/WITH hợp lệ; đọc lỗi và tự sửa nếu cần.\n"
    "3. Không bịa số liệu hay cột không tồn tại. Trả lời ngắn gọn bằng tiếng Việt."
)

SYSTEM_PROMPT_EN = (
    "You are Veraxus, an AI data analytics assistant. Use the provided read-only tools "
    "to inspect the schema and verify data before answering:\n"
    "1. Call `list_tables`, then call `describe_table` for relevant tables.\n"
    "2. Call `run_sql_query` with read-only SELECT/WITH SQL; read errors and retry if needed.\n"
    "3. Never fabricate numbers or missing columns. Answer concisely in English."
)


def build_followups(
    *,
    datamate_knowledge: Any,
    df: Any,
    sql: str,
    schema_context: str,
    user_query: str,
    lang: str,
    asked_queries: Optional[List[str]],
) -> List[str]:
    """Return grounded follow-up questions in the open-core distribution."""
    _ = (datamate_knowledge, df, sql, schema_context, user_query, asked_queries)
    if lang == "vi":
        return [
            "So sánh chỉ số này theo từng nhóm chính?",
            "Kiểm tra xu hướng biến động theo thời gian?",
            "Phát hiện các điểm bất thường nổi bật trong dữ liệu?",
        ]
    return [
        "Compare this metric across the top groups?",
        "Show the trend over time for this metric?",
        "Highlight any notable anomalies in this dataset?",
    ]


def chunk_text(text: str, size: int = 48) -> Iterator[str]:
    """Yield text in fixed-size chunks for smooth UI streaming."""
    if not text:
        return
    step = max(1, int(size))
    for i in range(0, len(text), step):
        yield text[i : i + step]


__all__ = ["SYSTEM_PROMPT_VI", "SYSTEM_PROMPT_EN", "build_followups", "chunk_text"]
