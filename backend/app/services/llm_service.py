from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import settings


def get_llm():
    api_key = settings.GOOGLE_API_KEY

    if not api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is missing in backend/.env"
        )

    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
        temperature=0.2,
    )