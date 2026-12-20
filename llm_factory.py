
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# Models verified through your Groq API account
GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]


def get_llm(model_name):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing.")

    return ChatGroq(
        model=model_name,
        api_key=api_key,
        temperature=0.1,
        max_retries=0
    )


def get_available_models():
    return GROQ_MODELS.copy()
