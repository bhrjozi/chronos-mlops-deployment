# Forecasting values from CSV

UniTS-Hub accepts JSON time-series values and does not provide a CSV upload
endpoint. Read and validate the desired numeric column in your client, then
send its values to `POST /chronos/forecast`.

Example using Python's standard-library CSV reader:

```python
import csv
import json
import urllib.request

with open("data.csv", newline="") as csv_file:
    history = [float(row["demand"]) for row in csv.DictReader(csv_file) if row["demand"]]

payload = json.dumps({
    "series": history,
    "horizon": 12,
    "quantiles": [0.1, 0.5, 0.9],
}).encode("utf-8")
request = urllib.request.Request(
    "http://localhost:8000/chronos/forecast",
    data=payload,
    headers={
        "Authorization": "Bearer your-secret-key",
        "Content-Type": "application/json",
    },
    method="POST",
)
with urllib.request.urlopen(request) as response:
    print(response.read().decode("utf-8"))
```

Clean or reject malformed and non-numeric values in the client before sending
the request. The service validates that `series` is non-empty and that the
horizon is positive.
