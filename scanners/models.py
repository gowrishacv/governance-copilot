from dataclasses import dataclass, field
from enum import Enum


class FindingKind(str, Enum):
    CLOUD_AI_RESOURCE = "cloud_ai_resource"
    UNDOCUMENTED_LLM_CALL = "undocumented_llm_call"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class Finding:
    kind: FindingKind
    severity: Severity
    file: str
    line: int
    resource_or_symbol: str
    detail: str
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "kind": self.kind.value,
            "severity": self.severity.value,
            "file": self.file,
            "line": self.line,
            "resource_or_symbol": self.resource_or_symbol,
            "detail": self.detail,
            "tags": self.tags,
        }
