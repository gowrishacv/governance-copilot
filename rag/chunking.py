"""Split EU AI Act source text into per-article chunks.

Expects plain text with articles marked as a line starting with "Article <n>"
(optionally followed by a title on the same line), which is how the official
consolidated text and most copy-pasted sources are laid out.
"""
import re
from dataclasses import dataclass

ARTICLE_HEADER = re.compile(r"^Article\s+(\d+[a-z]?)\s*(.*)$", re.MULTILINE)


@dataclass
class Chunk:
    article: str
    title: str
    text: str

    @property
    def id(self) -> str:
        return f"article-{self.article}"


def chunk_ai_act_text(raw_text: str) -> list[Chunk]:
    headers = list(ARTICLE_HEADER.finditer(raw_text))
    chunks = []
    for i, header in enumerate(headers):
        start = header.end()
        end = headers[i + 1].start() if i + 1 < len(headers) else len(raw_text)
        body = raw_text[start:end].strip()
        chunks.append(
            Chunk(
                article=header.group(1),
                title=header.group(2).strip(),
                text=body,
            )
        )
    return chunks
