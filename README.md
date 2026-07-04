# governance-copilot

Scans your infra/code for AI usage and answers EU AI Act questions via a
citation-grounded RAG agent.

## Setup

```bash
docker compose up -d          # Qdrant + Ollama
cp .env.example .env
ollama pull nomic-embed-text
ollama pull llama3.1
pip install -e ".[dev]"
```

## Usage

```bash
# Load the AI Act corpus into Qdrant
python cli.py ingest data/raw/ai_act_text

# Ask a question
python cli.py ask "What is a high-risk AI system?"

# Scan infra + code for undocumented AI usage
python cli.py scan . --out findings.json
python cli.py report findings.json --out report.md
```

## Eval

```bash
python -m eval.ragas_eval
```

## Tests

```bash
pytest
```
