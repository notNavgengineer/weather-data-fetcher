"""
Local Development & Testing Server
----------------------------------
Simulates API Gateway + AWS Lambda locally so you can test both the Lambda
function and the Testing UI before deploying to AWS.

Usage:
  1. With a real OpenWeatherMap API key:
     $env:OPENWEATHER_API_KEY="your_api_key_here"
     python local_server.py

  2. Without an API key (uses built-in mock weather data for UI testing):
     python local_server.py --mock
"""

import argparse
import importlib.util
import json
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
LAMBDA_PATH = ROOT_DIR / "lambda" / "lambda_function.py"
UI_DIR = ROOT_DIR / "ui"

spec = importlib.util.spec_from_file_location("lambda_function", LAMBDA_PATH)
lambda_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lambda_module)

MOCK_CITIES = {
    "delhi": {
        "name": "Delhi",
        "sys": {"country": "IN"},
        "coord": {"lat": 28.6667, "lon": 77.2167},
        "weather": [{"main": "Clear", "description": "clear sky", "icon": "01n"}],
        "main": {"temp": 19.5, "feels_like": 18.8, "temp_min": 18.0, "temp_max": 21.0, "humidity": 52, "pressure": 1015},
        "wind": {"speed": 2.6},
        "visibility": 6000,
    },
    "mumbai": {
        "name": "Mumbai",
        "sys": {"country": "IN"},
        "coord": {"lat": 19.0144, "lon": 72.8479},
        "weather": [{"main": "Haze", "description": "haze", "icon": "50n"}],
        "main": {"temp": 27.0, "feels_like": 28.4, "temp_min": 26.0, "temp_max": 28.5, "humidity": 68, "pressure": 1012},
        "wind": {"speed": 3.1},
        "visibility": 4000,
    },
    "london": {
        "name": "London",
        "sys": {"country": "GB"},
        "coord": {"lat": 51.5085, "lon": -0.1257},
        "weather": [{"main": "Clouds", "description": "scattered clouds", "icon": "03d"}],
        "main": {"temp": 8.4, "feels_like": 6.1, "temp_min": 7.0, "temp_max": 9.5, "humidity": 78, "pressure": 1020},
        "wind": {"speed": 4.2},
        "visibility": 10000,
    },
}


def enable_mock_mode() -> None:
    """Patch OpenWeatherMap call with realistic mock data when no key is set."""
    os.environ["OPENWEATHER_API_KEY"] = "MOCK_MODE_KEY"

    def mock_fetch(city: str, units: str, api_key: str) -> dict:
        key = city.strip().lower()
        if key in MOCK_CITIES:
            return MOCK_CITIES[key]
        return {
            "name": city.strip().title(),
            "sys": {"country": "XX"},
            "coord": {"lat": 20.5937, "lon": 78.9629},
            "weather": [{"main": "Clouds", "description": "few clouds (mock)", "icon": "02d"}],
            "main": {"temp": 24.0, "feels_like": 24.2, "temp_min": 22.0, "temp_max": 26.0, "humidity": 58, "pressure": 1013},
            "wind": {"speed": 3.0},
            "visibility": 8000,
        }

    lambda_module._fetch_openweather = mock_fetch


class LocalGatewayHandler(BaseHTTPRequestHandler):
    """Serves the /weather API endpoint (via Lambda) and static UI files."""

    def _send_lambda_response(self, result: dict) -> None:
        status = result.get("statusCode", 500)
        headers = result.get("headers", {})
        body = result.get("body", "{}").encode("utf-8")

        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        event = {"httpMethod": "OPTIONS", "queryStringParameters": {}}
        self._send_lambda_response(lambda_module.lambda_handler(event))

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/weather":
            raw_qs = urllib.parse.parse_qs(parsed.query)
            params = {k: v[0] for k, v in raw_qs.items() if v}
            event = {"httpMethod": "GET", "queryStringParameters": params}
            result = lambda_module.lambda_handler(event)
            self._send_lambda_response(result)
            return

        # Serve static UI files
        rel_path = "index.html" if parsed.path in ("/", "") else parsed.path.lstrip("/")
        target = (UI_DIR / rel_path).resolve()
        if not str(target).startswith(str(UI_DIR.resolve())) or not target.is_file():
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))
            return

        content_type = "text/html; charset=utf-8"
        if target.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        elif target.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"
        elif target.suffix == ".wav":
            content_type = "audio/wav"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(target.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local Weather API & UI server.")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    parser.add_argument("--mock", action="store_true", help="Use mock weather data without an API key")
    args = parser.parse_args()

    if args.mock or not os.environ.get("OPENWEATHER_API_KEY"):
        if not args.mock:
            print("Note: OPENWEATHER_API_KEY not set — starting in --mock mode.")
        enable_mock_mode()

    server = HTTPServer(("127.0.0.1", args.port), LocalGatewayHandler)
    print(f"Local server running at http://127.0.0.1:{args.port}")
    print(f"  - Testing UI : http://127.0.0.1:{args.port}/")
    print(f"  - Weather API: http://127.0.0.1:{args.port}/weather?city=Delhi")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        sys.exit(0)


if __name__ == "__main__":
    main()
