import io
import base64
import pandas as pd
import matplotlib
# Use the non-interactive 'Agg' backend to run in server environments without GUI
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from typing import List, Dict, Any, Optional

# Set visual style for premium aesthetics
sns.set_theme(style="whitegrid")
plt.rcParams.update({
    'font.size': 10,
    'axes.labelsize': 11,
    'axes.titlesize': 13,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'figure.titlesize': 14,
    'figure.facecolor': '#ffffff',
    'axes.facecolor': '#f8fafc',  # Sleek slate/gray background
    'grid.color': '#e2e8f0',     # Light gray grid lines
})

# Custom premium color palette
COLORS = ["#4f46e5", "#06b6d4", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6"]

def generate_chart(
    data: List[Dict[str, Any]],
    chart_type: str,
    x_column: str,
    y_columns: List[str],
    title: Optional[str] = None
) -> str:
    """
    Generates a Matplotlib/Seaborn chart based on parameters and returns a base64 encoded PNG.
    """
    if not data:
        raise ValueError("Cannot generate chart: Data is empty.")
    
    # 1. Convert to Pandas DataFrame
    df = pd.DataFrame(data)
    
    # Verify columns exist
    if x_column not in df.columns:
        raise ValueError(f"X-axis column '{x_column}' not found in query results.")
    for y_col in y_columns:
        if y_col not in df.columns:
            raise ValueError(f"Y-axis column '{y_col}' not found in query results.")
            
    # Try to convert numeric columns to float/int
    for col in [x_column] + y_columns:
        try:
            df[col] = pd.to_numeric(df[col])
        except Exception:
            # Keep as original if it's a date/string
            pass

    # 2. Initialize the plot
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    
    chart_type = chart_type.lower()
    palette = sns.color_palette(COLORS, len(y_columns))
    
    # 3. Create the plots
    try:
        if chart_type == "bar":
            # If multiple Y columns, we need to melt the dataframe to plot properly with Seaborn
            if len(y_columns) > 1:
                melted_df = df.melt(id_vars=[x_column], value_vars=y_columns, var_name="Metric", value_name="Value")
                sns.barplot(data=melted_df, x=x_column, y="Value", hue="Metric", ax=ax, palette=COLORS)
            else:
                sns.barplot(data=df, x=x_column, y=y_columns[0], ax=ax, color=COLORS[0])
                
        elif chart_type == "line":
            for i, y_col in enumerate(y_columns):
                # Sort values by X axis for correct line rendering (especially dates)
                sorted_df = df.sort_values(by=x_column)
                sns.lineplot(
                    data=sorted_df, 
                    x=x_column, 
                    y=y_col, 
                    ax=ax, 
                    marker="o", 
                    linewidth=2, 
                    color=COLORS[i % len(COLORS)], 
                    label=y_col if len(y_columns) > 1 else None
                )
                
        elif chart_type == "scatter":
            for i, y_col in enumerate(y_columns):
                sns.scatterplot(
                    data=df, 
                    x=x_column, 
                    y=y_col, 
                    ax=ax, 
                    s=80, 
                    alpha=0.8, 
                    color=COLORS[i % len(COLORS)], 
                    label=y_col if len(y_columns) > 1 else None
                )
                
        elif chart_type == "pie":
            # Pie charts can only have 1 Y-column and represent shares of category X-column
            y_col = y_columns[0]
            # Ensure no negative values
            pie_data = df[df[y_col] > 0]
            if pie_data.empty:
                raise ValueError("Pie chart requires positive values.")
            
            ax.pie(
                pie_data[y_col], 
                labels=pie_data[x_column].astype(str), 
                autopct='%1.1f%%', 
                colors=COLORS,
                startangle=140,
                wedgeprops={'edgecolor': 'w', 'linewidth': 1, 'antialiased': True}
            )
            ax.axis('equal') # Equal aspect ratio ensures that pie is drawn as a circle.
            
        else:
            raise ValueError(f"Unsupported chart type: {chart_type}")
            
        # 4. Styling adjustments
        if title:
            ax.set_title(title, pad=15, weight='bold', color='#1e293b')
            
        # Standard chart clean up (non-pie charts)
        if chart_type != "pie":
            ax.set_xlabel(str(x_column).replace("_", " ").title(), labelpad=10, weight='semibold', color='#475569')
            if len(y_columns) == 1:
                ax.set_ylabel(str(y_columns[0]).replace("_", " ").title(), labelpad=10, weight='semibold', color='#475569')
            else:
                ax.set_ylabel("Value", labelpad=10, weight='semibold', color='#475569')
                ax.legend(frameon=True, facecolor='#ffffff', edgecolor='#e2e8f0')
            
            # Rotate labels if they are strings and long
            x_labels = ax.get_xticklabels()
            if len(x_labels) > 5:
                plt.xticks(rotation=30, ha="right")
                
        plt.tight_layout()
        
        # 5. Convert figure to base64 string
        buf = io.BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight", dpi=150)
        plt.close(fig)
        buf.seek(0)
        
        base64_str = base64.b64encode(buf.read()).decode("utf-8")
        return f"data:image/png;base64,{base64_str}"
        
    except Exception as e:
        plt.close(fig)
        raise RuntimeError(f"Error rendering chart: {str(e)}")
