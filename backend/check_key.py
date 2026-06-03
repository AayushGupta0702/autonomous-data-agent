import os
from dotenv import load_dotenv

# Load .env file with override=True
load_dotenv(override=True)

key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

print("--- ENVIRONMENT CHECK ---")
print(f"Active Model: {model}")
if key:
    print(f"API Key Length: {len(key)}")
    print(f"API Key Starts With: {key[:8]}...")
    print(f"API Key Ends With: ...{key[-8:]}")
else:
    print("API Key: NOT FOUND!")
print("-------------------------")
