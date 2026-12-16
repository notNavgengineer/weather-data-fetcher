"""
AWS Lambda Function: Weather Data Fetcher
------------------------------------------
Fetches real-time weather data from OpenWeatherMap API and returns
a neatly formatted JSON response for Amazon API Gateway (REST & HTTP APIs).
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
CACHE_MAX_AGE_SECONDS = 300  # 5 minutes cache hint for API Gateway / CloudFront


def _cors_headers(cache_seconds: int = 0) -> dict:
    """Build standard CORS and JSON headers."""
    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }
    if cache_seconds > 0:
        headers["Cache-Control"] = f"public, max-age={cache_seconds}"
    else:
        headers["Cache-Control"] = "no-store"
    return headers


def _response(status_code: int, body: dict, cache_seconds: int = 0) -> dict:
    """Format an API Gateway proxy-compatible JSON response."""
    return {
        "statusCode": status_code,
        "headers": _cors_headers(cache_seconds),
        "body": json.dumps(body, indent=2),
    }


def _extract_http_method(event: dict) -> str:
    """Extract HTTP method from API Gateway v1 (REST) or v2 (HTTP) event."""
    if "httpMethod" in event:
        return event["httpMethod"].upper()
    http_ctx = event.get("requestContext", {}).get("http", {})
    if "method" in http_ctx:
        return http_ctx["method"].upper()
    return "GET"


def _extract_params(event: dict) -> tuple[str | None, str]:
    """Extract city and units from queryStringParameters or direct event payload."""
    query = event.get("queryStringParameters") or {}
    city = query.get("city") or event.get("city")
    units = (query.get("units") or event.get("units") or "metric").lower()
    if units not in ("metric", "imperial", "standard"):
        units = "metric"
    if isinstance(city, str):
        city = city.strip()
    return city, units


def _format_weather_data(raw: dict, units: str) -> dict:
    """Transform OpenWeatherMap raw JSON into a clean, user-friendly structure."""
    temp_unit = {"metric": "°C", "imperial": "°F", "standard": "K"}[units]
    wind_unit = "mph" if units == "imperial" else "m/s"

    weather_list = raw.get("weather") or [{}]
    primary_weather = weather_list[0]
    main = raw.get("main", {})
    wind = raw.get("wind", {})
    coord = raw.get("coord", {})
    sys_info = raw.get("sys", {})

    return {
        "success": True,
        "city": raw.get("name"),
        "country": sys_info.get("country"),
        "coordinates": {
            "lat": coord.get("lat"),
            "lon": coord.get("lon"),
        },
        "weather": {
            "condition": primary_weather.get("main"),
            "description": primary_weather.get("description"),
            "icon": primary_weather.get("icon"),
        },
        "temperature": {
            "current": main.get("temp"),
            "feels_like": main.get("feels_like"),
            "min": main.get("temp_min"),
            "max": main.get("temp_max"),
            "unit": temp_unit,
        },
        "humidity_percent": main.get("humidity"),
        "pressure_hpa": main.get("pressure"),
        "wind": {
            "speed": wind.get("speed"),
            "unit": wind_unit,
        },
        "visibility_meters": raw.get("visibility"),
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "OpenWeatherMap",
    }


def _fetch_openweather(city: str, units: str, api_key: str) -> dict:
    """Call OpenWeatherMap Current Weather API and return parsed JSON."""
    params = urllib.parse.urlencode(
        {
            "q": city,
            "appid": api_key,
            "units": units,
        }
    )
    url = f"{OPENWEATHER_BASE_URL}?{params}"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def lambda_handler(event: dict, context=None) -> dict:
    """AWS Lambda entry point."""
    event = event or {}

    # Handle browser CORS preflight requests
    if _extract_http_method(event) == "OPTIONS":
        return _response(200, {"message": "CORS preflight OK"})

    api_key = os.environ.get("OPENWEATHER_API_KEY", "").strip()
    if not api_key:
        return _response(
            500,
            {
                "success": False,
                "error": "Server configuration error: OPENWEATHER_API_KEY is not set.",
            },
        )

    city, units = _extract_params(event)
    if not city:
        return _response(
            400,
            {
                "success": False,
                "error": "Missing required query parameter: 'city'. Example: ?city=Delhi",
            },
        )

    try:
        raw_data = _fetch_openweather(city, units, api_key)
        formatted = _format_weather_data(raw_data, units)
        return _response(200, formatted, cache_seconds=CACHE_MAX_AGE_SECONDS)

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="ignore")
        try:
            parsed_err = json.loads(error_body)
            message = parsed_err.get("message", exc.reason)
        except json.JSONDecodeError:
            message = exc.reason

        if exc.code == 404:
            return _response(
                404,
                {
                    "success": False,
                    "error": f"City '{city}' not found.",
                    "details": message,
                },
            )
        if exc.code == 401:
            return _response(
                401,
                {
                    "success": False,
                    "error": "Invalid OpenWeatherMap API key.",
                    "details": message,
                },
            )
        return _response(
            502,
            {
                "success": False,
                "error": f"Weather provider returned HTTP {exc.code}.",
                "details": message,
            },
        )

    except urllib.error.URLError as exc:
        return _response(
            502,
            {
                "success": False,
                "error": "Failed to reach OpenWeatherMap API.",
                "details": str(exc.reason),
            },
        )

    except Exception as exc:
        return _response(
            500,
            {
                "success": False,
                "error": "Unexpected internal server error.",
                "details": str(exc),
            },
        )
