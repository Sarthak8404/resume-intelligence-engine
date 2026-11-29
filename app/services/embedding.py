from google import genai
from google.genai import types

from app.core.config import settings


# Initialize Gemini client
client = genai.Client(
    api_key=settings.GEMINI_API_KEY
)

MODEL_NAME = "gemini-embedding-2"
EMBEDDING_DIMENSION = 1536


async def embed_text(text: str) -> list[float]:

    response = await client.aio.models.embed_content(
        model=MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(
            output_dimensionality=EMBEDDING_DIMENSION
        )
    )

    if not response.embeddings:
        raise RuntimeError("Gemini returned no embeddings")

    return response.embeddings[0].values
