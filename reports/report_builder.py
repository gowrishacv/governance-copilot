"""Build a markdown compliance report from scanner findings.

ponytail: markdown only, no PDF renderer dependency. Pipe through
`pandoc report.md -o report.pdf` if a PDF is ever actually needed.
"""
from datetime import date

from scanners.models import Finding

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def build_report(findings: list[Finding], title: str = "AI Governance Scan Report") -> str:
    findings = sorted(findings, key=lambda f: SEVERITY_ORDER.get(f.severity.value, 3))

    lines = [f"# {title}", "", f"Generated: {date.today().isoformat()}", ""]
    lines.append(f"**Total findings:** {len(findings)}")
    lines.append("")

    if not findings:
        lines.append("No findings. Nothing to report.")
        return "\n".join(lines)

    lines.append("| Severity | Kind | File | Line | Resource/Symbol | Detail |")
    lines.append("|---|---|---|---|---|---|")
    for f in findings:
        lines.append(
            f"| {f.severity.value} | {f.kind.value} | {f.file} | {f.line} | "
            f"`{f.resource_or_symbol}` | {f.detail} |"
        )

    return "\n".join(lines)


def write_report(findings: list[Finding], path: str) -> None:
    with open(path, "w") as f:
        f.write(build_report(findings))
