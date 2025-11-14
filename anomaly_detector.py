import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import json
from datetime import datetime, timedelta
import firebase_admin
from firebase_admin import credentials, firestore
import os # To read environment variables

# --- CONFIGURATION ---
# Setting END_DATE to today and START_DATE 30 days prior.
END_DATE = datetime.now().strftime('%Y-%m-%d')
START_DATE = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
TIME_SERIES_FREQUENCY = 'H' # Hourly data for high granularity

# --- FIRESTORE CONFIGURATION ---
# IMPORTANT: When deploying this script, you must set this environment variable.
# Example: CANVAS_APP_ID = 'c_ab60ec267537b92a_index.html-330'
CANVAS_APP_ID = os.environ.get('CANVAS_APP_ID', 'YOUR_APP_ID_HERE')
DB_PATH = f"artifacts/{CANVAS_APP_ID}/public/data/anomaly_dashboard/latest_data"

print(f"Time Series Range set from {START_DATE} to {END_DATE} (Indian Traffic Context)")
print(f"Target Firestore Document: {DB_PATH}")


# --- Data Generation and Feature Engineering ---

def generate_synthetic_traffic_data():
    """Generates a synthetic time-series dataset for web traffic analysis 
    simulating high-density, high-variance traffic patterns (India context).
    """
    print("Generating synthetic data...")
    dates = pd.date_range(start=START_DATE, end=END_DATE, freq=TIME_SERIES_FREQUENCY)
    df = pd.DataFrame(index=dates)

    # 1. Base Traffic (Daily Seasonality + Long-term Trend + Noise)
    time_in_hours = np.arange(len(df))
    # Adjusted seasonality: Higher base volume and steeper daily peaks/dips
    daily_traffic = 350 * np.sin(2 * np.pi * time_in_hours / (24 * 1)) + 700 
    trend = 500 + 0.1 * time_in_hours
    # Increased noise to simulate unpredictable high-density traffic
    noise = np.random.normal(0, 70, len(df))
    
    df['traffic'] = (daily_traffic + trend + noise).astype(int)
    df['traffic'] = df['traffic'].apply(lambda x: max(1, x))

    # 2. Injecting Anomalies (Simulating Spikes/Drops)
    # Anomalies injected more frequently (every ~300 hours)
    anomaly_dates = dates[::300] 
    for date in anomaly_dates:
        i = df.index.get_loc(date)
        if np.random.rand() > 0.5:
            # Spike (major event, sudden traffic increase)
            df.iloc[i, df.columns.get_loc('traffic')] *= np.random.uniform(4.0, 7.0)
        else:
            # Drop (widespread network outage)
            df.iloc[i, df.columns.get_loc('traffic')] *= np.random.uniform(0.05, 0.2)

    return df

def feature_engineering(df):
    """Creates time-series features (time elements, lags, rolling means)."""
    df['hour'] = df.index.hour
    df['dayofweek'] = df.index.dayofweek
    df['month'] = df.index.month
    
    # Lagged features capture temporal dependence
    df['traffic_lag_1'] = df['traffic'].shift(1)
    df['traffic_lag_24'] = df['traffic'].shift(24) 
    
    # Rolling window features capture local mean and variance
    df['rolling_mean_24h'] = df['traffic'].rolling(window=24).mean()
    df['rolling_std_24h'] = df['traffic'].rolling(window=24).std()
    return df.dropna()

def train_isolation_forest(df):
    """Trains an Isolation Forest model for unsupervised anomaly detection."""
    features = [col for col in df.columns if col not in ['traffic', 'residual', 'is_anomaly_resid', 'predicted_traffic']]
    X = df[features]
    
    # Scale features for model stability
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(contamination=0.01, random_state=42)
    model.fit(X_scaled)
    
    # -1 = anomaly, 1 = normal
    df['is_anomaly_if'] = model.predict(X_scaled)
    df['is_anomaly_if'] = df['is_anomaly_if'].apply(lambda x: 1 if x == -1 else 0)
    return df

def train_regression_anomaly_detector(df):
    """Trains a Linear Regression model (forecasting proxy) and uses residuals for detection."""
    features = [col for col in df.columns if col not in ['traffic', 'is_anomaly_if', 'residual', 'predicted_traffic']]
    X = df[features]
    y = df['traffic']

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = LinearRegression()
    model.fit(X_scaled, y)
    
    df['predicted_traffic'] = model.predict(X_scaled)
    df['residual'] = np.abs(df['traffic'] - df['predicted_traffic'])

    # Anomaly threshold set at 3 standard deviations of the prediction error
    threshold = df['residual'].std() * 3
    df['is_anomaly_resid'] = (df['residual'] > threshold).astype(int)

    return df

# --- FIRESTORE WRITE FUNCTION ---

def push_data_to_firestore(json_data):
    """Initializes Firebase Admin SDK and uploads the JSON results."""
    
    # 1. Initialize SDK
    try:
        # On a Cloud Function or similar service, this uses Application Default Credentials.
        if not firebase_admin._apps:
            cred = credentials.ApplicationDefault()
            firebase_admin.initialize_app(cred)
        
        db = firestore.client()
        print("Firebase Admin SDK initialized successfully.")
    except Exception as e:
        # In a Cloud Function, this usually succeeds if the service account has Firestore access.
        print(f"ERROR: Could not initialize Firebase Admin SDK. {e}")
        return

    # 2. Upload Data
    try:
        if CANVAS_APP_ID == 'YOUR_APP_ID_HERE':
             print("ERROR: CANVAS_APP_ID environment variable not set. Aborting upload.")
             return
             
        # Structure the data to match the expected format in the HTML script
        payload = {
            'data_json': json_data,
            'updated_at': datetime.now().isoformat()
        }
        
        # Use set() to write the data to the specified document path
        doc_ref = db.document(DB_PATH)
        doc_ref.set(payload)
        
        print(f"SUCCESS: Data written to Firestore document: {DB_PATH}")

    except Exception as e:
        print(f"ERROR: Failed to write data to Firestore. {e}")
        
# --- GCF ENTRY POINT ---

def run_pipeline(request=None):
    """
    Main function to be called by the Google Cloud Function trigger (HTTP or Scheduler).
    
    The 'request' argument is included for compatibility with HTTP triggers, 
    but is ignored when triggered by Cloud Scheduler or Pub/Sub.
    """
    print("Starting ML Pipeline execution...")
    # 1. Run ML Pipeline
    data = generate_synthetic_traffic_data()
    processed_data = feature_engineering(data.copy())
    processed_data = train_isolation_forest(processed_data.copy())
    final_df = train_regression_anomaly_detector(processed_data.copy())
    
    # 2. Prepare Data for Firestore
    viz_data = final_df.reset_index().rename(columns={'index': 'timestamp'})
    viz_data = viz_data[['timestamp', 'traffic', 'is_anomaly_if', 'is_anomaly_resid']]
    # Sample and limit data for efficient transfer and chart rendering
    viz_data_sampled = viz_data.iloc[::10, :].tail(500)
    viz_data_json = viz_data_sampled.to_json(orient='records', date_format='iso')
    
    # 3. Push to Firestore
    push_data_to_firestore(viz_data_json)
    
    print("ML Pipeline execution finished.")
    return 'ML Pipeline finished successfully!', 200


# --- Local Execution Compatibility ---
if __name__ == "__main__":
    # If running locally (not in GCF), execute the pipeline directly.
    run_pipeline()