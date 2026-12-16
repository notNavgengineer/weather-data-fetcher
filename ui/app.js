const STORAGE_KEY = "weather_api_endpoint_url";
const SFX_STORAGE_KEY = "weather_ui_sfx_enabled";
const LIVE_AWS_ENDPOINT = "https://1x6uatz9w2.execute-api.eu-north-1.amazonaws.com/weather";
const BROWSER_CACHE_TTL_MS = 5 * 60 * 1000; // 5 minutes
const responseCache = new Map();

const sfxToggleBtn = document.getElementById("sfxToggleBtn");
let sfxEnabled = localStorage.getItem(SFX_STORAGE_KEY) !== "false";

const sfxBank = {
  click: new Audio("sfx/click.wav"),
  fetch: new Audio("sfx/fetch.wav"),
  success: new Audio("sfx/success.wav"),
  error: new Audio("sfx/error.wav"),
};
Object.values(sfxBank).forEach((audio) => {
  audio.preload = "auto";
  audio.volume = 0.45;
});

function playSfx(name) {
  if (!sfxEnabled) return;
  const sound = sfxBank[name];
  if (!sound) return;
  try {
    sound.currentTime = 0;
    sound.play().catch(() => {});
  } catch {
    // Ignore autoplay restrictions
  }
}

function updateSfxButton() {
  sfxToggleBtn.textContent = sfxEnabled ? "🔊 SFX: ON" : "🔇 SFX: OFF";
  sfxToggleBtn.setAttribute("aria-pressed", String(sfxEnabled));
  sfxToggleBtn.className = `btn-mini ${sfxEnabled ? "bg-white" : "bg-coral"}`;
}

sfxToggleBtn.addEventListener("click", () => {
  sfxEnabled = !sfxEnabled;
  localStorage.setItem(SFX_STORAGE_KEY, String(sfxEnabled));
  updateSfxButton();
  if (sfxEnabled) playSfx("click");
});
updateSfxButton();

const apiUrlInput = document.getElementById("apiUrl");
const useLiveBtn = document.getElementById("useLiveBtn");
const useLocalBtn = document.getElementById("useLocalBtn");
const weatherForm = document.getElementById("weatherForm");
const cityInput = document.getElementById("cityInput");
const unitsSelect = document.getElementById("unitsSelect");
const fetchBtn = document.getElementById("fetchBtn");
const refreshBtn = document.getElementById("refreshBtn");

const statusBar = document.getElementById("statusBar");
const statusBadge = document.getElementById("statusBadge");
const latencyText = document.getElementById("latencyText");
const cacheText = document.getElementById("cacheText");

const loadingCard = document.getElementById("loadingCard");
const errorBox = document.getElementById("errorBox");
const weatherCard = document.getElementById("weatherCard");
const jsonCard = document.getElementById("jsonCard");
const rawJsonEl = document.getElementById("rawJson");
const requestUrlPreview = document.getElementById("requestUrlPreview");
const copyJsonBtn = document.getElementById("copyJsonBtn");

function getLocalEndpoint() {
  if (window.location.protocol.startsWith("http")) {
    return `${window.location.origin}/weather`;
  }
  return "http://127.0.0.1:8000/weather";
}

function initEndpoint() {
  const saved = localStorage.getItem(STORAGE_KEY);
  apiUrlInput.value = saved || LIVE_AWS_ENDPOINT;
}

apiUrlInput.addEventListener("change", () => {
  localStorage.setItem(STORAGE_KEY, apiUrlInput.value.trim());
});

useLiveBtn.addEventListener("click", () => {
  playSfx("click");
  apiUrlInput.value = LIVE_AWS_ENDPOINT;
  localStorage.setItem(STORAGE_KEY, LIVE_AWS_ENDPOINT);
});

useLocalBtn.addEventListener("click", () => {
  playSfx("click");
  const localUrl = getLocalEndpoint();
  apiUrlInput.value = localUrl;
  localStorage.setItem(STORAGE_KEY, localUrl);
});

document.querySelectorAll(".chip[data-city]").forEach((chip) => {
  chip.addEventListener("click", () => {
    playSfx("click");
    cityInput.value = chip.dataset.city;
    fetchWeather(false);
  });
});

refreshBtn.addEventListener("click", () => {
  playSfx("click");
  fetchWeather(true);
});

weatherForm.addEventListener("submit", (e) => {
  e.preventDefault();
  playSfx("fetch");
  fetchWeather(false);
});

copyJsonBtn.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(rawJsonEl.textContent);
    playSfx("click");
    copyJsonBtn.textContent = "COPIED!";
    setTimeout(() => (copyJsonBtn.textContent = "COPY JSON"), 1500);
  } catch {
    playSfx("error");
    copyJsonBtn.textContent = "COPY FAILED";
  }
});

