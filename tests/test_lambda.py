"""Unit tests for lambda/lambda_function.py."""

import importlib.util
import io
import json
import os
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

LAMBDA_PATH = Path(__file__).resolve().parent.parent / "lambda" / "lambda_function.py"
spec = importlib.util.spec_from_file_location("lambda_function", LAMBDA_PATH)
lambda_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lambda_module)

SAMPLE_OWM_RESPONSE = {
    "name": "Delhi",
    "sys": {"country": "IN"},
    "coord": {"lat": 28.6667, "lon": 77.2167},
    "weather": [{"main": "Haze", "description": "haze", "icon": "50n"}],
    "main": {
        "temp": 18.05,
        "feels_like": 17.6,
        "temp_min": 18.05,
        "temp_max": 18.05,
        "humidity": 63,
        "pressure": 1016,
    },
    "wind": {"speed": 2.06},
    "visibility": 2500,
}


class TestWeatherLambda(unittest.TestCase):
    def test_options_cors_preflight(self):
        res = lambda_module.lambda_handler({"httpMethod": "OPTIONS"})
        self.assertEqual(res["statusCode"], 200)
        self.assertEqual(res["headers"]["Access-Control-Allow-Origin"], "*")

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_api_key_returns_500(self):
        res = lambda_module.lambda_handler({"queryStringParameters": {"city": "Delhi"}})
        self.assertEqual(res["statusCode"], 500)
        body = json.loads(res["body"])
        self.assertFalse(body["success"])

    @patch.dict(os.environ, {"OPENWEATHER_API_KEY": "test-key"})
    def test_missing_city_returns_400(self):
        res = lambda_module.lambda_handler({"queryStringParameters": {}})
        self.assertEqual(res["statusCode"], 400)
        body = json.loads(res["body"])
        self.assertFalse(body["success"])

    @patch.dict(os.environ, {"OPENWEATHER_API_KEY": "test-key"})
    def test_success_formatted_json_and_cache_header(self):
        with patch.object(lambda_module, "_fetch_openweather", return_value=SAMPLE_OWM_RESPONSE):
            res = lambda_module.lambda_handler(
                {
                    "requestContext": {"http": {"method": "GET"}},
                    "queryStringParameters": {"city": "Delhi", "units": "metric"},
                }
            )
        self.assertEqual(res["statusCode"], 200)
        self.assertIn("max-age=300", res["headers"]["Cache-Control"])
        body = json.loads(res["body"])
        self.assertTrue(body["success"])
        self.assertEqual(body["city"], "Delhi")
        self.assertEqual(body["country"], "IN")
        self.assertEqual(body["temperature"]["current"], 18.05)
        self.assertEqual(body["temperature"]["unit"], "°C")
        self.assertEqual(body["humidity_percent"], 63)

    @patch.dict(os.environ, {"OPENWEATHER_API_KEY": "test-key"})
    def test_city_not_found_returns_404(self):
        http_err = urllib.error.HTTPError(
            url="https://api.openweathermap.org",
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=io.BytesIO(b'{"cod":"404","message":"city not found"}'),
        )
        with patch.object(lambda_module, "_fetch_openweather", side_effect=http_err):
            res = lambda_module.lambda_handler({"queryStringParameters": {"city": "NoSuchCity123"}})
        self.assertEqual(res["statusCode"], 404)
        body = json.loads(res["body"])
        self.assertFalse(body["success"])
        self.assertIn("NoSuchCity123", body["error"])


if __name__ == "__main__":
    unittest.main()
