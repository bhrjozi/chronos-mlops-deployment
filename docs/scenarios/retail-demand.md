# Scenario: Retail Demand Forecasting 🛒

In retail, understocking leads to lost sales, and overstocking leads to waste. Chronos-2 can forecast demand from a SKU's historical sales.

## 📋 Problem Description
Predict the next 14 days of sales for a SKU based on the last 90 days of history.

## 🛠️ Implementation with UniTS-Hub

### Model Selection
UniTS-Hub serves Chronos-2. Use `POST /chronos/forecast` with the SKU's demand history.

### Sample Request
```json
{
  "series": [10, 15, 12, 14, 20, 25],
  "horizon": 14,
  "quantiles": [0.1, 0.5, 0.9]
}
```

## 💡 Best Practices for Retail
- **Data Density**: Provide at least 30 points. If you have weekly data, provide at least 30 weeks.
- **Seasonality**: Foundation models are great at spotting weekly patterns (e.g., weekend peaks) without you telling them.
- **Uncertainty**: Use the quantile forecasts to compare lower- and higher-demand scenarios.
