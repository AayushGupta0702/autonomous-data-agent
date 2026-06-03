import os
import sys

# Add current folder to sys.path to allow absolute imports of app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from app import config, database, models
    from app.services import db_engine, agent, visualizer
    print("SUCCESS: All app backend modules imported correctly!")
    
    # Try local DuckDB execution on mock sales CSV
    print("Testing DuckDB engine on mock_sales.csv...")
    file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "mock_sales.csv"))
    
    schema = db_engine.infer_schema(file_path)
    print("Inferred Schema:", schema)
    
    res, cols = db_engine.execute_query(
        file_path,
        "SELECT category, SUM(revenue) as total_rev FROM data_table GROUP BY category ORDER BY total_rev DESC"
    )
    print("Query success! Result columns:", cols)
    print("First row:", res[0] if res else "No rows")
    
    print("Testing Seaborn visualization...")
    chart_base64 = visualizer.generate_chart(
        data=res,
        chart_type="bar",
        x_column="category",
        y_columns=["total_rev"],
        title="Revenue by Category"
    )
    print("Chart rendering success! Base64 chart starts with:", chart_base64[:50] + "...")
    print("ALL LOCAL BACKEND TESTS PASSED!")
    
except Exception as e:
    print("TEST FAILED:", str(e))
    import traceback
    traceback.print_exc()
