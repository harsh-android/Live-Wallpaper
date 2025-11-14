import ctypes
import time
import os
from PyQt5.QtGui import QWindow
from PyQt5.QtCore import QTimer, Qt
from scene_renderer import SceneRenderer
import win32gui
import win32con
import win32process
import win32api




class WallpaperEngine:
    def __init__(self, weather_client, lat, lon, update_interval_seconds=600):
        self.weather_client = weather_client
        self.lat = lat
        self.lon = lon
        self.update_interval_seconds = update_interval_seconds
        self.renderer = None
        self.update_timer = None


    def _create_window(self):
    # SceneRenderer is a QWindow-based renderer
        self.renderer = SceneRenderer(self.weather_client, self.lat, self.lon)
        self.renderer.setTitle('LiveWallpaper')
        self.renderer.setFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint)
        self.renderer.resize(self.renderer.screen().size())
        self.renderer.show()


    # Attach to desktop WorkerW
        self._attach_to_workerw(self.renderer.winId())


    def _attach_to_workerw(self, winid):
        # Convert PyQt winId to HWND
        hwnd = int(winid)
        # Find Progman and send message to create WorkerW
        progman = win32gui.FindWindow('Progman', None)
        result = ctypes.c_ulong()
        win32gui.SendMessageTimeout(progman, 0x052C, 0, 0, win32con.SMTO_NORMAL, 1000)


        workerw = 0


        def enum_windows(hwnd_enum, lParam):
            nonlocal workerw
            cls = win32gui.GetClassName(hwnd_enum)
            # We want a WorkerW which does NOT have SHELLDLL_DefView child
            if cls == 'WorkerW':
                child = win32gui.FindWindowEx(hwnd_enum, 0, 'SHELLDLL_DefView', None)
                if child == 0:
                    workerw = hwnd_enum
            return True


        win32gui.EnumWindows(enum_windows, 0)


        if workerw != 0:
            # Reparent our window under workerw
            win32gui.SetParent(hwnd, workerw)
            # Make sure window is bottom-most but visible
            win32gui.SetWindowLong(hwnd, win32con.GWL_STYLE, win32con.WS_VISIBLE)


    def start(self):
        self._create_window()
        # schedule periodic weather updates
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(lambda: self.renderer.request_weather_update())
        self.update_timer.start(self.update_interval_seconds * 1000)