from rag.chunking import chunk_ai_act_text

SAMPLE = """Article 5 Prohibited AI practices

The following AI practices shall be prohibited:
(a) manipulation causing harm.

Article 6 Classification rules for high-risk AI systems

An AI system shall be considered high-risk if the following conditions are met.
"""


def test_chunks_by_article():
    chunks = chunk_ai_act_text(SAMPLE)

    assert [c.article for c in chunks] == ["5", "6"]
    assert chunks[0].title == "Prohibited AI practices"
    assert "manipulation causing harm" in chunks[0].text
    assert chunks[1].id == "article-6"
