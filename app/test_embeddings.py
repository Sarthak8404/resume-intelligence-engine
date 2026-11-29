import asyncio

from app.services.embedding import embed_text


async def main():

    sample_text = """
    Python developer with experience in FastAPI,
    PostgreSQL, Docker and REST APIs.
    """

    embedding = await embed_text(sample_text)

    print("Embedding generated successfully!")
    print("Vector dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])


asyncio.run(main())