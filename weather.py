import requests
import math
import time


class WeatherClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = 'https://api.openweathermap.org/data/2.5/weather'


    def get_current(self, lat, lon):
        params = {
            'lat': lat,
            'lon': lon,
            'exclude': 'minutely,hourly,alerts',
            'units': 'metric',
            'appid': self.api_key
        }
        r = requests.get(self.base_url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        # Parse useful fields
        current = data.get('current', {})
        weather = current.get('weather', [{}])[0]
        cloud = current.get('clouds', 0)
        rain = current.get('rain', {}).get('1h', 0) if 'rain' in current else 0
        snow = current.get('snow', {}).get('1h', 0) if 'snow' in current else 0
        sunrise = current.get('sunrise')
        sunset = current.get('sunset')
        dt = current.get('dt')


        is_day = True
        if sunrise and sunset and dt:
            is_day = (dt >= sunrise and dt <= sunset)


        # Simplified thunder check
        weather_id = weather.get('id', 0)
        is_thunder = 200 <= weather_id < 300


        return {
            'clouds': cloud,
            'rain': rain,
            'snow': snow,
            'is_rain': rain > 0,
            'is_snow': snow > 0,
            'is_thunder': is_thunder,
            'is_day': is_day,
            'weather_id': weather_id,
            'dt': dt,
            'sunrise': sunrise,
            'sunset': sunset
        }