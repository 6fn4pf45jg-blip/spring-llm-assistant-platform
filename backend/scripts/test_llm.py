
from dotenv import load_dotenv
from openai import OpenAI
import os

load_dotenv()
key = os.getenv("LLM_API_KEY")

print("Ключ найден:", bool(key))
print("Длина ключа:", len(key) if key else 0)
print("Только ASCII:", key.isascii() if key else False)

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL")
)

response = client.chat.completions.create(
    model=os.getenv("LLM_CHEAP_MODEL"),
    messages=[
        {
            "role": "system",
            "content": "Ты технический ассистент. Отвечай кратко."
        },
        {
            "role": "user",
            "content": "Объясни, что такое RAG."
        }
    ],
    temperature=0.1
)

print(response.choices[0].message.content)
