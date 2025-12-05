import os
import time

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "..", "data", "agent_output")

with open("prompt.md", "r", encoding="utf-8") as f:
    prompt_text = f.read()

llm = init_chat_model(
    model="gemini-2.5-flash",
    model_provider="google_genai",
    api_key=os.environ["DAT_GEMINI_API_KEY"],
)
for i in range(7,10):

    prompt_text = (
        prompt_text
        + f"\n\n### YÊU CẦU THÊM:\n"
          f"- Tạo phiên bản khác biệt hoàn toàn so với các phiên bản trước.\n"
          f"- Biến thể số: {i}\n"
          f"- Thay đổi cấu trúc câu, ví dụ, cách diễn đạt.\n"
          f"- Không lặp lại câu hoặc đoạn dài đã từng dùng.\n"
    )

    result = llm.invoke(prompt_text)

    output_file = os.path.join(OUTPUT_DIR, f"agent_output_{i}.txt")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(result.content)
        # f.write(prompt_text)
    time.sleep(15)
    print(f"✓ Saved: {output_file}")
