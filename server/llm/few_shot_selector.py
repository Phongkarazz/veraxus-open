"""Open-core few-shot selector stub with an optional private extension hook.

Curated few-shot corpora live in the private repository (shared under DD/NDA).
Set ``VERAXUS_PRIVATE_FEW_SHOTS_MODULE`` to plug in a private selector at runtime.
"""

from __future__ import annotations

import importlib
import os
import re
from typing import Dict, List

_TOKEN_RE = re.compile(r"[0-9a-zA-ZÀ-ỹ_]+")


def tokenize(text: str) -> set[str]:
    """Tokenize free-text queries into normalized lowercase terms."""
    return {tok.lower() for tok in _TOKEN_RE.findall(text or "") if len(tok) > 1}


def detect_database_domain(schema_context: str) -> str:
    """Return generic domain tag in the open-core distribution."""
    return "generic"


def score_few_shot_relevance(user_query: str, example: Dict) -> float:
    """Compute lightweight token-overlap relevance between a query and an example."""
    q_tokens = tokenize(user_query)
    if not q_tokens:
        return 0.0
    ex_text = " ".join(
        str(example.get(k, "")) for k in ("question", "query", "intent", "tags")
    )
    e_tokens = tokenize(ex_text)
    if not e_tokens:
        return 0.0
    return len(q_tokens & e_tokens) / float(len(q_tokens))


def select_dynamic_few_shots(
    user_query: str,
    schema_context: str = "",
    dialect: str = "MySQL",
    top_k: int = 2,
) -> List[Dict]:
    """Return no bundled few-shots in open-core mode; override via private hook."""
    return []


def format_few_shots_for_prompt(
    selected_examples: List[Dict],
    dialect: str = "MySQL",
    lang: str = "vi",
) -> str:
    """Format caller-supplied few-shot examples as concise SQL reference blocks."""
    if not selected_examples:
        return ""
    header = "Ví dụ tham khảo:" if lang == "vi" else "Reference examples:"
    lines = [header]
    for ex in selected_examples:
        q = str(ex.get("question") or ex.get("query") or "").strip()
        sql = str(ex.get("sql") or "").strip()
        if q and sql:
            lines.append(f"Q: {q}\nSQL ({dialect}): {sql}")
    return "\n\n".join(lines) if len(lines) > 1 else ""


_PRIVATE_MODULE_NAME = os.getenv("VERAXUS_PRIVATE_FEW_SHOTS_MODULE", "").strip()
if _PRIVATE_MODULE_NAME:
    try:
        _private_mod = importlib.import_module(_PRIVATE_MODULE_NAME)
        for _sym in (
            "tokenize",
            "detect_database_domain",
            "score_few_shot_relevance",
            "select_dynamic_few_shots",
            "format_few_shots_for_prompt",
        ):
            if hasattr(_private_mod, _sym):
                globals()[_sym] = getattr(_private_mod, _sym)
    except ImportError:
        pass

__all__ = [
    "tokenize",
    "detect_database_domain",
    "score_few_shot_relevance",
    "select_dynamic_few_shots",
    "format_few_shots_for_prompt",
]
