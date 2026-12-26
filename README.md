# 영양 자료 근거 답변 서비스

PDF에 근거가 있을 때만 답합니다. Claude가 답변을 쓰고, 별도의 Claude 호출이 **채점만** 합니다. 임베딩은 로컬 모델 `BAAI/bge-m3`(첫 실행 때 약 2GB 다운로드)를 씁니다.

흐름: 벡터 + 키워드(BM25) 검색 → 생성(Claude) → 평가(Claude). 불합격이면 1회 재생성하고, 또 불합격이면 답변을 보여주지 않습니다.
유사도가 임계값 미만이거나 자료에 답이 없으면 "관련 자료가 없습니다"로 끝납니다.

## PDF 내려받기

원본 PDF(5개, 약 45MB)는 저장소에 없습니다. 색인하기 전에 [보건복지부 게시글](https://www.mohw.go.kr/board.es?mid=a10411010200&bid=0019&act=view&list_no=1488446)의 첨부파일을 `data/raw/`에 받으세요. 프로젝트 폴더에서 실행합니다(macOS·Linux).

```bash
mkdir -p data/raw
url="https://www.mohw.go.kr/boardDownload.es?bid=0019&list_no=1488446&seq="
for item in 1:1_energy_macronutrients 2:2_vitamins 3:3_minerals 4:summary_ko 6:errata; do
  curl -fL -o "data/raw/kdri2025_${item#*:}.pdf" "$url${item%%:*}"
done
```

직접 받는다면 파일 이름을 `data/SOURCES.md`의 표와 똑같이 바꿔 주세요. 이름에 `errata`가 들어간 파일은 정오표로 처리합니다.
공공누리 2유형 자료라 출처를 표시해야 하며 상업적으로 이용할 수 없습니다.

## 실행

```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                    # ANTHROPIC_API_KEY 입력

# 위의 "PDF 내려받기"를 먼저 마친 뒤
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
