import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", BASE_DIR / "storage"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "data" / "uploads"))
FAQ_PATH = Path(os.getenv("FAQ_PATH", BASE_DIR / "data" / "faq.json"))
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{STORAGE_DIR / 'spring.db'}")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
QDRANT_PATH = os.getenv("QDRANT_PATH", str(STORAGE_DIR / "qdrant"))
QDRANT_URL = os.getenv("QDRANT_URL", "")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "spring_support_docs")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1")
LLM_CHEAP_MODEL = os.getenv("LLM_CHEAP_MODEL", os.getenv("LLM_MODEL", "deepseek/deepseek-chat"))
LLM_EXPENSIVE_MODEL = os.getenv("LLM_EXPENSIVE_MODEL", LLM_CHEAP_MODEL)

GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS", "")
GIGACHAT_SCOPE = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")
GIGACHAT_MODEL = os.getenv("GIGACHAT_MODEL", "GigaChat-2")
GIGACHAT_CA_BUNDLE = os.getenv(
    "GIGACHAT_CA_BUNDLE",
    str(BASE_DIR / "certs" / "Russian_Trusted_CA.pem")
)

LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

BERT_MODEL_DIR = Path(os.getenv("BERT_MODEL_DIR", BASE_DIR / "outputs" / "bert-ticket-classifier"))
LORA_OUTPUT_DIR = Path(os.getenv("LORA_OUTPUT_DIR", BASE_DIR / "outputs" / "lora-adapter"))
LORA_TRAINING_DIR = Path(os.getenv("LORA_TRAINING_DIR", BASE_DIR / "outputs" / "lora-training"))


def secret_values() -> list[str]:
    return [
        value
        for value in (LLM_API_KEY, GIGACHAT_CREDENTIALS, LANGFUSE_SECRET_KEY)
        if value
    ]
