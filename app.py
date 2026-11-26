import streamlit as st
from google import genai
from google.genai import types

# 사용할 Gemini 모델
MODEL = "gemini-3.5-flash-lite"

st.title("🤖 Gemini Chatbot")
st.caption("Gemini API를 활용한 AI 챗봇")


# Gemini API 연결
# Streamlit이 다시 실행되어도 Client를 재사용
@st.cache_resource
def get_client():
    return genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"],
        http_options=types.HttpOptions(
            timeout=30000,
            retry_options=types.HttpRetryOptions(
                attempts=2
            )
        )
    )


client = get_client()


# Gemini 채팅 세션 생성
if "gemini_chat" not in st.session_state:
    st.session_state.gemini_chat = client.chats.create(
        model=MODEL
    )


# 채팅 기록 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []


# 대화 초기화 버튼
if st.sidebar.button("대화 초기화"):
    st.session_state.messages = []
    st.session_state.gemini_chat = client.chats.create(
        model=MODEL
    )
    st.rerun()


# 이전 채팅 기록 출력
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])


# 사용자 메시지 입력
if prompt := st.chat_input("메시지를 입력하세요."):

    # 사용자 메시지 화면 출력
    with st.chat_message("user"):
        st.write(prompt)

    # Gemini API 호출
    with st.chat_message("assistant"):
        try:
            with st.spinner("Gemini가 답변을 작성 중입니다..."):
                response = (
                    st.session_state.gemini_chat.send_message(
                        prompt
                    )
                )

                answer = response.text or (
                    "응답이 생성되지 않았습니다."
                )

        except Exception as e:
            if "503" in str(e):
                st.error(
                    "Gemini 서버가 현재 혼잡합니다. "
                    "잠시 후 다시 질문해 주세요."
                )
            else:
                st.error(
                    f"API 호출 오류: {type(e).__name__}: {e}"
                )
            st.stop()

        # Gemini 답변 출력
        st.write(answer)

    # 성공한 대화만 채팅 기록에 저장
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })
