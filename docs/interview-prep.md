# Interview prep — presenting governance-copilot

## The 30-second pitch

> "I built governance-copilot, a local-first AI governance tool for the EU AI Act.
> It does two things: it **finds** AI usage in a codebase — scanning Terraform for
> cloud AI services and source code for undocumented LLM API calls — and it
> **answers** compliance questions with a RAG agent grounded in the actual text of
> the AI Act, citing article numbers. Everything runs locally with Ollama and
> Qdrant, so no company code or questions ever leave the machine — which matters,
> because it's a compliance tool."

Practice saying this out loud until it's smooth. It answers *what*, *how*, and
*why* in three sentences.

## The 2-minute architecture walkthrough

Draw or show `docs/architecture.html`. Walk left to right:

1. **One CLI, two independent paths.** `scan`/`report` are pure static analysis —
   no LLM, no services, runs in any CI. `ingest`/`ask` are the RAG path.
2. **Scanners.** Terraform files are parsed with `python-hcl2` and matched against
   AI service markers (SageMaker, Bedrock, Vertex AI, Azure OpenAI…). Source code
   is regex-scanned for LLM API calls that lack a governance comment within 3
   lines. Findings are typed records (`kind`, `severity`, `file`, `line`) →
   JSON → markdown report. `--fail-on-findings` makes it a CI gate.
3. **Ingestion.** The AI Act text is chunked **per article** — not fixed-size
   windows — because legal citations map to articles. Each chunk is embedded with
   `nomic-embed-text` via Ollama and upserted into Qdrant with article/title
   metadata.
4. **The agent** is a LangGraph pipeline: `classify → retrieve → cite`.
   Classify labels the question type; retrieve does hybrid search (dense top-20,
   reranked by keyword overlap, top-5); cite prompts the LLM to answer *only from
   the retrieved articles* and name them.

## Questions they will ask — and strong answers

### "How do you prevent hallucination?"

> "Three layers. First, grounding: the answer prompt only gets the retrieved
> article chunks as context, and instructs the model to answer from them and cite
> article numbers. Second, the citations themselves are verifiable — a reader can
> check Article 6 says what the answer claims. Third, evaluation: a golden
> question set scored with ragas (faithfulness, answer relevancy) catches
> regressions. I won't claim zero hallucination — no RAG system can — but wrong
> answers are *auditable*, which is the standard that matters in compliance."

### "Why chunk by article instead of fixed-size chunks?"

> "The retrieval unit should match the citation unit. Lawyers and auditors think
> in articles; a 512-token window that splits Article 6 in half destroys both
> retrieval quality and citation accuracy. Domain-aware chunking was the single
> highest-leverage RAG decision in this project."

### "Why hybrid search? Why not just vector similarity?"

> "Legal text is full of exact terms that embeddings blur — 'Annex III',
> 'conformity assessment', article numbers. Dense retrieval gets the semantics;
> a keyword-overlap rerank on top catches exact-term matches. I deliberately used
> a simple token-overlap score rather than full BM25 or sparse vectors — it's
> documented in the code as an upgrade path if recall on rare legal terms needs
> it. I ship the simplest thing that works and leave a marked ceiling."

(That last sentence is gold in an interview — it shows engineering judgment.)

### "Why LangGraph for a linear pipeline? Isn't that overkill?"

Be honest — interviewers probe exactly this:

> "Today it's a straight classify → retrieve → cite pipeline, so plain function
> calls would work. I chose LangGraph because the next obvious features are
> conditional: routing prohibited-practice questions differently, retrying
> retrieval when confidence is low, or a human-review branch. The state-machine
> structure costs almost nothing now and those become edge additions instead of
> a rewrite. If that never materializes, I'd happily delete it."

### "Why local models instead of GPT-4/Claude? Isn't quality worse?"

> "Deliberate tradeoff. The tool's users are asking compliance questions about
> their own AI systems — sending those to a third-party API is itself a
> governance concern. Local-first (Ollama + Qdrant in Docker) means zero data
> egress. Quality is lower than frontier models, but the grounding + citation
> design compensates: the model mostly *summarizes retrieved law*, which small
> models do well. And the model is one env var — `OLLAMA_CHAT_MODEL` — so
> swapping in a hosted model for teams that accept the tradeoff is trivial."

### "How does the code scanner work? Regex — really?"

> "Regex over source lines for known LLM call patterns (openai., anthropic.,
> ChatOpenAI, API URLs), suppressed when a governance comment appears within
> three lines above. Yes, regex, deliberately: it's language-agnostic — one
> scanner covers Python, JS, TS, Go, Java — where per-language AST parsing would
> be five parsers for marginal precision. False positives are cheap here: the
> fix is adding a one-line documentation comment, which is exactly the behavior
> the tool wants to drive. If false positives became a real problem, per-language
> AST is the documented upgrade path."

### "How do you evaluate it / know it works?"

> "Three levels. Unit tests for the deterministic parts — chunking, both
> scanners. A ragas eval against a golden question set for the RAG quality —
> faithfulness and relevancy metrics. And CI integration testing on itself: the
> repo scans its own code, and the scan is clean because its one LLM call is
> documented with a governance comment — the tool eats its own dog food."

### "How would you scale this?"

> "The corpus is tiny — one regulation, ~100 articles — so retrieval scale isn't
> the issue. Scaling is about *breadth*: more regulations (GDPR, DSA) become new
> Qdrant collections with the same per-unit chunking; more scanner rules become
> data (the Terraform markers are already just a tuple). The scan path
> parallelizes trivially per-file if repos get huge. The honest bottleneck is
> LLM latency on `ask`, which batching or a hosted model solves."

### "What would you build next?"

Pick two, max — rehearsed:

> "First, linking the two halves: today `scan` finds an undocumented SageMaker
> endpoint and `ask` can explain Article 6, but the report doesn't yet say
> 'this finding likely makes you a high-risk provider — here are your
> obligations.' Mapping finding types to AI Act obligations is the killer
> feature. Second, expanding the eval set — RAG quality claims are only as good
> as the golden dataset behind them."

## Weaknesses — own them before they're found

If asked "what's wrong with it," don't dodge:

- The corpus is a sample, not the full AI Act — ingestion pipeline is real,
  corpus completeness is not.
- Classification category is computed but doesn't yet change retrieval —
  it's wiring for future routing.
- Keyword rerank weight (0.05) is hand-tuned, not learned from the eval set.
- No streaming responses; fine for a CLI, needed for a UI.

Naming your own limitations with upgrade paths reads as senior. Hiding them
reads as junior.

## One-line answers to rapid-fire questions

| Question | Answer |
|---|---|
| Stack? | Python, Typer CLI, LangGraph, Ollama, Qdrant, python-hcl2, ragas |
| Why Qdrant? | Lightweight, local Docker, good filtering on payload metadata |
| Embedding model? | nomic-embed-text — small, local, strong on retrieval benchmarks |
| Retrieval? | Dense top-20 cosine → keyword-overlap rerank → top-5 |
| State between agent nodes? | A TypedDict: question, category, chunks, answer |
| CI story? | `scan --fail-on-findings` exits 1; pure static, no services needed |
| Test coverage? | Unit tests on chunking + both scanners; ragas for RAG quality |
| Suppressing a finding? | `# ai-act: documented use, see …` comment within 3 lines |
