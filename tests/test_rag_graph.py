from app import rag_graph


def test_empty_index_always_abstains(monkeypatch):
    monkeypatch.setattr(rag_graph, "ask_llm", lambda *args, **kwargs: "odpady komunalne")
    monkeypatch.setattr(rag_graph, "retrieve", lambda query: [])
    result = rag_graph.run_rag("Ile wynosi opłata za odpady?")
    assert result["abstained"] is True
    assert result["confidence"] == "none"
    assert "Nie znalazłem" in result["answer"]


def test_strong_context_is_answered(monkeypatch):
    responses = iter(["opłata odpady 2026", "Odpowiedź [S1]"])
    monkeypatch.setattr(rag_graph, "ask_llm", lambda *args, **kwargs: next(responses))
    monkeypatch.setattr(rag_graph, "retrieve", lambda query: [{"score": 0.9, "text": "Stawka", "title": "Uchwała"}])
    result = rag_graph.run_rag("Jaka jest stawka?")
    assert result["abstained"] is False
    assert result["confidence"] == "high"

