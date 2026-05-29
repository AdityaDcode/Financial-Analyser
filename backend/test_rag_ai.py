import json
import logging
from pathlib import Path
from config import GEMINI_API_KEY, GEMINI_MODEL, PARSED_REPORTS_DIR
from services.rag_service import RAGService
from services.ai_analyzer import AIAnalyzer
from services.chatbot_service import ChatbotService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("RAG_AI_TEST")

def test_rag_and_ai():
    print("\n==============================================")
    print("🚀 STARTING RAG & AI INTEGRATION TEST")
    print("==============================================\n")
    
    # ----------------------------------------------------
    # 1. TEST RAG RETRIEVAL & CHATBOT
    # ----------------------------------------------------
    print("🟢 Step 1: Testing RAG Retrieval...")
    rag = RAGService()
    user_query = "What is the growth strategy and operational performance described in the report?"
    
    # Query for INFY_NS
    rag_result = rag.query(
        user_query=user_query,
        company_name="INFY_NS",
        year=2024,
        top_k=3
    )
    
    print(f"   Query: '{user_query}'")
    print(f"   Detected Section: {rag_result.get('detected_section')}")
    print(f"   Chunks Retrieved: {rag_result.get('total_results')}")
    
    if rag_result.get('total_results', 0) > 0:
        print("\n   --- Sample Retrieved Context ---")
        first_chunk = rag_result['retrieved_chunks'][0]
        print(f"   Source Page: {first_chunk.get('page_number')} | Section: {first_chunk.get('section')}")
        print(f"   Text snippet: {first_chunk.get('text')[:200]}...")
        
        # Test Chatbot Service
        print("\n🟢 Step 2: Testing Chatbot Response generation...")
        chatbot = ChatbotService(api_key=GEMINI_API_KEY, model_name=GEMINI_MODEL)
        chatbot_response = chatbot.generate_response(
            query=user_query,
            context=rag_result["context"]
        )
        print("\n   --- Chatbot Answer ---")
        print(chatbot_response[:800] + ("\n... [truncated]" if len(chatbot_response) > 800 else ""))
    else:
        print("❌ RAG retrieval returned no matches. Is INFY_NS data in ChromaDB?")
        
    # ----------------------------------------------------
    # 2. TEST AI SECTION ANALYZER
    # ----------------------------------------------------
    print("\n🟢 Step 3: Testing AI Section Analyzer...")
    analyzer = AIAnalyzer(api_key=GEMINI_API_KEY, model_name=GEMINI_MODEL)
    
    file_name = "INFY_NS_2024_sections.json"
    parsed_report_path = PARSED_REPORTS_DIR / file_name
    
    if parsed_report_path.exists():
        print(f"   Loading section data from: {parsed_report_path.name}")
        with open(parsed_report_path, "r", encoding="utf-8") as f:
            classified_data = json.load(f)
            
        print("   Running MD&A Section Analysis...")
        analysis_result = analyzer.analyze_section(
            classified_data=classified_data,
            section_name="mdna",
            save_output=True
        )
        
        print("\n   --- AI Analysis Output (MD&A) ---")
        print(analysis_result.get("analysis", "")[:800] + ("\n... [truncated]" if len(analysis_result.get("analysis", "")) > 800 else ""))
        print(f"\n✅ Output successfully saved in data/ai_outputs/ directory!")
    else:
        print(f"❌ Parsed sections file {file_name} not found in {PARSED_REPORTS_DIR}.")

if __name__ == "__main__":
    test_rag_and_ai()
