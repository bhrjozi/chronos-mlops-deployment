#!/bin/bash

# API Configuration
URL="http://localhost:8000/chronos/forecast"
API_KEY="unitshub-secret"

# JSON Payload
# Note: history should be a list of floats
PAYLOAD='{
  "series": [681.16, 682.62, 683.5, 684.1, 685.2],
  "horizon": 12,
  "quantiles": [0.1, 0.5, 0.9]
}'

# Execute Curl
curl -X POST "$URL" \
     -H "Authorization: Bearer $API_KEY" \
     -H "Content-Type: application/json" \
     -d "$PAYLOAD"
