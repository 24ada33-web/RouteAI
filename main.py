import os
import random
import pandas as pd
from routing_engine import RoutingEngine

def simulate_current_conditions(graph, time_of_day, day_of_week, weather_condition):
    """
    Simulates a snapshot of current traffic conditions for all edges in the graph.
    """
    print(f"\n--- Simulating Live Conditions ---")
    print(f"Time: {time_of_day}:00, Day of Week: {day_of_week}, Weather: {weather_condition}")
    
    current_data = []
    is_rush_hour = (7 <= time_of_day <= 9) or (16 <= time_of_day <= 18)
    is_weekday = day_of_week < 5
    
    for u, v, attrs in graph.edges(data=True):
        # Simulate current volume just like in training data generation, 
        # but with maybe extreme spikes to show dynamic routing benefits
        base_volume = random.uniform(0.1, 0.5) * attrs['capacity']
        
        # Add local congestion (traffic jams on certain random streets)
        if random.random() < 0.1: # 10% chance of an accident/jam
            volume_multiplier = random.uniform(3.0, 5.0) 
        elif is_weekday and is_rush_hour:
            volume_multiplier = random.uniform(1.5, 2.5)
        elif is_weekday:
            volume_multiplier = random.uniform(0.8, 1.2)
        else:
            volume_multiplier = random.uniform(0.4, 0.8)
            
        current_volume = int(base_volume * volume_multiplier)
        current_volume = max(0, current_volume)
        
        current_data.append({
            'u': u,
            'v': v,
            'edge_id': attrs['edge_id'],
            'distance': attrs['distance'],
            'base_travel_time': attrs['base_travel_time'],
            'capacity': attrs['capacity'],
            'time_of_day': time_of_day,
            'day_of_week': day_of_week,
            'weather_condition': weather_condition,
            'current_volume': current_volume
        })
        
    return pd.DataFrame(current_data)

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    graph_path = os.path.join(base_dir, 'data', 'city_graph.pkl')
    # Use Random Forest as default, fallback to xgb if needed
    model_path = os.path.join(base_dir, 'models', 'rf_model.pkl') 
    
    if not os.path.exists(graph_path) or not os.path.exists(model_path):
        print("Please run data_generator.py and train_model.py first.")
        exit(1)
        
    engine = RoutingEngine(graph_path, model_path)
    
    # Simulate a rainy weekday rush hour
    current_conditions_df = simulate_current_conditions(
        engine.graph, 
        time_of_day=8, 
        day_of_week=2, 
        weather_condition='Rain'
    )
    
    # Update weights dynamically
    print("Predicting dynamic travel times using ML model...")
    engine.update_edge_weights(current_conditions_df)
    
    # Pick random start and end nodes
    nodes = list(engine.graph.nodes())
    start_node = random.choice(nodes)
    end_node = random.choice(nodes)
    while end_node == start_node:
        end_node = random.choice(nodes)
        
    print(f"\nRouting from {start_node} to {end_node}...")
    
    # Get Static Route
    static_path, static_dist = engine.get_static_shortest_path(start_node, end_node)
    # The actual travel time the static path would take right now
    static_path_actual_time = engine.evaluate_path_travel_time(static_path)
    
    print("\n--- Standard Distance-Based Route (Static) ---")
    print(f"Path: {static_path}")
    print(f"Total Distance: {static_dist:.2f} units")
    print(f"Predicted Travel Time in Current Traffic: {static_path_actual_time:.2f} mins")
    
    # Get Dynamic Route
    dynamic_path, dynamic_time = engine.get_dynamic_shortest_path(start_node, end_node)
    
    print("\n--- ML-Optimized Route (Dynamic) ---")
    print(f"Path: {dynamic_path}")
    print(f"Predicted Travel Time: {dynamic_time:.2f} mins")
    
    # Compare
    if dynamic_time < static_path_actual_time:
        saved_time = static_path_actual_time - dynamic_time
        print(f"\n=> Dynamic routing saved {saved_time:.2f} minutes ({(saved_time/static_path_actual_time)*100:.1f}%)!")
    else:
        print("\n=> Dynamic routing found the same optimal path as standard routing.")
