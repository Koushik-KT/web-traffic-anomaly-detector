# Firestore Data Store Configuration

The database serves as the real-time bridge between the scheduled Python ML Worker (backend) and the HTML Dashboard (frontend). It utilizes the public data path structure to ensure the dashboard can read the most up-to-date anomaly results without requiring user-specific permissions.

## Document Path and Purpose

The data payload is stored in a single document within a public collection. The unique application ID (`{appId}`) is used for namespace separation, while the public scope ensures global read access for the dashboard.

| Element          | Value                                                          | Description                                                                 |
|------------------|----------------------------------------------------------------|-----------------------------------------------------------------------------|
| Document Path    | `/artifacts/{appId}/public/data/anomaly_dashboard/latest_data` | The absolute path where the ML worker pushes results.                       |
| Collection ID    | `anomaly_dashboard`                                            | A custom collection for this specific data feed.                            |
| Document ID      | `latest_data`                                                  | A fixed document ID containing the most recent result.                      |
| Access Type      | Public Read                                                    | Allows the anonymous web dashboard to fetch data via `onSnapshot`.          |

## Document Schema (`latest_data`)

The document contains a single primary field (`data_json`) which holds the serialized output from the Python worker, ensuring the client only processes one large string instead of multiple Firestore fields.

| Field Name  | Type        | Description                                                                                   |
|-------------|------------|-----------------------------------------------------------------------------------------------|
| `data_json` | String (JSON) | The full serialized string output from the `anomaly_detector.py` script. Contains a list of dictionaries with traffic data, timestamps, and anomaly flags. |
| `updated_at` | Timestamp   | *(Recommended Addition)* Timestamp indicating when the Python worker last ran and updated this document. |

## Example Structure (within `data_json` field)

The frontend parses this string back into a JavaScript array of objects, where each object represents an hourly data point:

```json
[
  {
    "timestamp": "2025-10-15T00:00:00.000Z",
    "traffic": 1250,
    "is_anomaly_if": 0,
    "is_anomaly_resid": 0
  },
  {
    "timestamp": "2025-10-15T01:00:00.000Z",
    "traffic": 5200,
    "is_anomaly_if": 1,
    "is_anomaly_resid": 1
  }
]
