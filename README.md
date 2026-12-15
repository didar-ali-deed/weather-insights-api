# Weather Insights API

A production-minded FastAPI service that combines current weather, multi-day forecasts, air-quality measurements, and computed recommendations using the free [Open-Meteo APIs](https://open-meteo.com/). No API key is required.

## Features

- City geocoding
- Current conditions and daily forecasts
- Air-quality summaries (PM2.5, PM10, AQI)
- Comfort, 24-hour rain, and seven-day temperature-trend insights
- Async HTTP requests, bounded retries, request timeouts, and in-memory TTL caching
- Rate limiting and structured application logging
- Interactive OpenAPI documentation

## Requirements

- Python 3.11+
- pip

## Run locally

```bash
git clone https://github.com/didar-ali-deed/weather-insights-api.git
cd weather-insights-api

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at http://127.0.0.1:8000.

## Configuration

All settings are optional and can be supplied as environment variables or in a root-level `.env` file.

| Variable | Default | Description |
|---|---:|---|
| `APP_NAME` | `weather-insights-api` | FastAPI application title |
| `APP_VERSION` | `0.1.0` | API version returned by health check |
| `LOG_LEVEL` | `INFO` | Logging level |
| `HTTP_TIMEOUT_SECONDS` | `5.0` | Upstream request timeout |
| `HTTP_MAX_RETRIES` | `3` | Maximum attempts for transient failures |
| `CACHE_TTL_SECONDS` | `600` | In-memory cache lifetime |
| `CACHE_MAXSIZE` | `256` | Maximum cached entries |
| `RATE_LIMIT` | `60/minute` | Per-client default rate limit |

Example `.env`:

```dotenv
APP_NAME=Weather Insights API
APP_VERSION=0.1.0
LOG_LEVEL=INFO
HTTP_TIMEOUT_SECONDS=5
HTTP_MAX_RETRIES=3
CACHE_TTL_SECONDS=600
CACHE_MAXSIZE=256
RATE_LIMIT=60/minute
```

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service health and version |
| GET | `/geocode?city=London` | Resolve a city to coordinates |
| GET | `/weather?city=London&days=3` | Current weather and 1–7 day forecast |
| GET | `/insights?city=London` | Comfort, air quality, rain, temperature trend, and recommendation |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc |

### Example requests

```bash
curl "http://127.0.0.1:8000/health"
curl "http://127.0.0.1:8000/geocode?city=Islamabad"
curl "http://127.0.0.1:8000/weather?city=Islamabad&days=3"
curl "http://127.0.0.1:8000/insights?city=Islamabad"
```

## Run tests and quality checks

Install development dependencies:

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
ruff format --check .
```

## Data provider

Weather, geocoding, and air-quality data are provided by [Open-Meteo](https://open-meteo.com/). Availability and upstream response times are outside this service's control.

## License

No license file is currently included. Add a license before redistributing this project.
