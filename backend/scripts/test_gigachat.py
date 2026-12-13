
import os
from dotenv import load_dotenv
from gigachat import GigaChat

load_dotenv(override=True)

credentials = os.getenv("GIGACHAT_CREDENTIALS")
scope = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")

if not credentials:
    raise ValueError("GIGACHAT_CREDENTIALS не найден в .env")

print("Ключ найден:", bool(credentials))
print("Длина ключа:", len(credentials))

with GigaChat(
    credentials=credentials,
    scope=scope,
    ca_bundle_file=os.getenv("GIGACHAT_CA_BUNDLE", "backend/certs/Russian_Trusted_CA.pem"),
) as giga:
    response = giga.chat(
        "Объясни простыми словами, что такое RAG и из каких компонентов он состоит."
    )

print("\nОтвет GigaChat:\n")
print(response.choices[0].message.content)
