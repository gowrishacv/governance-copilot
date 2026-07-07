"""Entry point: governance-copilot scan|ingest|ask|report."""
import json
import os
from pathlib import Path

import typer

# ponytail: 5-line .env loader instead of a python-dotenv dependency
if Path(".env").exists():
    for _line in Path(".env").read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _, _v = _line.partition("=")
            os.environ.setdefault(_k.strip(), _v.strip())

from rag.ingest import ingest as ingest_corpus
from reports.report_builder import write_report
from scanners.code_scanner import scan_directory as scan_code
from scanners.models import Finding, FindingKind, Severity
from scanners.terraform_scanner import scan_directory as scan_terraform

app = typer.Typer()


@app.command()
def scan(
    path: Path = Path("."),
    out: Path = Path("findings.json"),
    fail_on_findings: bool = typer.Option(False, help="Exit 1 if any findings (for CI gates)."),
):
    """Scan Terraform and source code for undocumented AI usage, write raw findings."""
    findings = scan_terraform(path) + scan_code(path)
    out.write_text(json.dumps([f.to_dict() for f in findings], indent=2))
    typer.echo(f"{len(findings)} findings written to {out}")
    if fail_on_findings and findings:
        raise typer.Exit(1)


@app.command()
def ingest(source: Path = Path("data/raw/ai_act_text")):
    """Chunk and embed the AI Act corpus into Qdrant."""
    ingest_corpus(source)


@app.command()
def ask(question: str):
    """Ask the governance copilot a question about the EU AI Act."""
    from agent.graph import ask as ask_agent

    result = ask_agent(question)
    typer.echo(result["answer"])


@app.command()
def report(findings_file: Path = Path("findings.json"), out: Path = Path("report.md")):
    """Render a findings.json (from `scan`) into a markdown report."""
    raw = json.loads(findings_file.read_text())
    findings = [
        Finding(
            kind=FindingKind(f["kind"]),
            severity=Severity(f["severity"]),
            file=f["file"],
            line=f["line"],
            resource_or_symbol=f["resource_or_symbol"],
            detail=f["detail"],
            tags=f["tags"],
        )
        for f in raw
    ]
    write_report(findings, str(out))
    typer.echo(f"Report written to {out}")


if __name__ == "__main__":
    app()
