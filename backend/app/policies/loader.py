"""
Loads policy .md files and splits them into section-level chunks.
Each chunk carries source document ID, section heading, and citation string.
"""

from dataclasses import dataclass
from pathlib import Path
import re

DOCS_DIR = Path(__file__).parent / "documents"


@dataclass
class PolicyChunk:
    doc_id: str       # e.g. "refund_policy"
    section: str      # e.g. "2.1 Standard Return Window"
    text: str         # full text of the section
    citation: str     # e.g. "[refund_policy §2.1 Standard Return Window]"


def _slug_to_title(doc_id: str) -> str:
    return doc_id.replace("_", " ").title()


def load_chunks() -> list[PolicyChunk]:
    chunks: list[PolicyChunk] = []

    for path in sorted(DOCS_DIR.glob("*.md")):
        doc_id = path.stem
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()

        current_section = "Introduction"
        current_lines: list[str] = []

        def flush(section: str, lines: list[str], doc_id: str) -> PolicyChunk | None:
            body = "\n".join(lines).strip()
            if not body:
                return None
            return PolicyChunk(
                doc_id=doc_id,
                section=section,
                text=body,
                citation=f"[{doc_id} §{section}]",
            )

        for line in lines:
            # Treat ## and ### as section breaks
            if re.match(r"^#{2,3}\s+", line):
                chunk = flush(current_section, current_lines, doc_id)
                if chunk:
                    chunks.append(chunk)
                # Strip leading ### / ## and whitespace
                current_section = re.sub(r"^#{2,3}\s+", "", line).strip()
                current_lines = []
            else:
                current_lines.append(line)

        # flush last section
        chunk = flush(current_section, current_lines, doc_id)
        if chunk:
            chunks.append(chunk)

    return chunks


# Singleton — loaded once at import time
_chunks: list[PolicyChunk] | None = None


def get_chunks() -> list[PolicyChunk]:
    global _chunks
    if _chunks is None:
        _chunks = load_chunks()
    return _chunks
