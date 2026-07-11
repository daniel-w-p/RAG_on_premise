from typing import TypedDict

from app.config import settings
from app.llm_client import LLMUnavailable, ask_llm
from app.retriever import retrieve


ABSTENTION = "Nie znalazłem wystarczającej podstawy w zaindeksowanych dokumentach gminy, aby rzetelnie odpowiedzieć. Dodaj dokumenty lub doprecyzuj pytanie, rok albo typ dokumentu."


class RagState(TypedDict):
    question: str
    device_id: str | None
    rewritten_query: str
    contexts: list[dict]
    answer: str
    confidence: str
    abstained: bool


def rewrite_query(state: RagState) -> RagState:
    try:
        state["rewritten_query"] = ask_llm([
            {"role": "system", "content": "Przepisz pytanie na krótkie polskie zapytanie do dokumentów gminnych. Zwróć tylko zapytanie."},
            {"role": "user", "content": state["question"]},
        ], temperature=0, max_tokens=80).strip()
    except LLMUnavailable:
        state["rewritten_query"] = state["question"].strip()
    return state


def retrieve_node(state: RagState) -> RagState:
    state["contexts"] = retrieve(state["rewritten_query"])
    return state


def context_check(state: RagState) -> RagState:
    best = max((item.get("score", 0.0) for item in state["contexts"]), default=0.0)
    state["confidence"] = "high" if best >= 0.78 else "medium" if best >= settings.min_retrieval_score else "low" if best else "none"
    return state


def answer(state: RagState) -> RagState:
    contexts = state["contexts"][:settings.max_context_chunks]
    context = "\n\n".join(f"[S{i}] {c.get('title', '')}, strona {c.get('page') or '?'}\n{c.get('text', '')}" for i, c in enumerate(contexts, 1))
    try:
        state["answer"] = ask_llm([
            {"role": "system", "content": "Jesteś demonstracyjnym asystentem gminnym. Odpowiadaj po polsku wyłącznie na podstawie kontekstu. Każde twierdzenie faktograficzne podeprzyj oznaczeniem [S1], [S2]. Nie interpretuj prawa i nie zgaduj. Użyj sekcji: Odpowiedź, Kroki, Źródła, Pewność."},
            {"role": "user", "content": f"Pytanie:\n{state['question']}\n\nKontekst:\n{context}"},
        ])
        state["abstained"] = False
    except LLMUnavailable:
        state["answer"], state["abstained"] = ABSTENTION + " Lokalny model językowy jest obecnie niedostępny.", True
    return state


def verify_citations(state: RagState) -> RagState:
    if state["abstained"]:
        return state
    valid_markers = {f"[S{i}]" for i in range(1, len(state["contexts"]) + 1)}
    if not any(marker in state["answer"] for marker in valid_markers):
        state["answer"] = ABSTENTION + " Wygenerowana odpowiedź nie przeszła kontroli cytowań."
        state["confidence"] = "low"
        state["abstained"] = True
    return state


def abstain(state: RagState) -> RagState:
    state["answer"], state["abstained"] = ABSTENTION, True
    return state


def run_rag(question: str, device_id: str | None = None) -> RagState:
    state: RagState = {"question": question, "device_id": device_id, "rewritten_query": "", "contexts": [], "answer": "", "confidence": "none", "abstained": False}
    return compiled_graph.invoke(state)


def _route(state: RagState) -> str:
    return "answer" if state["confidence"] in {"medium", "high"} else "abstain"


def build_graph():
    from langgraph.graph import END, StateGraph

    graph = StateGraph(RagState)
    graph.add_node("rewrite_query", rewrite_query)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("context_check", context_check)
    graph.add_node("answer", answer)
    graph.add_node("citation_verifier", verify_citations)
    graph.add_node("abstain", abstain)
    graph.set_entry_point("rewrite_query")
    graph.add_edge("rewrite_query", "retrieve")
    graph.add_edge("retrieve", "context_check")
    graph.add_conditional_edges("context_check", _route, {"answer": "answer", "abstain": "abstain"})
    graph.add_edge("answer", "citation_verifier")
    graph.add_edge("citation_verifier", END)
    graph.add_edge("abstain", END)
    return graph.compile()


compiled_graph = build_graph()
