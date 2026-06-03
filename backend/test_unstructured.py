import os
import json
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services import parser

try:
    file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "unstructured_logs.txt"))
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()
        
    print("Testing unstructured text parser with raw logs...")
    records = parser.structure_text(text)
    
    print(f"SUCCESS: Extracted {len(records)} transaction records!")
    print("First record structure:")
    print(json.dumps(records[0], indent=2))
    
except Exception as e:
    print("FAILED TO PARSE UNSTRUCTURED TEXT:", str(e))
