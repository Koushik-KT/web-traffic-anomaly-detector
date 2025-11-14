# Full-Stack Real-Time Anomaly Detection Pipeline (Python, ML, Firestore)

Developed and deployed a full-stack Real-Time Anomaly Detection Pipeline for continuous web traffic monitoring, demonstrating end-to-end data science proficiency. The system is configured to simulate high-variance traffic patterns typical of major Indian metropolitan areas and dynamically analyzes data up to the current date.

## Pipeline Overview

- **Python Worker**
  - Scheduled Python script using **Scikit-learn**.
  - Implements **Isolation Forest (unsupervised)** and **Residual-Based Linear Regression** models.
  - Leverages advanced time-series features such as **lags** and **rolling means**.
  - Detects critical anomalies like **outages** and **traffic spikes**.

- **Data Storage**
  - Validated anomaly detection results are persisted in **Google Firestore**.
  - Provides real-time access to the latest anomaly data for frontend consumption.

- **Front-End Dashboard**
  - Responsive **HTML/JavaScript** interface.
  - Uses **Firestore real-time listeners** for instant data updates.
  - Visualizations rendered with **Chart.js** for interactive insights.
  - Designed for **cloud deployment** (e.g., Google Cloud Functions).

## Key Features

- Continuous monitoring of simulated high-variance web traffic.
- Real-time anomaly detection and alerting.
- Scalable architecture separating backend computation from frontend visualization.
- Fully cloud-compatible with serverless and static hosting options.

## Technologies Used

- **Python** – Data processing and anomaly detection logic.
- **Scikit-learn** – Machine learning models (Isolation Forest, Linear Regression).
- **Google Firestore** – Real-time NoSQL database.
- **HTML / JavaScript** – Frontend interface.
- **Chart.js** – Interactive visualizations.
- **Cloud Functions** – Optional cloud deployment for Python worker.

