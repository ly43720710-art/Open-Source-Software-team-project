# analyzer.py
# 담당자: 이예준 (기준 차트 사전 학습 및 사용자 차트 롱/숏 분석 엔진)

import os
from PIL import Image
from google.genai import types


def create_trading_chat(client, system_prompt, data_dir="data", model="gemini-3.5-flash-lite"):
    """
    기준 차트 데이터(data_dir)를 사전 학습시킨 Gemini 채팅 세션을 생성합니다.
    """
    chat = client.chats.create(
        model=model,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt
        )
    )

    # data 폴더가 존재하고 이미지가 들어있으면 사전 학습 수행
    if os.path.exists(data_dir) and os.path.isdir(data_dir):
        valid_exts = (".png", ".jpg", ".jpeg", ".webp")
        image_files = sorted([
            f for f in os.listdir(data_dir)
            if f.lower().endswith(valid_exts)
        ])

        if image_files:
            contents = [
                "다음은 앞으로 사용자가 올릴 차트를 분석할 때 참고해야 할 기준 차트 패턴 데이터들입니다. "
                "각 차트의 추세, 캔들 흐름, 지지/저항 구조를 학습해 두고 이후 사용자 차트 분석의 기준으로 삼아 주세요."
            ]
            for filename in image_files:
                file_path = os.path.join(data_dir, filename)
                try:
                    img = Image.open(file_path)
                    contents.append(f"[기준 차트 파일명: {filename}]")
                    contents.append(img)
                except Exception:
                    continue

            if len(contents) > 1:
                chat.send_message(contents)

    return chat


def analyze_user_chart(chat, uploaded_file, user_question):
    """
    사용자가 업로드한 차트 이미지(또는 추가 텍스트 질문)를 분석하여 답변 텍스트를 반환합니다.
    """
    if uploaded_file is not None:
        img = Image.open(uploaded_file)
        contents = [user_question, img]
    else:
        contents = user_question

    response = chat.send_message(contents)
    return response.text or "응답이 생성되지 않았습니다."