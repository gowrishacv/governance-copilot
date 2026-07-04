"""LangGraph node functions: classify -> retrieve -> answer-with-citations."""
import os
from typing import TypedDict

import ollama

from agent.prompts import ANSWER_PROMPT, CLASSIFY_PROMPT
from rag.retrieve import hybrid_search

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL = os.environ.get("OLLAMA_CHAT_MODEL", "llama3.1")

VALID_CATEGORIES = {"risk_classification", "obligations", "definitions", "other"}


class AgentState(TypedDict, total=False):
    question: str
    category: str
    context_chunks: list[dict]
    answer: str


def _chat(prompt: str) -> str:
    client = ollama.Client(host=OLLAMA_URL)
    response = client.chat(model=CHAT_MODEL, messages=[{"role": "user", "content": prompt}])
    return response["message"]["content"].strip()


def classify_node(state: AgentState) -> AgentState:
    raw = _chat(CLASSIFY_PROMPT.format(question=state["question"])).lower()
    category = raw if raw in VALID_CATEGORIES else "other"
    return {"category": category}


def retrieve_node(state: AgentState) -> AgentState:
    chunks = hybrid_search(state["question"])
    return {
        "context_chunks": [
            {"article": c.article, "title": c.title, "text": c.text} for c in chunks
        ]
    }


def cite_node(state: AgentState) -> AgentState:
    context = "\n\n".join(
        f"Article {c['article']} - {c['title']}\n{c['text']}" for c in state["context_chunks"]
    )
    answer = _chat(ANSWER_PROMPT.format(question=state["question"], context=context))
    return {"answer": answer}
