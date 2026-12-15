# Weather Insights API

A production-minded FastAPI service for current weather, multi-day forecasts, air-quality measurements, and computed recommendations using the free [Open-Meteo APIs](https://open-meteo.com/). No API key is required.

## Features

- City geocoding and current conditions with 1–7 day forecasts
- Air-quality summaries (PM2.5, PM10, and category)
- Comfort, 24-hour rain, and seven-day temperature-trend insights
- Responsive browser dashboard with city search, forecast cards, and temperature chart
- Async HTTP requests, bounded retries, request timeouts, and in-memory TTL caching
- Rate limiting, structured logging, and interactive OpenAPI documentation

## Run locally

```bash
git clone https://github.com/didar-ali-deed/weather-insights-api.git
cd weather-insights-api
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open the dashboard at **http://127.0.0.1:8000/dashboard**. The API documentation is at http://127.0.0.1:8000/docs.

## Dashboard

The dashboard is served directly by FastAPI and calls the same-origin API endpoints. It includes:

- Search for a city and select a 3-, 5-, or 7-day forecast
- Current temperature, feels-like temperature, humidity, wind, and precipitation
- Daily forecast cards and a high/low temperature chart
- Air-quality category, PM2.5, PM10, thermal comfort, rain probability, and trend summaries
- Responsive layout for desktop and mobile screens

## Configuration

Settings can be supplied as environment variables or in a root-level `.env` file.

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

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/dashboard` | Interactive weather dashboard |
| GET | `/health` | Service health and version |
| GET | `/geocode?city=Islamabad` | Resolve a city to coordinates |
| GET | `/weather?city=Islamabad&days=3` | Current weather and 1–7 day forecast |
| GET | `/insights?city=Islamabad` | Comfort, air quality, rain, trend, and recommendation |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc |

## Tests and quality checks

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
ruff format --check .
```

## Data provider and limitations

Weather, geocoding, and air-quality data are provided by [Open-Meteo](https://open-meteo.com/). Availability and upstream response times are outside this service's control. The cache is in-memory and is not shared between multiple application workers.

## License

No license file is currently included. Add a license before redistributing this project.