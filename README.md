"""
Live Weather-Based Desktop Wallpaper (Windows) — Python + PyQt5


Features:
- Animated wallpaper window embedded behind desktop icons (WorkerW technique)
- Weather-driven scenes using OpenWeatherMap One Call API
- Sun/Moon approximate position (visual placement)
- Animated clouds, rain, snow, fog, lightning
- Auto updates weather periodically


Requirements:
- Windows 10/11
- Python 3.10+
- pip install -r requirements.txt


Files in this project:
- main.py (entrypoint)
- wallpaper_engine.py (window hosting / WorkerW attach)
- weather.py (OpenWeatherMap fetch + parsing)
- scene_renderer.py (PyQt5 QWindow rendering and animation)
- config.json (your API key + coords + intervals)
- assets/ (place the required PNG/JPG assets here)


How to run:
1. Install dependencies: `pip install -r requirements.txt`
2. Edit `config.json` and put your OpenWeatherMap API key, latitude, longitude.
3. Run `python main.py`
4. To autostart on login, create a scheduled task or put a shortcut to pythonw.exe with arguments
into your Windows Startup folder.


Notes and limitations:
- This uses a simplified solar position approximation for visual placement only.
- For production and performance improvements, move rendering to a GPU-backed renderer (e.g., PyOpenGL).
- Keep weather update interval sensible (e.g., 300 seconds) to avoid hitting API rate limits.
"""