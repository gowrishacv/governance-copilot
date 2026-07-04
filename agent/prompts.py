CLASSIFY_PROMPT = """Classify the following compliance question into exactly one category:
- risk_classification (is a system prohibited / high-risk / limited-risk / minimal-risk)
- obligations (what a provider/deployer must do)
- definitions (what a term means under the Act)
- other

Question: {question}

Reply with only the category name.
"""

ANSWER_PROMPT = """You are a governance copilot answering questions about the EU AI Act.
Answer using ONLY the context below. Cite the article number for every claim,
like "(Article 6)". If the context doesn't contain the answer, say so plainly.

Question: {question}

Context:
{context}

Answer:
"""
