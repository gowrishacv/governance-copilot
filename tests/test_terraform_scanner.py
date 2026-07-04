from pathlib import Path

from scanners.terraform_scanner import scan_file


def test_flags_ai_resource(tmp_path: Path):
    tf = tmp_path / "main.tf"
    tf.write_text(
        """
        resource "aws_sagemaker_endpoint" "prod" {
          name = "prod-endpoint"
        }

        resource "aws_s3_bucket" "logs" {
          bucket = "my-logs"
        }
        """
    )

    findings = scan_file(tf)

    assert len(findings) == 1
    assert findings[0].resource_or_symbol == "aws_sagemaker_endpoint.prod"


def test_no_findings_for_non_ai_resources(tmp_path: Path):
    tf = tmp_path / "main.tf"
    tf.write_text('resource "aws_s3_bucket" "logs" { bucket = "my-logs" }')

    assert scan_file(tf) == []
