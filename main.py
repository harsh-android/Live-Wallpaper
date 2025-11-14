import sys
import json
import os
from PyQt5.QtWidgets import QApplication
from wallpaper_engine import WallpaperEngine
from weather import WeatherClient


CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')




def load_config():
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)




def main():
    config = load_config()
    api_key = config.get('openweathermap_api_key')
    lat = config.get('latitude')
    lon = config.get('longitude')
    interval = config.get('update_interval_seconds', 600)


    if not api_key or api_key == 'YOUR_API_KEY_HERE':
        print('Please configure your OpenWeatherMap API key in config.json')
        return


    app = QApplication(sys.argv)


    weather_client = WeatherClient(api_key)
    engine = WallpaperEngine(weather_client, lat, lon, interval)
    engine.start()


    sys.exit(app.exec_())




if __name__ == '__main__':
    main()