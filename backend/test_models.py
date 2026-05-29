import google.generativeai as genai
from config import GEMINI_API_KEY

def list_models():
    print(f"Using API key: {GEMINI_API_KEY[:10]}...")
    genai.configure(api_key=GEMINI_API_KEY)
    
    print("\nListing models:")
    try:
        for model in genai.list_models():
            print(f" - {model.name} ({model.supported_generation_methods})")
    except Exception as e:
        print(f"Error listing models: {e}")

if __name__ == "__main__":
    list_models()
