import os
import duckdb
from typing import Dict, List, Tuple, Any

def get_duckdb_connection():
    # Use an in-memory database connection for each request thread
    return duckdb.connect(database=":memory:")

def infer_schema(file_path: str) -> Dict[str, str]:
    """
    Infers the columns and data types of an uploaded CSV or JSON file.
    Returns a dictionary of {column_name: data_type}.
    """
    conn = get_duckdb_connection()
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        if ext == ".csv":
            query = f"DESCRIBE SELECT * FROM read_csv_auto('{file_path}', ignore_errors=true)"
        elif ext == ".json":
            query = f"DESCRIBE SELECT * FROM read_json_auto('{file_path}')"
        elif ext in [".db", ".sqlite", ".sqlite3"]:
            # For SQLite files, we can attach the database and list tables
            # But for simple analytical agent querying, we assume a single table or we list the table names
            # To keep schema inference consistent, let's extract schema for the first table
            conn.execute(f"INSTALL sqlite; LOAD sqlite;")
            conn.execute(f"ATTACH '{file_path}' AS sqlite_db (TYPE SQLITE)")
            # Get list of tables
            tables = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='sqlite_db'").fetchall()
            if not tables:
                raise ValueError("No tables found in the SQLite database.")
            first_table = tables[0][0]
            query = f"DESCRIBE SELECT * FROM sqlite_db.{first_table}"
        else:
            raise ValueError(f"Unsupported file format: {ext}")
            
        res = conn.execute(query).fetchall()
        # DESCRIBE returns: column_name, column_type, null, key, default, extra
        schema = {row[0]: str(row[1]) for row in res}
        return schema
    except Exception as e:
        raise RuntimeError(f"Failed to infer schema: {str(e)}")
    finally:
        conn.close()

def execute_query(file_path: str, sql_query: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Creates a temp view 'data_table' pointing to the user's file and runs the SQL query.
    Returns:
        - A list of rows represented as dictionaries (col -> val).
        - A list of column names in the output order.
    """
    conn = get_duckdb_connection()
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        # 1. Register the file as a temporary view called 'data_table'
        if ext == ".csv":
            conn.execute(f"CREATE TEMP VIEW data_table AS SELECT * FROM read_csv_auto('{file_path}', ignore_errors=true)")
        elif ext == ".json":
            conn.execute(f"CREATE TEMP VIEW data_table AS SELECT * FROM read_json_auto('{file_path}')")
        elif ext in [".db", ".sqlite", ".sqlite3"]:
            conn.execute(f"INSTALL sqlite; LOAD sqlite;")
            conn.execute(f"ATTACH '{file_path}' AS sqlite_db (TYPE SQLITE)")
            # Get first table name in SQLite
            tables = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='sqlite_db'").fetchall()
            if not tables:
                raise ValueError("No tables found in SQLite database.")
            first_table = tables[0][0]
            conn.execute(f"CREATE TEMP VIEW data_table AS SELECT * FROM sqlite_db.{first_table}")
        else:
            raise ValueError(f"Unsupported file format: {ext}")
        
        # 2. Run the SQL query against 'data_table'
        # To make it safer, we only allow SELECT statements
        clean_query = sql_query.strip()
        if not clean_query.lower().startswith("select"):
            raise ValueError("Only SELECT queries are allowed for security reasons.")
            
        result = conn.execute(clean_query)
        columns = [desc[0] for desc in result.description]
        rows = result.fetchall()
        
        # 3. Format result as list of dicts
        formatted_rows = []
        for row in rows:
            formatted_row = {}
            for col_idx, col_name in enumerate(columns):
                val = row[col_idx]
                # Convert DuckDB objects/timestamps to string/JSON serializable types if needed
                if hasattr(val, "isoformat"):
                    val = val.isoformat()
                elif isinstance(val, str):
                    # Clean quotes and strip trailing spaces
                    val_clean = val.strip().strip('"').strip("'").strip()
                    # Clean trailing garbage chars like '?ÿ' in text values
                    val_clean = val_clean.replace("?ÿ", "").replace("ÿ?", "")
                    
                    # Try to parse string numbers to actual numeric types for clean JSON responses
                    if val_clean.isdigit():
                        val = int(val_clean)
                    else:
                        try:
                            # Try parsing as float if it looks like a decimal number
                            if "." in val_clean and val_clean.replace(".", "", 1).isdigit():
                                val = float(val_clean)
                            else:
                                val = val_clean
                        except ValueError:
                            val = val_clean
                formatted_row[col_name] = val
            formatted_rows.append(formatted_row)
            
        return formatted_rows, columns
    except Exception as e:
        raise RuntimeError(f"SQL Execution Error: {str(e)}")
    finally:
        conn.close()
