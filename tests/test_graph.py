import pytest

from rag.graph import ask, build_graph
from rag.types import Evaluation, Hit

HIT = Hit("1", "칼슘 권장섭취량 800 mg", "a.pdf", 3, 0.8)


def ev(g=5, r=5, claims=()):
    return Evaluation(groundedness=g, relevance=r, unsupported_claims=list(claims), feedback="fix")


class Fake:
    def __init__(self, hits=(HIT,), drafts=("답 [1]",), evals=(ev(),)):
        self.hits, self.drafts, self.evals = list(hits), list(drafts), list(evals)
        self.generated, self.evaluated = [], 0

    def retrieve(self, question):
        return self.hits

    def generate(self, question, hits, previous, feedback):
        self.generated.append((previous, feedback))
        return self.drafts.pop(0)

    def evaluate(self, question, answer, hits):
        self.evaluated += 1
        return self.evals.pop(0)


def run(fake):
    return ask(build_graph(fake.retrieve, fake.generate, fake.evaluate), "질문")


def test_no_hits_calls_no_llm():
    fake = Fake(hits=())
    result = run(fake)
    assert (result["status"], result["answer"]) == ("no_data", "")
    assert fake.generated == [] and fake.evaluated == 0


def test_no_answer_is_not_evaluated():
    fake = Fake(drafts=("NO_ANSWER",))
    result = run(fake)
    assert (result["status"], result["answer"]) == ("no_data", "")
    assert fake.evaluated == 0


def test_pass():
    result = run(Fake())
    assert (result["status"], result["answer"], result["attempts"]) == ("passed", "답 [1]", 1)


def test_retry_once_with_feedback_then_pass():
    fake = Fake(drafts=("v1", "v2"), evals=(ev(g=2), ev()))
    result = run(fake)
    assert (result["status"], result["answer"], result["attempts"]) == ("passed", "v2", 2)
    assert fake.generated[1] == ("v1", "fix")


@pytest.mark.parametrize("bad", [ev(g=3), ev(r=3), ev(claims=["지어낸 수치"])])
def test_failing_twice_hides_the_answer(bad):
    fake = Fake(drafts=("v1", "v2"), evals=(bad, bad))
    result = run(fake)
    assert (result["status"], result["answer"]) == ("rejected", "")
    assert len(fake.generated) == 2


@pytest.mark.parametrize("step", ["retrieve", "generate", "evaluate"])
def test_api_error_hides_the_answer(step):
    fake = Fake()

    def boom(*args):
        raise RuntimeError("down")

    setattr(fake, step, boom)
    result = run(fake)
    assert (result["status"], result["answer"]) == ("error", "")


def test_error_on_retry_reports_error():
    fake = Fake(drafts=("v1",), evals=(ev(g=1),))
    result = run(fake)  # second generate has no draft left and raises
    assert (result["status"], result["answer"]) == ("error", "")
