"""Scan source files for LLM API usage that lacks a nearby governance comment.

ponytail: regex over source text, not a per-language AST. Works across
python/js/ts/etc without a parser per language; upgrade to per-language ASTs
if regex false-positives become a real problem.
"""
import re
from pathlib import Path

from scanners.models import Finding, FindingKind, Severity, is_vendored

LLM_CALL_PATTERNS = (
    re.compile(r"\bopenai\.[A-Za-z_.]+\("),
    re.compile(r"\banthropic\.[A-Za-z_.]+\("),
    re.compile(r"\bChatOpenAI\("),
    re.compile(r"\bChatAnthropic\("),
    re.compile(r"\bcohere\.[A-Za-z_.]+\("),
    re.compile(r"https?://api\.openai\.com"),
    re.compile(r"https?://api\.anthropic\.com"),
    re.compile(r"\bollama\.(chat|generate)\("),
)

GOVERNANCE_MARKERS = re.compile(r"ai-act|governance|compliance|documented", re.IGNORECASE)

SOURCE_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".java"}
CONTEXT_LINES_ABOVE = 3


def _has_nearby_governance_comment(lines: list[str], line_idx: int) -> bool:
    start = max(0, line_idx - CONTEXT_LINES_ABOVE)
    context = "\n".join(lines[start : line_idx + 1])
    return bool(GOVERNANCE_MARKERS.search(context))


def scan_file(path: Path) -> list[Finding]:
    findings = []
    lines = path.read_text(errors="ignore").splitlines()
    for i, line in enumerate(lines):
        for pattern in LLM_CALL_PATTERNS:
            match = pattern.search(line)
            if not match:
                continue
            if _has_nearby_governance_comment(lines, i):
                continue
            findings.append(
                Finding(
                    kind=FindingKind.UNDOCUMENTED_LLM_CALL,
                    severity=Severity.HIGH,
                    file=str(path),
                    line=i + 1,
                    resource_or_symbol=match.group(0),
                    detail="LLM API call with no nearby governance/compliance comment",
                    tags=["code", "ai-act"],
                )
            )
    return findings


def scan_directory(root: Path) -> list[Finding]:
    findings = []
    for file_path in sorted(root.rglob("*")):
        if file_path.is_file() and file_path.suffix in SOURCE_SUFFIXES and not is_vendored(file_path):
            findings.extend(scan_file(file_path))
    return findings


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    for finding in scan_directory(target):
        print(finding.to_dict())
