from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os
import random
from routing_engine import RoutingEngine
from main import simulate_current_conditions

app = Flask(__name__, static_folder='static')
CORS(app)

# Load engine globally
base_dir = os.path.dirname(os.path.abspath(__file__))
graph_path = os.path.join(base_dir, 'data', 'city_graph.pkl')
model_path = os.path.join(base_dir, 'models', 'rf_model.pkl')

engine = None

def get_engine():
    global engine
    if engine is None:
        if os.path.exists(graph_path) and os.path.exists(model_path):
            engine = RoutingEngine(graph_path, model_path)
    return engine

@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory(app.static_folder, path)

@app.route('/api/graph', methods=['GET'])
def get_graph():
    eng = get_engine()
    if not eng:
        return jsonify({"error": "Graph or model not loaded. Run training scripts first."}), 500
        
    nodes = []
    # In networkx 2d grid graph, nodes are tuples like (x, y)
    for n in eng.graph.nodes():
        nodes.append({
            "id": f"{n[0]}_{n[1]}",
            "label": f"N({n[0]},{n[1]})",
            "x": n[0] * 100, # simple layout positioning
            "y": n[1] * 100
        })
        
    edges = []
    for u, v, data in eng.graph.edges(data=True):
        edges.append({
            "id": data['edge_id'],
            "from": f"{u[0]}_{u[1]}",
            "to": f"{v[0]}_{v[1]}",
            "capacity": data['capacity'],
            "base_time": data['base_travel_time']
        })
        
    return jsonify({"nodes": nodes, "edges": edges})

@app.route('/api/route', methods=['POST'])
def calculate_route():
    eng = get_engine()
    if not eng:
        return jsonify({"error": "Engine not loaded"}), 500
        
    data = request.json
    start_str = data.get('start')
    end_str = data.get('end')
    time_of_day = int(data.get('time_of_day', 12))
    day_of_week = int(data.get('day_of_week', 2))
    weather_condition = data.get('weather', 'Clear')
    
    if not start_str or not end_str:
        return jsonify({"error": "Start and end nodes are required"}), 400
        
    try:
        start_node = tuple(map(int, start_str.split('_')))
        end_node = tuple(map(int, end_str.split('_')))
    except ValueError:
        return jsonify({"error": "Invalid node format. Expected x_y"}), 400
        
    if start_node not in eng.graph.nodes() or end_node not in eng.graph.nodes():
        return jsonify({"error": "Start or end node not found in graph"}), 400
        
    # Simulate current conditions
    current_conditions_df = simulate_current_conditions(eng.graph, time_of_day, day_of_week, weather_condition)
    
    # Extract current volumes for visualization
    volumes = {}
    for _, row in current_conditions_df.iterrows():
        volumes[row['edge_id']] = row['current_volume'] / row['capacity'] # load factor
        
    # Update weights dynamically
    eng.update_edge_weights(current_conditions_df)
    
    # Calculate routes
    static_path, static_dist = eng.get_static_shortest_path(start_node, end_node)
    static_time = eng.evaluate_path_travel_time(static_path)
    
    dynamic_path, dynamic_time = eng.get_dynamic_shortest_path(start_node, end_node)
    
    # Format paths for frontend
    def format_path(path):
        if not path: return []
        return [f"{n[0]}_{n[1]}" for n in path]
        
    def get_path_edges(path):
        if not path: return []
        edges = []
        for i in range(len(path)-1):
            u = path[i]
            v = path[i+1]
            edges.append(eng.graph[u][v]['edge_id'])
        return edges

    return jsonify({
        "static_route": {
            "path": format_path(static_path),
            "edges": get_path_edges(static_path),
            "travel_time": round(static_time, 2),
            "distance": round(static_dist, 2)
        },
        "dynamic_route": {
            "path": format_path(dynamic_path),
            "edges": get_path_edges(dynamic_path),
            "travel_time": round(dynamic_time, 2)
        },
        "edge_loads": volumes # sending back load factors to color the graph
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
