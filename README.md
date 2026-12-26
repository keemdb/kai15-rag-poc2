# 영양 자료 근거 답변 서비스

PDF에 근거가 있을 때만 답합니다. Claude가 답변을 쓰고, 별도의 Claude 호출이 **채점만** 합니다. 임베딩은 로컬 모델 `BAAI/bge-m3`(첫 실행 때 약 2GB 다운로드)를 씁니다.

흐름: 벡터 + 키워드(BM25) 검색 → 생성(Claude) → 평가(Claude). 불합격이면 1회 재생성하고, 또 불합격이면 답변을 보여주지 않습니다.
유사도가 임계값 미만이거나 자료에 답이 없으면 "관련 자료가 없습니다"로 끝납니다.

## 실행

```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                    # ANTHROPIC_API_KEY 입력

python -m scripts.ingest --dry-run      # 청크 수 확인 (API 호출 없음)
python -m scripts.ingest summary errata # 작은 파일 먼저 색인 (로컬 임베딩, API 비용 없음)
python -m scripts.ingest                # 전체 색인
python -m scripts.check_threshold       # 임계값 확인 (기본 0.52, 요약본+정오표 기준으로 측정)
streamlit run app.py
pytest                                  # API 키 없이 실행됩니다
```

- 생성·평가 모델 기본값은 `claude-opus-5-6`(30일 데이터 보존 필요)입니다. `.env`의 `GENERATOR_MODEL`, `EVALUATOR_MODEL`로 바꿉니다. 비용을 줄이려면 `claude-sonnet-5-6`.
- 색인 방식을 바꿨다면 `data/chroma/`를 지우고 다시 색인하세요.
- 부록의 2020년 섭취기준 표는 색인하지 않습니다. 2020년과의 비교 질문에는 답하기 어렵습니다.
- 스캔 이미지만 있는 쪽은 색인하지 않습니다(실행 시 쪽 번호 출력).
- 질문은 하나씩 독립적으로 처리합니다. 이전 대화를 참조하는 후속 질문은 지원하지 않습니다.

데이터 출처와 이용 조건은 `data/SOURCES.md`를 참고하세요(상업적 이용 불가).
