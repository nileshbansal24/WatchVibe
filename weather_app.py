import os
import sys
from datetime import datetime
from urllib.parse import quote

import requests

API_KEY = os.getenv("OPENWEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5"
TIMEOUT = 10
SESSION = requests.Session()


class WeatherError(Exception):
    """Error returned by the weather service."""


def fetch(endpoint, params):
    """Request data from OpenWeatherMap and return the parsed JSON."""
    if not API_KEY:
        raise WeatherError(
            "API key not found. Set the OPENWEATHER_API_KEY environment variable."
        )

    params["appid"] = API_KEY

    try:
        response = SESSION.get(
            f"{BASE_URL}/{endpoint}",
            params=params,
            timeout=TIMEOUT,
        )
    except requests.exceptions.Timeout as exc:
        raise WeatherError("The request timed out. Please try again.") from exc
    except requests.exceptions.ConnectionError as exc:
        raise WeatherError("Could not connect. Check your internet connection.") from exc
    except requests.exceptions.RequestException as exc:
        raise WeatherError(f"Request failed: {exc}") from exc

    if response.status_code == 401:
        raise WeatherError("Invalid API key. Check your key and try again.")
    if response.status_code == 404:
        raise WeatherError("City not found. Check the spelling and try again.")
    if response.status_code == 429:
        raise WeatherError("API request limit reached. Please try again later.")

    try:
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as exc:
        raise WeatherError(f"Weather service returned an error: {response.status_code}") from exc
    except ValueError as exc:
        raise WeatherError("The weather service returned an invalid response.") from exc


def get_current_weather(city):
    return fetch(
        "weather",
        {
            "q": city,
            "units": "metric",
        },
    )


def get_forecast(city):
    return fetch(
        "forecast",
        {
            "q": city,
            "units": "metric",
        },
    )


def display_current(data):
    location = f"{data['name']}, {data['sys']['country']}"
    condition = data["weather"][0]["description"].capitalize()
    main = data["main"]
    wind = data.get("wind", {})

    print(f"\nWeather in {location}")
    print("-" * 40)
    print(f"Condition:   {condition}")
    print(f"Temperature: {main['temp']:.1f} °C")
    print(f"Feels like:  {main['feels_like']:.1f} °C")
    print(f"Min / max:   {main['temp_min']:.1f} °C / {main['temp_max']:.1f} °C")
    print(f"Humidity:    {main['humidity']}%")
    print(f"Wind speed:  {wind.get('speed', 'N/A')} m/s")


def display_forecast(data):
    """Show one forecast entry per day, around midday."""
    daily = {}

    for item in data.get("list", []):
        timestamp = item["dt"]
        day = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d")
        hour = datetime.fromtimestamp(timestamp).hour

        # Prefer the entry closest to noon for each day.
        if day not in daily or abs(hour - 12) < abs(
            datetime.fromtimestamp(daily[day]["dt"]).hour - 12
        ):
            daily[day] = item

    print("\n5-day forecast")
    print("-" * 58)
    print(f"{'Date':<14} {'Condition':<20} {'Temp':>10} {'Humidity':>10}")

    for day, item in list(daily.items())[:5]:
        date = datetime.strptime(day, "%Y-%m-%d").strftime("%a, %d %b")
        condition = item["weather"][0]["description"].capitalize()
        temp = item["main"]["temp"]
        humidity = item["main"]["humidity"]
        print(f"{date:<14} {condition:<20} {temp:>7.1f} °C {humidity:>7}%")


def main():
    print("Weather App — type 'quit' to exit.")

    while True:
        city = input("\nEnter a city (optionally include a country code, e.g. Pune,IN): ").strip()

        if city.lower() in {"quit", "exit"}:
            print("Goodbye!")
            break
        if not city:
            print("Please enter a city name.")
            continue

        try:
            current = get_current_weather(city)
            display_current(current)

            forecast = get_forecast(city)
            display_forecast(forecast)
        except WeatherError as error:
            print(f"\nError: {error}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
        sys.exit(0)
