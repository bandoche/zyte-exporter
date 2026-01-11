# Zyte Usage Stats Exporter

A Python-based Prometheus exporter that collects usage statistics (requests, costs, status codes) from the [Zyte](https://www.zyte.com/) API Dashboard.

This exporter scrapes the **Zyte Dashboard API** to retrieve daily cumulative metrics (from 00:00 UTC to current time) and exposes them for Prometheus consumption.

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python](https://img.shields.io/badge/python-3.9+-blue.svg)

## Features

- Exports total request counts.
- Exports total cost (in micro USD).
- Exports request counts grouped by HTTP status codes.
- Lightweight and Docker-ready.
- Handles graceful shutdown (Docker stop).

## Prerequisites

To use this exporter, you need credentials from the Zyte Dashboard, **not** your standard proxy API key.

1. **Organization ID**: Found in your dashboard URL (e.g., `https://app.zyte.com/o/123456/...` -> `123456`).
2. **Dashboard API Key**: Generate one at [Zyte Organization Settings](https://app.zyte.com/o/YOUR_ORG_ID/api-access).

## Installation & Usage

### Option 1: Using Docker (Recommended)

1. **Build the image**
   ```bash
   docker build -t zyte-exporter .
   ```

2. **Run the container**
   ```bash
   docker run -d \
     -p 9188:9188 \
     -e ZYTE_DASHBOARD_API_KEY="YOUR_DASHBOARD_API_KEY" \
     -e ZYTE_ORG_ID="YOUR_ORG_ID" \
     --name zyte-exporter \
     zyte-exporter
   ```

### Option 2: Running Locally

1. **Install dependencies**
   ```bash
   pip install prometheus-client requests
   ```

2. **Set environment variables and run**
   ```bash
   export ZYTE_DASHBOARD_API_KEY="YOUR_DASHBOARD_API_KEY"
   export ZYTE_ORG_ID="YOUR_ORG_ID"
   
   python zyte_exporter.py
   ```

## Metrics

The exporter exposes metrics on port `9188` (default).

| Metric Name | Type | Description |
|---|---|---|
| `zyte_requests_total` | Counter | Total number of requests sent today (UTC). |
| `zyte_cost_microusd_total` | Counter | Total cost incurred today in Micro USD. |
| `zyte_requests_status_total` | Counter | Count of requests grouped by status code (label: `code`). |

*Note: Metrics are reset daily at 00:00 UTC by the Zyte API.*

## Prometheus Configuration

Add the following job to your `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'zyte-exporter'
    scrape_interval: 60s
    static_configs:
      - targets: ['your-exporter-host:9188']
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
