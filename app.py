import os
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# --- FIX: Absolute Path for PythonAnywhere ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Ensure this matches your filename in GitHub exactly
DATA_FILE = os.path.join(BASE_DIR, "bus_data.xlsx") 

try:
    # Read the excel file, skipping the header rows.
    df_raw = pd.read_excel(DATA_FILE, skiprows=4, header=None)

    # Column Mapping based on your specific Excel structure
    df = pd.DataFrame({
        'Route No':        df_raw[0],  
        'Stop Name':       df_raw[1],  
        'Stop Name Tamil': df_raw[2],  
        'Bus Fee':         df_raw[7],  
        'Time':            df_raw[8],  
        'RouteMapURL':     df_raw[9]   
    })

    df['Route No'] = pd.to_numeric(df['Route No'], errors='coerce')
    df.dropna(subset=['Route No', 'Stop Name'], inplace=True)
    df['Route No'] = df['Route No'].astype(int)

except Exception as e:
    print(f"An error occurred while processing data: {e}")
    df = pd.DataFrame()

# --- ROUTES ---

@app.route("/")
def home():
    if not df.empty:
        stop_names = sorted(df['Stop Name'].dropna().unique())
        all_routes = sorted(df['Route No'].unique())
    else:
        stop_names, all_routes = [], []
    return render_template("index.html", stop_names=stop_names, all_routes=all_routes)

@app.route("/search")
def search():
    query = request.args.get('stop_name')
    if query:
        return redirect(url_for('show_stop_info', stop_name=query))
    return redirect(url_for('home'))

@app.route("/stop/<string:stop_name>")
def show_stop_info(stop_name):
    matching_routes_df = df[df['Stop Name'].str.strip().str.lower() == stop_name.strip().lower()]
    route_numbers = sorted(matching_routes_df['Route No'].unique())
    
    if not route_numbers:
        return f"<h2>No routes found for stop: {stop_name}</h2>"

    all_routes_data = []
    for route_no in route_numbers:
        route_df = df[df['Route No'] == route_no].copy()
        if not route_df.empty:
            map_url = route_df['RouteMapURL'].iloc[0] if 'RouteMapURL' in route_df.columns and pd.notna(route_df['RouteMapURL'].iloc[0]) else None
            
            def format_time(t):
                if pd.isna(t): return ""
                try:
                    t_str = str(t)
                    if '.' in t_str:
                        parts = t_str.split('.')
                        hour = int(parts[0])
                        minute_str = parts[1].ljust(2, '0')[:2]
                        minute = int(minute_str)
                        return f"{hour:02d}:{minute:02d}"
                    else:
                        return f"{int(t):02d}:00"
                except (ValueError, TypeError):
                    return str(t)

            stops_for_chart = []
            for _, row in route_df.iterrows():
                stops_for_chart.append({
                    'Stop Name': row['Stop Name'],
                    'Stop Name Tamil': row['Stop Name Tamil'],
                    'Bus Fee': f"{row['Bus Fee']:,.0f}" if pd.notna(row['Bus Fee']) else "",
                    'Time': format_time(row['Time'])
                })
            
            all_routes_data.append({
                "route_no": route_no,
                "map_url": map_url,
                "stops": stops_for_chart
            })
            
    return render_template("stop_info.html", stop_name=stop_name, routes_data=all_routes_data)

@app.route("/route/<int:route_no>")
def show_route(route_no):
    route_df = df[df['Route No'] == route_no]
    if not route_df.empty:
        # Instead of just the first stop, we show the full route info
        # This matches the user flow of your index page cards
        return redirect(url_for('show_stop_info', stop_name=route_df['Stop Name'].iloc[0]))
    return f"<h2>No data found for Route {route_no}</h2>"

# Alias application for WSGI compatibility
application = app

if __name__ == '__main__':
    app.run(debug=True)