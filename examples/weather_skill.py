"""Example: Weather skill that fetches forecasts via Open-Meteo (free, no API key).

Demonstrates the full skill lifecycle:
1. Routing triggers match "weather", "forecast", "temperature"
2. Regex extracts the location from the message
3. execute() geocodes the location and fetches the forecast
4. Returns a user-friendly message via SkillResult
"""

from __future__ import annotations

import json
from typing import Any
from urllib.request import urlopen, Request

from skills.base import Skill, SkillResult


class WeatherSkill(Skill):
    name = "weather"
    description = "Get current weather and forecasts for any location"
    triggers = ["weather", "forecast", "temperature", "rain", "sunny"]
    requires_tier = "free"

    async def execute(
        self, params: dict[str, Any], user_context: dict[str, Any], db: Any = None,
    ) -> SkillResult:
        location = params.get("location", "").strip()
        if not location:
            return SkillResult(
                success=False,
                message="Where do you want the weather for? Just say something like 'weather in Austin'.",
            )

        coords = self._geocode(location)
        if not coords:
            return SkillResult(
                success=False,
                message=f"Couldn't find '{location}'. Try a city name like 'San Francisco' or 'Tokyo'.",
            )

        lat, lon, display_name = coords
        weather = self._fetch_weather(lat, lon)
        if not weather:
            return SkillResult(success=False, message="Weather service is down. Try again in a minute.")

        temp_f = weather["current"]["temperature_2m"] * 9 / 5 + 32
        wind_mph = weather["current"]["wind_speed_10m"] * 0.621371

        msg = (
            f"📍 {display_name}\n"
            f"🌡 {temp_f:.0f}°F ({weather['current']['temperature_2m']:.0f}°C)\n"
            f"💨 Wind: {wind_mph:.0f} mph\n"
        )

        return SkillResult(
            success=True,
            message=msg,
            action_type="weather_check",
            metadata={"location": display_name, "temp_f": round(temp_f, 1)},
        )

    def _geocode(self, location: str) -> tuple[float, float, str] | None:
        url = f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1"
        try:
            req = Request(url, headers={"User-Agent": "aiOS-Skills/1.0"})
            with urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read())
            results = data.get("results", [])
            if not results:
                return None
            r = results[0]
            return r["latitude"], r["longitude"], r.get("name", location)
        except Exception:
            return None

    def _fetch_weather(self, lat: float, lon: float) -> dict | None:
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,wind_speed_10m"
        )
        try:
            req = Request(url, headers={"User-Agent": "aiOS-Skills/1.0"})
            with urlopen(req, timeout=5) as resp:
                return json.loads(resp.read())
        except Exception:
            return None
