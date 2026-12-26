import streamlit as st

from rag.config import missing_keys
from rag.graph import ask
from rag.services import create_services

NO_DATA = "관련 자료가 없습니다."
REJECTED = "자료로 확인되는 답변을 만들지 못해 답변을 보여드리지 않습니다. 아래 근거 자료를 직접 확인해 주세요."
ERROR = "처리 중 오류가 발생해 답변을 드리지 못했습니다. 터미널 로그를 확인해 주세요."

st.set_page_config(page_title="영양 자료 Q&A", page_icon="🥗")
st.title("🥗 영양 자료 Q&A")
st.caption("출처: 보건복지부 「2025 한국인 영양소 섭취기준」 (공공누리 2유형, 상업적 이용 금지)")

if missing := missing_keys():
    st.error(f".env에 다음 값이 필요합니다: {', '.join(missing)}")
    st.stop()


@st.cache_resource
def services():
    return create_services()


settings, store, _, graph = services()
if store.count() == 0:
    st.warning("색인이 비어 있습니다. 먼저 `python -m scripts.ingest` 를 실행하세요.")
    st.stop()


def show(result):
    status = result["status"]
    if status == "passed":
        st.markdown(result["answer"])
    else:
        {"no_data": st.info, "rejected": st.warning, "error": st.error}[status](
            {"no_data": NO_DATA, "rejected": REJECTED, "error": ERROR}[status]
        )
    evaluation = result.get("evaluation")
    if evaluation and status in ("passed", "rejected"):
        st.caption(
            f"Claude 평가: 근거 충실도 {evaluation.groundedness}/5 · 질문 적합성 {evaluation.relevance}/5"
            f" · 생성 {result['attempts']}회"
        )
    # nothing to cite when there is no answer in the documents
    if status in ("passed", "rejected"):
        with st.expander(f"근거 자료 {len(result['hits'])}건"):
            for i, hit in enumerate(result["hits"], 1):
                score = f" · 유사도 {hit.score:.2f}" if hit.score else (" · 정오표" if "errata" in hit.document else " · 키워드 일치")
                st.markdown(f"**[{i}] {hit.document} — PDF {hit.page}쪽{score}**")
                st.text(hit.content)


history = st.session_state.setdefault("history", [])
for question, result in history:
    st.chat_message("user").markdown(question)
    with st.chat_message("assistant"):
        show(result)

if question := st.chat_input("영양소 섭취기준에 대해 물어보세요"):
    st.chat_message("user").markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("검색 · 생성 · 평가 중..."):
            result = ask(graph, question)
        show(result)
    history.append((question, result))
