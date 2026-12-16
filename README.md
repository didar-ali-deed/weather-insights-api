# Weather Insights API

[![CI](https://github.com/didar-ali-deed/weather-insights-api/actions/workflows/ci.yml/badge.svg)](https://github.com/didar-ali-deed/weather-insights-api/actions/workflows/ci.yml)

An async **FastAPI weather and air-quality service** powered by the free [Open-Meteo APIs](https://open-meteo.com/). It geocodes a city, retrieves current conditions and forecasts, calculates environmental insights, and returns structured JSON. No API key is required.

## Highlights

- City geocoding and current weather with 1–7 day forecasts
- Air-quality measurements (PM2.5, PM10, and AQI category)
- Derived comfort, precipitation, and temperature-trend insights
- Responsive browser dashboard with city search, forecast cards, and temperature chart
- Async HTTP client with bounded retries and configurable timeouts
- In-memory TTL caching and per-client rate limiting
- Structured JSON logs and consistent API error responses
- OpenAPI / Swagger documentation
- Docker image and GitHub Actions CI for Python 3.11 and 3.12
- Mocked upstream tests that do not depend on live weather services

## Quick start

**Requirements:** Python 3.11+ and pip.

```bash
git clone https://github.com/didar-ali-deed/weather-insights-api.git
cd weather-insights-api

python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open the interactive dashboard at **http://127.0.0.1:8000/dashboard** and API documentation at http://127.0.0.1:8000/docs.

## Dashboard

The dashboard is served directly by FastAPI and calls the same-origin API endpoints. It includes:

- City search and selectable 3-, 5-, or 7-day forecasts
- Current temperature, feels-like temperature, humidity, wind, and precipitation
- Daily forecast cards and a high/low temperature chart
- Air-quality category, PM2.5, PM10, thermal comfort, rain probability, and trend summaries
- Responsive layout for desktop and mobile screens

## Run with Docker

```bash
docker build -t weather-insights-api .
docker run --rm -p 8000:8000 weather-insights-api
```

The container runs as a non-root user and includes a `/health` Docker health check.

## Configuration

Copy `.env.example` to `.env` and adjust values as needed. All settings have defaults.

| Variable | Default | Description |
|---|---:|---|
| `APP_NAME` | `weather-insights-api` | FastAPI application title |
| `APP_VERSION` | `0.1.0` | Version returned by health check |
| `LOG_LEVEL` | `INFO` | Logging level |
| `HTTP_TIMEOUT_SECONDS` | `5.0` | Upstream timeout (greater than 0, up to 120) |
| `HTTP_MAX_RETRIES` | `3` | Attempts for transient failures (1–10) |
| `CACHE_TTL_SECONDS` | `600` | Cache lifetime in seconds |
| `CACHE_MAXSIZE` | `256` | Maximum cached entries |
| `RATE_LIMIT` | `60/minute` | Default per-client rate limit |

## API reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/dashboard` | Interactive weather dashboard |
| GET | `/health` | Service status and application version |
| GET | `/geocode?city=Islamabad` | Resolve a city to coordinates |
| GET | `/weather?city=Islamabad&days=3` | Current weather and daily forecast |
| GET | `/insights?city=Islamabad` | Comfort, air quality, rain, trend, and recommendation |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc |
| GET | `/openapi.json` | OpenAPI schema |

### Example requests

```bash
curl "http://127.0.0.1:8000/health"
curl "http://127.0.0.1:8000/geocode?city=Islamabad"
curl "http://127.0.0.1:8000/weather?city=Islamabad&days=3"
curl "http://127.0.0.1:8000/insights?city=Islamabad"
```

### Error format

Application errors use a predictable structure:

```json
{
  "error": {
    "code": "city_not_found",
    "message": "City not found: Example"
  }
}
```

## Development and tests

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
ruff format --check .
```

Tests mock Open-Meteo HTTP responses, so they can run without network access or API credentials. GitHub Actions runs linting, formatting checks, and tests on Python 3.11 and 3.12 for pushes and pull requests to `main`.

## Data source and limitations

Weather, geocoding, and air-quality data are provided by [Open-Meteo](https://open-meteo.com/). The six U.S. AQI categories follow [AirNow's category definitions](https://www.airnow.gov/aqi/aqi-basics/); when the numeric U.S. AQI is unavailable, the service falls back to particulate-matter concentration breakpoints. Missing pollutant readings remain `null` and are reported as unavailable rather than being treated as zero. Upstream availability, data coverage, and response times are outside this service's control. The cache is in-memory and is not shared between multiple application workers.

## License

No license file is currently included. Add a license before redistributing this project.
