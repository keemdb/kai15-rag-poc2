from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel

Score = Literal[1, 2, 3, 4, 5]


@dataclass
class Hit:
    id: str
    content: str
    document: str
    page: int
    score: float


class Evaluation(BaseModel):
    groundedness: Score
    relevance: Score
    unsupported_claims: list[str]
    feedback: str
