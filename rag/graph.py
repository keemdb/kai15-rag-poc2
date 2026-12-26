"""retrieve -> generate -> evaluate, one retry. An answer leaves only if it passed evaluation."""
import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

log = logging.getLogger(__name__)
NO_ANSWER = "NO_ANSWER"
MAX_ATTEMPTS = 2
PASS_SCORE = 4


class State(TypedDict, total=False):
    question: str
    hits: list
    draft: str
    attempts: int
    evaluation: object
    error: str
    status: str  # passed | rejected | no_data | error
    answer: str


def passed(e) -> bool:
    return e.groundedness >= PASS_SCORE and e.relevance >= PASS_SCORE and not e.unsupported_claims


def build_graph(retrieve, generate, evaluate):
    def guarded(node):
        def run(state):
            try:
                return node(state)
            except Exception as exc:  # any external API failure ends the run
                log.exception("%s failed", node.__name__)
                return {"error": f"{node.__name__}: {type(exc).__name__}"}

        return run

    def retrieve_node(state):
        return {"hits": retrieve(state["question"])}

    def generate_node(state):
        previous = state.get("draft")
        feedback = state["evaluation"].feedback if previous else None
        return {"draft": generate(state["question"], state["hits"], previous, feedback).strip()}

    def evaluate_node(state):
        evaluation = evaluate(state["question"], state["draft"], state["hits"])
        return {"evaluation": evaluation, "attempts": state["attempts"] + 1}

    def has_answer(state):
        return bool(state.get("draft")) and NO_ANSWER not in state["draft"]

    def finalize(state):
        if state.get("error"):
            return {"status": "error", "answer": ""}
        if not state.get("hits") or not has_answer(state):
            return {"status": "no_data", "answer": ""}
        if passed(state["evaluation"]):
            return {"status": "passed", "answer": state["draft"]}
        return {"status": "rejected", "answer": ""}

    def after_retrieve(state):
        return "generate" if not state.get("error") and state["hits"] else "finalize"

    def after_generate(state):
        return "evaluate" if not state.get("error") and has_answer(state) else "finalize"

    def after_evaluate(state):
        if state.get("error") or passed(state["evaluation"]) or state["attempts"] >= MAX_ATTEMPTS:
            return "finalize"
        return "generate"

    graph = StateGraph(State)
    graph.add_node("retrieve", guarded(retrieve_node))
    graph.add_node("generate", guarded(generate_node))
    graph.add_node("evaluate", guarded(evaluate_node))
    graph.add_node("finalize", finalize)
    graph.add_edge(START, "retrieve")
    graph.add_conditional_edges("retrieve", after_retrieve, ["generate", "finalize"])
    graph.add_conditional_edges("generate", after_generate, ["evaluate", "finalize"])
    graph.add_conditional_edges("evaluate", after_evaluate, ["generate", "finalize"])
    graph.add_edge("finalize", END)
    return graph.compile()


def ask(graph, question: str) -> State:
    return graph.invoke({"question": question, "attempts": 0})
