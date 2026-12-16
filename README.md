# Weather Data Fetcher — AWS API Gateway + Lambda

![AWS Lambda](https://img.shields.io/badge/AWS-Lambda%20(Python%203.12)-FF9900?style=for-the-badge&logo=awslambda&logoColor=white)
![Amazon API Gateway](https://img.shields.io/badge/Amazon-API%20Gateway-FF4F8B?style=for-the-badge&logo=amazonapigateway&logoColor=white)
![OpenWeatherMap](https://img.shields.io/badge/API-OpenWeatherMap-eb6e4b?style=for-the-badge)
![Tests](https://img.shields.io/badge/Unit%20Tests-5%2F5%20Passing-22c55e?style=for-the-badge)

A serverless real-time weather API built with **AWS Lambda (Python 3.12)** and **Amazon API Gateway**, paired with a **Neo-Brutalism Testing UI**, interactive **CC0 sound effects**, 5-minute caching, automated unit tests, and complete step-by-step documentation.

---

## Live UI Preview

![Weather Data Fetcher Neo-Brutalism UI](docs/screenshots/ui-preview.png)

### Key Features
- **Serverless Backend:** Zero-dependency Python 3.12 AWS Lambda handler using `urllib` (no external packages or `.zip` layers required).
- **API Gateway Integration:** Public HTTPS `/weather` endpoint with CORS enabled and clean HTTP status codes (`200`, `400`, `401`, `404`, `500`, `502`).
- **Neat JSON Formatting:** Transforms verbose OpenWeatherMap payloads into a clean, client-friendly JSON structure.
- **Caching Support:** Returns `Cache-Control: public, max-age=300` (5 minutes) for CDN/API Gateway caching, plus an instant **5-minute browser memory cache** in the UI (`1 ms` cache hits).
- **Neo-Brutalism Testing UI + Interactive SFX:** High-contrast UI with loading animations, raw JSON payload inspector, and toggleable CC0 UI sound effects (`click`, `fetch`, `success`, `error`).

---

## Architecture

```mermaid
flowchart LR
    U["Testing UI (HTML/CSS/JS + SFX)"] -->|"GET /weather?city=Delhi"| CF["(Optional) CloudFront / Cache"]
    CF -->|"Cache Miss"| APIGW["Amazon API Gateway (HTTP API)"]
    APIGW -->|"Proxy Event"| LAMBDA["AWS Lambda (Python 3.12)"]
    LAMBDA -->|"GET /data/2.5/weather"| OWM["OpenWeatherMap API"]
    OWM -->|"Raw JSON"| LAMBDA
    LAMBDA -->|"Formatted JSON + CORS + Cache-Control"| APIGW
    APIGW -->|"HTTPS 200 JSON"| U
```

---

## Project Structure

```text
├── lambda/
│   └── lambda_function.py       # AWS Lambda handler (Python 3.12 stdlib only)
├── ui/
│   ├── index.html               # Neo-Brutalism Weather API Testing UI
│   ├── style.css                # Brutalist styling & snappy animations
│   ├── app.js                   # Fetch client, 5-min browser cache & SFX player
│   └── sfx/                     # CC0 1.0 UI sound effects (Kenney UI Audio)
├── tests/
│   └── test_lambda.py           # Automated unit tests (unittest)
├── docs/
│   ├── BUILD_GUIDE.md           # Step-by-step build & AWS Console deployment guide
│   └── screenshots/
│       └── ui-preview.png       # Live UI screenshot
├── local_server.py              # Local API Gateway + UI simulator
├── start_ui.bat                 # One-click Windows launcher for the Testing UI
└── README.md
```

---

## Quick Start

### 1. Launch the Testing UI (Windows One-Click)
Double-click **`start_ui.bat`** (or run `python local_server.py` and open `http://127.0.0.1:8000/`).
> **Note:** Opening `ui/index.html` directly via `file://` sends `Origin: null`, which browsers block under CORS. Serving via `start_ui.bat` / `local_server.py` uses `http://127.0.0.1:8000/` so live AWS API calls work cleanly.

### 2. Local Mock Mode (No AWS / No API Key Needed)
```powershell
python local_server.py --mock
```

### 3. Run Automated Unit Tests
```powershell
python -m unittest discover -s tests -v
```

---

## API Reference

### Endpoint
`GET /weather?city={city_name}&units={metric|imperial}`

| Query Parameter | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `city` | Yes | — | City name (e.g., `Delhi`, `Mumbai`, `London`) |
| `units` | No | `metric` | `metric` (°C, m/s) or `imperial` (°F, mph) |

### Sample Response (`200 OK`)
```json
{
  "success": true,
  "city": "Delhi",
  "country": "IN",
  "coordinates": { "lat": 28.6667, "lon": 77.2167 },
  "weather": {
    "condition": "Mist",
    "description": "mist",
    "icon": "50n"
  },
  "temperature": {
    "current": 12.98,
    "feels_like": 12.68,
    "min": 12.94,
    "max": 13.05,
    "unit": "°C"
  },
  "humidity_percent": 90,
  "pressure_hpa": 1017,
  "wind": { "speed": 2.06, "unit": "m/s" },
  "visibility_meters": 1200,
  "timestamp_utc": "2026-12-16T18:27:27Z",
  "source": "OpenWeatherMap"
}
```

---

## Documentation & Credits
- **Full Step-by-Step Build & AWS Deployment Guide:** [docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md)
- **Sound Effects:** [Kenney UI Audio Pack](https://kenney.nl/assets/ui-audio) (CC0 1.0 Universal Public Domain)
