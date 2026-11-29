from app.services.chunking import chunk_text

text = " ".join([f"word{i}" for i in range(1200)])

chunks = chunk_text(text)

print("Total chunks:", len(chunks))

for index, chunk in enumerate(chunks):
    print(f"\nChunk {index}:")
    print("Word count:", len(chunk.split()))
    print("First word:", chunk.split()[0])
    print("Last word:", chunk.split()[-1])