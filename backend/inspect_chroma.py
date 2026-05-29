import chromadb
from chromadb.config import Settings

def inspect_db():
    print("Connecting to ChromaDB at 'data/chroma_db'...")
    try:
        client = chromadb.PersistentClient(
            path="data/chroma_db",
            settings=Settings(anonymized_telemetry=False)
        )
        
        collections = client.list_collections()
        print(f"\nFound {len(collections)} collection(s):")
        for col in collections:
            print(f"\n📁 Collection Name: '{col.name}'")
            count = col.count()
            print(f"   Total chunks stored: {count}")
            
            if count > 0:
                print("   Fetching sample entries (up to 3)...")
                results = col.peek(limit=3)
                for idx in range(len(results['ids'])):
                    print(f"\n   --- Sample {idx + 1} ---")
                    print(f"   ID: {results['ids'][idx]}")
                    print(f"   Metadata: {results['metadatas'][idx]}")
                    document_text = results['documents'][idx]
                    print(f"   Document (first 250 chars):\n   {document_text[:250]}...")
            else:
                print("   Collection is currently empty.")
                
    except Exception as e:
        print(f"Error accessing ChromaDB: {e}")

if __name__ == "__main__":
    inspect_db()
