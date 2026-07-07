# governance-copilot

Scans your infra/code for AI usage and answers EU AI Act questions via a
citation-grounded RAG agent. Everything runs locally: Ollama for models,
Qdrant for vectors — no data leaves your machine.

## Setup

Requires Python 3.11+ and Docker.

```bash
docker compose up -d                # Qdrant (vector DB) + Ollama (LLM server)
cp .env.example .env

# Pull models into the Ollama container
docker compose exec ollama ollama pull nomic-embed-text   # embeddings (~270MB)
docker compose exec ollama ollama pull llama3.1           # chat (~4.7GB)

# Create a virtualenv and install (every new shell: re-run the activate line)
python3 -m venv .venv          # or: uv venv --python 3.12
source .venv/bin/activate
pip install -e ".[dev]"        # or: uv pip install -e ".[dev]"
```

Any Ollama chat model works — override with `OLLAMA_CHAT_MODEL`, e.g.:

```bash
export OLLAMA_CHAT_MODEL=deepseek-r1:7b
```

All connection settings (`QDRANT_URL`, `OLLAMA_URL`, `QDRANT_COLLECTION`,
`OLLAMA_EMBED_MODEL`, `OLLAMA_CHAT_MODEL`) are env vars with localhost
defaults — see `.env.example`.

## Usage

### 1. Ingest the AI Act corpus (once, and after corpus changes)

```bash
python cli.py ingest data/raw/ai_act_text
```

Reads every `.txt` file, splits it into per-article chunks, embeds each
chunk with `nomic-embed-text`, and upserts them into the `ai_act` Qdrant
collection.

### 2. Ask questions

```bash
python cli.py ask "What is a high-risk AI system?"
```

Answers are grounded in the ingested articles and cite them.

### 3. Scan a codebase for AI usage

```bash
python cli.py scan --path /path/to/repo --out findings.json
python cli.py report --findings-file findings.json --out report.md
```

`scan` finds two kinds of issues:

- **Terraform**: resources that provision cloud AI/ML services
  (SageMaker, Bedrock, Azure Cognitive/OpenAI, Vertex AI, …)
- **Source code** (py/js/ts/go/java): LLM API calls with no governance
  comment within 3 lines above. Silence a finding by documenting it:

  ```python
  # ai-act: documented use, see compliance_notes/chatbot.md
  response = openai.chat.completions.create(...)
  ```

Vendored dirs (`.venv`, `node_modules`, `.git`, `.terraform`, …) are
skipped. `report` renders the JSON findings as a markdown table.

## Integrating into your project

### CI gate (GitHub Actions)

The scanners are pure static analysis — **no Qdrant or Ollama needed** — so
they run anywhere. `--fail-on-findings` makes `scan` exit 1 when it finds
undocumented AI usage, failing the build:

```yaml
# .github/workflows/ai-governance.yml
name: AI governance scan
on: [pull_request]

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install git+https://github.com/<you>/governance-copilot
      - run: governance-copilot scan --path . --out findings.json --fail-on-findings
      - if: failure()
        run: governance-copilot report --findings-file findings.json --out report.md
      - if: failure()
        uses: actions/upload-artifact@v4
        with: { name: governance-report, path: report.md }
```

Any other CI works the same way: install, `scan --fail-on-findings`, done.
Findings are silenced per-line with an `# ai-act:` comment (see Usage above),
so the gate only fails on *undocumented* usage.

### Python API

```python
from pathlib import Path

# Static scanning (no services needed)
from scanners.code_scanner import scan_directory as scan_code
from scanners.terraform_scanner import scan_directory as scan_terraform

findings = scan_terraform(Path("infra/")) + scan_code(Path("src/"))
for f in findings:
    print(f.to_dict())   # kind, severity, file, line, detail, tags

# Q&A (needs Qdrant + Ollama running, corpus ingested)
from agent.graph import ask
result = ask("Which systems need a conformity assessment?")
print(result["answer"])
```

`findings.json` is a plain JSON array of those dicts — easy to feed into any
dashboard or ticketing system.

## Architecture

```mermaid
flowchart LR
    subgraph CLI["cli.py (Typer)"]
        scan[scan]
        ingest[ingest]
        askc[ask]
        report[report]
    end

    subgraph Scanners["scanners/"]
        tf[terraform_scanner<br/>HCL parse]
        code[code_scanner<br/>regex match]
    end

    subgraph RAG["rag/"]
        chunk[chunking<br/>per-article split]
        embed[embed]
        retrieve[retrieve<br/>hybrid search]
    end

    subgraph Agent["agent/ (LangGraph)"]
        graphn[classify → retrieve → cite]
    end

    Qdrant[(Qdrant<br/>ai_act collection)]
    Ollama[Ollama<br/>nomic-embed-text + llama3.1]
    rep[reports/report_builder]

    scan --> tf & code --> rep
    report --> rep
    ingest --> chunk --> embed --> Qdrant
    embed <--> Ollama
    askc --> graphn
    graphn --> retrieve --> Qdrant
    graphn <--> Ollama
```

Two independent halves share one CLI:

- **Scanner path** (no LLM needed): `scan` walks a directory, the Terraform
  scanner parses `.tf` files with `python-hcl2` and flags AI/ML resource
  types, the code scanner regex-matches LLM API calls lacking a nearby
  governance comment. Both emit `Finding` records (`scanners/models.py`);
  `report` renders them to markdown.
- **RAG path**: `ingest` chunks the corpus by article heading
  (`rag/chunking.py`), embeds chunks via Ollama, and stores them in Qdrant.
  `ask` runs the LangGraph agent below.

### Ask flow

```mermaid
flowchart TD
    q[Question] --> classify
    classify["classify_node<br/>LLM labels the question:<br/>risk_classification / obligations / definitions / other"]
    classify --> retrieve
    retrieve["retrieve_node<br/>hybrid_search: embed query → Qdrant top-20 by cosine<br/>→ rerank by keyword overlap → top-5"]
    retrieve --> cite
    cite["cite_node<br/>LLM answers from retrieved articles,<br/>citing article numbers"]
    cite --> a[Answer with citations]
```

The graph is a straight `classify → retrieve → cite` pipeline
(`agent/graph.py`); state is a `TypedDict` carrying question, category,
retrieved chunks, and answer. Retrieval is dense vector search reranked by
plain keyword overlap (`combined_score = vector_score + 0.05 × overlap`).

## Eval

```bash
python -m eval.ragas_eval    # scores answers against eval/golden_set.yaml
```

## Tests

```bash
pytest
```
