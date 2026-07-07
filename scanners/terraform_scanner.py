"""Scan Terraform files for cloud resources that provision AI/ML services."""
from pathlib import Path

import hcl2

from scanners.models import Finding, FindingKind, Severity, is_vendored

# resource type substrings that indicate an AI/ML service, per cloud provider.
# ponytail: substring match on resource type, not a full provider SDK/taxonomy lookup
AI_RESOURCE_MARKERS = (
    "sagemaker",
    "bedrock",
    "cognitive",  # azure cognitive services / openai
    "openai",
    "vertex_ai",
    "ai_platform",
    "comprehend",
    "rekognition",
    "textract",
    "translate",
    "transcribe",
    "polly",
    "lex",
    "kendra",
    "personalize",
)


def _is_ai_resource(resource_type: str) -> bool:
    lowered = resource_type.lower()
    return any(marker in lowered for marker in AI_RESOURCE_MARKERS)


def _unquote(value: str) -> str:
    return value.strip('"')


def scan_file(path: Path) -> list[Finding]:
    findings = []
    with path.open() as f:
        try:
            doc = hcl2.load(f)
        except Exception as e:
            findings.append(
                Finding(
                    kind=FindingKind.CLOUD_AI_RESOURCE,
                    severity=Severity.LOW,
                    file=str(path),
                    line=0,
                    resource_or_symbol="<parse error>",
                    detail=f"Could not parse Terraform file: {e}",
                )
            )
            return findings

    for resource_block in doc.get("resource", []):
        for resource_type, instances in resource_block.items():
            if not _is_ai_resource(resource_type):
                continue
            clean_type = _unquote(resource_type)
            for name in instances:
                findings.append(
                    Finding(
                        kind=FindingKind.CLOUD_AI_RESOURCE,
                        severity=Severity.MEDIUM,
                        file=str(path),
                        line=0,  # hcl2 does not preserve line numbers
                        resource_or_symbol=f"{clean_type}.{_unquote(name)}",
                        detail=f"Terraform resource '{clean_type}' provisions an AI/ML service",
                        tags=["terraform", "ai-act"],
                    )
                )
    return findings


def scan_directory(root: Path) -> list[Finding]:
    findings = []
    for tf_file in sorted(root.rglob("*.tf")):
        if not is_vendored(tf_file):
            findings.extend(scan_file(tf_file))
    return findings


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    for finding in scan_directory(target):
        print(finding.to_dict())
