import pandas as pd
import numpy as np
import os
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import joblib

def load_data(data_path):
    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path)
    return df

def build_and_train_model(df):
    print(f"Training Random Forest model...")
    # Define features and target
    X = df[['distance', 'base_travel_time', 'capacity', 'time_of_day', 'day_of_week', 'weather_condition', 'current_volume']]
    y = df['actual_travel_time']
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Preprocessing for categorical data
    categorical_features = ['weather_condition']
    categorical_transformer = OneHotEncoder(handle_unknown='ignore')
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', categorical_transformer, categorical_features)
        ],
        remainder='passthrough' # Keep other columns as they are
    )
    
    # Select model
    regressor = RandomForestRegressor(n_estimators=50, random_state=42, n_jobs=-1)
        
    # Create pipeline
    model_pipeline = Pipeline(steps=[('preprocessor', preprocessor),
                                     ('model', regressor)])
                                     
    # Train
    model_pipeline.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model_pipeline.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_test, y_pred)
    
    print(f"--- Model Evaluation (Random Forest) ---")
    print(f"RMSE: {rmse:.4f}")
    print(f"R2 Score: {r2:.4f}")
    
    return model_pipeline

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, 'data', 'traffic_data.csv')
    models_dir = os.path.join(base_dir, 'models')
    os.makedirs(models_dir, exist_ok=True)
    
    if not os.path.exists(data_path):
        print(f"Error: Dataset not found at {data_path}. Please run data_generator.py first.")
        exit(1)
        
    df = load_data(data_path)
    
    # Train Random Forest
    rf_model = build_and_train_model(df)
    rf_model_path = os.path.join(models_dir, 'rf_model.pkl')
    joblib.dump(rf_model, rf_model_path)
    print(f"Random Forest model saved to {rf_model_path}\n")
