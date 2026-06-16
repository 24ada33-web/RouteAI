import networkx as nx
import pandas as pd
import numpy as np
import random
import pickle
import os

# Set seed for reproducibility
np.random.seed(42)
random.seed(42)

def generate_city_graph():
    """Generates a 5x5 grid graph representing city streets."""
    print("Generating city road network...")
    # Create a grid graph (5x5 nodes = 25 intersections)
    G = nx.grid_2d_graph(5, 5)
    # Convert to directed graph so we can have 2-way streets with different conditions
    G = nx.DiGraph(G)
    
    # Assign base properties to each road segment (edge)
    for u, v in G.edges():
        # Distance in abstract units
        G[u][v]['distance'] = random.uniform(1.0, 3.0) 
        # Base travel time in minutes without traffic
        G[u][v]['base_travel_time'] = G[u][v]['distance'] * random.uniform(1.5, 2.5) 
        # Capacity of the road (max vehicles before heavy congestion)
        G[u][v]['capacity'] = int(random.uniform(50, 200))
        # An ID for the edge to link with the dataset
        G[u][v]['edge_id'] = f"{u}_{v}"

    return G

def generate_traffic_dataset(G, num_samples=50000):
    """Generates synthetic historical traffic data."""
    print(f"Generating {num_samples} samples of synthetic traffic data...")
    data = []
    edges = list(G.edges(data=True))
    
    for _ in range(num_samples):
        # Pick a random edge
        u, v, attrs = random.choice(edges)
        
        # Features
        time_of_day = random.randint(0, 23)
        day_of_week = random.randint(0, 6) # 0-4 weekday, 5-6 weekend
        weather_condition = random.choice(['Clear', 'Rain', 'Snow'])
        
        # Simulate traffic volume based on time and day
        is_rush_hour = (7 <= time_of_day <= 9) or (16 <= time_of_day <= 18)
        is_weekday = day_of_week < 5
        
        base_volume = random.uniform(0.1, 0.5) * attrs['capacity']
        if is_weekday and is_rush_hour:
            volume_multiplier = random.uniform(1.5, 2.5)
        elif is_weekday:
            volume_multiplier = random.uniform(0.8, 1.2)
        else:
            volume_multiplier = random.uniform(0.4, 0.8)
            
        current_volume = int(base_volume * volume_multiplier)
        
        # Add random noise
        current_volume = max(0, current_volume + random.randint(-10, 10))
        
        # Calculate actual travel time (Target Variable)
        # BPR (Bureau of Public Roads) function for travel time:
        # T = T0 * (1 + alpha * (V/C)^beta)
        alpha = 0.15
        beta = 4.0
        
        # Weather impact
        weather_multiplier = 1.0
        if weather_condition == 'Rain':
            weather_multiplier = 1.2
        elif weather_condition == 'Snow':
            weather_multiplier = 1.5
            
        volume_capacity_ratio = current_volume / attrs['capacity']
        congestion_factor = 1 + alpha * (volume_capacity_ratio ** beta)
        
        actual_travel_time = attrs['base_travel_time'] * congestion_factor * weather_multiplier
        
        # Add some random variance
        actual_travel_time *= random.uniform(0.9, 1.1)

        data.append({
            'edge_id': attrs['edge_id'],
            'distance': attrs['distance'],
            'base_travel_time': attrs['base_travel_time'],
            'capacity': attrs['capacity'],
            'time_of_day': time_of_day,
            'day_of_week': day_of_week,
            'weather_condition': weather_condition,
            'current_volume': current_volume,
            'actual_travel_time': actual_travel_time
        })
        
    return pd.DataFrame(data)

if __name__ == "__main__":
    # Setup paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, 'data')
    os.makedirs(data_dir, exist_ok=True)
    
    # Generate graph
    graph = generate_city_graph()
    
    # Save graph
    graph_path = os.path.join(data_dir, 'city_graph.pkl')
    with open(graph_path, 'wb') as f:
        pickle.dump(graph, f)
    print(f"Graph saved to {graph_path}")
    
    # Generate dataset
    df = generate_traffic_dataset(graph, num_samples=100000)
    
    # Save dataset
    dataset_path = os.path.join(data_dir, 'traffic_data.csv')
    df.to_csv(dataset_path, index=False)
    print(f"Dataset saved to {dataset_path}")
    print(df.head())
