# test_ollama_connection.py
from openai import OpenAI

def test_ollama_connection():
    """Test if Ollama is running and accessible"""
    try:
        client = OpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama"
        )
        
        print("🔍 Testing Ollama connection...")
        
        # Try a simple request
        response = client.chat.completions.create(
            model="gpt-oss:20b",
            messages=[
                {"role": "user", "content": "Hello! Just say 'Hi' to test the connection."}
            ],
            stream=False,
            timeout=10
        )
        
        print("✅ Ollama connection successful!")
        print(f"🤖 Response: {response.choices[0].message.content}")
        return True
        
    except Exception as e:
        print(f"❌ Ollama connection failed: {e}")
        print("💡 Make sure Ollama is running with: ollama serve")
        print("💡 And that gpt-oss:20b model is available: ollama list")
        return False

if __name__ == "__main__":
    test_ollama_connection()
