import streamlit as st
from google import genai
from google.genai import types
from prompts import SYSTEM_PROMPT
from analyzer import create_trading_chat, analyze_user_chart

# 사용할 Gemini 모델
MODEL = "gemini-3.5-flash-lite"

st.set_page_config(page_title="코인선물 매매 도우미", page_icon="📈")
st.title("📈 코인선물 매매 도우미")
st.caption("Gemini API를 활용한 AI 차트 분석 서비스")


@st.cache_resource
def get_client():
    return genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"],
        http_options=types.HttpOptions(
            timeout=30000,
            retry_options=types.HttpRetryOptions(attempts=2)
        )
    )


client = get_client()


def create_chat():
    # 임은석 팀원의 프롬프트와 data/ 폴더의 기준 차트를 사전 학습한 채팅 세션 생성
    return create_trading_chat(
        client=client,
        system_prompt=SYSTEM_PROMPT,
        data_dir="data",
        model=MODEL
    )


if "gemini_chat" not in st.session_state:
    with st.spinner("기준 차트 데이터를 사전 학습 중입니다..."):
        st.session_state.gemini_chat = create_chat()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "upload_key" not in st.session_state:
    st.session_state.upload_key = 0
if "analyzed_file_id" not in st.session_state:
    st.session_state.analyzed_file_id = None

# 사이드바: 사용 안내 및 초기화
with st.sidebar:
    st.header("사용 방법")
    st.markdown("1. 차트 이미지 업로드\n2. AI 차트 분석 시작\n3. 분석 결과 확인 및 추가 질문")
    if st.button("대화 초기화"):
        st.session_state.messages = []
        st.session_state.upload_key += 1
        st.session_state.analyzed_file_id = None
        with st.spinner("세션을 초기화하고 기준 차트를 다시 학습 중입니다..."):
            st.session_state.gemini_chat = create_chat()
        st.rerun()
    st.caption("AI 분석 결과는 참고용이며 수익을 보장하지 않습니다.")

# Streamlit 담당 기능: 이미지 업로드 및 미리보기
st.subheader("차트 이미지 업로드")
uploaded_file = st.file_uploader(
    "분석할 차트 이미지를 선택하세요.",
    type=["png", "jpg", "jpeg"],
    accept_multiple_files=False,
    key=f"chart_upload_{st.session_state.upload_key}"
)

image_ready = False
if uploaded_file is not None:
    try:
        st.image(uploaded_file.getvalue(), caption="업로드한 차트 미리보기")
        st.success(f"업로드 완료: {uploaded_file.name}")
        image_ready = True
    except Exception:
        st.error("이미지를 표시할 수 없습니다. 다른 이미지 파일을 선택해 주세요.")

analyze_clicked = st.button(
    "🔍 AI 차트 분석 시작",
    type="primary",
    disabled=not image_ready
)

st.divider()
st.subheader("AI 분석 결과 및 대화")

# 이전 대화 출력
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message.get("file_name"):
            st.caption(f"📎 {message['file_name']}")
        st.markdown(message["content"])

# 기존 채팅 입력 UI 유지
prompt = st.chat_input("차트에 대한 추가 질문을 입력하세요.")

# 분석 버튼 및 채팅 입력을 팀장 분석 모듈(analyzer.py)에 연결
if analyze_clicked or prompt:
    question = (
        "업로드한 차트 이미지를 분석해서 롱(Long)과 숏(Short) 중 어떤 포지션이 유리한지 판단하고, "
        "기술적 분석과 기본적 분석 근거를 자세히 설명해 주세요."
        if analyze_clicked else prompt
    )

    # 분석 버튼을 눌렀거나 아직 한 번도 분석하지 않은 새 이미지인 경우에만 파일 첨부
    current_file_id = f"{uploaded_file.name}_{uploaded_file.size}" if image_ready else None
    should_attach = image_ready and (
        analyze_clicked or st.session_state.analyzed_file_id != current_file_id
    )
    attachment = uploaded_file if should_attach else None

    with st.chat_message("user"):
        st.write(question)
        if attachment is not None:
            st.caption(f"📎 {attachment.name}")

    with st.chat_message("assistant"):
        try:
            with st.spinner("Gemini가 차트를 분석하고 답변을 작성 중입니다..."):
                answer = analyze_user_chart(
                    chat=st.session_state.gemini_chat,
                    uploaded_file=attachment,
                    user_question=question
                )
        except Exception as e:
            if "503" in str(e):
                st.error("Gemini 서버가 현재 혼잡합니다. 잠시 후 다시 질문해 주세요.")
            else:
                st.error(f"API 호출 오류: {type(e).__name__}: {e}")
            st.stop()

        st.markdown(answer)

    # 성공한 대화만 저장 및 분석 완료 파일 기록
    user_message = {"role": "user", "content": question}
    if attachment is not None:
        user_message["file_name"] = attachment.name
        st.session_state.analyzed_file_id = current_file_id
    st.session_state.messages.append(user_message)
    st.session_state.messages.append({"role": "assistant", "content": answer})