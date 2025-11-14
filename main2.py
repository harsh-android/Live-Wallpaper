import os
import sys
import time
import requests
from datetime import datetime
from astral import LocationInfo
from astral.sun import sun
from astral.moon import moon_position
from PIL import Image, ImageDraw, ImageFont
import ctypes
import platform

# CONFIG
API_KEY = "e791b9a1a3314f03b9994041252710"
CITY = "Surat"
UPDATE_INTERVAL = 300
ASSET_DIR = "assets"
OUTPUT_DIR = "output"
OUTPUT_WALL = os.path.join(OUTPUT_DIR, "current_wallpaper.png")
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FONT_PATH = os.path.join(ASSET_DIR, "fonts", "SegoeUI.ttf")

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# Map WeatherAPI condition codes/text to local wallpapers
def choose_base_image(condition_text, is_day):
    condition_text = condition_text.lower()
    if "thunder" in condition_text and "rain" in condition_text:
        return os.path.join(ASSET_DIR, "base", "thunder_rain.png")
    elif "thunder" in condition_text:
        return os.path.join(ASSET_DIR, "base", "thunder_dry.png")
    elif "snow" in condition_text:
        return os.path.join(ASSET_DIR, "base", "snow_light.png")
    elif "rain" in condition_text:
        # Could check intensity for light/medium/heavy
        return os.path.join(ASSET_DIR, "base", "rain_light.png")
    elif "mist" in condition_text:
        return os.path.join(ASSET_DIR, "base", "mist.png")
    elif "fog" in condition_text or "haze" in condition_text:
        return os.path.join(ASSET_DIR, "base", "fog.png")
    elif "cloud" in condition_text:
        return os.path.join(ASSET_DIR, "base", "cloudy.png")
    else:
        return os.path.join(ASSET_DIR, "base", "clear_day.png" if is_day else "clear_night.png")

def fetch_weather():
    url = f"https://api.weatherapi.com/v1/current.json?key={API_KEY}&q={CITY}&aqi=no"
    r = requests.get(url)
    r.raise_for_status()
    return r.json()

def calculate_sun_moon(lat, lon):
    city = LocationInfo("", "", "UTC", lat, lon)
    now = datetime.now()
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
    except:
        pass

    # Overlay moon
    try:
        moon_icon = Image.open(os.path.join(ASSET_DIR, "overlays", "moon.png")).convert("RGBA")
        moon_x = int(SCREEN_WIDTH * (moon_pos.azimuth / 360.0))
        moon_y = int(SCREEN_HEIGHT * (1 - moon_pos.altitude / 90.0))
        base.paste(moon_icon, (moon_x, moon_y), moon_icon)
    except:
        pass

    # Draw temperature + condition
    temp_text = f"{round(weather_data['current']['temp_c'])}°C"
    cond_text = weather_data['current']['condition']['text']
    now_str = datetime.now().strftime("%d %b %Y %H:%M")

    try:
        font_large = ImageFont.truetype(FONT_PATH, 64) if FONT_PATH else ImageFont.load_default()
        font_small = ImageFont.truetype(FONT_PATH, 28) if FONT_PATH else ImageFont.load_default()
    except:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()

    padding = 30
    rect_w, rect_h = 420, 140
    rect_x, rect_y = SCREEN_WIDTH - rect_w - padding, SCREEN_HEIGHT - rect_h - padding
    overlay = Image.new("RGBA", (rect_w, rect_h), (0,0,0,120))
    base.paste(overlay, (rect_x, rect_y), overlay)

    draw.text((rect_x + 20, rect_y + 10), temp_text, font=font_large, fill=(255,255,255,255))
    draw.text((rect_x + 20, rect_y + 70), cond_text, font=font_small, fill=(255,255,255,230))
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
    print(f"Live weather wallpaper for {CITY} starting...")
    while True:
        try:
            w = fetch_weather()
            lat = w['location']['lat']
            lon = w['location']['lon']
            is_day = w['current']['is_day'] == 1
            cond_text = w['current']['condition']['text']

            base_img = choose_base_image(cond_text, is_day)
            sun_pos, moon_pos = calculate_sun_moon(lat, lon)
            compose_wallpaper(base_img, w, sun_pos, moon_pos, f"{w['location']['name']}, {w['location']['region']}")
            set_wallpaper(OUTPUT_WALL)

            print(f"[{datetime.now().strftime('%H:%M:%S')}] Updated wallpaper: {cond_text}")
        except Exception as e:
            print("Error:", e)
        time.sleep(UPDATE_INTERVAL)

if __name__ == "__main__":
    main_loop()
