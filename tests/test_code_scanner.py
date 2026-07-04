from pathlib import Path

from scanners.code_scanner import scan_file


def test_flags_undocumented_llm_call(tmp_path: Path):
    py = tmp_path / "app.py"
    py.write_text("response = openai.ChatCompletion.create(model='gpt-4')\n")

    findings = scan_file(py)

    assert len(findings) == 1
    assert findings[0].line == 1


def test_does_not_flag_documented_call(tmp_path: Path):
    py = tmp_path / "app.py"
    py.write_text(
        "# ai-act: documented use, see compliance_notes/app.md\n"
        "response = openai.ChatCompletion.create(model='gpt-4')\n"
    )

    assert scan_file(py) == []
