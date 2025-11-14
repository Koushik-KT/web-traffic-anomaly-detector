# Deployment Guide: End-to-End Anomaly Detection Pipeline

This project is a full-stack data pipeline demonstrating proficiency in Python ML, real-time data engineering, and web visualization.

## Architecture Overview

- **Python Worker (`anomaly_detector.py`)**  
  Runs on a schedule in the cloud, processes data, trains models, and generates the final JSON result.  
  **(MUST BE DEPLOYED TO CLOUD)**

- **Firestore (Data Store)**  
  Stores the JSON payload at a public path:  
  `/artifacts/{appId}/public/data/anomaly_dashboard/latest_data`

- **HTML Dashboard (`index.html`)**  
  Runs in the browser, connects to Firestore, and fetches the `latest_data` document instantly, updating charts in real-time.

---

## 1. Defining Dependencies (`requirements.txt`)

Provide a `requirements.txt` file alongside your Python script for the cloud environment to install necessary libraries.

**Content of `requirements.txt`:**

pandas
numpy
scikit-learn
firebase-admin

---

## 2. Deploying the Worker to Google Cloud Functions (GCF)

Google Cloud Functions (GCF) provides a generous free tier and is the recommended serverless approach for running the scheduled Python worker.

### Prerequisites

- A Google Cloud Project with **Billing Enabled** (required for Functions and Scheduler)  
- The **gcloud CLI** installed or access to **Cloud Shell**

### Step-by-Step Deployment

#### A. Prepare Files

Ensure you have the following files in the same directory:

- `anomaly_detector.py` – The updated Python script containing the `run_pipeline` function  
- `requirements.txt` – Listing the dependencies above

#### B. Deploy the Cloud Function

Use the `gcloud functions deploy` command. Replace placeholders with your values:

```bash
gcloud functions deploy [YOUR_FUNCTION_NAME] \
  --runtime python311 \
  --trigger-http \
  --allow-unauthenticated \
  --entry-point run_pipeline \
  --region [REGION] \
  --set-env-vars CANVAS_APP_ID='[YOUR_APP_ID]' \
  --service-account [SERVICE_ACCOUNT_WITH_FIRESTORE_ACCESS]
```

---

### Notes

- **entry-point run_pipeline**: Executes the function named run_pipeline in your script

- **set-env-vars CANVAS_APP_ID='[YOUR_APP_ID]'**: Critical for targeting the correct Firestore document path

- The service account must have "Cloud Datastore User" or "Firebase Admin SDK" role to write to Firestore

---

#### C. Set up Scheduling (Cloud Scheduler)

Navigate to Cloud Scheduler in the Google Cloud Console

- Create a Job with the following configuration:

- - Frequency: Set the cron string (e.g., 0 * * * * for hourly)

- - Target Type: HTTP

- - URL: Use the URL of the deployed Cloud Function

- - HTTP Method: POST

- - Body: {"schedule": "true"} (optional, recommended)

- Once the scheduled job runs, anomaly_detector.py will execute, write the data to Firestore, and your dashboard will update immediately via the onSnapshot listener.