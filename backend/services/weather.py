from typing import Any, Dict
import httpx

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

FALLBACK_CITIES: Dict[str, Dict[str, Any]] = {
    "lucknow": {"city": "Lucknow", "min_c": 11.0, "max_c": 21.0, "rain_prob": 5, "source": "fallback"},
    "delhi": {"city": "Delhi", "min_c": 9.0, "max_c": 19.0, "rain_prob": 10, "source": "fallback"},
    "varanasi": {"city": "Varanasi", "min_c": 12.0, "max_c": 22.0, "rain_prob": 5, "source": "fallback"},
    "kanpur": {"city": "Kanpur", "min_c": 11.0, "max_c": 20.0, "rain_prob": 5, "source": "fallback"},
    "bengaluru": {"city": "Bengaluru", "min_c": 16.0, "max_c": 28.0, "rain_prob": 15, "source": "fallback"},
    "bangalore": {"city": "Bengaluru", "min_c": 16.0, "max_c": 28.0, "rain_prob": 15, "source": "fallback"},
    "mumbai": {"city": "Mumbai", "min_c": 21.0, "max_c": 31.0, "rain_prob": 5, "source": "fallback"},
    "shimla": {"city": "Shimla", "min_c": 3.0, "max_c": 11.0, "rain_prob": 20, "source": "fallback"},
    "manali": {"city": "Manali", "min_c": 1.0, "max_c": 9.0, "rain_prob": 25, "source": "fallback"},
    "jaipur": {"city": "Jaipur", "min_c": 10.0, "max_c": 23.0, "rain_prob": 5, "source": "fallback"},
}


async def fetch_city_weather(city: str, days: int = 3) -> Dict[str, Any]:
    key = city.strip().lower()
    forecast_days = max(1, min(int(days), 7))
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            geo = await client.get(GEO_URL, params={"name": city, "count": 1, "language": "en"})
            geo.raise_for_status()
            results = geo.json().get("results") or []
            if not results:
                raise ValueError(f"City not found: {city}")
            place = results[0]
            lat, lon = place["latitude"], place["longitude"]
            resolved_name = place.get("name", city.title())

            fc = await client.get(
                FORECAST_URL,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                    "forecast_days": forecast_days,
                    "timezone": "auto",
                },
            )
            fc.raise_for_status()
            daily = fc.json().get("daily", {})
            mins = daily.get("temperature_2m_min") or [15.0]
            maxs = daily.get("temperature_2m_max") or [25.0]
            rains = daily.get("precipitation_probability_max") or [0]
            return {
                "city": resolved_name,
                "min_c": round(min(mins), 1),
                "max_c": round(max(maxs), 1),
                "avg_c": round((min(mins) + max(maxs)) / 2, 1),
                "rain_prob": int(max(rains)),
                "source": "open-meteo",
            }
    except Exception:
        base = FALLBACK_CITIES.get(key, {"city": city.title(), "min_c": 14.0, "max_c": 24.0, "rain_prob": 10, "source": "fallback"})
        base = dict(base)
        base["avg_c"] = round((base["min_c"] + base["max_c"]) / 2, 1)
        return base