async function fetchWeather(forceLive = false) {
  const baseUrl = apiUrlInput.value.trim();
  const city = cityInput.value.trim();
  const units = unitsSelect.value;

  if (!baseUrl) {
    showError("Please enter your API Gateway or local endpoint URL.");
    return;
  }
  if (!city) {
    showError("Please enter a city name.");
    return;
  }

  localStorage.setItem(STORAGE_KEY, baseUrl);
  const separator = baseUrl.includes("?") ? "&" : "?";
  const fullUrl = `${baseUrl}${separator}city=${encodeURIComponent(city)}&units=${encodeURIComponent(units)}`;
  const cacheKey = `${baseUrl}|${city.toLowerCase()}|${units}`;

  errorBox.classList.add("hidden");

  // Serve from instant 5-min browser cache if available
  const cached = responseCache.get(cacheKey);
  if (!forceLive && cached && Date.now() - cached.savedAt < BROWSER_CACHE_TTL_MS) {
    displayResult(cached.status, cached.ok, 1, "BROWSER CACHE HIT (5M)", fullUrl, cached.data);
    return;
  }

  fetchBtn.disabled = true;
  fetchBtn.textContent = "LOADING...";
  loadingCard.classList.remove("hidden");

  const start = performance.now();
  try {
    const response = await fetch(fullUrl);
    const elapsedMs = Math.round(performance.now() - start);
    const data = await response.json();

    if (response.ok && data.success) {
      responseCache.set(cacheKey, {
        status: response.status,
        ok: true,
        data,
        savedAt: Date.now(),
      });
    }

    displayResult(response.status, response.ok, elapsedMs, "LIVE AWS NETWORK", fullUrl, data);
  } catch (err) {
    statusBar.classList.add("hidden");
    weatherCard.classList.add("hidden");
    jsonCard.classList.add("hidden");
    showError(
      `Network/CORS error: ${err.message}. Make sure you opened the UI via start_ui.bat (http://127.0.0.1:8000/) rather than file://.`
    );
  } finally {
    loadingCard.classList.add("hidden");
    fetchBtn.disabled = false;
    fetchBtn.textContent = "FETCH WEATHER →";
  }
}

function displayResult(status, ok, elapsedMs, cacheLabel, fullUrl, data) {
  statusBar.classList.remove("hidden");
  statusBadge.textContent = `HTTP ${status}`;
  statusBadge.className = `stamp ${ok ? "ok" : "err"}`;
  latencyText.textContent = `LATENCY: ${elapsedMs} ms`;
  cacheText.textContent = cacheLabel;

  requestUrlPreview.textContent = `GET ${fullUrl}`;
  rawJsonEl.textContent = JSON.stringify(data, null, 2);
  jsonCard.classList.remove("hidden");

  if (!ok || !data.success) {
    weatherCard.classList.add("hidden");
    showError(data.error || `Request failed with HTTP ${status}`);
    return;
  }

  playSfx("success");
  renderWeather(data);
}

function showError(msg) {
  playSfx("error");
  errorBox.textContent = `ERROR // ${msg}`;
  errorBox.classList.remove("hidden");
}

function renderWeather(data) {
  const unit = data.temperature?.unit || "°C";
  const windUnit = data.wind?.unit || "m/s";

  document.getElementById("countryTag").textContent = `COUNTRY // ${data.country || "--"}`;
  document.getElementById("cityTitle").textContent = data.city || "--";
  document.getElementById("conditionText").textContent =
    `${data.weather?.condition || ""} — ${data.weather?.description || ""}`;
  document.getElementById("currentTemp").textContent = `${data.temperature?.current ?? "--"}${unit}`;

  const iconCode = data.weather?.icon;
  const iconEl = document.getElementById("weatherIcon");
  if (iconCode) {
    iconEl.src = `https://openweathermap.org/img/wn/${iconCode}@2x.png`;
    iconEl.classList.remove("hidden");
  } else {
    iconEl.classList.add("hidden");
  }

  document.getElementById("feelsLike").textContent = `${data.temperature?.feels_like ?? "--"}${unit}`;
  document.getElementById("humidity").textContent = `${data.humidity_percent ?? "--"}%`;
  document.getElementById("windSpeed").textContent = `${data.wind?.speed ?? "--"} ${windUnit}`;
  document.getElementById("pressure").textContent = `${data.pressure_hpa ?? "--"} hPa`;

  const visKm = data.visibility_meters != null ? (data.visibility_meters / 1000).toFixed(1) + " km" : "--";
  document.getElementById("visibility").textContent = visKm;
  document.getElementById("coords").textContent =
    `${data.coordinates?.lat ?? "--"}, ${data.coordinates?.lon ?? "--"}`;

  document.getElementById("timestampText").textContent = `UPDATED (UTC): ${data.timestamp_utc || "--"}`;
  document.getElementById("sourceText").textContent = `SOURCE: ${data.source || "OpenWeatherMap"}`;

  weatherCard.classList.remove("hidden");
}

initEndpoint();
