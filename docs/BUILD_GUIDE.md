# Step-by-Step Build & Deployment Documentation

**Project Title:** Weather Data Fetcher using API Gateway and Lambda  
**Objective:** Build a serverless API that fetches real-time weather data from a third-party API (OpenWeatherMap), formats it neatly as JSON, exposes it publicly via Amazon API Gateway, optionally caches responses, and verifies everything with a lightweight web UI.

---

## 1. Design Decisions & Architecture

1. **Runtime — Python 3.12 (Standard Library Only):**
   - `lambda/lambda_function.py` uses Python's built-in `urllib.request`, `urllib.parse`, `json`, `os`, and `datetime`.
   - **Why:** Zero third-party packages (`requests`, etc.) means no `pip install` or `.zip` deployment package is needed — the code can be pasted directly into the AWS Lambda Console editor.
2. **Compatibility with API Gateway v1 (REST API) & v2 (HTTP API):**
   - The handler inspects both `event["httpMethod"]` (REST API) and `event["requestContext"]["http"]["method"]` (HTTP API), as well as `queryStringParameters`.
3. **Security via Environment Variables:**
   - The OpenWeatherMap API key is never hardcoded; it is stored in the Lambda environment variable `OPENWEATHER_API_KEY`.
4. **CORS & Caching Headers:**
   - Every response includes `Access-Control-Allow-Origin: *` so browser-based UIs can call the API.
   - Successful `200` responses include `Cache-Control: public, max-age=300` (5 minutes) to support browser, API Gateway, or CloudFront caching.

---

## 2. Step-by-Step Build Process

### Step 1: Obtain a Third-Party Weather API Key (OpenWeatherMap)
1. Sign up / log in at [openweathermap.org](https://openweathermap.org/).
2. Go to **My API Keys** in your profile and copy your default key (or generate a new one).
3. Note: Newly created OpenWeatherMap keys can take **10–30 minutes** to activate.

### Step 2: Create the AWS Lambda Function
1. Open **AWS Management Console** → search for **Lambda** → click **Create function**.
2. Choose **Author from scratch**:
   - **Function name:** `weather-data-fetcher`
   - **Runtime:** `Python 3.12`
   - **Architecture:** `x86_64`
3. Click **Create function**.
4. In the **Code** tab, open `lambda_function.py`, replace its contents with the code from `lambda/lambda_function.py`, and click **Deploy**.
5. Go to **Configuration** → **Environment variables** → **Edit** → **Add environment variable**:
   - **Key:** `OPENWEATHER_API_KEY`
   - **Value:** `<your_openweathermap_api_key>`
   - Click **Save**.
6. **Test the Lambda function directly:**
   - Go to the **Test** tab → **Create new event** → Name: `TestDelhi`.
   - Use this JSON payload:
     ```json
     {
       "httpMethod": "GET",
       "queryStringParameters": {
         "city": "Delhi",
         "units": "metric"
       }
     }
     ```
   - Click **Test** and verify `"statusCode": 200` with formatted weather JSON in `"body"`.

### Step 3: Set Up Amazon API Gateway
1. Open **AWS Management Console** → search for **API Gateway** → click **Create API**.
2. Under **HTTP API** (recommended for simplicity and Free Tier), click **Build**:
   - **Integrations:** Add integration → **Lambda** → select `weather-data-fetcher`.
   - **API name:** `weather-fetcher-api`
   - Click **Next**.
3. **Configure routes:**
   - **Method:** `GET`
   - **Resource path:** `/weather`
   - **Integration target:** `weather-data-fetcher`
   - Click **Next**.
4. **Configure stages:** Keep `$default` (auto-deploy enabled) → click **Next** → **Create**.
5. **Enable CORS (so the Testing UI can call it from any browser):**
   - In the left sidebar of your API, click **CORS** → **Configure**:
     - `Access-Control-Allow-Origin`: `*`
     - `Access-Control-Allow-Methods`: `GET`, `OPTIONS`
     - `Access-Control-Allow-Headers`: `Content-Type`
   - Click **Save**.
6. Copy the **Invoke URL** from the API Overview (e.g., `https://abc123.execute-api.ap-south-1.amazonaws.com`).
7. Your live endpoint is:
   `https://abc123.execute-api.ap-south-1.amazonaws.com/weather?city=Delhi`

### Step 4 (Optional): Enable Caching (API Gateway Caching or CloudFront)
Why cache? Weather data for a city does not change every second. Caching avoids hitting OpenWeatherMap repeatedly and lowers latency.

- **Option A — CloudFront (Free Tier Friendly):**
  1. Open **CloudFront** in AWS Console → **Create distribution**.
  2. **Origin domain:** Paste your API Gateway domain (without `https://` and without `/weather`).
  3. **Cache key and origin requests:** Select **CachingOptimized** (or create a policy that forwards query strings `city` and `units`!).
     - **Important:** Make sure `city` and `units` query strings are included in the Cache Key, otherwise CloudFront will return Delhi's weather for Mumbai!
  4. Since Lambda returns `Cache-Control: public, max-age=300`, CloudFront caches each city's weather for 5 minutes.

- **Option B — API Gateway REST API Stage Caching:**
  1. If using a **REST API** instead of HTTP API, deploy to a stage (e.g., `prod`).
  2. Open **Stages** → `prod` → **Settings** → enable **API cache** (TTL `300` seconds) and add `city` and `units` as cache key parameters.
  3. *(Note: API Gateway stage cache provisions a dedicated cache node and incurs an hourly charge even in Free Tier, so remember to disable it after your demo.)*

### Step 5: Verify with the Testing UI
1. Open `ui/index.html` (or run `python local_server.py` and visit `http://127.0.0.1:8000/`).
2. Paste your live API Gateway URL (`https://<api-id>.execute-api.<region>.amazonaws.com/weather`) into **API Endpoint URL**.
3. Enter a city (e.g., `Delhi`, `Mumbai`, `London`) and click **Fetch Weather**.
4. Confirm:
   - Status pill shows `HTTP 200`
   - Weather card displays live temperature, humidity, wind, pressure, and timestamp
   - Raw JSON panel displays neatly formatted JSON

---

## 3. Verification & Testing Summary

- **Automated Unit Tests (`tests/test_lambda.py`):** Verified CORS preflight (`OPTIONS`), missing API key (`500`), missing `city` (`400`), city not found (`404`), and formatted `200` JSON + `Cache-Control: public, max-age=300`.
- **Local Simulation (`local_server.py`):** Verified end-to-end request flow from `ui/index.html` to `lambda_handler`.
- **Live AWS Verification:** Tested via API Gateway Invoke URL and Testing UI.

---

## 4. Key Learnings
- **Serverless Compute:** Running backend Python code on AWS Lambda without managing EC2 servers.
- **External API Integration:** Safely calling third-party REST APIs using environment variables (`OPENWEATHER_API_KEY`) and handling upstream errors (`401`, `404`, `502`).
- **API Gateway Routing & CORS:** Exposing Lambda over HTTPS with query parameters and browser-compatible CORS headers.
- **Response Transformation & Caching:** Turning verbose third-party payloads into clean, client-ready JSON and reducing redundant API calls with `Cache-Control` / CloudFront.
