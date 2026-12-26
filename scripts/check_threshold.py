"""Print the best similarity for in-scope and out-of-scope questions to pick SCORE_THRESHOLD."""
from rag.services import create_services

IN_SCOPE = [
    "19~29세 남자의 칼슘 권장섭취량은?",
    "임신부의 엽산 권장섭취량은?",
    "나트륨을 많이 먹으면 왜 안 좋은가요?",
    "비타민 D가 부족하면 어떻게 되나요?",
]
OUT_OF_SCOPE = ["서울에서 부산까지 가는 법", "파이썬에서 리스트를 정렬하는 방법", "오늘 주식 시장 전망"]

if __name__ == "__main__":
    settings, store, llm, _ = create_services()
    for label, questions in (("자료에 있음", IN_SCOPE), ("자료에 없음", OUT_OF_SCOPE)):
        for question in questions:
            top = max((h.score for h in store.search(llm.embed([question])[0], settings.top_k)), default=0.0)
            print(f"[{label}] {top:.3f}  {question}")
    print(f"현재 SCORE_THRESHOLD = {settings.score_threshold}")
