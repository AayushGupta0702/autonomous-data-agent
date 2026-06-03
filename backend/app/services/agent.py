import json
from typing import Optional, List
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_random_exponential
from app import config

class AgentResponse(BaseModel):
    is_data_query: bool = Field(
        description="True if the user's message is asking for data analysis, calculations, sorting, summaries, or charts. False if it is a general greeting, conversational follow-up, or unrelated question."
    )
    sql_query: Optional[str] = Field(
        None, 
        description="A valid SQL SELECT query to execute against the 'data_table' view. Required if is_data_query is True. Must use DuckDB SQL syntax."
    )
    direct_response: Optional[str] = Field(
        None, 
        description="Text response to the user. If is_data_query is False, this is your complete conversational response. If is_data_query is True, this is an explanation of what data you are fetching to answer their question."
    )
    requires_chart: bool = Field(
        False, 
        description="True if the query results should be visualized as a chart (e.g. bar chart, line chart, scatter plot, pie chart). False otherwise."
    )
    chart_title: Optional[str] = Field(
        None, 
        description="A descriptive title for the generated chart."
    )
    chart_type: Optional[str] = Field(
        None, 
        description="The type of chart: 'bar', 'line', 'scatter', 'pie'."
    )
    x_column: Optional[str] = Field(
        None, 
        description="The exact name of the column in the SELECT query outputs to use as the X-axis for the chart."
    )
    y_columns: Optional[List[str]] = Field(
        None, 
        description="A list of column names in the SELECT query outputs to use as the Y-axis for the chart."
    )
    save_results_as_new_dataset: bool = Field(
        False,
        description="Set to True ONLY if the user explicitly asks to clean, update, modify, filter, or save the data for future reference, indicating the query results should overwrite the active dataset on disk."
    )

def get_gemini_client():
    if not config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in the environment configuration.")
    return genai.Client(api_key=config.GEMINI_API_KEY)

# Automatically retries the LLM request up to 3 times with exponential backoff if it hits 429/errors
@retry(wait=wait_random_exponential(min=2, max=10), stop=stop_after_attempt(3), reraise=True)
def generate_agent_response(
    user_message: str, 
    schema_metadata: dict, 
    chat_history: List[dict] = None
) -> AgentResponse:
    """
    Sends the user query, data schema, and chat history to Gemini.
    Gemini uses structured outputs to return a clean SQL query and visualization plan.
    """
    client = get_gemini_client()
    
    # 1. Format the database schema for the system instructions
    schema_str = "\n".join([f"- {col}: {dtype}" for col, dtype in schema_metadata.items()])
    
    system_instruction = f"""
You are an expert Data Analyst AI Assistant. You have access to a dataset uploaded by the user.
The dataset is registered as a temporary SQL view named 'data_table'.

Here is the schema of 'data_table':
{schema_str}

Your goal:
1. Understand the user's natural language question.
2. Determine if the user is asking to analyze, visualize, clean, or transform the dataset.
3. If they are, write a single valid SQL SELECT query against 'data_table' to get the necessary data. Use standard DuckDB SQL functions if needed (e.g., date functions, aggregation, pattern matching).
4. If a visualization (chart) makes sense for the query results (e.g., trend lines, comparisons, distributions), set requires_chart to True and specify the x_column and y_columns (which must be present in your SQL query's output columns).
5. If they are just greeting you, asking meta-questions, or general questions not requiring database queries, set is_data_query to False and provide a friendly direct_response.
6. If the user explicitly asks to clean, update, modify, filter, or save the dataset for future reference (e.g., fill missing values, drop columns, filter rows, replace values):
   - Set save_results_as_new_dataset to True.
   - Your SQL SELECT query MUST return the entire transformed dataset (all columns and rows), not just a summary.
   - Use DuckDB's SELECT * EXCLUDE(...) syntax to transform specific columns while retaining all other columns.
     - Example (filling missing values in column 'sales' with its average):
       SELECT * EXCLUDE(sales), COALESCE(sales, (SELECT AVG(sales) FROM data_table)) AS sales FROM data_table
     - Example (filling missing values in 'category' with 'Unknown'):
       SELECT * EXCLUDE(category), COALESCE(category, 'Unknown') AS category FROM data_table
     - Example (deleting a column 'unused'):
       SELECT * EXCLUDE(unused) FROM data_table
     - Example (filtering rows):
       SELECT * FROM data_table WHERE status = 'active'

Important Security Rules:
- Only generate SELECT queries. NEVER attempt to run INSERT, UPDATE, DELETE, DROP, or administrative queries.
- Do NOT make up columns. Only query columns listed in the schema.
- If the user asks a question that cannot be answered with the current schema, set is_data_query to False and explain that the data doesn't contain that information in the direct_response.
"""

    # 2. Build contents including conversational history
    contents = []
    
    if chat_history:
        for msg in chat_history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg["content"])]
                )
            )
            
    # Add current user message
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_message)]
        )
    )
    
    try:
        response = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AgentResponse,
                system_instruction=system_instruction,
                temperature=0.1  # Low temperature for highly deterministic SQL generation
            )
        )
        
        # Parse the JSON response
        response_dict = json.loads(response.text)
        return AgentResponse(**response_dict)
    except Exception as e:
        # Fallback in case of API failure or parsing error
        raise RuntimeError(f"Gemini API request failed: {str(e)}")
