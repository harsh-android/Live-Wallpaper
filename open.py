# main.py
import os
import sys
import time
import requests
from datetime import datetime, timezone
from astral import LocationInfo
from astral.sun import sun
from astral.moon import moon_position
from PIL import Image, ImageDraw, ImageFont
import ctypes
import platform

# ========== CONFIG ==========
OPENWEATHER_API_KEY = "9cb92991d55fc44fe48ef37eaa167bb9"  # <-- Put your OpenWeatherMap key here
UPDATE_INTERVAL = 300  # seconds
ASSET_DIR = "assets"
OUTPUT_DIR = "output"
OUTPUT_WALL = os.path.join(OUTPUT_DIR, "current_wallpaper.png")
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FALLBACK_LOCATION = (25.2048, 55.2708)  # Dubai default
FONT_PATH = os.path.join(ASSET_DIR, "fonts", "SegoeUI.ttf")
# ============================

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def get_location():
    try:
        r = requests.get("https://ipinfo.io/json", timeout=6)
        data = r.json()
        if "loc" in data:
            lat, lon = map(float, data["loc"].split(","))
            city = data.get("city", "")
            region = data.get("region", "")
            country = data.get("country", "")
            return lat, lon, city, region, country
    except Exception as e:
        print("Geo-location failed:", e)
    # fallback
    lat, lon = FALLBACK_LOCATION
    return lat, lon, "", "", ""

def fetch_weather(lat, lon):
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric"
    r = requests.get(url, timeout=8)
    r.raise_for_status()
    return r.json()

def is_night(now_ts, sunrise_ts, sunset_ts):
    return not (sunrise_ts <= now_ts < sunset_ts)

def choose_base_image(weather_id, night_flag):
    # map weather id → base image
    if 200 <= weather_id < 300:
        return os.path.join(ASSET_DIR, "base", "thunder_rain.png")
    elif 300 <= weather_id < 400 or 500 <= weather_id < 505:
        return os.path.join(ASSET_DIR, "base", "rain_light.png")
    elif 505 <= weather_id < 512:
        return os.path.join(ASSET_DIR, "base", "rain_medium.png")
    elif 512 <= weather_id < 600:
        return os.path.join(ASSET_DIR, "base", "rain_heavy.png")
    elif 600 <= weather_id < 603:
        return os.path.join(ASSET_DIR, "base", "snow_light.png")
    elif 700 <= weather_id < 800:
        return os.path.join(ASSET_DIR, "base", "fog.png")
    elif weather_id == 800:
        return os.path.join(ASSET_DIR, "base", "clear_night.png" if night_flag else "clear_day.png")
    elif 801 <= weather_id < 900:
        return os.path.join(ASSET_DIR, "base", "cloudy.png")
    else:
        return os.path.join(ASSET_DIR, "base", "midnight.png")

def calculate_sun_moon(lat, lon):
    city = LocationInfo("", "", "UTC", lat, lon)
    now = datetime.now(timezone.utc)
    s = sun(city.observer, date=now)
    moon = moon_position(city.observer, now)
    return s, moon

def compose_wallpaper(base_img_path, weather_data, sun_pos, moon_pos, location_name=""):
    base = Image.open(base_img_path).convert("RGBA")
    base = base.resize((SCREEN_WIDTH, SCREEN_HEIGHT), Image.LANCZOS)
    draw = ImageDraw.Draw(base)

    # Overlay sun
    try:
        sun_icon = Image.open(os.path.join(ASSET_DIR, "overlays", "sun.png")).convert("RGBA")
        sun_x = int(SCREEN_WIDTH * (sun_pos.azimuth / 360.0))
        sun_y = int(SCREEN_HEIGHT * (1 - sun_pos.altitude / 90.0))
        base.paste(sun_icon, (sun_x, sun_y), sun_icon)
    except Exception:
        pass

    # Overlay moon
    try:
        moon_icon = Image.open(os.path.join(ASSET_DIR, "overlays", "moon.png")).convert("RGBA")
        moon_x = int(SCREEN_WIDTH * (moon_pos.azimuth / 360.0))
        moon_y = int(SCREEN_HEIGHT * (1 - moon_pos.altitude / 90.0))
        base.paste(moon_icon, (moon_x, moon_y), moon_icon)
    except Exception:
        pass

    # Temperature + description
    temp_text = f"{round(weather_data['main']['temp'])}°C"
    cond_text = weather_data['weather'][0]['description'].capitalize()
    now_str = datetime.now().strftime("%d %b %Y %H:%M")

    try:
        font_large = ImageFont.truetype(FONT_PATH, 64) if FONT_PATH else ImageFont.load_default()
        font_small = ImageFont.truetype(FONT_PATH, 28) if FONT_PATH else ImageFont.load_default()
    except Exception:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()

    padding = 30
    rect_w, rect_h = 420, 140
    rect_x, rect_y = SCREEN_WIDTH - rect_w - padding, SCREEN_HEIGHT - rect_h - padding
    overlay = Image.new("RGBA", (rect_w, rect_h), (0,0,0,120))
    base.paste(overlay, (rect_x, rect_y), overlay)

    draw.text((rect_x + 20, rect_y + 10), temp_text, font=font_large, fill=(255,255,255,255))
    draw.text((rect_x + 20, rect_y + 70), cond_text, font=font_small, fill=(255,255,255,230))

    if location_name:
        draw.text((20, 20), location_name, font=font_small, fill=(255,255,255,200))
    draw.text((20, SCREEN_HEIGHT - 40), now_str, font=font_small, fill=(255,255,255,180))

    base.convert("RGB").save(OUTPUT_WALL, quality=95)
    return OUTPUT_WALL

def set_wallpaper(filepath):
    system = platform.system()
    if system == "Windows":
        abs_path = os.path.abspath(filepath)
        ctypes.windll.user32.SystemParametersInfoW(20, 0, abs_path, 3)
        return True
    else:
        print("Currently only Windows wallpaper set is implemented.")
        return False

def main_loop():
    if OPENWEATHER_API_KEY == "":
        print("Please set your OpenWeatherMap API key in main.py")
        sys.exit(1)

    lat, lon, city, region, country = get_location()
    location_name = f"{city}, {region}, {country}" if city else f"{lat},{lon}"
    print(f"Using location: {location_name}")

    while True:
        try:
            w = fetch_weather(lat, lon)
            now_ts = int(datetime.now(timezone.utc).timestamp())
            sunrise_ts = w["sys"]["sunrise"]
            sunset_ts = w["sys"]["sunset"]
            night = is_night(now_ts, sunrise_ts, sunset_ts)
            weather_id = w["weather"][0]["id"]

            base_img = choose_base_image(weather_id, night)
            sun_pos, moon_pos = calculate_sun_moon(lat, lon)
            compose_wallpaper(base_img, w, sun_pos, moon_pos, location_name)
            set_wallpaper(OUTPUT_WALL)

            print(f"[{datetime.now().strftime('%H:%M:%S')}] Updated wallpaper: {base_img}")

        except Exception as e:
            print("Error:", e)

        time.sleep(UPDATE_INTERVAL)

if __name__ == "__main__":
    main_loop()
