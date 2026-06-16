import networkx as nx
import pandas as pd
import joblib

class RoutingEngine:
    def __init__(self, graph_path, model_path):
        """
        Initializes the routing engine with a loaded graph and trained ML model.
        """
        print(f"Loading graph from {graph_path}...")
        self.graph = joblib.load(graph_path)
        
        print(f"Loading model from {model_path}...")
        self.model = joblib.load(model_path)
        
    def update_edge_weights(self, current_conditions_df):
        """
        Predicts travel times for all edges based on current conditions and updates graph weights.
        
        current_conditions_df should be a DataFrame with columns:
        edge_id, u, v, distance, base_travel_time, capacity, time_of_day, 
        day_of_week, weather_condition, current_volume
        """
        # Prepare features for prediction
        features = current_conditions_df[['distance', 'base_travel_time', 'capacity', 
                                          'time_of_day', 'day_of_week', 'weather_condition', 
                                          'current_volume']]
                                          
        # Predict dynamic travel times
        predicted_times = self.model.predict(features)
        
        # Update graph weights
        for idx, row in current_conditions_df.iterrows():
            u = row['u']
            v = row['v']
            # We add a small epsilon to ensure weights are strictly positive
            dynamic_weight = max(0.1, predicted_times[idx])
            
            # Add weight back to the graph
            self.graph[u][v]['dynamic_travel_time'] = dynamic_weight

    def get_static_shortest_path(self, start_node, end_node):
        """
        Finds the shortest path based purely on distance (static route).
        """
        try:
            path = nx.shortest_path(self.graph, source=start_node, target=end_node, weight='distance')
            length = nx.shortest_path_length(self.graph, source=start_node, target=end_node, weight='distance')
            # Calculate what the static path would actually take in reality (base travel time roughly)
            # We just return distance length for static comparison metric
            return path, length
        except nx.NetworkXNoPath:
            return None, float('inf')

    def get_dynamic_shortest_path(self, start_node, end_node):
        """
        Finds the shortest path based on ML predicted dynamic travel times.
        """
        try:
            path = nx.shortest_path(self.graph, source=start_node, target=end_node, weight='dynamic_travel_time')
            length = nx.shortest_path_length(self.graph, source=start_node, target=end_node, weight='dynamic_travel_time')
            return path, length
        except nx.NetworkXNoPath:
            return None, float('inf')
            
    def evaluate_path_travel_time(self, path):
        """
        Calculates the dynamic travel time for a given path 
        (useful for seeing how long the static path takes dynamically).
        """
        if not path:
            return float('inf')
        total_time = 0.0
        for i in range(len(path) - 1):
            u = path[i]
            v = path[i+1]
            total_time += self.graph[u][v].get('dynamic_travel_time', self.graph[u][v]['base_travel_time'])
        return total_time
