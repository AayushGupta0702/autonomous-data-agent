import os
from dotenv import load_dotenv
from google import genai

load_dotenv(override=True)

api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-lite")

print("Testing Gemini API Direct Call...")
print(f"Loaded Key: {api_key[:10]}...{api_key[-10:]}")
print(f"Loaded Model: {model_name}")

try:
    client = genai.Client(api_key=api_key)
    print("Sending prompt 'Hi, test'...")
    response = client.models.generate_content(
        model=model_name,
        contents="Hi, test"
    )
    print("SUCCESS! API Response:")
    print(response.text)
except Exception as e:
    print("DIRECT API CALL FAILED:")
    print(str(e))
