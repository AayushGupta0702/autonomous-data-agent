import json
from typing import List, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from app import config

class TransactionRecord(BaseModel):
    date: str = Field(description="The date of the transaction formatted as YYYY-MM-DD. Infer the year as 2025 if not specified.")
    product: str = Field(description="The name of the product sold.")
    units: int = Field(description="Number of units sold.")
    revenue: float = Field(description="Total transaction revenue amount.")
    region: str = Field(description="The region name (e.g. East, West, North, South).")
    customer_name: Optional[str] = Field(None, description="Name of the customer if mentioned.")

class StructuredData(BaseModel):
    records: List[TransactionRecord] = Field(description="List of all extracted structured records from the text.")

def get_gemini_client():
    if not config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set.")
    return genai.Client(api_key=config.GEMINI_API_KEY)

def structure_text(raw_text: str) -> List[dict]:
    """
    Uses Gemini API to structure raw, natural-language logs/prose into structured records.
    """
    client = get_gemini_client()
    
    system_instruction = """
You are a Data Parsing Agent. Your task is to read raw, unstructured text files containing transaction logs, sales details, or invoices, and extract them into a clean tabular structure. 
Extract every single transaction mentioned in the text. Ensure numbers and dates are parsed accurately.
"""

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[raw_text],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=StructuredData,
                system_instruction=system_instruction,
                temperature=0.1
            )
        )
        
        # Parse the structured JSON output
        parsed = json.loads(response.text)
        # Convert Pydantic models back to dictionaries
        records_list = parsed.get("records", [])
        return records_list
    except Exception as e:
        raise RuntimeError(f"Failed to structure unstructured text: {str(e)}")
