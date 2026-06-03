import os
from dotenv import load_dotenv
from google import genai

# Load env variables from backend directory
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

try:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found in environment.")
        exit(1)
        
    client = genai.Client(api_key=api_key)
    print("Fetching models list...")
    
    # List models
    models = list(client.models.list())
    print(f"Found {len(models)} models:")
    for m in models:
        # Filter for models that support generating content
        if "generateContent" in m.supported_actions:
            print(f"- Name: {m.name} (DisplayName: {m.display_name})")
except Exception as e:
    print("Failed to list models:", str(e))
