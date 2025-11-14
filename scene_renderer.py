import os
import math
import random
import time
from PyQt5.QtGui import QPainter, QColor, QPixmap, QBrush
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtCore import QTimer, QRectF, Qt
from PyQt5.QtWidgets import QOpenGLWidget, QWidget
from PyQt5.QtGui import QImage
from PyQt5.QtGui import QWindow

ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')


def load_asset(name, fallback=None):
    path = os.path.join(ASSETS_DIR, name)
    if os.path.exists(path):
        return QPixmap(path)
    if fallback:
        fpath = os.path.join(ASSETS_DIR, fallback)
        if os.path.exists(fpath):
            return QPixmap(fpath)
    return QPixmap()


class Particle:
    def __init__(self, x, y, vx, vy, size, life=1.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.life = life


class SceneRenderer(QWindow):
    def __init__(self, weather_client, lat, lon):
        super().__init__()
        self.weather_client = weather_client
        self.lat = lat
        self.lon = lon
        self.setSurfaceType(QWindow.OpenGLSurface)

        # Load assets
        self.bg_day = load_asset('day.png')
        self.bg_night = load_asset('night.png')
        self.sun = load_asset('sun.png')
        self.moon = load_asset('moon.png')
        self.cloud = load_asset('cloud.png')

        # state
        self.current_weather = None
        self.last_update = 0

        # particles
        self.rain_particles = []
        self.snow_particles = []
        self.cloud_positions = []

        # timers
        self.frame_timer = QTimer()
        self.frame_timer.timeout.connect(self.update_frame)
        self.frame_timer.start(33)  # ~30 FPS

        # request first weather
        self.request_weather_update()

        # lightning
        self.lightning_alpha = 0.0
        self.next_lightning = time.time() + 9999

    def request_weather_update(self):
        try:
            data = self.weather_client.get_current(self.lat, self.lon)
            self.apply_weather_data(data)
            self.last_update = time.time()
        except Exception as e:
            print('Weather update failed:', e)

    def apply_weather_data(self, data):
        self.current_weather = data
        # Setup clouds
        cloud_count = max(1, int(data['clouds'] // 15))
        self.cloud_positions = []
        w = self.width() or QGuiApplication.primaryScreen().size().width()
        h = self.height() or QGuiApplication.primaryScreen().size().height()
        for i in range(cloud_count):
            x = random.uniform(0, w)
            y = random.uniform(0, h * 0.5)
            speed = random.uniform(5, 30)
            self.cloud_positions.append({'x': x, 'y': y, 'speed': speed})

        # Setup precipitation
        self.rain_particles.clear()
        self.snow_particles.clear()
        if data['is_rain']:
            drops = 120 if data['rain'] > 2 else 50
            for _ in range(drops):
                x = random.uniform(0, w)
                y = random.uniform(-h, 0)
                vx = random.uniform(-20, 20)
                vy = random.uniform(400, 800)
                size = random.uniform(1, 2)
                self.rain_particles.append(Particle(x, y, vx, vy, size))
        if data['is_snow']:
            flakes = 80
            for _ in range(flakes):
                x = random.uniform(0, w)
                y = random.uniform(-h, 0)
                vx = random.uniform(-20, 20)
                vy = random.uniform(30, 80)
                size = random.uniform(2, 6)
                self.snow_particles.append(Particle(x, y, vx, vy, size))

        if data['is_thunder']:
            self.next_lightning = time.time() + random.uniform(2, 10)
        else:
            self.next_lightning = time.time() + 9999

    def update_frame(self):
        # update particles
        dt = 0.033
        w = self.width() or QGuiApplication.primaryScreen().size().width()
        h = self.height() or QGuiApplication.primaryScreen().size().height()

        for p in self.rain_particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt * 0.1
            if p.y > h:
                p.y = random.uniform(-h, 0)
                p.x = random.uniform(0, w)

        for p in self.snow_particles:
            p.x += p.vx * dt * 0.1
            p.y += p.vy * dt
            if p.y > h:
                p.y = random.uniform(-h, 0)
                p.x = random.uniform(0, w)

        # clouds
        for c in self.cloud_positions:
            c['x'] -= c['speed'] * dt
            if c['x'] < -400:
                c['x'] = w + random.uniform(0, 200)
                c['y'] = random.uniform(0, h * 0.5)

        # lightning check
        if time.time() >= self.next_lightning:
            self.lightning_alpha = 1.0
            self.next_lightning = time.time() + random.uniform(3, 12)
        self.lightning_alpha = max(0.0, self.lightning_alpha - dt * 6.0)

        self.requestUpdate()

    def requestUpdate(self):
        # trigger repaint
        super().requestUpdate()

    def paintEvent(self, event=None):
        # Using beginNativePainting is possible; we use QPainter
        painter = QPainter(self)
        w = self.width()
        h = self.height()

        # background
        is_day = True
        if self.current_weather:
            is_day = self.current_weather.get('is_day', True)

        bg = self.bg_day if is_day else self.bg_night
        if not bg.isNull():
            painter.drawPixmap(0, 0, w, h, bg)
        else:
            # fallback gradient
            grad = QBrush(QColor(120, 180, 255) if is_day else QColor(10, 10, 40))
            painter.fillRect(0, 0, w, h, grad)

        # sun/moon position (approx)
        cx, cy = self._compute_celestial_position(is_day)
        if is_day and not self.sun.isNull():
            painter.setOpacity(0.95)
            painter.drawPixmap(int(cx - 80), int(cy - 80), 160, 160, self.sun)
        elif not is_day and not self.moon.isNull():
            painter.setOpacity(0.95)
            painter.drawPixmap(int(cx - 60), int(cy - 60), 120, 120, self.moon)

        painter.setOpacity(1.0)

        # clouds
        painter.setOpacity(0.85)
        for c in self.cloud_positions:
            if not self.cloud.isNull():
                painter.drawPixmap(int(c['x']), int(c['y']), 600, 240, self.cloud)
        painter.setOpacity(1.0)

        # precipitation
        if self.current_weather and self.current_weather.get('is_rain'):
            painter.setPen(QColor(180, 200, 255))
            for p in self.rain_particles:
                painter.drawLine(int(p.x), int(p.y), int(p.x + p.vx * 0.02), int(p.y + 10))
        if self.current_weather and self.current_weather.get('is_snow'):
            painter.setPen(QColor(255, 255, 255))
            for p in self.snow_particles:
                painter.setBrush(QBrush(QColor(255, 255, 255)))
                painter.drawEllipse(int(p.x), int(p.y), int(p.size), int(p.size))

        # fog overlay
        if self.current_weather and self.current_weather.get('clouds', 0) > 80 and not self.current_weather.get('is_rain'):
            painter.fillRect(0, int(h * 0.6), w, int(h * 0.4), QColor(230, 230, 230, 120))

        # lightning flash
        if self.lightning_alpha > 0.01:
            painter.fillRect(0, 0, w, h, QColor(255, 255, 255, int(255 * self.lightning_alpha)))

        # clock overlay (optional) - big centered time
        painter.setPen(QColor(255, 255, 255, 220))
        painter.setFont(painter.font())
        time_text = time.strftime('%H:%M')
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(time_text)
        th = fm.height()
        painter.drawText((w - tw) / 2, (h + th) / 2, time_text)

        painter.end()

    def _compute_celestial_position(self, is_day):
        # Simplified: place along an arc from left (sunrise) to right (sunset) based on local time
        # Use sunrise/sunset timestamps if available
        w = self.width() or QGuiApplication.primaryScreen().size().width()
        h = self.height() or QGuiApplication.primaryScreen().size().height()
        now = time.time()
        sunrise = self.current_weather.get('sunrise') if self.current_weather else None
        sunset = self.current_weather.get('sunset') if self.current_weather else None
        if sunrise and sunset and sunrise < sunset:
            fraction = (now - sunrise) / (sunset - sunrise)
            fraction = max(0.0, min(1.0, fraction))
            x = fraction * w
            # arc height
            y = h * (0.2 + (1 - math.sin(fraction * math.pi)) * 0.3)
            return x, y
        # fallback: time-of-day mapping
        t = time.localtime()
        secs = t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec
        fraction = (secs % 86400) / 86400.0
        x = fraction * w
        y = h * 0.25 if is_day else h * 0.15
        return x, y


# assets/ (place these files inside /assets folder)
# - day.png (background daytime landscape)
# - night.png (background night landscape)
# - sun.png
# - moon.png
# - cloud.png

# End of code files
