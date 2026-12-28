# Clawd - masaüstünde kendi kendine takılan piksel arkadaş.
# Aşağı fırlat: jetpack | Yüksekten düşür: paraşüt | Çok yukarı fırlat: yamaç paraşütüyle süzülür
# Kendi başına: yürür, koşar, laptopta yazar, çekiç sallar, hokkabazlık yapar, kitap okur,
# kahve içer, düşünür, dans eder, uyur ve emote baloncukları atar.
# Editörde yazarken sana eşlik eder. Bilgisayar boşta kalınca uyur.
# Tek tık: sev  |  Sağ tık: menü
import ctypes
from ctypes import wintypes as wt
from datetime import date, datetime, timedelta
import math
import os
import random
import shutil
import re
import time
import tkinter as tk

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def work_area():
    r = RECT()
    ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0)
    return r.left, r.top, r.right, r.bottom


class MonitorInfo(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("full", RECT), ("work", RECT), ("flags", wt.DWORD)]


def monitors():
    """(whole, usable) rectangles of every screen."""
    found = []

    def one(handle, *_):
        info = MonitorInfo(size=ctypes.sizeof(MonitorInfo))
        if ctypes.windll.user32.GetMonitorInfoW(wt.HMONITOR(handle), ctypes.byref(info)):
            found.append(tuple((r.left, r.top, r.right, r.bottom) for r in (info.full, info.work)))
        return 1
    kind = ctypes.WINFUNCTYPE(ctypes.c_int, wt.HMONITOR, wt.HDC, ctypes.POINTER(RECT), wt.LPARAM)
    ctypes.windll.user32.EnumDisplayMonitors(None, None, kind(one), 0)
    return found


def screens():
    """Usable areas, the main screen first."""
    home, areas = work_area(), [work for _, work in monitors()]
    return [home] + [a for a in areas if a != home] if home in areas else [home]


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def wrap(a):
    return (a + math.pi) % math.tau - math.pi


# ---------------- Windows activity ----------------
SLEEP_AFTER = 90  # seconds since the last Windows input
TYPING_PAUSE = 4.0
EDITORS = {
    "code.exe", "code - insiders.exe", "vscodium.exe", "cursor.exe",
    "windsurf.exe", "antigravity.exe", "devenv.exe", "zed.exe",
    "pycharm64.exe", "idea64.exe", "rider64.exe", "webstorm64.exe",
    "clion64.exe", "studio64.exe", "goland64.exe", "phpstorm64.exe",
    "sublime_text.exe", "notepad++.exe", "arduino ide.exe", "matlab.exe",
    "eclipse.exe", "gvim.exe", "nvim-qt.exe", "thonny.exe",
}


class LastInput(ctypes.Structure):
    _fields_ = [("size", wt.UINT), ("stamp", wt.DWORD)]


class InputDevice(ctypes.Structure):
    _fields_ = [("page", wt.USHORT), ("usage", wt.USHORT),
                ("flags", wt.DWORD), ("target", wt.HWND)]


user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
controls = ctypes.windll.comctl32
user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
kernel32.GetTickCount.restype = wt.DWORD
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.CloseHandle.argtypes = [wt.HANDLE]
SubclassProc = ctypes.WINFUNCTYPE(
    wt.LPARAM, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.WPARAM, wt.WPARAM)
controls.SetWindowSubclass.argtypes = [wt.HWND, SubclassProc, wt.WPARAM, wt.WPARAM]
controls.RemoveWindowSubclass.argtypes = [wt.HWND, SubclassProc, wt.WPARAM]
controls.DefSubclassProc.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
controls.DefSubclassProc.restype = wt.LPARAM


def is_editor(hwnd):
    if not hwnd:
        return False
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        path = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(len(path))
        return bool(kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
                    and os.path.basename(path.value).casefold() in EDITORS)
    finally:
        kernel32.CloseHandle(handle)


def idle_seconds():
    info = LastInput(ctypes.sizeof(LastInput), 0)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    elapsed = (kernel32.GetTickCount() - info.stamp) & 0xffffffff
    return elapsed / 1000 if elapsed < 0x80000000 else 0.0


class Activity:
    """Listen only while an editor is active. Never request the keystroke payload."""
    def __init__(self, root):
        self.focus = None
        self.listening = False
        self.reset()
        self.widget = tk.Frame(root)  # dedicated, unmapped window owned by this app
        self.hwnd = self.widget.winfo_id()
        self.callback = SubclassProc(self._message)
        self.ready = controls.SetWindowSubclass(self.hwnd, self.callback, 1, 0)
        self.widget.bind("<Destroy>", self.close)

    def reset(self):
        self.first = None
        self.until = 0.0

    def keyboard_activity(self, now):
        # Ignore a quick, isolated shortcut. Bridge brief pauses between words.
        if now < self.until:
            self.until = now + TYPING_PAUSE
        elif self.first is None or now - self.first > 1.6:
            self.first = now
        elif now - self.first >= 0.16:
            self.until = now + TYPING_PAUSE

    def _message(self, hwnd, msg, wp, lp, ident, data):
        if msg == 0x00FF and self.listening and self.focus == user32.GetForegroundWindow():
            self.keyboard_activity(time.monotonic())  # WM_INPUT notification only
        return controls.DefSubclassProc(hwnd, msg, wp, lp)

    def listen(self, enabled):
        if enabled == self.listening or not self.ready:
            return
        # Generic desktop keyboard. RIDEV_INPUTSINK to subscribe, RIDEV_REMOVE to stop.
        device = InputDevice(1, 6, 0x100 if enabled else 1, self.hwnd if enabled else None)
        if user32.RegisterRawInputDevices(ctypes.byref(device), 1, ctypes.sizeof(device)):
            self.listening = enabled

    def poll(self, now):
        focus = user32.GetForegroundWindow()
        if self.focus != focus:
            self.reset()
            self.focus = focus
            self.listen(is_editor(focus))
        if idle_seconds() >= SLEEP_AFTER:
            self.reset()
            return "sleep"
        if self.listening and now < self.until:
            return "laptop"
        return None

    def close(self, event):
        self.listen(False)
        if self.ready:
            controls.RemoveWindowSubclass(self.hwnd, self.callback, 1)
            self.ready = False


import json
from pathlib import Path
import sys
import threading
import uuid
import winreg

HOME = Path(os.environ["LOCALAPPDATA"]) / "ClawdDesktop"
PREFS = HOME / "clawd.json"
SIGNAL = HOME / "reaction.txt"
HABER = Path.home() / ".clawd"  # outside AppData: packaged apps get a private copy of that


def personal():
    """Optional kisisel.json next to the save file: {"ad": "Ada", "enlem": 41.0, "boylam": 29.0}"""
    try:
        data = json.loads((HOME / "kisisel.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    name = data.get("ad") or os.environ.get("USERNAME") or "arkadaşım"
    name = str(name).strip()[:14]
    try:
        place = float(data["enlem"]), float(data["boylam"])
    except (KeyError, TypeError, ValueError):
        place = None
    return name[:1].upper() + name[1:], place


AD, KONUM = personal()
RUNKEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUNNAME = "ClawdDesktopPet"
def startup_command():
    script = globals().get("__file__")
    if not script:
        raise OSError("Script path unavailable")
    return f'"{Path(sys.executable).with_name("pythonw.exe")}" "{Path(script).resolve().with_name("Clawd.pyw")}"'

def startup_on():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUNKEY) as key:
            return winreg.QueryValueEx(key, RUNNAME)[0] == startup_command()
    except OSError:
        return False

def startup_change(enable):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUNKEY, 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as key:
        if enable:
            try:
                if winreg.QueryValueEx(key, RUNNAME)[0] != startup_command():
                    raise ValueError("Name in use")
            except FileNotFoundError:
                pass
            winreg.SetValueEx(key, RUNNAME, 0, winreg.REG_SZ, startup_command())
        elif startup_on():
            winreg.DeleteValue(key, RUNNAME)


def battery_low():
    data = (ctypes.c_ubyte * 12)()
    return bool(kernel32.GetSystemPowerStatus(data) and data[0] == 0 and data[2] <= 20)


def weather():
    # Open-Meteo. No device geolocation or account; off until kisisel.json has a location.
    if KONUM is None:
        raise ValueError("no location set")
    from urllib.request import urlopen
    url = f"https://api.open-meteo.com/v1/forecast?latitude={KONUM[0]}&longitude={KONUM[1]}&current=rain,showers,weather_code,temperature_2m"
    with urlopen(url, timeout=6) as r:
        data = json.loads(r.read(32768))["current"]
    code = int(data.get("weather_code", 0))
    rain = (data["rain"] + data["showers"] > 0 or
            code in (51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99))
    return rain, float(data["temperature_2m"]), code


user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.IsIconic.argtypes = [wt.HWND]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsZoomed.argtypes = [wt.HWND]
user32.GetShellWindow.restype = wt.HWND
dwm = ctypes.windll.dwmapi
dwm.DwmGetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]

def bounds(hwnd):
    if not hwnd or user32.IsIconic(hwnd) or not user32.IsWindowVisible(hwnd):
        return None
    name = ctypes.create_unicode_buffer(96)
    user32.GetClassNameW(hwnd, name, 96)
    if name.value in ("WorkerW","Progman","Shell_TrayWnd","Shell_SecondaryTrayWnd","TkTopLevel","Windows.UI.Core.CoreWindow","#32768"):
        return None
    r = RECT()
    if dwm.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r)) != 0:
        if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
    if r.right-r.left < 220 or r.bottom-r.top < 95:
        return None
    return r


user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.GetWindow.restype = wt.HWND
user32.GetTopWindow.argtypes = [wt.HWND]
user32.GetTopWindow.restype = wt.HWND


def top_windows():
    """Visible windows from front to back; handles only, no titles."""
    out, hwnd = [], user32.GetTopWindow(None)
    for _ in range(600):
        if not hwnd:
            break
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            hidden = ctypes.c_int(0)  # other virtual desktops and suspended apps are "cloaked"
            dwm.DwmGetWindowAttribute(wt.HWND(hwnd), 14, ctypes.byref(hidden), 4)
            if not hidden.value:
                out.append(hwnd)
        hwnd = user32.GetWindow(hwnd, 2)
    return out


def fullscreen(hwnd):
    r = bounds(hwnd)
    if not r:
        return False
    if not any(r.left <= x0 + 1 and r.top <= y0 + 1 and r.right >= x1 - 1 and r.bottom >= y1 - 1 and r.left < x1 and r.top < y1 and r.right > x0 and r.bottom > y0
               for (x0, y0, x1, y1), _ in monitors()):
        return False
    if user32.IsZoomed(hwnd) and user32.GetWindowLongW(wt.HWND(hwnd), -16) & 0x00C00000:
        return False
    return True


# Windows Media playback status only, no track names and no audio recording.
# WinRT ABI slots from Windows.Media.Control in the Windows SDK.
def music_worker(owner):
    combase = ctypes.windll.combase
    ptr = ctypes.c_void_p
    ref = ctypes.byref
    def call(obj, slot, *args):
        table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ptr))).contents
        proto = ctypes.WINFUNCTYPE(ctypes.c_long, ptr, *([ptr]*len(args)))
        result = proto(table[slot])(obj, *args)
        if result < 0:
            raise OSError(result)
    def release(obj):
        if obj:
            call(obj, 2)

    def get(obj, slot, kind=ptr):
        result = kind()
        call(obj, slot, ref(result))
        return result

    def manager():
        name = "Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
        cls, factory, op, info = ptr(),ptr(),ptr(),ptr()
        try:
            if combase.WindowsCreateString(ctypes.c_wchar_p(name),len(name),ref(cls)) < 0:
                return None
            iid = uuid.UUID("2050c4ee-11a0-57de-aed7-c97c70338245").bytes_le
            if combase.RoGetActivationFactory(cls, iid, ref(factory)) < 0:
                return None
            op = get(factory,6)
            asyncid = uuid.UUID("00000036-0000-0000-c000-000000000046").bytes_le
            call(op,0,asyncid,ref(info))
            for _ in range(60):
                status = get(info,7,ctypes.c_int).value
                if status == 1:
                    return get(op,8)
                if status != 0 or owner.stop.wait(.05):
                    break
        finally:
            release(info)
            release(op)
            release(factory)
            if cls:
                combase.WindowsDeleteString(cls)

    def playing(mgr):
        session, playback, kind = ptr(),ptr(),ptr()
        try:
            session = get(mgr,6)
            if not session:
                return False
            playback = get(session,9)
            if not playback or get(playback,7,ctypes.c_int).value != 4:
                return False
            kind = get(playback,8)
            # Music = 1, Video = 2. Some apps don't publish a type.
            return not kind or get(kind,6,ctypes.c_int).value != 2
        finally:
            release(kind)
            release(playback)
            release(session)

    if combase.RoInitialize(1) < 0:
        return
    mgr = None
    try:
        while not owner.stop.is_set():
            try:
                if (owner.options["music"] or owner.options.get("v3_osc")) and not owner.hidden:
                    if not mgr:
                        mgr = manager()
                    owner.music_ok = bool(mgr)
                    owner.playing = bool(mgr and playing(mgr))
                else:
                    owner.playing = False
            except (OSError, ValueError):
                release(mgr)
                mgr = None
                owner.music_ok = owner.playing = False
            if owner.stop.wait(3 if mgr else 25):
                break
    finally:
        release(mgr)
        combase.RoUninitialize()



# ---------------- look ----------------
TRANS = "#ff00fe"
P = 6
W, H = 300, 360
CX = W / 2
BODY_Y = H - 90
HW = 6.5 * P  # update_bounds adds one more pixel on each side
FEET = 5.5 * P
TOP = 3.5 * P

CLAY = "#DE886D"
SHADE = "#AF553D"
INK = "#000000"
ROPE = "#604A41"
METAL = "#8C96A3"
METAL_D = "#5E6773"
FIRE_O = "#FF8A3D"
FIRE_Y = "#FFE066"
WOOD = "#9A6A3F"
WOOD_D = "#6E4927"
PAPER = "#FFFDF6"
SMOKE = ["#E4E0DC", "#D3CEC9", "#BDB6B0", "#A39B94"]
CHUTE = (CLAY, "#FFF4E0")
GLIDER = ("#FFC857", "#FF7B7B")

EMOTES = {
    "heart": ("♥", "#E5484D"),
    "note": ("♪", "#6C5CE7"),
    "zzz": ("z", "#5B7DB1"),
    "!": ("!", "#E5484D"),
    "?": ("?", "#D9822B"),
    "sparkle": ("✦", "#F4B400"),
    "dizzy": ("@", "#8A8A8A"),
    "dots": ("…", INK),
    "sun": ("☀", "#F4B400"),
    "star": ("★", "#F4B400"),
    "flower": ("✿", "#E86A9A"),
    "coffee": ("☕", "#8A5A2B"),
    "idea": ("", "#F4B400"),
}

ACTIONS = {
    "laptop":("Laptopta yaz","dots"), "hammer":("Bir şeyler inşa et","star"),
    "juggle":("Hokkabazlık","sparkle"), "read":("Kitap oku","flower"),
    "coffee":("Kahve iç","coffee"), "think":("Düşün","?"), "dance":("Dans et","note"),
    "paint":("Resim yap","flower"), "fish":("Balık tut","?"),
    "yawn":("Esne","zzz"), "umbrella":("Şemsiye aç","dots"),
    "plug":("Şarj kablosu getir","!"), "error":("Kafanı kaşı","?"),
    "celebrate":("Konfeti patlat","star"), "eat":("Kurabiye ye","heart"),
    "sulk":("Küs","dots")
}
ACTS = list(ACTIONS)
ACTIONS["commit"] = ("Git commit", "star")
ACTIONS.update(friend_flip=("Kalp taklası","heart"), friend_stars=("Yıldız yağmuru","star"),
               friend_kite=("Yıldızlı uçurtma","star"))
FREE_ACTS = ["hammer","juggle","read","coffee","think","dance","paint","fish"]
GRAVITY = 2100


class Clawd:
    POMODORO_WORK_SECONDS = 25 * 60
    POMODORO_BREAK_SECONDS = 5 * 60
    FRIEND_GOALS = (8, 24, 40, 60, 85, 115, 150, 190, 235)
    COSTUMES = (("Yıldız tacı", 5), ("Gökyüzü atkısı", 7), ("Altın şapka", 10))
    HOME_UPGRADES = (("İkinci kat", 14), ("Balkon", 9), ("Oyuncak sandığı", 6),
                     ("Mama kabı", 4), ("Tırmalama tahtası", 5))
    AG_HOME_UPGRADES = (("Mutfak", 12), ("Üçüncü kat", 18), ("Çatı katı", 20),
                        ("Küçük havuz", 14))
    HOUSE_FURNITURE = (("Koltuk", 29, 35, 18, 8), ("TV", 50, 35, 13, 8),
                       ("Lamba", 68, 34, 7, 14), ("Saksı", 65, 32, 10, 23))

    def progress_defaults(self):
        self.options.update(costume="", album=[], task_claimed="")
        self.album_pending = None
        self.home_last_stars = ""
        self.home_toy = ""
        self.home_toy_until = self.telescope_until = 0

    def progress_menu(self, menu):
        panel = tk.Menu(menu, tearoff=0, postcommand=lambda: self.progress_refresh(panel))
        menu.add_cascade(label="Görevler, rozetler ve albüm", menu=panel)

    def daily_task(self):
        today = date.today()
        actions = self.options["friend_memory"].get(today.isoformat(), [])
        target = 3 + today.toordinal() % 2
        return today.isoformat(), len(set(actions)), target

    def claim_task(self):
        today, count, target = self.daily_task()
        if count >= target and self.options["task_claimed"] != today:
            self.options["task_claimed"] = today
            self.options["friend_xp"] += 3
            self.save()
            self.tell("Günlük görev tamamlandı · +3 puan")

    def progress_refresh(self, panel):
        panel.delete(0, "end")
        for child in panel.winfo_children():
            child.destroy()
        today, count, target = self.daily_task()
        claimed = today == self.options["task_claimed"]
        panel.add_command(label=f"Günlük görev · {min(count, target)}/{target} farklı etkinlik", state="disabled")
        panel.add_command(label="Ödül alındı" if claimed else "3 puanlık ödülü al",
                          state="normal" if count >= target and not claimed else "disabled",
                          command=self.claim_task)
        badges = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Başarım rozetleri", menu=badges)
        for title, earned in (
            ("İlk dostluk · Seviye 2", self.friend_level() >= 2),
            ("Yedi günlük dostluk", len(self.options["friend_days"]) >= 7),
            ("Ev mimarı · İkinci kat", "İkinci kat" in self.options["furnishings"]),
            ("İlk hatıra fotoğrafı", bool(self.options["album"])),
            ("En yakın dost · Seviye 10", self.friend_level() == 10),
        ):
            badges.add_command(label=("Kazanıldı · " if earned else "Kilitli · ") + title, state="disabled")
        clothes = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Kostümler", menu=clothes)
        clothes.add_command(label="Kostümü çıkar", command=lambda: self.wear_costume(""))
        for title, level in self.COSTUMES:
            unlocked = self.friend_level() >= level
            label = title if unlocked else f"{title} · Seviye {level}"
            if self.options["costume"] == title:
                label += " · Giyili"
            clothes.add_command(label=label, state="normal" if unlocked else "disabled",
                                command=lambda name=title: self.wear_costume(name))
        panel.add_command(label="Hatıra fotoğrafı çek", command=lambda: self.album_add("Clawd ile hatıra"))
        panel.add_command(label="Hatıra albümünü aç", command=self.album_open)

    def wear_costume(self, name):
        if not name or any(name == title and self.friend_level() >= level for title, level in self.COSTUMES):
            self.options["costume"] = name
            self.save()

    def costume_draw(self):
        name = self.options["costume"]
        if name == "Yıldız tacı":
            self.rect(-3 * P, -4.3 * P, 3 * P, -3.5 * P, "#e9ad42")
            for x in (-2, 0, 2):
                self.rect((x - .4) * P, -5.2 * P, (x + .4) * P, -4.2 * P, "#ffe07a")
        elif name == "Gökyüzü atkısı":
            self.rect(-5.5 * P, 2.4 * P, 5.5 * P, 3.4 * P, "#65c7e0")
            self.rect(2.6 * P, 3.4 * P, 3.7 * P, 4.8 * P, "#4e9ed0")
        elif name == "Altın şapka":
            self.rect(-4.5 * P, -4.2 * P, 4.5 * P, -3.5 * P, "#d99f45")
            self.rect(-3 * P, -6 * P, 3 * P, -4.2 * P, "#f8c559")

    def album_add(self, label):
        self.album_pending = str(label)[:70]

    def album_save_pose(self, shapes):
        self.options["album"].append({"date": time.strftime("%d.%m.%Y %H:%M"),
                                      "label": self.album_pending, "pose": shapes})
        album = self.options["album"]
        while len(album) > 30:
            del album[next((i for i, e in enumerate(album[:-1])
                            if e["label"].startswith("Clawd fotoğraf pozu")), 0)]
        self.album_pending = None
        self.save()
        self.tell("Hatıra albüme eklendi")

    def album_open(self):
        prev = getattr(self, "album_win", None)
        if prev is not None:
            try:
                if prev.winfo_exists():
                    prev.destroy()
            except tk.TclError:
                pass
        photos = self.options["album"][:]
        window = tk.Toplevel(self.root)
        self.album_win = window
        window.title("Clawd · Hatıra albümü")
        window.resizable(False, False)
        title = tk.Label(window, font=("Segoe UI", 11), padx=12, pady=8)
        title.pack()
        canvas = tk.Canvas(window, width=320, height=190, bg="#362b49", highlightthickness=0)
        canvas.pack()
        nav = tk.Frame(window)
        nav.pack(pady=6)
        index = len(photos) - 1

        def show(step=0):
            nonlocal index
            canvas.delete("all")
            if not photos:
                title.config(text="Albüm henüz boş")
                return
            index = max(0, min(len(photos) - 1, index + step))
            photo = photos[index]
            title.config(text=f"{photo['label']} · {photo['date']}  ({index + 1}/{len(photos)})")
            for kind, coords, fill, outline, width in photo["pose"]:
                points = [value * .72 + (160 if i % 2 == 0 else 106)
                          for i, value in enumerate(coords)]
                if kind == "line":
                    canvas.create_line(*points, fill=fill, width=width)
                else:
                    getattr(canvas, f"create_{kind}")(*points, fill=fill, outline=outline, width=width)

        tk.Button(nav, text="Önceki", command=lambda: show(-1)).pack(side="left", padx=4)
        tk.Button(nav, text="Sonraki", command=lambda: show(1)).pack(side="left", padx=4)
        show()
        return window

    def album_capture(self, first):
        shapes = []
        for item in self.c.find_all()[first:]:
            kind = self.c.type(item)
            if kind not in ("rectangle", "polygon", "oval", "line"):
                continue
            coords = [round(value - (CX if i % 2 == 0 else BODY_Y), 2)
                      for i, value in enumerate(self.c.coords(item))]
            fill = self.c.itemcget(item, "fill")
            outline = "" if kind == "line" else self.c.itemcget(item, "outline")
            shapes.append((kind, coords, fill, outline, float(self.c.itemcget(item, "width") or 1)))
        return shapes

    def home_rise(self):
        return self.ag_home_rise()

    def home_toys_refresh(self, panel):
        panel.delete(0, "end")
        owned = "Oyuncak sandığı" in self.options["furnishings"]
        if not owned:
            panel.add_command(label="Önce Mobilya ve genişletme'den al", state="disabled")
        for toy in ("Top", "Yıldız", "Oyuncak fare"):
            panel.add_command(label=toy, command=lambda name=toy: self.home_play_toy(name),
                              state="normal" if owned else "disabled")

    def home_play_toy(self, name):
        self.home_toy = name
        self.home_toy_until = self.t + 7
        self.v3_learn_pref("pet", "toy", name)
        if self.options["pet_cat"]:
            self.v3_learn_pref("cat", "toy", name)
        self.bond(f"Oyuncak sandığından {name.lower()} çıkardı")
        self.tell(f"Sandıktan çıktı · {name}")
        self.extras_repaint_home()

    def home_stargaze(self):
        if "Balkon" not in self.options["furnishings"]:
            self.tell("Teleskop için balkonu aç.")
        elif 7 <= time.localtime().tm_hour < 19:
            self.tell("Teleskop 19.00–07.00 arasında hazır.")
        else:
            self.home_last_stars = date.today().isoformat()
            self.telescope_until = self.t + 10
            self.extras_repaint_home()
            self.bond("Teleskopla yıldız izledi")
            self.tell("Balkondaki teleskop yıldızları izliyor")

    def home_feed_cat(self):
        if not self.options["pet_cat"] or "Mama kabı" not in self.options["furnishings"]:
            self.tell("Mama için bir kedi ve mama kabı gerekli.")
            return
        self.extras_cat_mood = "mama"
        self.extras_cat_until = self.t + 7
        self.bond("Kedinin mama kabını doldurdu")
        self.tell(f"{self.options['pet_cat']} yemek yiyor")
        self.extras_repaint_home()

    def upgraded_home_draw(self, p):
        items = self.options["furnishings"]
        if "İkinci kat" in items:
            p(11, -14, 63, 32, "#674457")
            p(13, -12, 59, 27, "#e6b89b")
            p(13, 13, 59, 3, "#a47363")
            p(8, 16, 68, 3, "#80546a")
            if "Üçüncü kat" not in items:
                p(60, -27, 8, 11, "#704651")
                p(59, -28, 10, 2, "#a95c65")
                cold = time.localtime().tm_mon in (12, 1, 2)
                for row in range(15):
                    x = 36 - row * 2
                    p(x, -29 + row, 84 - 2*x, 1, "#713947")
                    if row > 1:
                        color = "#e0edf1" if cold and row < 7 else "#cb6f70" if row % 4 else "#a9555a"
                        p(x + 2, -29 + row, 80 - 2*x, 1, color)
            p(21, -9, 18, 14, "#795269")
            p(22, -8, 16, 12, "#90bdd3")
            p(29, -8, 1, 12, "#f3d4b7")
            p(22, -2, 16, 1, "#f3d4b7")
            p(49, 9, 12, 5, "#a66a65")
            p(50, 4, 10, 5, "#ffd189")
        if "Balkon" in items:
            p(73, 15, 3, 10, "#80546a")
            p(79, 14, 2, 8, "#80546a")
            p(66, 13, 17, 3, "#80546a")
            p(67, 3, 16, 1, "#9c675c")
            for x in (67, 72, 77, 82):
                p(x, 3, 1, 10, "#9c675c")
            p(72, 1, 2, 11, "#c87d65")
            p(69, -2, 10, 3, "#59455e")
            p(77, -4, 5, 4, "#746d9a")
            if self.t < self.telescope_until:
                p(62, -4, 8, 6, "#db8459")
                p(66, -2, 2, 2, "#382743")
                p(63, 2, 2, 2, "#b76c51")
                p(67, 2, 2, 2, "#b76c51")
                for i, (x, y) in enumerate(((68, -10), (76, -19), (79, -10), (81, -24))):
                    radius = 1 + (int(self.t * 5) + i) % 3
                    p(x-radius, y, 2*radius+1, 1, "#ffe18b")
                    p(x, y-radius, 1, 2*radius+1, "#ffe18b")
        if self.options["weather"] and self.rain:
            for i in range(4):
                p(15 + i * 3, 26 + (int(self.t * 11) + i * 3) % 9, 1, 2, "#d4f4ff")
        if "Oyuncak sandığı" in items:
            p(2, 47, 7, 8, "#a36252")
            p(2, 46, 7, 2, "#cd9570")
            p(5, 49, 2, 2, "#f9d985")
            if self.t < self.home_toy_until:
                y = 42 - int(abs(math.sin(self.t * 6)) * 5)
                if self.home_toy == "Top":
                    p(3, y, 5, 4, "#e97981")
                elif self.home_toy == "Yıldız":
                    p(1, y + 2, 7, 1, "#ffdc7f")
                    p(4, y, 1, 5, "#ffdc7f")
                else:
                    p(2, y + 1, 6, 4, "#8f7b99")
                    p(6, y, 2, 2, "#ba9db0")
                    p(0, y + 3, 2, 1, "#8f7b99")
        if "Mama kabı" in items:
            p(61, 54, 8, 3, "#75a9be")
            p(62, 53, 6, 1, "#a66441" if self.extras_cat_mood == "mama" and
              self.t < self.extras_cat_until else "#c4def0")
        if "Tırmalama tahtası" in items:
            p(27, 42, 4, 3, "#846464")
            p(28, 33, 2, 9, "#cea879")
            for y in range(34, 42, 2):
                p(28, y, 2, 1, "#9f7759")

    def buddy_defaults(self):
        self.options["buddy_enabled"] = True

    def buddy_menu(self, menu):
        panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10))
        for action, label in (
            ("code", "Birlikte kod yaz"), ("coffee", "Birlikte kahve iç"), ("joke", "Şakalaş"),
            ("argue", "Tartış"), ("peace", "Barış"), ("photo", "Fotoğraf için poz ver"),
        ):
            panel.add_command(label=label, command=lambda a=action: self.buddy_play(a))
        panel.add_command(label="Sohbet edin", command=lambda: self.v3_pick_dialogue(manual=True))
        panel.add_separator()
        for code, label in (
            ("v3_hide_seek", "Saklambaç"), ("v3_pillow_fight", "Yastık savaşı"),
            ("v3_mimic", "Gecikmeli taklit"), ("v3_paint_duo", "Birlikte resim yapma"),
            ("v3_umbrella_duo", "Yağmurda şemsiye paylaşma"), ("v3_bday_prep", "Doğum günü gizli hazırlığı"),
        ):
            panel.add_command(label=label, command=lambda c=code: self.v3_play(c, manual=True))
        panel.add_separator()
        for code, label in (("blanket", "Battaniye örtsün"), ("charge", "Ona şarj kablosu getir"),
                            ("whisper", "Fısıldaşma (yaklaşınca dağıl)")):
            panel.add_command(label=label, command=lambda c=code: self.ag_start_scene(c, manual=True))
        panel.add_command(label="Gezintiye çıksın", command=lambda: self.v5_bot_start(manual=True))
        menu.add_cascade(label="Mini Codex", menu=panel)

    def buddy_init(self):
        self.buddy_scene = ""
        self.buddy_begin = self.buddy_end = 0
        self.buddy_box = None
        self.buddy_cat_seen = self.extras_cat_until
        self.buddy_cat_times = []
        self.buddy_pointer = []
        self.buddy_pointer_next = self.buddy_circle_next = 0
        self.buddy_idle_next = self.t + 65
        self.buddy_sample = None
        self.buddy_previous = None
        self.buddy_worn = self.buddy_coding = False
        self.buddy_closing = self.buddy_session_end = False
        self.buddy_native = None
        self.buddy_area = self.area
        self.buddy_area_next = self.t + 1
        if self.live:
            self.root.update_idletasks()
            self.buddy_watch_shutdown()
            threading.Thread(target=self.buddy_monitor, daemon=True, name="Clawd desktop cues").start()

    def buddy_play(self, scene):
        if self.buddy_closing and scene != "bye":
            return
        if scene in ("code", "joke", "argue", "peace", "coffee") and not self.options["buddy_enabled"]:
            self.tell("Önce Mini Codex'i aç.")
            return
        labels = {
            "code": "Kod başına!",
            "joke": "Hata mı, kahve mi?",
            "argue": "Sekme mi, boşluk mu?",
            "peace": "Tamam, barıştık!",
            "coffee": "İki kupalık kod molası!",
            "photo": "Bir, iki, üç… gülümse!",
            "cookie": "Çıtır… Kimse duymadı, değil mi?",
            "cat": "Ben de oyuna katılabilir miyim?",
            "break_cat": "Mini Codex kedinin peşinde!",
            "circle": "Bir tur da benden!",
            "parcel": "Kurye Clawd yolda!",
            "hot": "Puf! İşlemci çok çalışıyor.",
            "quiet": "Şşş!",
            "bye": "Görüşürüz!",
        }
        self.buddy_scene = scene
        self.buddy_begin = self.t
        self.buddy_end = self.t + (6 if scene in ("code", "coffee", "break_cat") else 3)
        self.tell(labels[scene], 2.6)
        if scene == "photo":
            self.happy = 2
            self.album_add("Clawd fotoğraf pozu" + (" · Mini Codex ile" if self.options["buddy_enabled"] else ""))
        if scene in ("peace", "circle"):
            self.happy = 2
        if scene == "bye":
            self.wave = 2

    def buddy_press(self, event):
        if not self.options["buddy_enabled"] or self.buddy_box is None:
            return False
        if self.state == "act" and self.act == "peek" and self.perch:
            return False
        left, top, right, bottom = self.buddy_box
        x = event.x_root - self.x
        y = event.y_root - self.y
        if left <= x <= right and top <= y <= bottom:
            scenes = ("joke", "coffee", "argue", "peace")
            scene = "peace" if self.buddy_scene == "argue" else random.choice(scenes)
            self.buddy_play(scene)
            return True
        return False

    def buddy_circle(self):
        if self.t < self.buddy_pointer_next:
            return
        self.buddy_pointer_next = self.t + .08
        dx = self.ptr[0] - self.x - CX
        dy = self.ptr[1] - self.y - BODY_Y
        if not 18 <= math.hypot(dx, dy) <= 155 or self.state in ("held", "sleep"):
            self.buddy_pointer.clear()
            return
        angle = math.atan2(dy, dx)
        self.buddy_pointer.append((self.t, angle))
        self.buddy_pointer[:] = [(t, a) for t, a in self.buddy_pointer if self.t - t <= 2.5]
        if self.t < self.buddy_circle_next or len(self.buddy_pointer) < 8:
            return
        angles = [a for _, a in self.buddy_pointer]
        turns = [(b - a + math.pi) % math.tau - math.pi for a, b in zip(angles, angles[1:])]
        sweep = sum(turns)
        if abs(sweep) >= 5.4 and abs(sweep) >= .82 * sum(map(abs, turns)):
            self.buddy_pointer.clear()
            self.buddy_circle_next = self.t + 10
            self.buddy_play("circle")

    def buddy_step(self, dt):
        if self.t >= self.buddy_end:
            if self.buddy_scene == "argue" and self.options["buddy_enabled"]:
                self.buddy_play("peace")
            else:
                self.buddy_scene = ""
        if self.t >= self.buddy_area_next:
            self.buddy_area = self.area
            self.buddy_area_next = self.t + 1
        if self.buddy_session_end:
            self.buddy_session_end = False
            self.buddy_play("bye")
        if self.buddy_closing or self.buddy_scene == "bye":
            return
        if (self.state == "act" and self.act == "friend_kite"):
            self.buddy_pointer.clear()
            return
        self.buddy_circle()
        if self.extras_cat_until != self.buddy_cat_seen:
            self.buddy_cat_seen = self.extras_cat_until
            self.buddy_cat_times = [t for t in self.buddy_cat_times if self.t - t < 35]
            self.buddy_cat_times.append(self.t)
            if len(self.buddy_cat_times) >= 3:
                self.buddy_cat_times.clear()
                self.buddy_play("cat")
        if self.buddy_sample is not None and self.buddy_sample is not self.buddy_previous:
            previous = self.buddy_previous
            current = self.buddy_previous = self.buddy_sample
            coding, parcel, hot, headphones, muted = current
            self.buddy_coding = coding
            self.buddy_worn = headphones
            if previous and self.state not in ("held", "sleep") and not self.extras_focus and not self.world_busy():
                for index, active, scene in ((1, parcel, "parcel"), (2, hot, "hot"), (4, muted, "quiet")):
                    if active and not previous[index]:
                        self.buddy_play(scene)
                        break
        if self.t >= self.buddy_idle_next and not self.v5_bot and self.state in ("idle", "sit") and not self.extras_focus and not self.world_busy():
            self.buddy_idle_next = self.t + random.uniform(70, 130)
            choices = ["cookie", "photo", "joke", "argue", "coffee"] if self.options["buddy_enabled"] else ["cookie", "photo"]
            day = time.strftime("%d.%m.%Y")
            if any(e["date"].startswith(day) and e["label"].startswith("Clawd fotoğraf pozu") for e in self.options["album"]):
                choices.remove("photo")  # one automatic pose a day is enough for the album
            self.buddy_play(random.choice(choices))

    def buddy_farewell(self):
        if self.buddy_closing:
            return
        self.buddy_closing = True
        self.buddy_play("bye")
        self.root.after(850, self.close_pet)

    def buddy_watch_shutdown(self):
        # Tk wraps the canvas Toplevel in a native window that gets session messages.
        get_parent = user32.GetParent
        get_parent.argtypes = (wt.HWND,)
        get_parent.restype = wt.HWND
        hwnd = get_parent(self.root.winfo_id()) or self.root.winfo_id()
        ptr = ctypes.c_ssize_t
        callback_type = ctypes.WINFUNCTYPE(ptr, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        replace = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
        replace.argtypes = (wt.HWND, ctypes.c_int, ptr)
        replace.restype = ptr
        call = user32.CallWindowProcW
        call.argtypes = (ptr, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        call.restype = ptr
        original = 0

        @callback_type
        def on_message(window, message, wparam, lparam):
            if message == 0x0011:  # WM_QUERYENDSESSION
                self.buddy_session_end = True
                return 1
            if message == 0x0016:  # WM_ENDSESSION
                self.buddy_session_end = bool(wparam)
                if wparam:
                    self.save()  # Windows may end the process before the next tick
                return 0
            return call(original, window, message, wparam, lparam)

        original = replace(hwnd, -4, ctypes.cast(on_message, ctypes.c_void_p).value)
        if original:
            self.buddy_native = (replace, hwnd, original, on_message)

    def buddy_close(self):
        if self.buddy_native is not None:
            replace, hwnd, original, callback = self.buddy_native
            if replace(hwnd, -4, original):
                self.buddy_native = None

    def buddy_download_folder(self):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                folder = Path(os.path.expandvars(winreg.QueryValueEx(
                    key, "{374DE290-123F-4565-9164-39C4925E467B}")[0]))
        except OSError:
            folder = Path.home() / "Downloads"
        return folder

    def buddy_download_pending(self, browser):
        if browser not in {
            "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe", "browser.exe",
        }:
            return False
        folder = self.buddy_download_folder()
        try:
            with os.scandir(folder) as entries:
                for index, entry in enumerate(entries):
                    if index >= 600:
                        break
                    if entry.name.lower().endswith((".crdownload", ".part", ".opdownload")):
                        try:
                            if entry.is_file(follow_symlinks=False) and time.time() - entry.stat(follow_symlinks=False).st_mtime < 15:
                                return True
                        except OSError:
                            continue
        except OSError:
            pass
        return False

    def buddy_monitor(self):
        old_cpu = None
        hot_samples = 0
        while not self.stop.is_set():
            try:
                foreground = self.extras_foreground()
                active_download = self.buddy_download_pending(foreground)
                clocks = (ctypes.c_ulonglong * 3)()
                if ctypes.windll.kernel32.GetSystemTimes(
                    ctypes.byref(clocks, 0), ctypes.byref(clocks, 8), ctypes.byref(clocks, 16)
                ):
                    idle, kernel, user = clocks
                    total = kernel + user
                    if old_cpu and total > old_cpu[1]:
                        load = 1 - (idle - old_cpu[0]) / (total - old_cpu[1])
                        hot_samples = min(hot_samples + 1, 2) if load >= .82 else 0
                    old_cpu = (idle, total)
                headphones, muted = self.buddy_audio()
                self.buddy_sample = (foreground == "codex.exe", active_download, hot_samples >= 2, headphones, muted)
            except (OSError, ValueError):
                pass
            self.stop.wait(4)

    def buddy_audio(self):
        # Read the current render endpoint. Release every COM reference on the polling thread.
        import uuid

        class PropertyKey(ctypes.Structure):
            _fields_ = [("guid", ctypes.c_ubyte * 16), ("pid", wt.DWORD)]

        def guid(value):
            return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(value).bytes_le)

        def method(obj, index, result, *params):
            table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            return ctypes.WINFUNCTYPE(result, ctypes.c_void_p, *params)(table[index])

        ole = ctypes.windll.ole32
        if ole.CoInitializeEx(None, 0) < 0:
            return False, False
        enum, endpoint, audio, store = (ctypes.c_void_p() for _ in range(4))
        ref = ctypes.POINTER(ctypes.c_void_p)
        void = ctypes.c_void_p
        headphones = muted = False
        try:
            clsid = guid("bcde0395-e52f-467c-8e3d-c4579291692e")
            iid = guid("a95664d2-9614-4f35-a746-de8db63617e6")
            if ole.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(enum)) < 0:
                return False, False
            if method(enum, 4, ctypes.c_long, ctypes.c_int, ctypes.c_int, ref)(enum, 0, 1, ctypes.byref(endpoint)) < 0:
                return False, False
            iid_volume = guid("5cdf2c82-841e-4546-9722-0cf74078229a")
            if method(endpoint, 3, ctypes.c_long, void, wt.DWORD, void, ref)(
                endpoint, ctypes.byref(iid_volume), 1, None, ctypes.byref(audio)
            ) >= 0:
                value = wt.BOOL()
                if method(audio, 15, ctypes.c_long, ctypes.POINTER(wt.BOOL))(audio, ctypes.byref(value)) >= 0:
                    muted = bool(value.value)
            if method(endpoint, 4, ctypes.c_long, wt.DWORD, ref)(endpoint, 0, ctypes.byref(store)) >= 0:
                key = PropertyKey(guid("1da5d803-d492-4edd-8c23-e0c0ffee7f0e"), 0)
                variant = (ctypes.c_ulonglong * 3)()
                try:
                    if method(store, 5, ctypes.c_long, void, void)(store, ctypes.byref(key), ctypes.byref(variant)) >= 0:
                        headphones = (variant[0] & 0xffff) == 19 and (variant[1] & 0xffffffff) in (3, 5)
                finally:
                    ole.PropVariantClear(ctypes.byref(variant))
            return headphones, muted
        finally:
            for obj in (store, audio, endpoint, enum):
                if obj:
                    method(obj, 2, wt.ULONG)(obj)
            ole.CoUninitialize()

    def buddy_rotation(self):
        if self.buddy_scene == "circle":
            return math.tau * min(1, (self.t - self.buddy_begin) / 1.0)
        return 0

    def buddy_draw(self):
        scene = self.buddy_scene
        age = self.t - self.buddy_begin
        self.buddy_box = None
        if scene != "bye" and ((self.state == "act" and self.act == "friend_kite")):
            return
        c = self.c
        unit = max(2, round(P * .48))
        left, top, right, bottom = self.buddy_area
        base_x, base_y = self._bx, self._by
        dark, shade, shell, light = "#30344C", "#9CA9BC", "#F4F8FB", "#9EF8FF"

        if self.state == "sleep" and self.world_scene not in ("dream", "nightmare"):
            today = time.strftime("%Y-%m-%d")
            activity = self.options["friend_memory"].get(today, [])
            if isinstance(activity, list) and activity and isinstance(activity[-1], str):
                dreams = [label for label in activity[-4:] if isinstance(label, str)]
                label = dreams[int(self.t / 5) % len(dreams)][:32]
                x = clamp(base_x - 48, left - self.x + 68, right - self.x - 68)
                y = max(top - self.y + 19, base_y - 51 - math.sin(self.t * 2) * 2)
                for ox, oy, size in ((23, 26, 3), (15, 19, 5)):
                    c.create_oval(x + ox - size, y + oy - size, x + ox + size, y + oy + size,
                                  fill="#E7F0FF", outline="#667AA3")
                c.create_oval(x - 66, y - 17, x + 66, y + 17, fill="#E7F0FF", outline="#667AA3")
                c.create_text(x, y, text=label, width=110, font=("Segoe UI", 8), fill=dark)

        if self.buddy_worn and self.state != "sleep":
            self.block(-4.8, -4.05, 9.6, .7, dark)
            self.block(-5.2, -3.8, .8, 1.9, dark)
            self.block(4.4, -3.8, .8, 1.9, dark)
            self.block(-5.5, -2.8, 1.4, 2, "#838BE1")
            self.block(4.1, -2.8, 1.4, 2, "#838BE1")

        if scene == "bye" and self.state == "act":
            self.arm(1, -1.2 + math.sin(age * 20) * .5)
        if scene == "photo":
            self.block(3.2, -.4, 3.8, 2.7, dark)
            self.block(3.7, -1, 1.2, .7, dark)
            self.block(4.2, .12, 1.6, 1.6, "#70A9CC")
            self.block(4.6, .47, .8, .9, "#BCDFFF")
            if .5 < age < .72:
                self.magic_draw_star(*self.tf(7.5 * P, -1 * P), P * 1.45)
        elif scene == "cookie":
            bite = min(2, int(age * 2))
            self.block(2.6, .25, 2.2 - bite * .62, 1.9, "#C58952")
            self.block(2.9, .63, .33, .33, "#623A2D")
            self.block(3.2, 1.35, .4, .38, "#623A2D")
            for crumb in range(bite + 1):
                self.block(2.45 + crumb * .62, 2.4 + (age * 4 + crumb) % 1.4, .24, .24, "#DAA86B")
        elif scene == "parcel":
            self.block(2.3, 0, 4.5, 3.5, "#AE7347")
            self.block(2.3, 0, 4.5, 1, "#D6AB74")
            self.block(4, 0, 1, 2.7, "#F0D0A0")
            self.block(5.4, 1.8, .9, .55, "#F6EAD0")
        elif scene == "hot":
            self.block(2 + math.sin(age * 10), -2.5, 2.2, 1.65, "#F2F6FD")
            self.block(4.15, -1.4 + age % .8, .65, 1.05, "#9ADCF5")
        elif scene == "quiet":
            self.block(.45, -.85, .85, 2.7, "#F6AA8A")
        elif scene in ("cat", "break_cat"):
            reach = math.sin(age * 7) * .8
            self.block(-6.6 + reach, -1.1, 2, 1.2, "#F6AA8A")
            self.block(4.6 - reach, -1.1, 2, 1.2, "#F6AA8A")
            self.magic_draw_star(*self.tf(-6 * P, -3 * P), P * .7)
            if scene == "break_cat":
                cat_x = -10.5 - 1.8 * (1 + math.sin(age * 4))
                hop = -abs(math.sin(age * 7)) * 1.7
                self.block(cat_x, hop + 2.4, 3, 2, "#806476")
                self.block(cat_x - 1, hop + 1.5, 2.2, 2, "#947384")
                self.block(cat_x - 1, hop + 1, .5, .7, "#947384")
                self.block(cat_x + .5, hop + 1, .5, .7, "#947384")
                self.block(cat_x + 2.8, hop + 1.7, 1, .6, "#806476")

        if not self.options["buddy_enabled"] or self.ag_handles_buddy() or self.world_hides_desktop_buddy() or self.v3_hides_desktop_buddy() or self.v5_bot:
            return
        at_laptop = self.state == "act" and self.act == "laptop"
        can_type = at_laptop or self.state in ("idle", "sit")
        typing = can_type and (scene == "code" or (not scene and (at_laptop or self.buddy_coding)))
        spacing = 7.5 * P + 5 * unit
        margin = 7 * unit
        side = 1 if self.x + base_x + spacing + margin <= right else -1
        target = base_x + side * spacing
        if self.magic_star:
            sx, sy, _ = self.magic_star
            if abs(sy - (self.y + base_y)) < 75:
                side = -1 if sx >= self.x + base_x else 1
        elif (self.t < self.extras_cat_until or scene in ("photo", "parcel", "hot", "cookie", "cat", "break_cat")
              or (self.state == "act" and self.act not in ("laptop", "coffee"))):
            side = -1
        if scene == "break_cat":
            target -= side * abs(math.sin(age * 5)) * 12
        elif scene in ("argue", "peace", "cat"):
            target -= side * (3 + math.sin(age * 7) * 2)
        x = clamp(target, max(margin, left - self.x + margin), min(W - margin, right - self.x - margin))
        y = min(base_y + 3.6 * P, bottom - self.y - 5 * unit)
        if abs(x - base_x) < 6.8 * P + 4 * unit:
            return
        if self.magic_star and abs(self.magic_star[0] - self.x - x) < 11 * unit and abs(self.magic_star[1] - self.y - y) < 80:
            return
        if self.state in ("fly", "jet", "walk") or scene in ("joke", "break_cat"):
            frequency = 13 if scene == "joke" else 8
            y -= abs(math.sin(self.t * frequency)) * 2 * unit
        self.buddy_box = (x - 6 * unit, y - 12 * unit, x + 6 * unit, y + 4 * unit)

        def pixel(dx, dy, width, height, color):
            c.create_rectangle(round(x + dx * unit), round(y + dy * unit),
                               round(x + (dx + width) * unit), round(y + (dy + height) * unit),
                               fill=color, width=0)

        pixel(-5, -9, 10, 7, shade)
        pixel(-4, -10, 8, 8, shell)
        pixel(-4, -8, 8, 5, dark)
        pixel(-6, -7, 1, 3, shell)
        pixel(5, -7, 1, 3, shell)
        pixel(2, -12, 1, 2, shade)
        pixel(2, -13, 2, 1, light if int(self.t * 3) % 2 else "#72A5D0")
        eye = "#FFB765" if scene == "argue" else light
        blink = self.state == "sleep" or self.t % 4.8 < .15 or scene == "joke"
        for eye_x in (-3, 1):
            pixel(eye_x, -7, 2, 1 if blink else 2, eye)
        pixel(-1, -4.5, 2, .65, eye)
        pixel(-3, -2, 6, 4, shade)
        pixel(-2, -2, 4, 3, shell)
        pixel(0, -1, 1, 1, "#7794DC")
        for foot in (-3, 1):
            stride = math.sin(self.t * 12 + foot) if self.state == "walk" else 0
            pixel(foot, 2 - abs(stride), 2, 1.5, shell)
        for arm in (-5, 4):
            lift = 0
            if scene in ("bye", "argue", "joke") or typing:
                lift = abs(math.sin(self.t * 13 + arm)) * 2.5
            if scene == "peace" and arm * side < 0:
                lift = 2
            pixel(arm, -1.5 - lift, 1.5, 2.6, shell)
        if typing:
            pixel(-4, -.6, 8, 3.8, dark)
            pixel(-3.5, 0, 7, 2, "#557C99")
            pixel(-2.8, .4, 2 + int(age * 9) % 4, .5, light)
            pixel(-4.5, 2.8, 9, .7, shade)
            if self.act != "laptop" or self.state != "act":
                self.block(-3.25, .7, 6.5, 3.1, dark)
                self.block(-2.85, 1.1, 5.7, 2, "#557C99")
                self.block(-2.3, 1.5, 1.4 + int(self.t * 9) % 4 * .6, .48, light)
                self.block(-3.6, 3.55, 7.2, .6, shade)
                self.block(-3.7, 2.1 + abs(math.sin(self.t * 14)) * .65, 1, .85, "#F6AA8A")
                self.block(2.7, 2.1 + abs(math.cos(self.t * 14)) * .65, 1, .85, "#F6AA8A")
        elif scene == "coffee":
            lift = 1.7 * abs(math.sin(age * 2))
            pixel(-5, -2 - lift, 3, 3, "#D39977")
            pixel(-3, -1.7 - lift, 2, 1, "#D39977")
            pixel(-4.5, -2.4 - lift, 2, .6, "#533833")
            pixel(-4.5, -5 - lift - age % 1, .7, 1, "#D9EEF4")
            self.block(2.9, .1 - lift, 2.35, 2, "#E9B89B")
            self.block(3.2, -.1 - lift, 1.7, .5, "#533833")
        elif scene == "peace":
            self.magic_draw_star((x + base_x) / 2, y - 11 * unit, unit * 1.6)
        elif scene == "joke":
            c.create_text(x, y - 16 * unit, text="ha!", fill="#FFDC89", font=("Segoe UI", 8, "bold"))
        elif scene == "argue":
            c.create_text(x, y - 16 * unit, text="!", fill="#FFB765", font=("Segoe UI", 9, "bold"))
    def __init__(self, live=False):
        self.root = tk.Tk()
        self.root.title("Clawd")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", TRANS)
        self.root.config(bg=TRANS)
        self.c = tk.Canvas(self.root, width=W, height=H, bg=TRANS, highlightthickness=0)
        self.c.pack()
        self.c.bind("<ButtonPress-1>", self.press)
        self.c.bind("<B1-Motion>", self.motion)
        self.c.bind("<ButtonRelease-1>", self.release)
        self.c.bind("<Button-3>", self.popup)

        self.setup(live)
        self.extras_init()
        self.house_init()
        self.magic_init()
        ACTIONS.update(self.magic_actions())
        self.make_menu()

        self.update_bounds()
        self.x = random.uniform(self.xmin + 150, self.xmax - 150)
        self.y = self.ymin + 40
        self.vx = random.uniform(-60, 60)
        self.vy = 0.0
        self.state = "fly"
        self.glide_pending = False
        self.t = 0.0
        self.timer = 0.0
        self.rot = 0.0
        self.squish = 0.0
        self.canopy = "chute"     # chute | glider
        self.wing = 0.0
        self.gdir = 1
        self.sway = 0.0
        self.collapse = 1
        self.jet = 0.0
        self.power = 0.0
        self.jet_mode = "brake"
        self.dir = 1
        self.speed = 55
        self.phase = 0.0
        self.act = None
        self.act_t = 0.0
        self.prev_swing = 0.0
        self.blink = 0.0
        self.next_blink = 2.0
        self.happy = 0.0
        self.dizzy = 0.0
        self.wave = 0.0
        self.emote = None
        self.next_emote = random.uniform(6, 12)
        self.near_t = 0.0
        self.heart_cd = 0.0
        self.zzz_t = 0.0
        self.activity = Activity(self.root)
        self.next_poll = 0.0
        self.following = None
        self.particles = []
        self.hist = []
        self.ptr = (0, 0)
        self.bounds_t = 0.0
        self.lift_t = 0.0
        self.last = time.perf_counter()
        self.total_hidden_next = 0.0
        if self.live:
            self.friend_visit(time.strftime("%Y-%m-%d", time.localtime()))
        self.buddy_init()
        self.ag_init()
        self.cl_init()
        self.world_init()
        self.life_init()
        self.v3_init()
        self.v5_init()
        self.v6_init()
        self.v7_init()
        self.v8_init()
        self.v10_init()
        self.v11_init()
        self.v12_init()
        self.v13_init()
        self.v14_init()
        self.tick()

    def setup(self, live):
        self.live = live
        self.options = dict(size=6, level=1, music=True, weather=True, hide=True,
                            ledges=True, breaks=True, reactions=True, hunger=20.,
                            energy=90., joy=80., greeted="", greeting=-1)
        self.friend_defaults()
        self.house_defaults()
        self.magic_defaults()
        self.extras_defaults()
        self.progress_defaults()
        self.buddy_defaults()
        self.ag_defaults()
        self.cl_defaults()
        self.world_defaults()
        self.life_defaults()
        self.v3_defaults()
        self.save_blocked = False
        if live:
            self.total_load()
        self.total_sanitize()
        if self.options["size"] not in (4,6,8):
            self.options["size"] = 6
        if self.options["level"] not in (0,1,2):
            self.options["level"] = 1
        self.scale_pet(self.options["size"])
        self.extras_focus = None  # save() reads it before extras_init()
        self.stop = threading.Event()
        self.hidden = self.playing = self.music_ok = self.rain = False
        self.perch = self.candidate = None
        self.edge = self.destination = 0
        self.chasing = False
        self.throws = []
        self.sulk = False
        self.caption = ""
        self.caption_end = self.manual_end = 0
        self.last_contact = self.last_beat = self.saved = time.monotonic()
        self.attention = self.last_contact + 900
        self.work_seconds = self.next_weather = self.next_dance = 0
        self.last_signal = time.time_ns()
        self.pending = None
        self.low = False
        self.weather_ok = None
        self.prefs = {}
        self.next_beat = 0
        self.last_follow = None
        self.last_walk = 0
        self.next_rain = 0
        self.root.protocol("WM_DELETE_WINDOW", self.close_pet)
        if live:
            threading.Thread(target=music_worker,args=(self,),daemon=True).start()

    def save(self):
        if not self.live or self.save_blocked:
            return
        data = self.options
        if self.extras_focus:  # a crash or forced shutdown keeps the remaining time too
            phase, end = self.extras_focus
            data = dict(data, focus_checkpoint={"phase": phase, "remaining": max(0, math.ceil(end - time.monotonic()))})
        try:
            HOME.mkdir(parents=True,exist_ok=True)
            temp = PREFS.with_suffix(".tmp")
            temp.write_text(json.dumps(data),encoding="utf8")
            temp.replace(PREFS)
        except OSError:
            self.tell("Ayarlar kaydedilemedi")

    def close_pet(self):
        self.v3_close()
        self.ag_close()
        self.buddy_close()
        self.stop.set()
        if self.extras_focus:
            self.extras_store_focus()
        self.save()
        self.root.destroy()

    def scale_pet(self, size):
        global P, HW, FEET, TOP
        P = size
        HW, FEET, TOP = 6.5 * P, 5.5 * P, 3.5 * P
        if hasattr(self,"state"):
            self.update_bounds()
            self.x = clamp(self.x,self.xmin,self.xmax)
            if self.on_ground():
                self.y = self.ground

    def setting(self,k):
        v = self.prefs[k].get()
        if k == "startup":
            try:
                startup_change(v)
                if startup_on() != v:
                    raise ValueError
                self.tell("Açılışta gelirim!" if v else "Otomatik açılış kapalı")
            except (OSError,ValueError):
                self.prefs[k].set(startup_on())
                self.tell("Açılış ayarı değişmedi")
            return
        self.options[k] = v
        if k == "size":
            self.scale_pet(v)
        if k == "weather":
            self.next_weather = 0
            self.rain = False
            self.ag_weather_reset()
        if k == "ledges" and not v:
            self.leave_perch(True)
        if k == "breaks":
            self.work_seconds = 0
        if k == "reactions":
            self.pending = None
            self.last_signal = time.time_ns()
        self.save()

    def make_menu(self):
        def sub():
            return tk.Menu(self.root, tearoff=0, font=("Segoe UI",10))
        m = sub()
        self.menu = m
        m.add_command(label="Clawd",state="disabled")
        m.add_command(label="Kurabiye ver",command=self.feed)
        m.add_command(label="Uyu / Uyan",command=self.toggle_sleep)
        m.add_command(label="Yaz: hatırlat veya listeye ekle…",command=self.v8_write)
        m.add_command(label="Listemi göster",command=self.v8_board)
        m.add_separator()
        self.life_menu(m)
        play = sub()
        magic = self.magic_actions()
        def acts(title, *names):
            menu = sub()
            for a in names:
                if a in magic:
                    menu.add_command(label=magic[a][0], command=lambda a=a: self.perform(a, 5.5))
                else:
                    label = ACTIONS[a][0]
                    menu.add_command(label=label, command=lambda a=a, l=label: self.play_together(l, self.perform, a))
            play.add_cascade(label=title, menu=menu)
        acts("Bir şey yap", "laptop", "hammer", "read", "coffee", "paint", "fish", "juggle", "dance", "think", "plug")
        acts("Mimik", "yawn", "error", "sneeze", "sulk", "celebrate", "umbrella")
        acts("Benimle", "highfive", "welcome", "gift", "peek", "rainshare", "fallstar")
        moves = sub()
        for label,fn in (("Zıpla",lambda:self.hop(-650)),("Roketle uç",self.rocket_up),
                         ("Paraşütle at",self.drop_from_top),("Fareyi kovala",self.chase),
                         ("Kenara tırman",self.climb),("Pencerenin üstüne çık",self.visit),
                         ("Yere in",lambda:self.leave_perch(True))):
            moves.add_command(label=label,command=lambda l=label, f=fn:self.play_together(l,f))
        play.add_cascade(label="Hareket", menu=moves)
        m.add_cascade(label="Yaptır", menu=play)
        self.world_menu(m)
        m.add_separator()
        self.house_menu(m)
        self.extras_menu(m)
        bond = sub()
        self.friend_menu(bond)
        self.cl_menu(bond)
        self.progress_menu(bond)
        m.add_cascade(label="Arkadaşlık ve ödüller", menu=bond)
        m.add_separator()
        settings = sub()
        for key,title,choices in (("size","Boyut",((4,"Küçük"),(6,"Normal"),(8,"Büyük"))),
                                  ("level","Hareketlilik",((0,"Sakin"),(1,"Normal"),(2,"Enerjik")))):
            menu = sub()
            var = self.prefs[key] = tk.IntVar(self.root,self.options[key])
            for value,label in choices:
                menu.add_radiobutton(label=label,variable=var,value=value,command=lambda k=key:self.setting(k))
            settings.add_cascade(label=title,menu=menu)
        talk = tk.Menu(settings, tearoff=0, postcommand=lambda: self.v7_talk_refresh(talk))
        settings.add_cascade(label="Konuşma", menu=talk)
        settings.add_separator()
        for k,label in (("music","Müzikle dans et"),("v3_osc","Müzikte sinyal dalgası göster"),
                        ("ledges","Pencerelerde dolaş"),
                        ("hide","Tam ekranda gizlen"),("breaks","50 dakikada bir mola hatırlat"),
                        ("weather","Yağmuru takip et · Open-Meteo"),("reactions","VS Code tepkileri"),
                        ("startup","Windows açılınca başlat")):
            var = self.prefs[k] = tk.BooleanVar(self.root,startup_on() if k=="startup" else self.options[k])
            settings.add_checkbutton(label=label,variable=var,command=lambda k=k:self.setting(k))
        self.total_settings(settings, sub)
        m.add_cascade(label="Ayarlar",menu=settings)
        m.add_separator()
        m.add_command(label="Kapat",command=self.buddy_farewell)

    def tell(self,text,duration=3):
        if self.v7_auto and self.v7_hush(text):
            return
        self.caption, self.caption_end = text, self.t + duration

    def contact(self):
        self.last_contact = time.monotonic()
        self.attention = self.last_contact+900
        self.options["joy"] = min(100.,self.options["joy"]+4.)

    def feed(self):
        self.contact()
        self.options["hunger"] = max(0.,self.options["hunger"]-35.)
        self.options["energy"] = min(100.,self.options["energy"]+9.)
        self.throws.clear()
        self.sulk = False
        self.happy = 2.2
        self.perform("eat")
        self.tell("Kıtır kıtır!",2.2)
        self.bond("Kurabiye molası")

    def perform(self,a,duration=None):
        if not self.on_ground():
            self.pending = (a,time.monotonic()+15)
            return
        self.start_act(a)
        self.timer = duration or {"celebrate":3.2,"error":3.5,"eat":3.5,"yawn":3.2,
                                  "sulk":6.0,"plug":6.0,"umbrella":10.0}.get(a,self.timer)
        self.manual_end = self.t+self.timer
        if a in ("celebrate", "commit"):
            self.happy = 3.
            self.tell("Git commit başarılı!" if a == "commit" else "Testler geçti!",2.3)
            for _ in range(54 if a == "commit" else 45):
                self.add_particle(0,-P*2,random.uniform(-140,140),random.uniform(-360,-170),
                                  "paper"+str(random.randrange(5)),random.uniform(.8,1.6),520)
        if a == "error":
            self.tell("Bir hata var…",2.5)

    def chase(self):
        if not self.on_ground():
            return
        if self.v9_many:
            there = self.v9_at(*self.ptr)
            if there and there != self.area and self.v9_cross(there, self.chase):
                return
        self.poke()
        self.act = None
        self.chasing = True
        self.state = "walk"
        self.timer = 6.
        self.speed = 180
        self.manual_end = self.t+6
        self.say("!",1,True)

    def climb(self):
        if not self.on_ground():
            return
        self.leave_perch(False)
        self.poke()
        self.act = None
        self.state = "approach"
        self.edge = -1 if self.x < (self.xmin+self.xmax)/2 else 1
        self.dir = self.edge
        self.speed = 220
        self.destination = max(self.ymin+48,self.y-random.uniform(220,420))
        self.say("star")

    def step_climb(self,dt):
        wall = self.xmin if self.edge<0 else self.xmax
        self.phase += dt*16
        if self.state == "approach":
            self.x += clamp(wall-self.x,-220*dt,220*dt)
            if abs(wall-self.x)<1:
                self.state = "climb"
                self.timer = 0.
        else:
            self.timer += dt
            self.rot = self.edge*math.pi*.5*min(1,self.timer*4)
            self.x = wall+self.edge*2*P*min(1,self.timer*4)
            self.y -= dt*112
            if self.y<=self.destination:
                self.state = "fly"
                self.vy = -170
                self.vx = -self.edge*220
                self.glide_pending = False
                self.say("sparkle",1.3,True)

    def ledge(self,hwnd,cut=True):
        if hwnd == self.V7_CLOUD:
            return self.v7_cloud
        r = bounds(hwnd)
        if r is None:
            return None
        wl,wt,wr,wb = self.area
        a = max(wl,r.left)+HW+P-CX
        b = min(wr,r.right)-HW-P-CX
        if cut and hwnd in self.v7_segs:
            a, b = max(a, self.v7_segs[hwnd][0]), min(b, self.v7_segs[hwnd][1])
        if r.top < wt+10*P+8 or r.top > wb-40 or b-a<36:
            return None
        return a,b,r.top-BODY_Y-FEET

    def leave_perch(self,fall=False):
        if self.perch:
            self.perch = None
            self.update_bounds()
            if fall and self.on_ground():
                self.poke()
                self.act = None
                self.state = "fly"
                self.vx = self.vy = 0
                self.glide_pending = False
                self.candidate = None
                self.last_walk = self.t+3

    def visit(self,manual=True):
        if not self.on_ground():
            return False
        goal = self.v7_place()
        where = self.ledge(goal)
        if not where:
            return False
        self.leave_perch()
        self.poke()
        self.act = None
        self.state = "visit"
        self.perch = goal
        self.timer = 0.
        self.launch = self.x,self.y
        self.aim = clamp(self.x,where[0],where[1])
        self.say("star")
        return True

    def walk_ledge(self):
        self.state = "walk"
        self.act = None
        self.dir = 1 if self.x<(self.xmax+self.xmin)/2 else -1
        self.speed = 55
        self.timer = 5
        self.last_walk = self.t+12

    def step_visit(self,dt):
        point = self.ledge(self.perch)
        if not point:
            self.leave_perch()
            self.state = "fly"
            self.vx = self.vy = 0
            return
        self.timer += dt
        f = min(1,self.timer/.82)
        q = f*f*(3-2*f)
        self.x = self.launch[0]*(1-q)+clamp(self.aim,*point[:2])*q
        self.y = max(self.ymin,self.launch[1]*(1-q)+point[2]*q-120*math.sin(f*math.pi))
        if f>=1:
            self.state = "walk"
            self.update_bounds()
            self.y = self.ground
            self.walk_ledge()

    def platform_check(self,old_y):
        if (not self.options["ledges"] or self.perch or self.t<self.last_walk or
                self.vy<=0 or self.state not in ("fly","jet","canopy")):
            return
        for hwnd in {self.candidate, *self.v7_segs} - {None}:
            point = self.ledge(hwnd)
            if point and point[0]<=self.x<=point[1] and old_y<=point[2]<=self.y:
                self.perch = hwnd
                self.update_bounds()
                self.land(.2)
                self.walk_ledge()
                return

    def refresh_weather(self):
        try:
            result = weather()
            if isinstance(result, tuple):
                self.rain = bool(result[0])
                self.temperature = result[1] if len(result) > 1 else None
                code = result[2] if len(result) > 2 else 0
            else:
                self.rain = bool(result)
                self.temperature = None
                code = 0
            self.ag_weather_updated(code)
            self.weather_ok = True
        except (OSError,ValueError,KeyError,TypeError):
            self.weather_ok = False
            self.rain = False
            self.temperature = None
            self.ag_weather_updated(0)

    def beat(self,now):
        opt = self.options
        interval = clamp(now-self.last_beat,0,3)
        local = time.localtime()
        today = time.strftime("%Y-%m-%d",local)
        self.friend_visit(today)
        self.last_beat = now
        idle = idle_seconds()
        resting = self.state=="sleep"
        opt["energy"] = clamp(opt["energy"]+interval*(.15 if resting else -.006),0.,100.)
        opt["hunger"] = min(100.,opt["hunger"]+interval*.007)
        opt["joy"] = max(0.,opt["joy"]-interval*(.006 if opt["hunger"]>75 else .0015))
        if idle>=90:
            self.work_seconds = 0
        elif idle<60 and opt["breaks"]:
            self.work_seconds += interval
        if now-self.saved>=60:
            self.save()
            self.saved=now
        if now>=self.next_weather and opt["weather"]:
            self.next_weather = now+1200
            threading.Thread(target=self.refresh_weather,daemon=True).start()
        if opt["reactions"]:
            try:
                stamp = SIGNAL.stat().st_mtime_ns
                if stamp>self.last_signal:
                    with SIGNAL.open("r",encoding="ascii") as f:
                        signal = f.read(12).strip()
                    if signal in ("error","passed","commit"):
                        self.pending = ("celebrate" if signal=="passed" else signal,now+15)
                        self.last_signal = stamp
            except (OSError,ValueError):
                pass
        low = battery_low()
        if not low:
            self.low = False
        if resting or not self.on_ground() or self.state=="land" or idle>=90:
            return
        if self.extras_focus:
            self.work_seconds = 0  # Pomodoro already plans the breaks
        if self.total_on_stage():
            return  # a waiting VS Code reaction still expires on its own
        if self.pending:
            a,expiry = self.pending
            self.pending = None
            if now<expiry:
                self.perform(a)
                return
        if self.t<self.manual_end:
            return
        if low and not self.low:
            self.low=True
            self.perform("plug")
            if not self.options["v8_watch"]:
                self.tell("Şarjım azalıyor!",4)
            return
        if self.work_seconds >= 3000:
            self.work_seconds = 0
            self.tell("Biraz mola verelim mi?",7)
            self.say("coffee",3,True)
            return
        if 5<=local.tm_hour<12 and opt["greeted"]!=today:
            msgs = (f"Günaydın {AD}!", f"{AD}, bugün ne yapıyoruz?",
                    f"{AD}, kahveler benden!", f"{AD}, yeni güne hazırız!")
            yesterday = self.friend_yesterday(today)
            opt["greeting"] = (opt["greeting"]+random.randint(1,len(msgs)-1))%len(msgs)
            opt["greeted"] = today
            self.wave = 2
            self.say("sun",2,True)
            if yesterday:
                self.tell(f"{AD}, dünkü etkinliğimiz\n{yesterday[-1]}", 6)
            else:
                self.tell(msgs[opt["greeting"]],5)
            self.save()
            return
        if self.extras_focus or self.following or self.caption_end>self.t or self.world_busy():
            return
        if now>self.attention:
            self.attention = now+900
            self.wave = 2
            self.say("heart",2,True)
            self.tell(f"{AD}, kurabiye var mı?" if opt["hunger"]>65 else f"{AD}, buradayım!",4)
        elif self.playing and opt["music"] and now>=self.next_dance:
            self.next_dance = now+25
            self.perform("dance",7)
            self.manual_end = 0
        elif self.rain and opt["weather"] and now>=self.next_rain:
            self.next_rain = now+65
            self.perform("umbrella")
            self.manual_end = 0



    # ---------------- helpers ----------------
    def update_bounds(self):
        lost = self.v9_check()
        wl, wt, wr, wb = self.area
        self.xmin = wl - (CX - HW - P)
        self.xmax = wr - (CX + HW + P)
        self.ground = wb - (BODY_Y + FEET)
        self.ymin = wt - (BODY_Y - TOP)
        if lost and not self.perch:
            self.x = clamp(self.x, self.xmin, self.xmax)
            if self.on_ground():
                self.y = self.ground
        if self.perch and getattr(self,"state",None)!="visit":
            ledge = self.ledge(self.perch) or self.v9_carried(self.perch)
            if ledge:
                self.xmin,self.xmax,self.ground = ledge
                self.x = clamp(self.x,self.xmin,self.xmax)
                self.y = self.ground
            else:
                self.v6_fell = self.t
                self.v10_lost_seat(self.perch)

    def say(self, kind, dur=1.8, force=False):
        if self.emote and not force and self.emote[1] < 0.6:
            return
        self.emote = [kind, 0.0, dur]

    def poke(self):
        self.chasing = False
        self.following = None
        self.activity.reset()

    def follow_activity(self, target):
        if self.v10_show or self.extras_focus or self.t < self.extras_shelter or self.ag_blocks_follow(target):
            return
        if target != "sleep" and self.magic_wake():
            return
        if not self.on_ground() or self.state == "land":
            return
        if self.state == "sleep" and self.following != "sleep":
            return  # a nap explicitly chosen from the right-click menu
        if target=="laptop" and self.t<self.manual_end and self.act not in ("dance","umbrella"):
            return
        if target == self.following:
            return
        if target == "sleep":
            self.act = None
            self.state = "sleep"
            self.zzz_t = 0.0
            self.wave = self.happy = 0.0
        elif target == "laptop":
            self.start_act("laptop")
        else:
            self.state = "idle"
            self.act = None
            self.timer = 1.5
            self.wave = 1.0 if self.following == "sleep" else 0.0
            self.say("sun" if self.wave else "sparkle", 1.2, force=True)
        if target:
            self.timer = math.inf  # the next activity change ends this animation
        self.following = target

    def on_ground(self):
        return self.state in ("idle", "walk", "sit", "sleep", "act", "land")

    def hop(self, vy):
        self.leave_perch()
        self.act = None
        self.state = "fly"
        self.glide_pending = False
        self.vy = vy
        self.vx = random.uniform(-120, 120)
        self.happy = 0.8
        self.poke()

    def rocket_up(self):
        self.leave_perch()
        self.act = None
        self.state = "jet"
        self.jet_mode = "up"
        self.timer = random.uniform(0.6, 0.9)
        self.vx = random.uniform(-150, 150)
        self.say("!")
        self.poke()

    def drop_from_top(self):
        self.leave_perch()
        self.poke()
        self.act = None
        self.y = self.ymin + 20
        self.vx = random.uniform(-80, 80)
        self.vy = 0
        self.wing = 0.0
        self.glide_pending = False
        self.state = "fly"

    def toggle_sleep(self):
        if self.state == "sleep":
            self.state = "idle"
            self.timer = 1.0
            self.ag_on_manual_wake()
            self.bond("Uyandırma")
            self.say("sun")
        elif self.on_ground():
            self.act = None
            self.state = "sleep"
            self.timer = random.uniform(25, 45)
            self.bond("Uyku vakti")
        self.poke()

    def start_act(self, kind):
        if not self.on_ground():
            return
        self.following = None
        self.state = "act"
        self.act = kind
        self.act_t = 0.0
        self.timer = random.uniform(5, 9) if kind != "dance" else random.uniform(3.5, 5)
        self.say(ACTIONS[kind][1], 2.0, force=True)

    # ---------------- input ----------------
    def press(self, e):
        if self.magic_press(e) or self.buddy_press(e):
            return
        if self.extras_press(e):
            return
        self.contact()
        self.manual_end = self.caption_end = 0
        self.leave_perch()
        if self.state == "sleep":
            self.ag_on_manual_wake()
            self.say("!", force=True)
        self.ag_on_press()
        self.v11_clear()
        self.v12_clear()
        self.v13_clear()
        self.v14_clear()
        self.act = None
        self.state = "held"
        self.glide_pending = False
        self.wing = 0.0
        self.off = (e.x_root - self.x, e.y_root - self.y)
        self.press_pos = (e.x_root, e.y_root)
        self.moved = False
        self.v7_press_t, self.v7_flight, self.v7_thanks, self.v7_woozy_until = self.t, None, False, 0.0
        self.hist = [(time.perf_counter(), e.x_root, e.y_root)]
        self.poke()

    def motion(self, e):
        if self.magic_motion(e):
            return
        if self.extras_motion(e):
            return
        if self.state != "held":
            return
        if self.v9_many:
            under = self.v9_at(e.x_root, e.y_root)
            if under and under != self.area:
                self.v9_set(under)
        self.x = e.x_root - self.off[0]
        self.y = min(self.ground, e.y_root - self.off[1])
        now = time.perf_counter()
        self.hist.append((now, e.x_root, e.y_root))
        self.hist = [h for h in self.hist if now - h[0] < 0.12]
        if not self.moved and math.hypot(e.x_root - self.press_pos[0],
                                         e.y_root - self.press_pos[1]) > 5:
            self.moved = True
            self.say("!", 1.0, force=True)

    def release(self, e):
        if self.magic_release(e):
            return
        if self.extras_release(e):
            return
        if self.state != "held":
            return
        self.poke()
        if not self.moved:
            if self.v7_click():
                return
            self.say("heart", force=True)
            self.bond("Sevme")
            self.happy = 1.5
            self.wave = 1.2
            self.hop(-380)
            return
        now = time.perf_counter()
        pts = [h for h in self.hist if now - h[0] < 0.12]
        vx = vy = 0.0
        if len(pts) >= 2 and pts[-1][0] - pts[0][0] > 0.005:
            dt = pts[-1][0] - pts[0][0]
            vx = (pts[-1][1] - pts[0][1]) / dt
            vy = (pts[-1][2] - pts[0][2]) / dt
        sp = math.hypot(vx, vy)
        if sp>650:
            self.throws = [v for v in self.throws if now-v<25]+[now]
            if len(self.throws)>=3:
                self.sulk = True
                self.throws.clear()
                self.options["joy"] = max(0.,self.options["joy"]-15.)
        if sp > 3400:
            vx, vy = vx * 3400 / sp, vy * 3400 / sp
        self.vx, self.vy = vx, vy
        self.v7_released(sp)
        if vy > 300:
            self.state = "jet"
            self.jet_mode = "brake"
            self.rot = wrap(self.rot)
        else:
            self.state = "fly"
            self.glide_pending = vy < -1000

    def popup(self, e):
        self.contact()
        v=self.options
        self.menu.entryconfigure(0,label=f"Açlık %{v['hunger']:.0f}   ·   Enerji %{v['energy']:.0f}   ·   Mutluluk %{v['joy']:.0f}")
        self.prefs["startup"].set(startup_on())
        self.total_sync()
        self.world_menu_open = True
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.world_menu_open = False
            self.menu.grab_release()

    # ---------------- loop ----------------
    def tick(self):
        delay = 500  # after an unexpected error the pet keeps living instead of freezing for good
        try:
            delay = self.tick_once()
        finally:
            if not self.stop.is_set():
                self.root.after(delay, self.tick)

    def tick_once(self):
        now = time.perf_counter()
        gap = now - self.last
        dt = min(0.05, gap)
        self.last = now
        if gap > 90 and self.extras_focus:  # the PC slept: that time was not spent studying
            self.extras_focus = (self.extras_focus[0], self.extras_focus[1] + gap)
        self.extras_step_pomodoro()
        if now>=self.next_poll:
            self.next_poll = now + 0.15
            hwnd = user32.GetForegroundWindow()
            hide = self.live and self.options["hide"] and self.state!="held" and fullscreen(hwnd) and self.v9_must_hide(hwnd)
            if hide and not self.hidden:
                self.hidden = True
                self.root.withdraw()
                self.house_hide()
                self.ag_hide_windows()
                self.v5_bot_hide()
                self.v6_hide()
                self.activity.listen(False)
                self.activity.focus = None
                self.activity.reset()
            if hide:
                if self.live:
                    self.cl_trip_check()
                    if now >= self.total_hidden_next:  # self.t stands still while hidden
                        self.total_hidden_next = now + 5
                        self.life_next = self.t
                        self.life_step(5)
                        if time.monotonic() - self.saved >= 60:
                            self.saved = time.monotonic()
                            self.save()
                return 420
            if self.hidden:
                self.hidden = False
                self.root.deiconify()
                self.root.attributes("-topmost",True)
            if self.live:
                r = bounds(hwnd)
                if r and hwnd != self.candidate:
                    if self.perch and self.perch!=hwnd and self.state!="visit" and not self.v7_seat_ok():
                        self.v6_fell = self.t
                        self.leave_perch(True)
                    self.candidate = hwnd
                if self.perch and self.state!="visit":
                    self.update_bounds()
                target = self.activity.poll(time.monotonic())
                self.cl_activity(target)
                if self.sulk and self.on_ground() and self.state!="land":
                    self.sulk = False
                    self.perform("sulk")
                    self.tell("Küstüm işte…")
                    self.v7_upset()
                self.follow_activity(target)
                if now>=self.next_beat:
                    self.next_beat = now+1
                    self.beat(time.monotonic())
        self.t += dt
        self.bounds_t += dt
        if self.bounds_t > 1.0:
            self.bounds_t = 0.0
            self.update_bounds()
        try:
            self.ptr = self.root.winfo_pointerxy()
        except tk.TclError:
            pass
        old_y = self.y
        self.v7_auto = True
        try:
            self.step(dt)
        finally:
            self.v7_auto = False
        if self.live:
            self.platform_check(old_y)
        self.step_particles(dt)
        self.house_step(dt)
        self.magic_step(dt)
        self.extras_step(dt)
        self.buddy_step(dt)
        self.v7_auto = True  # from here on he speaks on his own account
        try:
            self.ag_step(dt)
            self.cl_step(dt)
            self.world_step(dt)
            self.life_step(dt)
            self.v3_step(dt)
            self.v5_step(dt)
            self.v6_step(dt)
            self.v7_step(dt)
            self.v8_step(dt)
            self.v10_step(dt)
            self.v11_step(dt)
            self.v12_step(dt)
            self.v13_step(dt)
            self.v14_step(dt)
        finally:
            self.v7_auto = False
        self.v10_camp_show()
        self.v11_prop_show()
        if self.v3_should_redraw():
            self.draw()
        geom = (int(self.x), int(self.y))
        if geom != getattr(self, "v3_last_geom", None):
            self.v3_last_geom = geom
            self.root.geometry(f"+{geom[0]}+{geom[1]}")
        if self.state == "act" and self.act in self.V5_CALM_ACTS and not self.v3_scene and not self.world_scene and not self.ag_scene:
            return 33  # reading does not need 60 frames a second
        return 45 if self.state in ("sleep","sit","idle") and not self.particles and not self.ag_needs_fast_tick() and not self.world_needs_fast_tick() and not self.v3_needs_fast_tick() and not self.v8_show and not self.v10_fast() and not self.v11_fast() and not self.v13_fast() else 16

    def walls(self):
        if self.v9_over():
            return
        if self.x < self.xmin:
            self.x = self.xmin
            self.v7_bump(abs(self.vx))
            self.vx = abs(self.vx) * 0.6
            self.gdir = 1
        elif self.x > self.xmax:
            self.x = self.xmax
            self.v7_bump(abs(self.vx))
            self.vx = -abs(self.vx) * 0.6
            self.gdir = -1
        if self.y < self.ymin:
            self.y = self.ymin
            self.vy = abs(self.vy) * 0.4

    def land(self, squish, hold=0.5):
        self.y = self.ground
        self.vx = self.vy = 0.0
        self.state = "land"
        self.timer = hold
        self.squish = max(self.squish, squish)
        self.glide_pending = False
        for _ in range(8):
            self.puff(random.uniform(-HW, HW), FEET, random.uniform(-90, 90), random.uniform(-60, -10))

    def open_canopy(self, kind):
        self.state = "canopy"
        self.canopy = kind
        self.wing = 0.0
        self.gdir = 1 if self.vx >= 0 else -1
        self.rot = wrap(self.rot)

    def step(self, dt):
        st = self.state
        height = self.ground - self.y

        if st in ("approach","climb"):
            self.step_climb(dt)
        elif st == "descend":
            self.v13_descend_step(dt)
        elif st == "hang":
            self.v10_hang_step(dt)
        elif st == "cross":
            self.v9_cross_step(dt)
        elif st == "visit":
            self.step_visit(dt)
        elif st == "fly":
            self.vy += GRAVITY * dt
            self.rot += self.vx * dt * 0.011
            if self.vy > 0 and height > 140 and self.glide_pending:
                self.open_canopy("glider")
                self.say("note", 2.2)
            elif self.vy > 320 and height > 380:
                self.open_canopy("chute")
                self.say("sparkle", 1.5)
            elif self.vy > 650 and height < 60 + self.vy * 0.28:
                self.state = "jet"
                self.jet_mode = "brake"
                self.rot = wrap(self.rot)
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.walls()
            if self.y >= self.ground:
                if self.vy > 420:
                    self.y = self.ground
                    self.squish = min(1.0, self.vy / 1600)
                    self.vy = -self.vy * 0.32
                    self.vx *= 0.7
                    if self.squish > 0.6:
                        self.dizzy = 1.4
                        self.say("dizzy", 1.4)
                else:
                    self.land(0.35, 0.3)

        elif st == "jet":
            self.jet = min(1.0, self.jet + dt * 6)
            if self.jet_mode == "up":
                self.vy += (-650 - self.vy) * min(1.0, dt * 4)
                self.power = 1.0
                self.timer -= dt
                if self.timer <= 0 or self.y < self.ymin + 30:
                    self.state = "fly"
                    self.glide_pending = random.random() < 0.6
            else:
                target = 170 if height > 140 else 55
                self.vy += (target - self.vy) * min(1.0, dt * 4.5)
                self.power = clamp((self.vy - target) / 500 + 0.35, 0.3, 1.0)
                self.vx *= 1 - min(1.0, dt * 2)
            self.rot *= 1 - min(1.0, dt * 7)
            self.rot += math.sin(self.t * 30) * 0.004
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.walls()
            self.spawn_smoke()
            if self.y >= self.ground:
                self.land(0.3, 0.6)
                if random.random() < 0.6:
                    self.say("sparkle")

        elif st == "canopy":
            self.wing = min(1.0, self.wing + dt * 3)
            if self.canopy == "glider":
                self.vy += (75 - self.vy) * min(1.0, dt * 3)
                self.vx += (self.gdir * 150 - self.vx) * min(1.0, dt * 1.2)
                self.sway = math.sin(self.t * 1.8) * 0.12 * self.wing
                self.rot += (self.gdir * 0.12 - self.rot) * min(1.0, dt * 4)
                if random.random() < dt * 0.25:
                    self.say("note", 1.6)
            else:
                self.vy += (115 - self.vy) * min(1.0, dt * 3.5)
                self.vx += (math.sin(self.t * 1.1) * 45 - self.vx) * min(1.0, dt * 1.5)
                self.sway = math.sin(self.t * 2.0) * 0.2 * self.wing
                self.rot *= 1 - min(1.0, dt * 5)
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.walls()
            if self.y >= self.ground:
                self.collapse = self.gdir if self.canopy == "glider" else random.choice((-1, 1))
                self.land(0.25, 0.7)
                self.happy = 1.2
                self.say(random.choice(["sparkle", "star", "heart"]))

        elif st == "land":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = random.uniform(0.8, 2.0)

        elif st == "idle":
            self.timer -= dt
            if self.timer <= 0:
                self.pick_action()

        elif st == "walk":
            if self.chasing:
                gap = self.ptr[0]-self.x-CX
                self.dir = 1 if gap>=0 else -1
                if abs(gap)<HW and abs(self.ptr[1]-self.y-BODY_Y)<100:
                    self.wave = self.happy = 1.2
                    self.say("heart",1.5,True)
                    self.timer=0
                    self.chasing=False
            self.x += self.dir * self.speed * self.v11_walk_scale() * dt
            self.phase += dt * (10 if self.speed < 100 else 20)
            if self.speed > 100 and random.random() < dt * 14:
                self.puff(-self.dir * HW * 0.6, FEET, -self.dir * random.uniform(30, 80),
                          random.uniform(-50, -15))
            if self.x < self.xmin:
                self.x, self.dir = self.xmin, 1
            elif self.x > self.xmax:
                self.x, self.dir = self.xmax, -1
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = random.uniform(1.0, 3.0)

        elif st == "act":
            self.act_t += dt
            self.step_act(dt)
            self.timer -= dt
            if self.timer <= 0:
                done = self.act
                self.house_finish(done)
                self.act = None
                self.state = "idle"
                self.timer = random.uniform(1.5, 3.0)
                if done == "think":
                    self.say("idea", 1.8, force=True)
                    self.happy = 1.0
                elif done in ("hammer", "laptop"):
                    self.say(random.choice(["star", "sparkle"]), force=True)
                    self.happy = 1.0

        elif st == "sit":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = 1.0

        elif st == "sleep":
            self.zzz_t -= dt
            if self.zzz_t <= 0:
                self.zzz_t = 2.6
                self.say("zzz", 2.2, force=True)
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = 1.0
                self.say("sun", force=True)
                self.wave = 1.0

        # shared easing
        if self.state != "jet":
            self.jet = max(0.0, self.jet - dt * 4)
            self.power = 0.0
        if self.state != "canopy" and self.wing > 0:
            self.wing = max(0.0, self.wing - dt * 1.6)
            self.sway *= 1 - min(1.0, dt * 3)
        if self.state == "act" and self.act == "friend_flip":
            self.rot = math.tau * clamp(self.act_t / 2.8, 0, 1)
        elif self.on_ground() and not (self.state == "act" and self.act == "dance"):
            self.rot = wrap(self.rot)
            self.rot *= 1 - min(1.0, dt * 8)
        if self.state == "held":
            mvx = 0.0
            if len(self.hist) >= 2:
                d = self.hist[-1][0] - self.hist[0][0]
                if d > 0.005:
                    mvx = (self.hist[-1][1] - self.hist[0][1]) / d
            self.rot += (clamp(-mvx * 0.0005, -0.6, 0.6) - self.rot) * min(1.0, dt * 10)

        # cursor nearby
        cx, cy = self.world_center()
        near = math.hypot(self.ptr[0] - cx, self.ptr[1] - cy) < 120
        if near and self.state in ("idle", "walk", "sit", "act"):
            self.near_t += dt
            if self.state == "walk" and not self.chasing and not self.v10_plan:
                self.state = "idle"
                self.timer = 2.0
            if self.near_t > 1.2 and self.heart_cd <= 0:
                self.say("heart")
                self.wave = 1.0
                self.heart_cd = 12.0
        else:
            self.near_t = 0.0
        self.heart_cd -= dt

        if self.state in ("idle", "walk", "sit"):
            self.next_emote -= dt
            if self.next_emote <= 0:
                self.next_emote = random.uniform(8, 18)
                self.say(random.choice(["note", "heart", "?", "sparkle", "dots", "sun", "flower", "star"]))

        if self.emote:
            self.emote[1] += dt
            if self.emote[1] >= self.emote[2]:
                self.emote = None

        self.squish = max(0.0, self.squish - dt * 3)
        self.dizzy = max(0.0, self.dizzy - dt)
        self.happy = max(0.0, self.happy - dt)
        self.wave = max(0.0, self.wave - dt)
        self.next_blink -= dt
        if self.next_blink <= 0:
            self.blink = 0.13
            self.next_blink = random.uniform(2.0, 5.0)
        self.blink = max(0.0, self.blink - dt)

    def step_act(self, dt):
        a = self.act
        if a == "laptop":
            if random.random() < dt * 9:
                self.spark(random.uniform(-2.5 * P, 2.5 * P), 4.2 * P, random.uniform(-30, 30),
                           random.uniform(-120, -70), "key")
            if random.random() < dt * 0.3:
                self.say(random.choice(["dots", "?", "!"]), 1.2)
        elif a == "hammer":
            s = math.sin(self.act_t * 7)
            if s < -0.97 and self.prev_swing >= -0.97:
                hx, hy = self.hammer_head()
                for _ in range(6):
                    self.spark(hx, hy, random.uniform(-160, 160), random.uniform(-260, -60), "spark")
                self.squish = max(self.squish, 0.08)
            self.prev_swing = s
        elif a == "coffee":
            if random.random() < dt * 4:
                self.spark(5.2 * P + random.uniform(-3, 3), 1.0 * P, random.uniform(-10, 10),
                           random.uniform(-60, -35), "steam")
        elif a == "dance":
            if self.squish == 0 and random.random() < dt * 2.5:
                self.squish = 0.25
            self.rot = math.sin(self.act_t * 8) * 0.18
            if random.random() < dt * 0.8:
                self.say(random.choice(["note", "sparkle", "heart"]), 1.2)
        elif a == "think":
            if self.act_t > 1.0 and random.random() < dt * 0.4:
                self.say("dots", 1.5)

    def pick_action(self):
        if self.extras_focus or self.t < max(self.extras_study_until, self.extras_shelter) or self.ag_blocks_pick():
            self.state, self.timer = "idle", 1.0
            return
        if self.v11_pick() or self.v12_pick() or self.v14_pick() or self.v10_pick() or self.v9_pick() or self.v7_pick() or self.v6_pick() or self.v5_pick() or self.magic_pick():
            return
        self.chasing = False
        level = self.options["level"]
        if self.perch and self.t>self.last_walk and random.random()<.42:
            self.v13_descend()
            return
        if time.localtime().tm_hour in (23,0,1,2,3,4) and random.random()<.18:
            self.start_act(random.choice(("yawn","coffee")))
            return
        if (level==0 or self.options["energy"]<20) and random.random()<.72:
            self.state = "sit"
            self.timer = random.uniform(5,12)
            return
        if level and random.random() < (.12 if level==1 else .27):
            if self.options["ledges"] and not self.perch and self.t>self.last_walk and self.visit(False):
                return
            random.choice([self.climb,self.chase])()
            return
        r = random.random()
        if r < 0.30:
            self.state = "walk"
            self.dir = random.choice((-1, 1))
            self.speed = (140 if random.random() < (0,.3,.75)[level] else 55) * self.v6_pace()
            self.timer = random.uniform(1.5, 5.0) if self.speed < 100 else random.uniform(1.0, 2.5)
        elif r < 0.62:
            self.start_act(self.v5_choose_act())
        elif r < 0.70:
            self.hop(-500)
        elif r < 0.75:
            self.rocket_up()
        elif r < 0.87:
            self.state = "sit"
            self.timer = random.uniform(3, 8)
        else:
            self.timer = random.uniform(1.5, 4.0)

    def world_center(self):
        return self.x + CX, self.y + BODY_Y

    # ---------------- particles (world coords) ----------------
    def add_particle(self, lx, ly, vx, vy, kind, life, grav=0.0):
        px, py = self.tf(lx, ly)
        self.particles.append([self.x + px, self.y + py, vx, vy, 0.0, life, kind, grav])

    def spawn_smoke(self):
        for side in (-1, 1):
            if random.random() < 0.7:
                self.add_particle(side * 4 * P, 5.5 * P + 22 * self.power,
                                  random.uniform(-40, 40) + self.vx * 0.2,
                                  self.vy * 0.3 + random.uniform(180, 260), "smoke",
                                  random.uniform(0.35, 0.6))

    def puff(self, lx, ly, vx, vy):
        self.add_particle(lx, ly, vx, vy, "dust", random.uniform(0.3, 0.5))

    def spark(self, lx, ly, vx, vy, kind):
        if kind == "spark":
            self.add_particle(lx, ly, vx, vy, kind, random.uniform(0.25, 0.45), 900)
        elif kind == "key":
            self.add_particle(lx, ly, vx, vy, kind, 0.5, 200)
        else:
            self.add_particle(lx, ly, vx, vy, kind, random.uniform(0.7, 1.1))

    def step_particles(self, dt):
        keep = []
        for p in self.particles:
            p[4] += dt
            if p[4] < p[5]:
                p[3] += p[7] * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                if p[6] in ("smoke", "dust"):
                    p[2] *= 0.95
                    p[3] *= 0.92
                keep.append(p)
        self.particles = keep[-120:]

    # ---------------- drawing ----------------
    def tf(self, px, py):
        px *= self._sx
        py *= self._sy
        c, s = math.cos(self._rot), math.sin(self._rot)
        return (self._bx + px * c - py * s, self._by + px * s + py * c)

    def rect(self, x0, y0, x1, y1, fill):
        pts = [*self.tf(x0, y0), *self.tf(x1, y0), *self.tf(x1, y1), *self.tf(x0, y1)]
        self.c.create_polygon(pts, fill=fill, outline="")

    def block(self, x, y, w, h, color=CLAY):
        """Pixel coordinates relative to the centre of the torso."""
        self.rect(x * P, y * P, (x + w) * P, (y + h) * P, color)

    def line(self, pts, **kw):
        flat = []
        for x, y in pts:
            flat.extend(self.tf(x, y))
        self.c.create_line(flat, **kw)

    def hammer_head(self):
        ang = -1.25 + 1.55 * (0.5 - 0.5 * math.sin(self.act_t * 7))
        hx, hy = 6.6 * P, 0.6 * P
        return hx + math.cos(ang) * 3.4 * P, hy + math.sin(ang) * 3.4 * P

    def draw(self):
        c = self.c
        c.delete("all")
        if self.world_pet_in_house():
            self.world_draw_desktop_badge()
            return
        sitting = self.state in ("sit", "sleep") or (self.state == "act" and self.act in ("read", "coffee"))
        bob = 0.0
        if self.state in ("walk","approach","climb","cross"):
            bob = -abs(math.sin(self.phase)) * (3 if self.speed < 100 else 5)
        elif self.state == "sleep":
            bob = math.sin(self.t * 2) * 1.2
        pose = self.v5_pose()
        bob += pose.get("bob", 0.0)
        sq = self.squish + pose.get("sq", 0.0)
        self._sx = 1 + 0.25 * sq
        self._sy = 1 - 0.25 * sq
        self._bx = CX
        offset = bob + P * 1.25 * self.v11_sit_k(sitting)
        self._by = BODY_Y + FEET * (1 - self._sy) + offset
        self._rot = self.rot + self.buddy_rotation() + pose.get("rot", 0.0)

        self.house_back()
        if self.magic_back():
            return
        self.draw_particles()
        if self.wing > 0.01:
            self.draw_canopy()

        if self.state == "jet" and self.power > 0:
            for side in (-1, 1):
                x = side * 4 * P
                top = 5.5 * P
                L = (14 + 34 * self.power) * random.uniform(0.8, 1.15)
                outer = [*self.tf(x - 5, top), *self.tf(x + 5, top), *self.tf(x + 2.5, top + L * 0.6),
                         *self.tf(x, top + L), *self.tf(x - 2.5, top + L * 0.6)]
                inner = [*self.tf(x - 2.5, top), *self.tf(x + 2.5, top), *self.tf(x, top + L * 0.55)]
                c.create_polygon(outer, fill=FIRE_O, outline="")
                c.create_polygon(inner, fill=FIRE_Y, outline="")

        if self.act == "hammer" and self.state == "act":
            self.rect(7.4 * P, 2.6 * P, 10.8 * P, 5.5 * P, WOOD)
            self.rect(7.4 * P, 2.6 * P, 10.8 * P, 3.1 * P, WOOD_D)
            self.rect(8.9 * P, 2.6 * P, 9.3 * P, 5.5 * P, WOOD_D)

        self.v8_big_draw(False)
        self.v7_back()
        self.v13_back()
        self.v14_back()
        self.ag_back()
        self.world_back()
        self.v3_back()
        capture = self.album_pending is not None
        if capture:
            first = len(c.find_all())
        # Four alternating feet. Keep the planted pair on the floor as the body bobs.
        stride = 0.0
        if self.state in ("walk","approach","climb","cross"):
            stride = math.sin(self.phase) * (0.75 if self.speed < 100 else 1.1) * pose.get("step", 1)
        elif self.state == "held":
            stride = math.sin(self.t * 16) * 0.65
        elif self.act == "dance":
            stride = math.sin(self.act_t * 8) * 0.8
        if not self.v13_sleep_legs(pose):
            for x, sign in ((-4, 1), (-2, -1), (2, 1), (4, -1)):
                lift = max(0.0, stride * sign)
                if x == 4:
                    lift += pose.get("foot", 0.0)
                if "legs" in pose:
                    swing = math.sin(pose["legs"] * 3 + x)
                    self.block(x - 0.5 + swing * .4, 3, 1, 3.1 + swing * .5)
                    continue
                self.block(x - 0.5, 3, 1, 2.5 - lift - (offset - pose.get('air', 0.0)) / (P * self._sy))

        self.block(-5.5, -3.5, 11, 7)

        if self.jet > 0.02:
            s = self.jet
            for side in (-1, 1):
                x = side * 4 * P
                self.rect(x - 0.7 * P * s, 3.1 * P, x + 0.7 * P * s, 5.5 * P, METAL)
                self.rect(x - 0.9 * P * s, 4.95 * P, x + 0.9 * P * s, 5.5 * P, METAL_D)

        if self.act!="sulk" and not self.v10_turned():
            self.draw_face()
        if self.state == "act":
            self.draw_act()
        else:
            self.draw_arms()
        self.costume_draw()
        if capture:
            pose = self.album_capture(first)
        self.ag_on_body()
        self.world_on_body()
        self.v3_on_body()
        self.house_front()
        self.magic_front()
        self.extras_front()
        if capture:
            friend_start = len(c.find_all())
        self.buddy_draw()
        if capture:
            self.album_save_pose(pose + self.album_capture(friend_start))
        self.ag_front()
        self.cl_draw()
        self.world_front()
        self.v3_front()
        self.v6_front()
        self.v7_front()
        self.v8_big_draw(True)
        self.v10_draw()
        self.v12_draw()
        self.v13_draw()
        self.v14_draw()
        if self.caption_end>self.t:
            self.draw_caption()
        elif self.emote and not self.v7_dream:
            self.draw_emote()

    def draw_particles(self):
        c = self.c
        for p in self.particles:
            k = p[4] / p[5]
            x, y = p[0] - self.x, p[1] - self.y
            kind = p[6]
            if kind in ("smoke", "dust"):
                r = (3 + 7 * k) if kind == "smoke" else (2 + 4 * k)
                col = SMOKE[min(3, int(k * 4))]
                c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")
            elif kind.startswith("paper"):
                palette = ("#FFBE43","#77CFB0","#FC6476","#B996FA","#80C8FF")
                w = 1+abs(math.cos(15*k))*3
                c.create_rectangle(x-w,y-2,x+w,y+2,fill=palette[int(kind[-1])],outline="")
            elif kind == "spark":
                c.create_rectangle(x - 2, y - 2, x + 2, y + 2, fill="#FFD34D" if k < 0.5 else "#FF9F43", outline="")
            elif kind == "key":
                c.create_rectangle(x - 2, y - 2, x + 2, y + 2, fill="white", outline=METAL_D)
            elif kind == "steam":
                r = 2 + 3 * k
                c.create_oval(x - r, y - r, x + r, y + r, fill="#F2EFEA", outline="")

    def arm(self, side, y=0.5):
        self.block(-7.5 if side < 0 else 5.5, y - 1, 2, 2)

    def draw_arms(self):
        for side in (-1, 1):
            y = 0.5
            if self.wing > 0.3:
                y = -1.5
            elif self.state == "held":
                y = -0.5 + math.sin(self.t * 18 + side) * 1.2
            elif self.wave > 0 and side == 1:
                y = -2 + math.sin(self.t * 16) * 0.8
            elif self.state == "jet":
                y = -0.5
            elif self.state == "walk" and self.speed > 100:
                y += side * math.sin(self.phase) * 0.8
            elif self.state == "sleep":
                sy = self.v13_sleep_arm_y()
                if sy == "hide":
                    continue
                y = 1.6 if sy is None else sy
            else:
                y += self.v5_pose().get("arms", (0.0, 0.0))[side > 0]
            self.arm(side, y)

    def draw_act(self):
        a, t = self.act, self.act_t
        c = self.c
        if a == "laptop":
            self.arm(-1, 1.6)
            self.arm(1, 1.6)
            self.block(-4, 1.25, 8, 3.5, "#41434D")
            self.block(-3.7, 1.55, 7.4, 3.2, METAL_D)
            self.block(-4.7, 4.75, 9.4, 0.75, METAL)
            self.block(-1.0, 2.45, 0.4, 0.4, PAPER)
            self.block(-0.6, 2.85, 0.4, 0.4, PAPER)
            self.block(-1.0, 3.25, 0.4, 0.4, PAPER)
            self.block(0.1, 3.25, 1, 0.4, PAPER)
            tap = math.sin(t * 18) * 0.35
            for side in (-1, 1):
                self.block(side * 4.6 - 1, 2.5 + side * tap, 2, 1.35, SHADE)
                self.block(side * 4.6 - 1, 2.25 + side * tap, 2, 1.25)
        elif a == "hammer":
            self.arm(-1)
            hx, hy = 6.6 * P, 0.6 * P
            ex, ey = self.hammer_head()
            self.line([(hx, hy), (ex, ey)], width=4, fill=WOOD)
            ang = math.atan2(ey - hy, ex - hx)
            nx, ny = -math.sin(ang), math.cos(ang)
            self.line([(ex - nx * 7, ey - ny * 7), (ex + nx * 7, ey + ny * 7)], width=8, fill=METAL_D)
            self.arm(1, 0.6)
        elif a == "juggle":
            cols = ("#E5484D", "#F4B400", "#3B82F6")
            for i in range(3):
                ph = t * 5 + i * math.tau / 3
                bx = math.cos(ph) * 4.2 * P
                by = -7.2 * P + abs(math.sin(ph)) * -2.5 * P + 2.5 * P
                x, y = self.tf(bx, by)
                c.create_oval(x - 5, y - 5, x + 5, y + 5, fill=cols[i], outline="")
            up = math.sin(t * 10) > 0
            self.arm(-1, -1.5 if up else 0)
            self.arm(1, 0 if up else -1.5)
        elif a == "read":
            flip = (t % 3.0) > 2.7
            self.rect(-3.8 * P, 2.2 * P, 3.8 * P, 4.9 * P, "#5B7DB1")
            self.rect(-3.5 * P, 2.0 * P, -0.1 * P, 4.6 * P, PAPER)
            self.rect(0.1 * P, 2.0 * P, 3.5 * P, 4.6 * P, PAPER)
            for i in range(3):
                yy = (2.6 + i * 0.6) * P
                self.rect(-3.0 * P, yy, -0.7 * P, yy + 0.2 * P, "#C9C2B8")
                self.rect(0.7 * P, yy, 3.0 * P, yy + 0.2 * P, "#C9C2B8")
            if flip:
                self.rect(0.1 * P, 1.4 * P, 2.0 * P, 4.0 * P, PAPER)
            for side in (-1, 1):
                self.arm(side, 1.75)
                self.block(side * 4.5 - 1, 2.6, 2, 1.55)
        elif a == "coffee":
            sip = (t % 4.0) > 3.0
            mx, my = (3.85, 0.8) if sip else (5.0, 1.55)
            self.arm(-1)
            self.arm(1, my + 0.6)
            self.block(mx + 1, my + 0.45, 1.4, 1.5, PAPER)
            self.block(mx + 1.4, my + 0.85, 0.6, 0.7)
            self.block(mx - 1.5, my, 3, 2.45, PAPER)
            self.block(mx - 1.25, my + 0.15, 2.5, 0.5, "#c87a28" if self.v12_is_tea() else "#804529")
            if self.v12_is_tea():
                self.block(mx - 1.6, my + 0.3, 0.35, 1.3, "#e6dcc8")
                self.block(mx - 1.9, my + 1.4, 0.7, 0.7, "#e04858")
            self.block(mx - 1.25, my + 2.45, 2.5, 0.25, "#CDC3AE")
        elif a == "think":
            self.arm(-1)
            y = 1.35 + math.sin(t * 3) * 0.15
            self.block(1.0, y, 2.25, 2.15, SHADE)
            self.block(2.5, y + 1, 3.6, 1.65, SHADE)
            self.block(1.35, y + 0.35, 1.9, 1.8)
            self.block(2.5, y + 1.35, 3.6, 1.3)
        elif a == "dance":
            up = math.sin(t * 8) > 0
            self.arm(-1, -2 if up else 1)
            self.arm(1, 1 if up else -2)

        else:
            self.draw_extra()

    def draw_extra(self):
        if self.magic_pose() or self.friend_pose(self.act, self.act_t):
            return
        a,t = self.act,self.act_t
        b = self.block
        def stroke(coords,color,width=.4):
            self.line([(x*P,y*P) for x,y in coords],fill=color,width=max(1,round(width*P)))
        if a=="fish":
            self.arm(-1)
            bob = math.sin(t*3)*.5
            lift = max(0,math.sin(t*1.1)*3)
            b(8.2,4.7,8.4,.6,"#397FAB")
            b(9,4.35,6.5,.4,"#7CD1E6")
            b(10+bob,4.2,2,.35,PAPER)
            stroke([(6,1),(10,-6-lift),(13,-7-lift)],WOOD,.55)
            stroke([(13,-7-lift),(13+bob,3.6-lift*2)],"#DDD4C4",.2)
            self.arm(1)
            x,y = 13+bob,3.6-lift*2
            b(x-.45,y-1,.9,.65,"#FF6E55")
            b(x-.45,y-.35,.9,.45,PAPER)
            if lift>0:
                b(x-.9,y+.1,2,1,"#FFAD4B")
                b(x+1,y-.2,.8,1.5,"#F78D34")
                b(x-.55,y+.3,.32,.32,INK)
        elif a=="paint":
            self.arm(-1)
            for x in (9,14):
                stroke([(11.5,-5),(x,5.5)],WOOD,.6)
            b(7.8,-4.6,7.4,7.2,WOOD_D)
            b(8.2,-4.25,6.6,6.4,PAPER)
            b(8.55,-3.9,5.9,5.7,"#97D2E9")
            b(12.3,-3.2,1.25,1.25,"#FFDA55")
            for i in range(7):
                y = .25-1.55*math.sin(i*.68+t*.08)
                if i<=t*2:
                    b(8.55+i*.84,y,.88,1.82-y,"#438566")
            y = math.sin(t*6)*1.25
            self.arm(1,y)
            stroke([(6.6,y+.5),(9.8,y-1)],WOOD,.45)
            b(9.4,y-1.4,.85,.85,"#438566")
        elif a=="umbrella":
            self.arm(-1)
            stroke([(6.45,1.2),(6.45,-8.5)],"#855533",.55)
            self.arm(1)
            for i in range(-10,11):
                h = round(4*math.sqrt(max(0,1-(i/10.5)**2)))
                b(i-.5,-6.7-h,1.04,h+.7+(.55 if i%4 else 0),
                  ("#FAC04C","#FFE3A1")[(i//4)%2])
            b(-.5,-11.55,1,.95,WOOD_D)
            for i in range(9):
                x = -10+((i*7)%21)
                y = -17+(t*12+i*1.2)%6
                b(x,y,.28,.86,"#66B7EE")
        elif a=="plug":
            self.arm(-1)
            stroke([(6.6,1),(7.8,4.7),(11,4.7),(12,2.5),(12,-1)],"#A4A9B8",.55)
            self.arm(1)
            b(10.5,-3,3,2.4,"#E4E0DE")
            for x in (11,12.5):
                b(x,-4.2,.55,1.2,METAL)
            b(-2,1.45,4,1.5,PAPER)
            b(2,1.85,.45,.7,PAPER)
            b(-1.7,1.75,3.4,.9,INK)
            if math.sin(t*6)>0:
                b(-1.65,1.8,.7,.8,"#FA5045")
        elif a=="eat":
            self.arm(-1,1)
            self.arm(1,1)
            y=1.15+.8*abs(math.sin(t*4))
            b(-1.6,y,3.2,2.35,"#A36132")
            b(-1.15,y-.4,2.3,3.1,"#A36132")
            b(-1.35,y+.1,2.7,1.9,"#E8AC5B")
            b(-1,y-.25,2,2.6,"#E8AC5B")
            for x,j in ((-.9,0),(.3,.5),(-.45,1.4),(.7,1.5)):
                b(x,y+j,.45,.45,WOOD_D)
            for side in (-1,1):
                b(1.45*side-.65,y+.5,1.3,1.35)
        elif a=="error":
            self.arm(-1)
            y = -.35*math.sin(t*14)
            b(5,-3.7,2,3.9)
            b(4.3+y,-4.55,1.85,1.6)
            for x in (3.7,4.7):
                b(x+y,-5.6,.3,.65,"#F5C451")
        elif a=="yawn":
            self.arm(-1,-2)
            self.arm(1,-2)
            h=.6+1.7*abs(math.sin(t))
            b(-1,1,2,h,INK)
            b(-.5,1+h-.4,1,.4,"#FF916E")
        elif a=="sulk":
            self.arm(-1,1.6)
            self.arm(1,1.6)
            for i in range(3):
                b(2+i,-2.9+.48*i,.4,1.4,SHADE)
        elif a=="celebrate":
            for s in (-1,1):
                self.arm(s,-2+.7*math.sin(t*12))

    def draw_caption(self):
        self.v3_draw_caption()


    def draw_face(self):
        if self.magic_face():
            return
        cx, cy = self.world_center()
        lx = clamp((self.ptr[0] - cx) / 250, -1, 1) * 0.5 * P
        ly = clamp((self.ptr[1] - cy) / 250, -1, 1) * 0.4 * P
        if self.state == "walk" and self.near_t == 0:
            lx, ly = self.dir * 0.5 * P, 0
        elif self.state in ("fly", "canopy", "jet"):
            lx, ly = clamp(self.vx * 0.003, -1, 1) * 0.5 * P, 0
        elif self.state == "act" and self.near_t == 0:
            if self.act in ("laptop", "read"):
                lx, ly = 0, 0.45 * P
            elif self.act == "juggle":
                lx, ly = math.cos(self.act_t * 5) * 0.4 * P, -0.45 * P
            elif self.act == "think":
                lx, ly = -0.4 * P, -0.45 * P
            elif self.act == "hammer":
                lx, ly = 0.5 * P, 0.2 * P
            elif self.act == "coffee":
                lx, ly = 0.3 * P, 0

        pose = self.v5_pose()
        if "look" in pose:
            lx, ly = pose["look"][0] * P, pose["look"][1] * P
        dancing = self.state == "act" and self.act == "dance"
        sipping = self.state == "act" and self.act == "coffee" and (self.act_t % 4.0) > 3.0
        happy = (self.happy > 0 or self.state == "canopy" or dancing or sipping
                 or (self.emote and self.emote[0] in ("heart", "idea")))
        fast = self.state == "fly" and math.hypot(self.vx, self.vy) > 1200
        if self.state == "sleep":
            lx = ly = 0
        for side in (-1, 1):
            x = side * 3 + round(lx) / P
            y = -0.5 + round(ly) / P
            if self.state == "sleep" or self.blink > 0 or self.act=="yawn" or pose.get("shut"):
                self.block(x - 0.85, y + 0.25, 1.7, 0.5, INK)
            elif self.dizzy > 0:
                for i in range(-2, 3):
                    for sign in (-1, 1):
                        self.block(x + i * 0.4 - 0.25, y + sign * i * 0.4 - 0.25, 0.5, 0.5, INK)
            elif self.state == "held" or happy:
                for i in (-1, 0, 1):
                    if self.state == "held":
                        dx, dy = side * (abs(i) - 0.5), i
                    else:
                        dx, dy = i, abs(i) - 0.5
                    self.block(x + dx * 0.6 - 0.35, y + dy * 0.6 - 0.35, 0.7, 0.7, INK)
            else:
                height = 2.5 if fast else 2
                self.block(x - 0.5, y - height / 2, 1, height, INK)

    def draw_canopy(self):
        c = self.c
        o = self.wing
        glider = self.canopy == "glider"
        RW, RH, INNER, CELLS = (100, 26, 0.35, 7) if glider else (66, 46, 0.22, 6)
        cols = GLIDER if glider else CHUTE
        if self.state == "canopy":
            e = 1 - (1 - o) ** 3
            rw, rh, L = RW * (0.35 + 0.65 * e), RH * e, 112 * (0.6 + 0.4 * e)
            tilt = (self.gdir * 0.12 if glider else 0) + self.sway
        else:
            e = o
            rw, rh, L = RW * (0.55 + 0.45 * e), RH * e, 112 * (0.45 + 0.55 * e)
            tilt = self.sway + (1 - e) * 1.0 * self.collapse
        tilt += self.rot * 0.3
        bx, by = self._bx, self._by
        ccx = bx + math.sin(tilt) * L
        ccy = by - math.cos(tilt) * L
        ct, st = math.cos(tilt), math.sin(tilt)

        def Pt(lx, ly):
            return (ccx + lx * ct - ly * st, ccy + lx * st + ly * ct)

        hands = (self.tf(-6.5 * P, -1.5 * P), self.tf(6.5 * P, -1.5 * P))
        for th in (0.0, math.pi * 0.3, math.pi * 0.7, math.pi):
            p = Pt(rw * math.cos(th), -rh * INNER * math.sin(th))
            hand = hands[1] if math.cos(th) > 0 else hands[0]
            c.create_line(*p, *hand, fill=ROPE, width=1.5)
        for k in range(CELLS):
            a0 = math.pi * k / CELLS
            a1 = math.pi * (k + 1) / CELLS
            pts = []
            for j in range(6):
                th = a0 + (a1 - a0) * j / 5
                pts.extend(Pt(rw * math.cos(th), -rh * math.sin(th)))
            for j in range(6):
                th = a1 - (a1 - a0) * j / 5
                pts.extend(Pt(rw * math.cos(th), -rh * INNER * math.sin(th)))
            c.create_polygon(pts, fill=cols[k % 2], outline=SHADE if not glider else "#C9824A", width=1)

    def draw_emote(self):
        c = self.c
        kind, age, dur = self.emote
        sym, color = EMOTES[kind]
        if age < 0.25:
            s = clamp(age / 0.12, 0, 1) * (1 + 0.25 * math.sin(clamp(age / 0.25, 0, 1) * math.pi))
        elif dur - age < 0.2:
            s = clamp((dur - age) / 0.2, 0, 1)
        else:
            s = 1.0
        if s <= 0.05:
            return
        bx = CX + 60
        by = BODY_Y - 72 + math.sin(age * 3) * 2
        if self.wing > 0.3:
            bx, by = CX + 72, BODY_Y - 22
        w, h = 19 * s, 16 * s
        c.create_polygon([bx - w, by - h, bx + w, by - h, bx + w, by + h, bx - w, by + h],
                         smooth=True, fill="white", outline="#CFC8C2", width=2)
        c.create_polygon(bx - w * 0.55, by + h * 0.55, bx - w * 0.1, by + h * 0.8,
                         bx - w * 1.0, by + h * 1.45, fill="white", outline="")
        if kind == "zzz":
            c.create_text(bx - 5 * s, by + 3 * s, text="z", fill=color,
                          font=("Segoe UI", max(1, int(10 * s)), "bold"))
            c.create_text(bx + 5 * s, by - 4 * s, text="Z", fill=color,
                          font=("Segoe UI", max(1, int(13 * s)), "bold"))
        elif kind == "idea":
            r = 7 * s
            c.create_oval(bx - r, by - r - 3 * s, bx + r, by + r - 3 * s, fill="#FFE066", outline="#E0A800", width=2)
            c.create_rectangle(bx - 3.5 * s, by + 4 * s, bx + 3.5 * s, by + 9 * s, fill=METAL, outline="")
            for a in (-0.9, 0, 0.9):
                x0 = bx + math.sin(a) * 11 * s
                y0 = by - 3 * s - math.cos(a) * 11 * s
                x1 = bx + math.sin(a) * 14 * s
                y1 = by - 3 * s - math.cos(a) * 14 * s
                c.create_line(x0, y0, x1, y1, fill="#E0A800", width=2)
        else:
            c.create_text(bx, by, text=sym, fill=color,
                          font=("Segoe UI Symbol", max(1, int(17 * s)), "bold"))

    def friend_defaults(self):
        self.options.update(friend_xp=0, friend_days=[], friend_memory={})

    def friend_level(self):
        xp = self.options["friend_xp"]
        return 1 + sum(xp >= goal for goal in self.FRIEND_GOALS)

    def friend_visit(self, today):
        days = self.options["friend_days"]
        changed = today not in days
        if changed:
            days.append(today)
        memory = self.options["friend_memory"]
        yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
        for day in list(memory):
            if day not in (today, yesterday):
                del memory[day]
                changed = True
        if changed:
            self.save()

    def bond(self, label, points=1):
        today = time.strftime("%Y-%m-%d", time.localtime())
        self.friend_visit(today)
        memory = self.options["friend_memory"]
        actions = memory.setdefault(today, [])
        if label not in actions:
            self.options["friend_xp"] += points
        else:
            actions.remove(label)
        actions.append(label)
        self.cl_on_bond(label)
        self.save()

    def friend_yesterday(self, today):
        yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
        return self.options["friend_memory"].get(yesterday, [])[-3:]

    def friend_menu(self, menu):
        m = self.friend_panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10),
                                        postcommand=self.friend_refresh)
        menu.add_cascade(label="Arkadaşlığımız", menu=m)

    def friend_refresh(self):
        m = self.friend_panel
        m.delete(0, "end")
        today = time.strftime("%Y-%m-%d", time.localtime())
        self.friend_visit(today)
        level = self.friend_level()
        days = len(self.options["friend_days"])
        xp = self.options["friend_xp"]
        m.add_command(label=f"Seviye {level} · {days} gün · {xp} puan", state="disabled")
        for label, kind, required, goal in (
            ("Kalp taklası", "friend_flip", 2, 8),
            ("Yıldız yağmuru", "friend_stars", 3, 24),
            ("Yıldızlı uçurtma", "friend_kite", 4, 40),
        ):
            unlocked = level >= required
            m.add_command(label=label if unlocked else f"{label} · {goal} puanda açılır",
                          state="normal" if unlocked else "disabled",
                          command=lambda k=kind, l=required: self.friend_move(k, l))
        m.add_separator()
        if level <= len(self.FRIEND_GOALS):
            remaining = self.FRIEND_GOALS[level - 1] - xp
            m.add_command(label=f"Sonraki seviyeye {remaining} puan kaldı", state="disabled")
        else:
            m.add_command(label="En yüksek arkadaşlık seviyesi", state="disabled")
        actions = self.options["friend_memory"].get(today, [])
        m.add_separator()
        title = "Bugünkü son 12 etkinlik" if len(actions) > 12 else "Bugünkü etkinlikler"
        m.add_command(label=title, state="disabled")
        for action in reversed(actions[-12:]):
            m.add_command(label=action, state="disabled")
        if not actions:
            m.add_command(label="Bugün henüz etkinlik yok", state="disabled")
        yesterday = self.friend_yesterday(today)
        if yesterday:
            m.add_separator()
            m.add_command(label="Dün yaptıklarımız", state="disabled")
            for action in reversed(yesterday):
                m.add_command(label=action, state="disabled")

    def friend_move(self, kind, required):
        if self.friend_level() >= required:
            self.play_together(ACTIONS[kind][0], self.perform, kind, 3.0)

    def play_together(self, label, fn, *args):
        result = fn(*args)
        if result is not False:
            self.bond(label)
        return result

    def friend_pose(self, kind, t):
        if kind == "friend_kite":
            _, _, right, _ = self.area
            side = -1 if self.x + CX + 17 * P + 3 > right else 1
            self.arm(-side)
            self.arm(side, -1.5)
            hand = self.tf(side * 7 * P, -1.5 * P)
            x = CX + side * P * (12 + 1.4 * math.sin(t * 2.7))
            y = BODY_Y - 142 + 8 * math.sin(t * 3.6)
            self.c.create_line(*hand, CX + side * 32, BODY_Y - 36,
                               CX + side * 32, BODY_Y - 100, x, y,
                               fill="#CBB4AC", width=2)
            self.c.create_polygon(x, y - 3.2 * P, x + 3 * P, y - P,
                                  x, y + 2.8 * P, x - 3 * P, y - P,
                                  fill="#997CD9", outline="#EBD8FF", width=2)
            self.c.create_rectangle(x - 1.2 * P, y - 1.2 * P, x + 1.2 * P, y - .45 * P,
                                    fill="#FFE477", outline="")
            self.c.create_rectangle(x - .4 * P, y - 2 * P, x + .4 * P, y + .45 * P,
                                    fill="#FFE477", outline="")
            self.c.create_line(x, y + 2.7 * P, x + side * P, y + 4 * P,
                               x + side * 2.4 * P, y + 4.3 * P, fill="#F79BB6", width=2)
            return True
        if kind == "friend_flip":
            for side in (-1, 1):
                self.arm(side, -1.5)
            self.c.create_text(*self.tf(0, -6.5 * P), text="♥",
                               fill="#F37098", font=("Segoe UI Symbol", -int(P * 3)))
            return True
        if kind == "friend_stars":
            for side in (-1, 1):
                self.arm(side, -1.1 + 0.4 * math.sin(t * 6))
            for index in range(9):
                phase = (t * 0.8 + index / 9) % 1
                x = CX + (index - 4) * P * 3.2
                y = BODY_Y - P * (13 - phase * 17)
                self.c.create_text(x, y, text="✦", fill=("#FFD568", "#FFF0B2")[index % 2],
                                   font=("Segoe UI Symbol", -int(P * (1.2 + phase))))
            return True
        return False

    def house_defaults(self):
        self.options.update(house_enabled=True, house_size="small", house_plant=0, house_watered="",
                            house_fish=0, house_art=0, furniture_positions={})

    def house_init(self):
        self.house_window = self.house_canvas = None
        self.house_position = self.house_geometry = None
        self.house_k = 1.0
        if self.options["house_size"] not in self.HOUSE_SIZES:
            self.options["house_size"] = "small"
        self.house_signature = None
        self.house_drag = None
        self.house_repair_until = 0
        self.house_visible = self.house_fullscreen = False
        self.house_check = self.house_frame = self.house_water_until = 0.0
        self.house_bed = self.house_bed_request = self.house_night_sleep = False
        self.house_manual_bed = False
        self.house_bed_since = 0.0
        for key, limit in (("house_plant", 7), ("house_fish", 6), ("house_art", 3)):
            self.options[key] = max(0, min(limit, self.options[key]))

    HOUSE_SIZES = {"small": ("Küçük", .5), "medium": ("Orta", .75), "big": ("Büyük", 1.0)}

    def house_set_size(self, size):
        self.options["house_size"] = size
        self.house_check = 0
        self.extras_repaint_home()
        self.save()

    def house_size_refresh(self, menu):
        menu.delete(0, "end")
        for size, (label, _) in self.HOUSE_SIZES.items():
            mark = "✓ " if size == self.options["house_size"] else "    "
            menu.add_command(label=mark + label, command=lambda v=size: self.house_set_size(v))

    def house_spot(self, offset):
        """Screen x of a point inside the house, given in full-size pixels."""
        return self.house_position[0] + round(offset * self.house_k)

    def house_mini_bed(self):
        """In a reduced house Clawd sleeps as the little figure; the big one would cover it."""
        return self.house_bed and self.options["house_size"] != "big"

    def house_menu(self, menu):
        home = self.house_items(menu)
        menu.add_cascade(label="Ev", menu=home)
        self.house_popup_menu = self.house_items(menu)  # evin kendi sağ tık menüsü
        self.house_popup_menu.add_separator()
        self.house_popup_menu.add_command(label="Ana menüyü aç (Clawd)", command=self.world_open_main_menu)

    def house_items(self, menu):
        home = tk.Menu(menu, tearoff=False, font=("Segoe UI", 10))
        def section(title, refresh=None):
            sub = tk.Menu(home, tearoff=0, font=("Segoe UI", 10))
            if refresh:
                sub.configure(postcommand=lambda: refresh(sub))
            home.add_cascade(label=title, menu=sub)
            return sub
        home.add_command(label="Evi göster / gizle", command=self.house_toggle)
        section("Ev boyutu", self.house_size_refresh)
        section("Mobilya ve genişletme", self.extras_shop)
        home.add_separator()
        fridge = self.world_fridge_menu = section("Buzdolabını aç")
        for food, label in (("apple", "Elma"), ("soup", "Çorba"), ("milk", "Süt")):
            fridge.add_command(label=label, command=lambda f=food: self.world_fridge_choose(f))
        section("Oyuncak sandığı", self.home_toys_refresh)
        garden = section("Çiçek ve sebze ek / sula")
        garden.add_command(label="Çiçek", command=self.house_water)
        for crop in ("Domates", "Çilek", "Papatya", "Lale"):
            garden.add_command(label=crop, command=lambda c=crop: self.extras_garden(c))
        home.add_command(label="Yatağa git / uyan", command=self.house_sleep)
        home.add_command(label="Teleskopla yıldız izle", command=self.home_stargaze)
        home.add_command(label="Posta kutusunu aç", command=self.extras_mail)
        home.add_command(label="Akvaryum koleksiyonu", command=self.extras_fish)
        home.add_command(label="Dev kurabiye çıkar", command=self.extras_spawn_cookie)
        events = section("Evde olay çıksın")
        events.add_command(label="Postacı kuş", command=self.v3_trigger_bird)
        events.add_command(label="Damlayan musluk (tıklayıp tamir et)", command=lambda: self.v3_trigger_issue("faucet"))
        events.add_command(label="Titreyen ampul (tıklayıp değiştir)", command=lambda: self.v3_trigger_issue("bulb"))
        events.add_command(label="Kapıya misafir", command=self.v3_summon_visitor)
        return home

    def house_toggle(self):
        self.options["house_enabled"] = not self.options["house_enabled"]
        if not self.options["house_enabled"]:
            self.house_hide()
            self.house_get_up()
            self.house_manual_bed = self.house_bed_request = self.house_night_sleep = False
        self.save()

    def house_sleep(self):
        if self.state == "sleep" and (self.house_bed or self.following != "sleep"):
            self.house_night_sleep = self.house_manual_bed = False
            self.following = None
            self.ag_on_manual_wake()
            self.toggle_sleep()
            self.house_get_up()
        else:
            self.house_bed_request = True
            self.options["house_enabled"] = True
            self.save()

    def house_water(self):
        import datetime

        if not self.options["house_enabled"]:
            self.options["house_enabled"] = True
            self.save()
        self.house_tend(datetime.date.today().isoformat(), plant=True)

    def house_tend(self, today, plant=False):
        options = self.options
        if not options["house_plant"]:
            if not plant:
                return
            options["house_plant"] = 1
            label = "Evde çiçek ekti ve suladı"
        elif options["house_watered"] == today:
            if plant:
                self.tell("Çiçeği bugün suladım")
            return
        else:
            options["house_plant"] = min(7, options["house_plant"] + 1)
            label = "Evde çiçeğini suladı"
        options["house_watered"] = today
        self.house_water_until = self.t + 2.3
        self.bond(label, points=1)
        self.save()

    def house_finish(self, action):
        if action == "fish":
            self.extras_catch()
        if action == "fish" and self.options["house_fish"] < 6:
            self.options["house_fish"] += 1
            self.bond("Tuttuğu balığı akvaryuma koydu", points=1)
            self.save()
        elif action == "paint":
            self.options["house_art"] = min(3, self.options["house_art"] + 1)
            self.bond("Yaptığı resmi evin duvarına astı", points=1)
            self.save()

    def house_hide(self):
        if self.house_drag is not None:
            self.house_drag = None
            self.house_signature = None
        if self.house_visible:
            self.house_window.withdraw()
            self.house_visible = False

    def house_popup(self, event):
        self.world_menu_open = True
        try:
            self.house_popup_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.world_menu_open = False
            self.house_popup_menu.grab_release()

    def house_step(self, dt):
        import datetime

        if not self.options["house_enabled"]:
            return
        if self.t >= self.house_check:
            self.house_check = self.t + 1.0
            now = datetime.datetime.now()
            night = now.hour >= 23 or now.hour < 7
            self.house_tend(now.date().isoformat(), plant=self.live and not self.options["house_plant"])
            if (self.live and self.t > 30 and (now.hour >= 19 or now.hour < 7)
                    and self.home_last_stars != now.date().isoformat()
                    and "Balkon" in self.options["furnishings"] and self.state != "sleep"):
                self.home_last_stars = now.date().isoformat()
                self.telescope_until = self.t + 10
            if self.live:
                self.house_fullscreen = self.v9_covered(work_area())
                self.house_night_sleep = (
                    night and self.state == "sleep" and self.following == "sleep"
                    and idle_seconds() >= SLEEP_AFTER and not self.ag_woke_tonight()
                )
            win_x, win_y, _, _, rise, left_pad, scale = self.ag_house_metrics()
            self.house_position = (round(win_x + left_pad * scale), round(win_y + rise * scale))
            self.house_k = scale
        if self.house_bed_request and self.on_ground() and not self.v9_go_home():
            self.house_bed_request = False
            self.house_manual_bed = True
            self.following = None
            if self.state != "sleep":
                self.toggle_sleep()
            elif not math.isfinite(self.timer):
                self.timer = 35.0
        if self.state != "sleep":
            self.house_manual_bed = self.house_night_sleep = False
        in_bed = (self.state == "sleep" and not self.house_fullscreen
                  and (self.house_manual_bed or self.house_night_sleep))
        if in_bed and not self.house_bed:
            self.house_bed_since = self.t
        elif self.house_bed and not in_bed:
            self.house_get_up()
        self.house_bed = in_bed
        if self.house_bed:
            if self.perch:
                self.leave_perch()
                self.update_bounds()
            self.ag_place_in_bed()
            self.rot = self.squish = 0.0
        if not self.live or self.house_fullscreen:
            self.house_hide()
            return
        if self.house_window is None:
            self.house_window = tk.Toplevel(self.root)
            self.house_window.withdraw()
            self.house_window.overrideredirect(True)
            self.house_window.attributes("-topmost", True)
            self.house_window.attributes("-transparentcolor", TRANS)
            self.house_canvas = tk.Canvas(self.house_window, width=168, height=120,
                                          bg=TRANS, highlightthickness=0)
            self.house_canvas.pack()
            self.house_canvas.bind("<Button-3>", self.house_popup)
            self.house_canvas.bind("<ButtonPress-1>", self.house_furniture_press)
            self.house_canvas.bind("<B1-Motion>", self.house_furniture_motion)
            self.house_canvas.bind("<ButtonRelease-1>", self.house_furniture_release)
            self.house_window.update_idletasks()
            hwnd = user32.GetParent(self.house_window.winfo_id())
            if hwnd:
                style = user32.GetWindowLongW(hwnd, -20)
                user32.SetWindowLongW(hwnd, -20, style | 0x08000000)
        win_x, win_y, win_w, win_h, rise, left_pad, scale = self.ag_house_metrics()
        position = (win_x, win_y, win_w, win_h)
        if position != self.house_geometry:
            self.house_geometry = position
            self.house_canvas.configure(width=win_w, height=win_h)
            self.house_window.geometry(f'{win_w}x{win_h}{win_x:+d}{win_y:+d}')
        if not self.house_visible:
            self.house_window.deiconify()
            self.root.lift(self.house_window)
            self.house_visible = True
        rain = self.options["weather"] and self.rain
        toy = self.t < self.home_toy_until
        stars = self.t < self.telescope_until
        cat = self.t < self.extras_cat_until
        ag_sig = self.ag_house_signature()
        phase = int(self.t*7) if rain or toy or stars or cat or ag_sig[0] else 0
        signature = (self.house_bed, self.options["house_fish"], self.options["house_art"],
                     self.options["house_plant"], self.t < self.house_water_until, self.state == "sleep", time.localtime().tm_hour,
                     rain, toy, stars, cat, phase, rise, left_pad, scale, self.t < self.house_repair_until, ag_sig)
        if signature != self.house_signature or (self.t < self.house_repair_until and self.t >= self.house_frame) or (
            self.t >= self.house_frame and (signature[1] or signature[4] or self.options["rare_fish"]
                                            or self.t < self.extras_cat_until)
        ):
            self.house_signature = signature
            self.house_frame = self.t + 0.16
            self.house_draw()

    def house_draw(self):
        canvas = self.house_canvas
        canvas.delete("all")

        _, _, _, _, rise, left_pad, scale = self.ag_house_metrics()

        def pixel(x, y, width, height, fill):
            canvas.create_rectangle((2*x + left_pad) * scale, (2*y + rise) * scale,
                                    (2*(x+width) + left_pad) * scale, (2*(y+height) + rise) * scale,
                                    fill=fill, width=0)

        if "İkinci kat" not in self.options["furnishings"]:
            # Cutaway cottage. The roof outline and shingles use stepped edges.
            pixel(62, 4, 8, 16, "#704651")
            pixel(60, 3, 12, 3, "#a95c65")
            for row in range(13):
                x = 35 - 2*row
                pixel(x, 5 + row, 84 - 2*x, 1, "#713947")
                if row > 2:
                    pixel(x + 2, 5 + row, 80 - 2*x, 1, ("#cb6f70", "#a9555a")[row % 4 == 0])
        pixel(7, 18, 70, 39, "#674457")
        pixel(9, 20, 66, 33, "#f1ceab")
        pixel(9, 21, 66, 2, "#d9a487")
        pixel(9, 53, 66, 3, "#c79267")
        pixel(4, 56, 76, 2, "#755069")
        for x in range(11, 74, 9):
            pixel(x, 54, 1, 2, "#b17a60")
        # Window, sky, pane, sill and curtains.
        pixel(13, 25, 16, 14, "#935e63")
        pixel(14, 26, 14, 11, "#83b5c7")
        pixel(15, 28, 5, 2, "#faf0d2")
        pixel(23, 32, 4, 2, "#bbdfe0")
        pixel(20, 26, 1, 11, "#f5dfc1")
        pixel(14, 31, 14, 1, "#f5dfc1")
        pixel(13, 26, 2, 10, "#dc827f")
        pixel(27, 26, 2, 10, "#dc827f")
        pixel(12, 38, 18, 2, "#986865")
        # Gallery.
        for i in range(self.options["house_art"]):
            x = 34 + 12*i
            pixel(x+4, 22, 2, 2, "#a97a6d")
            pixel(x, 24, 10, 10, "#8d5759")
            pixel(x+1, 25, 8, 8, "#fff0c7")
            pixel(x+2, 26, 6, 6, ("#97d2e9", "#c3addc", "#efb595")[i])
            pixel(x+6, 27, 1, 1, "#fff2a0")
            pixel(x+2, 30, 6, 2, "#438566")
            pixel(x+3, 29, 2, 1, "#438566")
        # Aquarium and cabinet.
        pixel(10, 43, 18, 1, "#466f8b")
        pixel(10, 44, 18, 8, "#86cacc")
        pixel(11, 45, 16, 1, "#bfeeed")
        pixel(11, 50, 16, 2, "#dfbd8e")
        pixel(11, 52, 16, 3, "#9c6661")
        for i in range(self.options["house_fish"]):
            x = 12 + (i*5 + int(self.t * (2 + i % 3))) % 12
            y = 46 + i % 4
            color = ("#df694e", "#ecad58", "#a170ad")[i % 3]
            pixel(x, y, 3, 1, color)
            pixel(x+3, y-1, 1, 2, color)
        # Bed, pillow and checked quilt.
        pixel(30, 46, 34, 9, "#8b5963")
        pixel(31, 42, 32, 9, "#bd8079")
        pixel(33, 44, 10, 6, "#fff1cd")
        pixel(43, 45, 18, 7, "#c96376")
        for x in range(45, 61, 4):
            pixel(x, 46, 2, 4, "#e89491")
        pixel(32, 54, 3, 2, "#794e58")
        pixel(60, 54, 3, 2, "#794e58")
        self.extras_house_draw(pixel)
        self.upgraded_home_draw(pixel)
        self.house_draw_furniture(pixel)
        self.house_draw_workshop(pixel)
        self.extras_draw_greenhouse(pixel)
        self.ag_house_draw(pixel)
        self.world_house_draw(pixel)
        if self.house_mini_bed():  # head on the pillow, quilt on top
            pixel(35, 42, 8, 5, CLAY)
            pixel(37, 44, 1, 1, INK)
            pixel(40, 44, 1, 1, INK)
            pixel(34, 46, 27, 6, "#c96376")
            pixel(34, 46, 27, 1, "#f7b1a3")
            for x in range(37, 60, 5):
                pixel(x, 48, 2, 3, "#e89491")
        self.v3_house_draw(pixel)

    def house_draw_workshop(self, p):
        if "İkinci kat" not in self.options["furnishings"]:
            return
        repairing = self.t < self.house_repair_until
        if not repairing and self.world_bot_in_house():
            p(58, 11, 3, 1, "#d8d9df")
            p(59, 10, 1, 3, "#d8d9df")
            return
        p(40, 4, 8, 7, "#9e8dbd")
        p(41, 5, 6, 4, "#d8cdf1")
        p(42, 6, 1, 1, "#44395b")
        p(45, 6, 1, 1, "#44395b")
        p(43, 1, 1, 3, "#74618f")
        p(42, 0, 3, 2, "#ffe276" if repairing and int(self.t * 8) % 2 else "#aa98c7")
        if repairing:
            clap = int(self.t * 6) % 2
            p(31, 5, 7, 6, "#e38b65")
            p(30 + 3 * clap, 5, 2, 2, "#f6ba8e")
            p(37 - 3 * clap, 5, 2, 2, "#f6ba8e")
        else:
            p(58, 11, 3, 1, "#d8d9df")
            p(59, 10, 1, 3, "#d8d9df")

    def house_get_up(self):
        if self.house_bed and self.on_ground():
            self.y = self.ground
        self.house_bed = False

    def house_back(self):
        if self.house_bed:
            self.block(-7, 1.6, 14, 3.3, "#fff1cd")

    def house_front(self):
        if self.house_bed:
            top = 5.5 - 4.0 * min(1.0, (self.t - self.house_bed_since) / 0.65)
            self.block(-6.5, top, 13, 5.5 - top, "#c96376")
            self.block(-6.5, top, 13, 0.55, "#f7b1a3")
            for x in (-5.5, -2.5, 0.5, 3.5):
                self.block(x, max(top + 0.55, 2.9), 1.3, min(1.55, max(0.0, 4.95-top)), "#e89491")

    def magic_defaults(self):
        self.options["magic_seen"] = 0.0

    def magic_init(self):
        self.magic_previous_seen = self.options["magic_seen"]
        self.magic_idle = False
        self.magic_return = (
            self.live and self.magic_previous_seen > 0
            and time.time() - self.magic_previous_seen >= 1800
        )
        self.magic_next_poll = 0
        self.magic_next_event = 110
        self.magic_hide_after_visit = False
        self.magic_wink_until = 0
        self.magic_auto_wake = None
        self.magic_hug_leap = False
        self.magic_palm_ready = 0
        self.magic_rain_ready = 0
        self.magic_star = None
        self.magic_star_drag = None
        self.magic_crown_until = 0
        self.magic_coffee_time = -100
        self.magic_coffee_act_t = None
        self.magic_boost_until = 0
        self.magic_sprinting = False

    def magic_actions(self):
        return {
            "peek": ("Saklambaç oyna", "?"),
            "highfive": ("Çak bir beşlik", "sparkle"),
            "rainshare": ("Şemsiyeyi paylaş", "heart"),
            "welcome": ("Hoş geldin sarılması", "heart"),
            "fallstar": ("Yıldız düşür", "star"),
            "gift": ("Hediye getir", "heart"),
            "kitten": ("Kediyle oyna", "heart"),
            "sneeze": ("Hapşır", "!"),
        }

    def magic_sleep(self):
        if self.on_ground():
            self.act = None
            self.state = "sleep"
            self.following = None
            self.timer = 36
            self.poke()

    def magic_wake(self):
        """Allow a pointed-at balloon to be popped before releasing automatic sleep."""
        if self.state != "sleep" or self.following != "sleep":
            self.magic_auto_wake = None
            return False
        if self.magic_auto_wake is None:
            cx, cy = self.world_center()
            px, py = self.root.winfo_pointerxy()
            self.magic_auto_wake = self.t + (.8 if math.hypot(px-cx, py-cy) < 11*P else 0)
        return self.t < self.magic_auto_wake or self.t < self.magic_wink_until

    def magic_press(self, e):
        if self.magic_star:
            sx, sy, born = self.magic_star
            if self.t - born > 1 and math.hypot(e.x_root - sx, e.y_root - sy) < 2.7 * P:
                self.contact()
                self.magic_star_drag = born
                return True
        if self.state == "act" and self.act == "peek":
            self.contact()
            self.state = "idle"
            self.act = None
            self.hop(-380)
            self.say("!", 1.1, True)
            self.bond("Saklambaçta yakalandı")
            return True
        cx, cy = self.world_center()
        if (self.state == "sleep" and self.t >= self.magic_wink_until
                and math.hypot(e.x_root - cx - P, e.y_root - cy - 2.9 * P) < 2.2 * P):
            self.contact()
            self.magic_wink_until = self.t + 1.25
            if self.following == "sleep":
                self.following = None
                self.timer = 12
            self.timer = max(self.timer, 4)
            for i in range(7):
                angle = i * math.tau / 7
                self.spark(0, 1.5 * P, math.cos(angle) * 100,
                           math.sin(angle) * 100, "spark")
            self.say("!", .65, True)
            self.bond("Burun balonu patladı")
            return True
        return False

    def magic_motion(self, e):
        if self.magic_star_drag is None:
            return False
        self.magic_star = (e.x_root, e.y_root, self.magic_star_drag)
        return True

    def magic_release(self, e):
        if self.magic_star_drag is None:
            return False
        self.magic_star_drag = None
        cx, cy = self.world_center()
        if math.hypot(e.x_root - cx, e.y_root - cy) < 7 * P:
            self.magic_collect_star()
        return True

    def magic_collect_star(self):
        self.magic_star = None
        self.magic_crown_until = self.t + 60
        self.say("star", 2, True)
        self.bond("Yıldızı taç yaptı", 2)

    def magic_pick(self):
        if self.t < self.magic_next_event:
            return False
        self.magic_next_event = self.t + random.uniform(120, 240)
        events = ["fallstar", "gift", "kitten", "sneeze"]
        if self.options["ledges"] and (self.perch or self.candidate):
            events.append("peek")
        self.perform(random.choice(events), 5.5)
        return True

    def magic_step(self, dt):
        if self.live and self.t >= self.magic_next_poll:
            self.magic_next_poll = self.t + 1
            self.options["magic_seen"] = time.time()
            idle = idle_seconds()
            if self.magic_idle and idle < 5:
                self.magic_return = True
            if idle >= 300:
                self.magic_idle = True
            elif idle < 5:
                self.magic_idle = False

        grounded = self.on_ground() and self.state not in ("land", "sleep")
        cx, cy = self.world_center()
        dx, dy = self.ptr[0] - cx, self.ptr[1] - cy
        near = math.hypot(dx, dy)
        side = 1 if dx >= 0 else -1
        if self.magic_return and self.on_ground():
            self.magic_return = False
            if not self.extras_focus and not self.total_on_stage():
                self.perform("welcome", 5.5)
        if grounded and (self.state in ("idle", "sit", "walk") or self.act == "umbrella"):
            if (self.options["weather"] and self.rain and near < 145 and self.t >= self.magic_rain_ready
                    and not self.extras_focus and not self.total_on_stage()):
                self.magic_rain_ready = self.t + 22
                self.perform("rainshare", 4.5)
                self.bond("Şemsiyesini paylaştı")
            elif self.act != "umbrella" and abs(abs(dx) - 6.5 * P) < .85 * P and abs(dy - .5 * P) < 1.3 * P and self.t >= self.magic_palm_ready:
                self.magic_palm_ready = self.t + 12
                self.perform("highfive", 1.25)
                self.happy = 1.3
                self.squish = .35
                for i in range(7):
                    self.spark(side * 6.5 * P, -P, side * (35 + 12 * i),
                               -120 + 20 * i, "spark")
                self.bond("Beşlik çaktı")

        if self.magic_hide_after_visit and self.state != "visit":
            self.magic_hide_after_visit = False
            if self.perch and grounded:
                self.perform("peek", 6.0)
        doing = self.act if self.state == "act" else None
        if doing == "peek" and not self.perch and self.act_t < .2:
            if self.options["ledges"] and self.visit(False):
                self.magic_hide_after_visit = True
            else:
                self.tell("Saklanacak bir pencere arıyor", 2.2)
                self.timer = min(self.timer, 2)

        if doing == "coffee":
            if self.magic_coffee_act_t is None or self.act_t < self.magic_coffee_act_t:
                if self.t - self.magic_coffee_time <= 35:
                    self.magic_boost_until = self.t + 9
                    self.tell("Çifte espresso!", 2.1)
                    self.bond("İki fincan kahve içti")
                self.magic_coffee_time = self.t
            self.magic_coffee_act_t = self.act_t
        else:
            self.magic_coffee_act_t = None
        if self.t < self.magic_boost_until and grounded and doing in (None, "coffee"):
            if doing != "coffee" or self.act_t > 1.2:
                self.act = None
                self.state = "walk"
                self.chasing = False
                self.speed = 360
                if not self.magic_sprinting:
                    self.dir = 1 if self.x < (self.xmin + self.xmax) / 2 else -1
                self.magic_sprinting = True
                self.timer = 1.0
        elif self.magic_sprinting:
            self.magic_sprinting = False
            if self.state == "walk":
                self.speed = 70

        if doing == "fallstar" and self.act_t < .18 and self.magic_star is None:
            star_side = -1 if cx > (self.xmin + self.xmax) / 2 + CX else 1
            self.magic_star = (cx + star_side * 12 * P, cy + 3.7 * P, self.t)
            self.tell("Yıldızı bana sürükle!", 3)
        if self.magic_star:
            sx, sy, born = self.magic_star
            if self.magic_star_drag is None and self.t - born > 18:
                self.magic_star = None
            elif self.t - born > 1 and self.state == "held" and math.hypot(cx - sx, cy - sy) < 5 * P:
                self.magic_collect_star()

        if grounded and doing != "welcome" and self.magic_hug_leap:
            self.y = self.ground
            self.magic_hug_leap = False
        if doing == "welcome" and self.act_t < 4.65:
            if self.perch and abs(dx) > P and (self.x + dx < self.xmin or self.x + dx > self.xmax):
                self.leave_perch()
            goal_x = clamp(self.ptr[0] - CX, self.xmin, self.xmax)
            gap = goal_x - self.x
            speed = max(250, abs(gap) / max(.05, 2.9 - self.act_t))
            self.x += clamp(gap, -speed * dt, speed * dt)
            if abs(goal_x - self.x) <= 2.5 * P or self.act_t >= 3.2:
                if not self.magic_hug_leap:
                    self.bond("Karşılamaya koşup sarıldı", 2)
                    self.act_t = max(self.act_t, 3.4)
                    self.timer = 1.8
                self.magic_hug_leap = True
                goal_y = clamp(self.ptr[1] - BODY_Y, self.ymin, self.ground)
                age = self.act_t - 3.4
                reach = min(1, age / .32, max(0, (1.25 - age) / .42))
                self.y = self.ground + (goal_y - self.ground) * reach
            else:
                self.y = min(self.ground, self.y + 480 * dt)
        if doing == "welcome" and self.act_t >= 4.65:
            self.y = self.ground
            self.magic_hug_leap = False
        if doing == "sneeze" and self.act_t >= 1.25:
            self.act = None
            self.state = "idle"
            self.hop(-540)
            self.vx = -side * 490
            self.say("!", 1.1, True)
            for i in range(10):
                self.spark(side * 3 * P, 1.4 * P, side * (100 + 15 * i),
                           -120 + 20 * i, "spark")
            self.bond("Hapşırıp geriye uçtu")
        if doing in ("gift", "kitten") and self.act_t - dt <= .8 < self.act_t:
            self.bond("Hediye getirdi" if doing == "gift" else "Kediyle oynadı")

    def magic_back(self):
        if self.state != "act" or self.act != "peek" or not self.perch:
            return False
        blink = .4 if self.blink > 0 else 1.6
        shift = math.sin(self.act_t * 2.2) * 1.6
        for x in (-2.8, 2.8):
            self.block(x + shift - .9, 3.7, 1.8, 1.65, SHADE)
            self.block(x + shift - .65, 4 - blink, 1.3, blink, "#FFF6DC")
            self.block(x + shift - .2, 4 - blink, .45, blink, INK)
        return True

    def magic_face(self):
        if self.state != "sleep" or self.t >= self.magic_wink_until:
            return False
        self.block(-3.8, -.25, 1.6, .5, INK)
        self.block(2.5, -1.5, 1, 2, INK)
        return True

    def magic_front(self):
        if self.state == "sleep" and self.t >= self.magic_wink_until:
            scale = .55 + .55 * (1 + math.sin(self.t * 2.7)) / 2
            x, y = .35 + scale, 1.65
            self.block(x-scale, y-scale*.6, scale*2, scale*1.35, "#8DC6DF")
            self.block(x-scale*.62, y-scale, scale*1.25, scale*2, "#ABDDEF")
            self.block(x+.15, y-scale*.57, scale*.5, scale*.4, "#F0FFFF")
        if self.magic_star:
            sx, sy, born = self.magic_star
            age = self.t - born
            sy -= 17 * P * (1 - min(1, age)) ** 2
            self.magic_draw_star(sx - self.x, sy - self.y, P * (1.1 + .15 * math.sin(age * 7)))
        if self.t < self.magic_crown_until:
            for x, y in ((-2, -4.8), (0, -5.2), (2, -4.8)):
                sx, sy = self.tf(x * P, y * P)
                self.magic_draw_star(sx, sy, P * (.95 if x == 0 else .7))
            self.block(-2.65, -4.25, 5.3, .6, "#E99D39")

    def magic_draw_star(self, x, y, size):
        for a, b, w, h, color in (
            (-.4,-1.6,.8,3.2,"#FFD054"),
            (-1.6,-.4,3.2,.8,"#FFD054"),
            (-.85,-.85,1.7,1.7,"#FFD054"),
            (-.32,-.36,.64,.72,"#FFF9C3"),
        ):
            self.c.create_rectangle(x + a*size, y+b*size, x+(a+w)*size,
                                    y+(b+h)*size, fill=color, outline="")

    def magic_pose(self):
        a, t = self.act, self.act_t
        if a not in self.magic_actions():
            return False
        b = self.block
        side = 1 if self.ptr[0] >= self.x + CX else -1
        if a == "highfive":
            self.arm(-side)
            self.arm(side, -2.3 + .45 * math.sin(t * 15))
            b(side * 6.4 - .5, -4.1, 1, 1, SHADE)
        elif a == "rainshare":
            self.arm(-side)
            self.arm(side, 0)
            stem = side * (7 + 4 * min(1, t * 2))
            b(min(stem, side * 7) - .4, -.65, abs(stem - side * 7) + .8, 1.35, CLAY)
            b(stem - .25, -5.6, .5, 6, "#747084")
            b(stem - .55, -.6, 1.1, .9, CLAY)
            b(stem - 6, -6.3, 12, 1.45, "#8F72CE")
            b(stem - 4.7, -7.7, 9.4, 1.4, "#AE91E9")
            b(stem - 2.7, -8.5, 5.4, .8, "#D5BCFF")
            for i in range(4):
                b(stem - 5 + 3.3*i, -4 + (t*9 + i*1.8)%6, .35, .77, "#86BFE7")
        elif a == "welcome":
            for hand in (-1, 1):
                self.arm(hand, -1.0 if t >= 3.4 else math.sin(t * 26 + hand * math.pi / 2))
            if t >= 3.4:
                b(-1.7, 1.9, 3.4, .8, SHADE)
        elif a == "gift":
            self.arm(-1, .9)
            self.arm(1, .9)
            y = 1.4 - .5 * math.sin(t * 5)
            b(-2.6, y, 5.2, 3.4, "#4A9D85")
            b(-2.8, y, 5.6, 1, "#65BE9E")
            b(-.45, y - .2, .9, 3.6, "#FFE082")
            b(-1.45, y - .95, 1.1, .85, "#FFE082")
            b(.35, y - .95, 1.1, .85, "#FFE082")
        elif a == "kitten":
            self.arm(-1)
            self.arm(1, .8 + math.sin(t * 9))
            x = 8 + 2.5 * (1 + math.cos(t * 4)) / 2
            if self.x + 20 * P > self.xmax:
                x = -x - 5.3
            y = 3.65 - 2.1 * abs(math.sin(t * 4))
            fur = "#645063"
            b(x+.7, y, 3.7, 1.5, fur)
            b(x, y-1.45, 2.65, 2.15, fur)
            b(x, y-1.95, .65, .7, fur)
            b(x+1.95, y-1.95, .65, .7, fur)
            b(x+.45, y-.85, .45, .5, "#F5DC9E")
            b(x+1.6, y-.85, .45, .5, "#F5DC9E")
            b(x+.9, y+1.25, .6, .7, fur)
            b(x+3.35, y+1.25, .6, .7, fur)
            b(x+4.2, y-.75 + .3 * math.sin(t * 9), 1.35, .65, fur)
        elif a == "sneeze":
            self.arm(side, 1.2 - min(t, 1) * 2)
            self.arm(-side)
            b(-.5, 1.2, 1, .65 + t, SHADE)
        else:
            self.draw_arms()
        return True

    def extras_defaults(self):
        self.options.update(pet_cat="", garden={}, furnishings=[], spent_xp=0, mailbox=[],
                            rare_fish=[], exams=[], birthday="", milestone_gifts=0,
                            calendar_seen={}, focus_log={}, focus_checkpoint={},
                            focus_chime=False, focus_growth=0, focus_flowers=0,
                            focus_balcony=False, sticky_note="", sticky_done=False)

    def extras_init(self):
        self.temperature = None
        self.extras_cursor = None
        self.extras_second = 0
        self.extras_held = self.extras_warning = self.extras_scurry = self.extras_shelter = 0
        self.extras_corner = self.extras_tools = self.extras_cat_until = 0
        self.extras_cat_mood = self.extras_tool = ""
        self.extras_cookie = None
        self.extras_drag_cookie = False
        self.extras_focus = None
        self.extras_break_index = 0
        self.extras_study_until = 0

    def extras_menu(self, menu):
        """Kedi, Mini Codex ve ders: her canlının işi kendi başlığında, bir kez."""
        def section(title, parent=menu):
            sub = tk.Menu(parent, tearoff=0, font=("Segoe UI", 10))
            parent.add_cascade(label=title, menu=sub)
            return sub
        cat = section("Kedi")
        cat.add_command(label="Kedi sahiplen / adını değiştir", command=self.extras_name_cat)
        cat.add_separator()
        cat.add_command(label="Evde kediyle oyna", command=self.extras_cat_play)
        cat.add_command(label="Masaüstünde kediyle oyna", command=lambda: self.perform("kitten", 5.5))
        cat.add_command(label="Mama kabını doldur", command=self.home_feed_cat)
        cat.add_separator()
        cat.add_command(label="Masaüstünde gezsin", command=lambda: self.ag_cat_start_roam(manual=True, want_nap=False))
        cat.add_command(label="Üstümde uyusun", command=lambda: self.ag_cat_start_nap(manual=True))
        cat.add_command(label="Eve dönsün", command=self.ag_cat_return_home)
        cat.add_separator()
        cat.add_command(label="Klavyeye uzansın", command=lambda: self.ag_start_scene("cat_keyboard", manual=True))
        cat.add_command(label="Kurabiye kaçırsın", command=lambda: self.v3_play("v3_cookie_theft", manual=True))
        cat.add_command(label="Bahçede salıncak", command=lambda: self.world_play("swing", 0, manual=True))
        cat.add_command(label="Kâbusta teselli", command=lambda: self.world_play("nightmare", 0, manual=True))
        self.buddy_menu(menu)
        menu.add_separator()
        study = section("Ders ve takvim")
        study.add_command(label="Not alma masası", command=self.extras_notes)
        focus = section("Pomodoro", study)
        focus.add_command(label="Başlat (25/5 döngüsü)", command=self.extras_pomodoro)
        focus.add_command(label="Duraklat / devam et", command=self.extras_pause_focus)
        focus.add_command(label="Durdur", command=self.extras_cancel_focus)
        focus.add_command(label="Kalan süre", command=self.extras_focus_status)
        focus.add_separator()
        focus.add_command(label="Haftalık odak özeti", command=self.extras_focus_week)
        focus.add_command(label="Serayı göster", command=self.extras_greenhouse_status)
        focus.add_command(label="Odak çiçeğini balkona koy", command=self.extras_place_focus_flower)
        study.add_separator()
        study.add_command(label="Sınav tarihi ekle / çıkar", command=self.extras_exam)
        study.add_command(label="Doğum günü ayarla", command=self.extras_birthday)
        study.add_separator()
        study.add_command(label="Diplomaları göster", command=self.v3_show_diplomas)
        equip = section("Mühendislik kıyafeti", study)
        equip.add_command(label="Çıkar", command=lambda: self.v3_wear_eng_costume(""))
        for name in self.V3_ENG_COSTUMES:
            equip.add_command(label=name, command=lambda n=name: self.v3_wear_eng_costume(n))

    def house_furniture_press(self, event):
        self.house_drag = None
        x, y, _, _ = self.ag_house_event_coords(event)
        if self.house_screw_hit(event):
            return
        for name, x0, y0, width, height in reversed(self.HOUSE_FURNITURE):
            if name not in self.options["furnishings"] and not (name == "Saksı" and self.options["house_plant"]):
                continue
            ox, oy = self.house_furniture_position(name, x0, y0, width, height)
            if ox <= x <= ox + width and oy <= y <= oy + height:
                self.house_drag = (name, x, y, ox, oy, width, height, None)
                return

    def house_furniture_position(self, name, x, y, width, height):
        if self.house_drag and self.house_drag[0] == name and self.house_drag[-1] is not None:
            return self.house_drag[-1]
        pos = self.options["furniture_positions"].get(name)
        if isinstance(pos, list) and len(pos) == 2 and all(type(value) is int for value in pos):
            x_min, x_max, y_min, y_max = self.ag_floor_bounds(pos[1], width, height)
            return clamp(pos[0], x_min, x_max), clamp(pos[1], y_min, y_max)
        return x, y

    def house_furniture_motion(self, event):
        if not self.house_drag:
            return
        name, x, y, ox, oy, width, height, preview = self.house_drag
        ex, ey, _, _ = self.ag_house_event_coords(event)
        dx, dy = ex - x, ey - y
        if abs(dx) + abs(dy) < 3 and preview is None:
            return
        x_min, x_max, floor_top, floor_bottom = self.ag_floor_bounds(ey, width, height)
        nx = clamp(round(ox + dx), x_min, x_max)
        ny = clamp(round(oy + dy), floor_top, floor_bottom)
        self.house_drag = (name, x, y, ox, oy, width, height, (nx, ny))
        self.extras_repaint_home()

    def house_furniture_release(self, event):
        drag = self.house_drag
        self.house_drag = None
        if drag and drag[-1] is not None:
            self.options["furniture_positions"][drag[0]] = list(drag[-1])
            self.extras_repaint_home()
            self.save()
        else:
            self.extras_house_click(event)

    def house_screw_hit(self, event):
        _, _, cx, cy = self.ag_house_event_coords(event)
        return ("İkinci kat" in self.options["furnishings"] and self.t >= self.house_repair_until
                and 114 <= cx <= 124 and 18 <= cy <= 26)

    def extras_house_click(self, event):
        _, _, cx, cy = self.ag_house_event_coords(event)
        if self.house_screw_hit(event):
            self.house_repair_until = self.t + 5
            self.tell("Mini Codex tamir edildi! Clawd alkışlıyor!", 5)
            self.v3_record_milestone("first_repair", "ilk kez birlikte tamir yaptık")
            self.v3_pair_contribute("pet_bot", 1, completed=True)
            self.extras_repaint_home()
        elif self.ag_house_click(cx, cy):
            return
        elif 4 <= cx <= 18 and 92 <= cy <= 110 and "Oyuncak sandığı" in self.options["furnishings"]:
            self.home_play_toy(random.choice(("Top", "Yıldız", "Oyuncak fare")))
        elif 122 <= cx <= 138 and 106 <= cy <= 114 and "Mama kabı" in self.options["furnishings"]:
            self.home_feed_cat()
        elif self.options["pet_cat"] and 54 <= cx <= 62 and 66 <= cy <= 90 and "Tırmalama tahtası" in self.options["furnishings"]:
            self.extras_cat_mood = "tırmalama"
            self.extras_cat_until = self.t + 6
            self.bond("Kedi tırmalama tahtasını kullandı")
            self.extras_repaint_home()
        elif 150 <= cx <= 165 and 86 <= cy <= 111:
            self.extras_mail()
        elif self.options["pet_cat"] and 128 <= cx <= 158 and 99 <= cy <= 115:
            self.extras_cat_play()
        elif -25 <= cy <= 32 and cx >= 124:
            self.home_stargaze()

    def extras_home_today(self):
        return time.strftime("%Y-%m-%d", time.localtime())

    def extras_prompt(self, title, message, current=""):
        from tkinter.simpledialog import askstring
        return askstring(title, message, initialvalue=current, parent=self.root)

    def extras_name_cat(self):
        name = self.extras_prompt("Kedinin adı", "Kedine bir isim ver.", self.options["pet_cat"])
        if name is not None and name.strip():
            self.options["pet_cat"] = name.strip()[:24]
            self.extras_repaint_home()
            self.save()

    def extras_cat_play(self):
        if not self.options["pet_cat"]:
            self.tell("Önce bir kedi sahiplen.")
            return
        self.extras_cat_mood = "kavga" if self.extras_cat_mood != "kavga" else "barış"
        self.extras_cat_until = self.t + 7
        self.tell(f"{self.options['pet_cat']} ile " +
                  ("ufak bir kavga!" if self.extras_cat_mood == "kavga" else "barıştık!"))
        self.bond("Kediyle oynadı")
        self.extras_repaint_home()

    def extras_repaint_home(self):
        self.house_signature = None

    def extras_garden(self, crop):
        today = self.extras_home_today()
        stage, last = self.options["garden"].get(crop, (0, ""))
        if last == today:
            self.tell(f"{crop} bugün sulandı.")
            return
        self.options["garden"][crop] = (1 if stage == 4 else stage + 1, today)
        self.tell(f"{crop} " + ("hasat edildi!" if stage == 4 else "sulandı."))
        self.bond(f"Bahçede {crop.lower()} yetiştirdi")
        self.extras_repaint_home()

    def extras_shop(self, menu):
        menu.delete(0, "end")
        budget = self.options["friend_xp"] - self.options["spent_xp"]
        menu.add_command(label=f"Harcayabileceğin puan: {max(0, budget)}", state="disabled")
        for name, price in (("Koltuk", 12), ("TV", 16), ("Lamba", 8)) + self.HOME_UPGRADES + self.AG_HOME_UPGRADES:
            owned = name in self.options["furnishings"]
            locked = self.ag_buy_lock_reason(name)
            status = "Alındı" if owned else locked or f"{price} puan"
            menu.add_command(label=f"{name} · {status}",
                             state="disabled" if owned or locked or budget < price else "normal",
                             command=lambda n=name, p=price: self.extras_buy(n, p))

    def extras_buy(self, name, price):
        if not self.ag_can_buy(name):
            return
        if name in self.options["furnishings"] or self.options["friend_xp"] - self.options["spent_xp"] < price:
            return
        self.options["furnishings"].append(name)
        self.options["spent_xp"] += price
        self.extras_repaint_home()
        self.save()

    def extras_letter(self, body):
        self.options["mailbox"].append(body)
        del self.options["mailbox"][:-12]
        self.extras_repaint_home()
        self.save()

    def extras_mail(self):
        from tkinter.messagebox import showinfo
        letters = self.options["mailbox"]
        if not letters:
            letters.append(f"{AD}, yeni evimize hoş geldin! · Clawd")
            self.save()
        showinfo("Posta kutusu", "\n\n".join(reversed(letters)), parent=self.root)

    def extras_catch(self):
        if random.random() >= .24:
            return
        collection = self.options["rare_fish"]
        choices = [name for name in ("Altın", "Mercan", "Mor", "Turkuaz") if name not in collection]
        if choices:
            fish = random.choice(choices)
            collection.append(fish)
            self.tell(f"Nadir balık: {fish}!")
            self.extras_repaint_home()
            self.save()

    def extras_fish(self):
        fish = self.options["rare_fish"]
        self.tell("Renkli balıklar: " + ", ".join(fish) if fish else "Henüz nadir balık yok.", 5)

    def extras_pomodoro(self):
        self.ag_abort_auto_scene()
        if self.extras_focus:
            self.extras_focus_status()
            return
        phase, remaining = self.extras_saved_focus() or ("Çalışma", self.POMODORO_WORK_SECONDS)
        self.extras_focus = (phase, time.monotonic() + remaining)
        if self.options["focus_checkpoint"]:
            self.options["focus_checkpoint"] = {}
            self.save()
        if self.on_ground():
            self.state, self.act, self.following, self.timer = "idle", None, None, 1.0
        self.extras_focus_status()

    def extras_focus_status(self):
        saved = self.extras_saved_focus()
        if self.extras_focus:
            title, end = self.extras_focus
            remaining = max(0, math.ceil(end - time.monotonic()))
        elif saved:
            title, remaining = saved
            title = f"Duraklatıldı · {title}"
        else:
            self.tell("Etkin Pomodoro yok.")
            return
        self.tell(f"Pomodoro · {title} {remaining // 60:02}:{remaining % 60:02}", 5)

    def extras_saved_focus(self):
        checkpoint = self.options["focus_checkpoint"]
        phase, remaining = checkpoint.get("phase"), checkpoint.get("remaining")
        durations = {"Çalışma": self.POMODORO_WORK_SECONDS, "Mola": self.POMODORO_BREAK_SECONDS}
        if isinstance(phase, str) and phase in durations and type(remaining) is int and 0 <= remaining <= durations[phase]:
            return phase, remaining
        return None

    def extras_store_focus(self):
        phase, end = self.extras_focus
        self.options["focus_checkpoint"] = {
            "phase": phase, "remaining": max(0, math.ceil(end - time.monotonic()))
        }

    def extras_pause_focus(self):
        if self.extras_focus:
            self.extras_store_focus()
            self.extras_focus = None
            self.save()
            self.extras_focus_status()
        elif self.extras_saved_focus():
            self.extras_pomodoro()
        else:
            self.tell("Önce Pomodoro başlat.")

    def extras_cancel_focus(self):
        self.extras_focus = None
        self.options["focus_checkpoint"] = {}
        self.save()
        self.tell("Pomodoro durduruldu.")

    def extras_step_pomodoro(self):
        if not self.extras_focus or self.buddy_closing:
            return
        phase, deadline = self.extras_focus
        now = time.monotonic()
        if now < deadline:
            return
        if phase == "Çalışma":
            self.extras_focus = ("Mola", now + self.POMODORO_BREAK_SECONDS)
            self.extras_record_focus()
            self.extras_break_scene()
        else:
            self.extras_focus = ("Çalışma", now + self.POMODORO_WORK_SECONDS)
            self.tell("Pomodoro · 25 dakika çalışma başladı!", 6)
            self.bond("Pomodoro tamamladı")

    def extras_record_focus(self):
        today = date.today()
        cutoff = (today - timedelta(days=90)).isoformat()
        log = {day: rounds for day, rounds in self.options["focus_log"].items()
               if cutoff <= day <= today.isoformat() and type(rounds) is int and rounds > 0}
        day = today.isoformat()
        log[day] = log.get(day, 0) + 1
        self.options["focus_log"] = log
        flowers, growth = divmod(self.options["focus_growth"] + 1, 3)
        self.options["focus_growth"] = growth
        self.options["focus_flowers"] += flowers
        self.life_on_focus_done()
        self.v3_on_focus_done()
        self.save()
        self.extras_repaint_home()

    def extras_focus_week(self):
        from tkinter import messagebox

        today = date.today()
        monday = today - timedelta(days=today.weekday())
        labels = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
        counts = []
        for offset in range(7):
            day = monday + timedelta(days=offset)
            rounds = self.options["focus_log"].get(day.isoformat(), 0) if day <= today else 0
            counts.append(rounds if type(rounds) is int and rounds > 0 else 0)
        total = sum(counts)
        minutes = self.POMODORO_WORK_SECONDS // 60
        lines = [f"{total} tamamlanan tur · {total * minutes} dk odak", ""]
        lines.extend(f"{label} · {count} tur · {count * minutes} dk"
                     for label, count in zip(labels, counts))
        messagebox.showinfo("Haftalık odak özeti", "\n".join(lines), parent=self.root)

    def extras_greenhouse_status(self):
        growth = self.options["focus_growth"]
        flowers = self.options["focus_flowers"]
        self.tell(f"Sera · {growth}/3 tur · {flowers} hazır çiçek", 6)

    def extras_draw_greenhouse(self, pixel):
        def plant(x, y, stage):
            pixel(x, y - 1, 6, 2, "#c68468")
            pixel(x + 1, y + 1, 4, 4, "#9f5b59")
            if stage:
                pixel(x + 2, y - 2 - 2 * stage, 2, 2 + 2 * stage, "#50875b")
                pixel(x, y - 2 - stage, 2, 1, "#6da862")
            if stage >= 2:
                pixel(x + 3, y - 5, 3, 1, "#83b36a")
            if stage == 3:
                pixel(x + 1, y - 9, 4, 3, "#f1a2bc")
                pixel(x + 2, y - 10, 2, 5, "#f1a2bc")
                pixel(x + 2, y - 8, 2, 2, "#ffe0a0")

        stage = 3 if self.options["focus_flowers"] else self.options["focus_growth"]
        pixel(16, 37, 12, 1, "#c59d75")
        plant(20, 36, stage)
        if "Balkon" in self.options["furnishings"]:
            if self.options["focus_balcony"]:
                plant(77, 10, 3)
            if self.buddy_scene == "coffee" and self.extras_focus and self.extras_focus[0] == "Mola":
                pixel(67, 6, 5, 5, "#e68e67")
                pixel(74, 6, 4, 5, "#e7edf7")
                pixel(75, 7, 2, 1, "#51516d")
                pixel(72, 9, 2, 2, "#f6deb0")

    def extras_place_focus_flower(self):
        if "Balkon" not in self.options["furnishings"]:
            self.tell("Çiçeği koymak için önce balkonu al.")
        elif self.options["focus_balcony"]:
            self.tell("Odak çiçeğin balkonda.")
        elif self.options["focus_flowers"] > 0:
            self.options["focus_flowers"] -= 1
            self.options["focus_balcony"] = True
            self.extras_repaint_home()
            self.save()
            self.tell("Odak çiçeğin balkona taşındı!")
        else:
            self.tell("Bir çiçek için üç çalışma turu tamamla.")

    def extras_set_chime(self, enabled):
        self.options["focus_chime"] = enabled
        self.save()

    def extras_break_scene(self):
        self.extras_break_index += 1
        if self.options["focus_chime"]:
            self.root.bell()
        scene = ""
        if self.options["buddy_enabled"]:
            if self.extras_break_index % 2 == 0:
                scene = "break_cat" if self.options["pet_cat"] else "peace"
            else:
                scene = "coffee"
            self.buddy_play(scene)
            self.extras_repaint_home()
        activity = {"coffee": "İki kupa çay", "break_cat": "Kedi peşinde",
                    "peace": "Mini Codex'le çak bir beşlik"}.get(scene, "Dinlenme vakti")
        self.tell(f"5 dakika mola · {activity}!", 6)

    def extras_notes(self):
        self.extras_study_until = self.t + 10
        if self.state in ("idle", "walk", "sit"):
            self.state, self.timer = "idle", 1.0
        self.tell("Not alıyorum…")
        self.bond("Birlikte not aldı")

    def extras_exam(self):
        raw = self.extras_prompt("Sınav tarihi", "Tarihi YYYY-AA-GG olarak yaz. Aynı tarihi tekrar yazmak kaldırır.")
        if not raw:
            return
        try:
            value = date.fromisoformat(raw.strip()).isoformat()
        except ValueError:
            self.tell("Tarih biçimi: YYYY-AA-GG")
            return
        exams = self.options["exams"]
        if value in exams:
            exams.remove(value)
            self.tell("Sınav tarihi kaldırıldı.")
        else:
            exams.append(value)
            self.tell("Sınav tarihi kaydedildi.")
        self.save()

    def extras_birthday(self):
        raw = self.extras_prompt("Doğum günü", "Ay ve günü AA-GG olarak yaz. Silmek için boş bırak.",
                                 self.options["birthday"])
        if raw is None:
            return
        try:
            self.options["birthday"] = date.fromisoformat("2000-" + raw.strip()).isoformat()[5:] if raw.strip() else ""
        except ValueError:
            self.tell("Tarih biçimi: AA-GG")
            return
        self.save()

    def extras_calendar(self, today):
        opt = self.options
        seen = opt["calendar_seen"]
        days = len(opt["friend_days"])
        age = days // 10
        if days and days % 3 == 0 and seen.get("letter_day") != days:
            seen["letter_day"] = days
            self.extras_letter(f"{AD}, bugün evin posta kutusuna bir selam bıraktım. · Clawd")
        if age > opt["milestone_gifts"] and not self.extras_focus and not self.total_on_stage():
            opt["milestone_gifts"] = age
            self.extras_letter(f"{AD}, birlikte geçirdiğimiz {age * 10} gün için bir hediyem var!")
            self.perform("gift")
        for key, active, msg in (
            ("exam", today in opt["exams"], f"Sınavında başarılar, {AD}!"),
            ("birthday", today[5:] == opt["birthday"], f"Doğum günün kutlu olsun, {AD}!"),
        ):
            if active and seen.get(key) != today:
                seen[key] = today
                self.extras_letter(msg)
                self.tell(msg, 6)
                if key == "birthday":
                    self.extras_tools = self.t + 12
                    self.extras_tool = "cake"

    def extras_foreground(self):
        hwnd = user32.GetForegroundWindow()
        proc_id = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = wt.HANDLE
        kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
        kernel.QueryFullProcessImageNameW.argtypes = (wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD))
        kernel.CloseHandle.argtypes = (wt.HANDLE,)
        process = kernel.OpenProcess(0x1000, False, proc_id)
        if process:
            try:
                name = ctypes.create_unicode_buffer(512)
                size = wt.DWORD(len(name))
                if kernel.QueryFullProcessImageNameW(process, 0, name, ctypes.byref(size)):
                    return Path(name.value).name.lower()
            finally:
                kernel.CloseHandle(process)
        return ""

    def extras_spawn_cookie(self):
        left, _, _, _ = self.area
        self.extras_cookie = (CX + (85 if self.x + CX - 109 < left else -85), BODY_Y + 15)
        self.extras_cookie_pull = self.t + 5
        self.extras_drag_cookie = False
        self.tell("Kurabiyeyi bana sürükle!")

    def extras_press(self, e):
        x, y = e.x_root - self.x, e.y_root - self.y
        if self.extras_cookie and math.hypot(x-self.extras_cookie[0], y-self.extras_cookie[1]) < 23:
            self.extras_drag_cookie = True
            return True
        self.extras_held = self.t
        self.extras_warning = self.t + 3.5
        return False

    def extras_motion(self, e):
        if not self.extras_drag_cookie:
            return False
        self.extras_cookie = (e.x_root-self.x, e.y_root-self.y)
        return True

    def extras_release(self, e):
        if not self.extras_drag_cookie:
            return False
        self.extras_drag_cookie = False
        self.extras_cookie = (e.x_root-self.x, e.y_root-self.y)
        if math.hypot(self.extras_cookie[0]-CX, self.extras_cookie[1]-BODY_Y) < 55:
            self.extras_cookie = None
            self.feed()
        return True

    def extras_step(self, dt):
        if self.extras_cat_mood == "kavga" and self.extras_cat_until - 4 <= self.t < self.extras_cat_until:
            self.extras_cat_mood = "barış"
            self.say("heart", 2, True)
            self.tell(f"{self.options['pet_cat']} ile barıştık!")
        if (self.extras_cookie and not self.extras_drag_cookie
                and self.on_ground() and self.t >= self.extras_cookie_pull):
            x, y = self.extras_cookie
            dx, dy = CX-x, BODY_Y-y
            distance = math.hypot(dx, dy)
            if distance <= 19:
                self.extras_cookie = None
                self.feed()
            else:
                self.extras_cookie = (x + dx/distance*74*dt, y + dy/distance*74*dt)
        if self.state == "held" and self.t >= self.extras_warning:
            self.extras_warning = self.t + 2
            self.say("!", 1.2, True)
        if not self.live:
            return
        previous = self.extras_cursor
        self.extras_cursor = self.ptr
        if (previous and not self.extras_focus
                and self.state in ("idle", "walk", "sit") and self.t >= self.extras_scurry
                and self.house_position and self.options["house_enabled"] and not self.v9_away
                and math.dist(previous, self.ptr) > max(65, 2800*dt)
                and math.dist(self.ptr, self.world_center()) < 105):
            self.extras_scurry = self.t + 14
            if self.perch:
                self.leave_perch()
                self.y = self.ground
            self.state, self.timer = "idle", 1.0
            distance = abs(self.house_spot(84) - CX - self.x)
            self.extras_shelter = self.t + distance / 420 + .2
        if (self.t < self.extras_shelter and not self.v9_away
                and not self.extras_focus and self.state in ("idle", "walk", "sit")):
            target = self.house_spot(84) - CX
            self.x += clamp(target-self.x, -420*dt, 420*dt)
            self.say("!", .7)
        if self.t >= self.extras_second:
            self.extras_second = self.t + 2
            today = self.extras_home_today()
            self.extras_calendar(today)
            if self.extras_foreground() in ("ltspice.exe", "ltspice64.exe", "xvii.exe", "kicad.exe",
                                            "eeschema.exe", "pcbnew.exe"):
                if self.extras_tools < self.t or self.extras_tool != "cake":
                    self.extras_tools, self.extras_tool = self.t + 3, "solder"
            left, _, right, _ = self.area
            if self.t > self.extras_corner and self.on_ground():
                if min(abs(self.x + CX-left), abs(right-self.x-CX)) < 83:
                    self.wave = 2
                    self.extras_corner = self.t + 30

    def house_draw_furniture(self, pixel):
        items = self.options["furnishings"]
        lamp_on = time.localtime().tm_hour >= 19 or time.localtime().tm_hour < 7
        lamp_on = lamp_on and self.state != "sleep" and not self.ag_lights_off
        growth = self.options["house_plant"]
        shapes = {
            "Koltuk": ((0, 0, 18, 7, "#ab5568"), (2, 4, 14, 4, "#dc7d8f")),
            "TV": ((0, 0, 13, 8, "#513944"),
                   (1, 1, 11, 6, "#6f95a4" if self.state != "sleep" else "#2d323d")),
            "Lamba": ((3, 2, 1, 12, "#926065"), (0, 0, 7, 4, "#ffe27f" if lamp_on else "#ab8066")),
        }
        for name, x0, y0, width, height in self.HOUSE_FURNITURE:
            x, y = self.house_furniture_position(name, x0, y0, width, height)
            if name == "Saksı" and growth:
                self.house_draw_plant(pixel, x, y, growth)
            elif name in shapes and (name in items or name == "Lamba" and lamp_on):
                for dx, dy, w, h, color in shapes[name]:
                    pixel(x + dx, y + dy, w, h, color)

    def house_draw_plant(self, pixel, x, y, growth):
        pixel(x + 1, y + 16, 8, 5, "#bc6758")
        pixel(x, y + 15, 10, 2, "#d58a6f")
        pixel(x + 1, y + 15, 8, 1, "#6f554e")
        stem = 2 + growth
        pixel(x + 4, y + 15 - stem, 1, stem, "#56895b")
        pixel(x + 1, y + 13 - stem // 2, 3, 1, "#6e9e57")
        if growth >= 3:
            pixel(x + 5, y + 11 - stem // 2, 3, 1, "#6e9e57")
        if growth >= 5:
            pixel(x + 2, y + 14 - stem, 5, 2, "#ed8291")
            pixel(x + 3, y + 13 - stem, 3, 4, "#ed8291")
            pixel(x + 4, y + 14 - stem, 1, 2, "#ffde79")
        if self.t < self.house_water_until:
            for i in range(3):
                pixel(x + 3 + i*2, y + 5 + (int(self.t*12) + i*3) % 9, 1, 2, "#61a7ca")

    def extras_house_draw(self, pixel):
        clock = time.localtime()
        night = clock.tm_hour >= 19 or clock.tm_hour < 7
        lamp_on = night and self.state != "sleep" and not self.ag_lights_off
        if night:
            pixel(15, 27, 12, 10, "#223251" if lamp_on else "#151827")
            pixel(19, 29, 3, 3, "#e8e1ba")
            pixel(24, 34, 1, 1, "#e8e1ba")
        items = self.options["furnishings"]
        garden = self.options["garden"]
        for i, (crop, color) in enumerate((("Domates", "#f05542"), ("Çilek", "#eb557e"),
                                            ("Papatya", "#fff6d4"), ("Lale", "#c270d1"))):
            stage = garden.get(crop, (0, ""))[0]
            if stage:
                x = 8 + i*8
                pixel(x, 56, 6, 3, "#935440")
                pixel(x+2, 56-stage*2, 2, stage*2, "#5aab63")
                if stage >= 3:
                    pixel(x+1, 54-stage*2, 4, 3, color)
        month = clock.tm_mon
        if month in (12, 1, 2):
            if "İkinci kat" not in items:
                for row in range(5):
                    x = 35 - 2*row
                    pixel(x, 5+row, 84-2*x, 1, "#e0edf1")
            pixel(4, 57, 76, 2, "#c3dce6")
        elif month in (3, 4, 5):
            for x in range(5, 82, 13):
                pixel(x, 54, 1, 4, "#659968")
                pixel(x-1, 53, 3, 2, "#e498ab")
        elif month in (6, 7, 8):
            pixel(75, 6, 5, 5, "#ffd376")
            pixel(76, 5, 3, 7, "#ffd376")
        else:
            for x, y in ((5, 45), (10, 51), (2, 56), (34, 58), (71, 58), (79, 27), (82, 33)):
                pixel(x, y, 3, 2, "#d59964")
        if (clock.tm_mon, clock.tm_mday) >= (12, 20) or (clock.tm_mon == 1 and clock.tm_mday <= 6):
            for i in range(9):
                pixel(9+8*i, 19, 2, 2, ("#f7d36a","#82c8ab","#f27690")[i%3])
        pixel(75, 44, 7, 5, "#83465b")
        pixel(77, 49, 2, 7, "#835755")
        if self.options["mailbox"]:
            pixel(77, 44, 4, 2, "#fff1ce")
        palettes = {"Altın":"#fff17d", "Mercan":"#ff7198", "Mor":"#a664e4", "Turkuaz":"#28e5ce"}
        for i, name in enumerate(self.options["rare_fish"]):
            x = 11 + (i*4 + int(self.t*3)) % 13
            pixel(x, 46+i%3, 3, 1, palettes.get(name, "#fff17d"))
        active = self.t < self.extras_cat_until
        home_mood = self.extras_cat_mood if active else ""
        if self.options["pet_cat"] and not self.ag_cat_is_away() and (not active or home_mood in ("mama", "tırmalama")):
            awake = active
            x = 22 if home_mood == "tırmalama" else 62 if home_mood == "mama" else 68
            y = 45 - int(abs(math.sin(self.t * 8)) * 4) if home_mood == "tırmalama" else 53
            pixel(x, y, 9, 3, "#69505f")
            pixel(x+6, y-2, 4, 4, "#806476")
            pixel(x+6, y-3, 1, 1, "#806476")
            pixel(x+9, y-3, 1, 1, "#806476")
            if awake:
                pixel(x+8, y, 1, 1, "#f4ce83")
            else:
                pixel(x+10, y-5, 2, 1, "#e6d0ed")

    def extras_front(self):
        if self.extras_focus:
            phase, deadline = self.extras_focus
            mins, secs = divmod(max(0, math.ceil(deadline - time.monotonic())), 60)
            self.c.create_rectangle(5, BODY_Y-78, 129, BODY_Y-58, fill="#524259", outline="")
            self.c.create_text(67, BODY_Y-68, text=f"{phase}  {mins:02}:{secs:02}",
                               fill="#fff1da", font=("Segoe UI", 10, "bold"))
        if self.extras_cookie:
            x, y = self.extras_cookie
            self.c.create_oval(x-21, y-21, x+21, y+21, fill="#d29861", outline="#985a43", width=3)
            for dx,dy in ((-9,-4),(5,-10),(8,6),(-6,10)):
                self.c.create_rectangle(x+dx-2,y+dy-2,x+dx+2,y+dy+2,fill="#774736",outline="")
        if self.state == "held" and self.t - self.extras_held > 3:
            for side in (-1, 1):
                self.arm(side, -1 + 1.5*math.sin(self.t*27+side))
        if (self.t < self.extras_cat_until and self.options["pet_cat"] and self.on_ground()
                and not self.total_cat_on_stage()
                and not (self.options["house_enabled"] and self.extras_cat_mood in ("mama", "tırmalama"))):
            x = 10 + 1.5*math.sin(self.t*8)
            self.block(x, 3.7, 4, 1.5, "#69505f")
            self.block(x+2.9, 2.5, 2, 2.1, "#806476")
            self.block(x+3, 1.9, .6, .8, "#806476")
            self.block(x+4.4, 1.9, .6, .8, "#806476")
            self.block(x+4, 3.1, .4, .4, "#f4ce83")
        if self.options["weather"] and self.temperature is not None and self.state not in ("sleep", "held"):
            if self.temperature <= 10:
                self.block(-5, 1.9, 10, .7, "#d84e65")
                self.block(3.2, 2.3, 1.3, 2.7, "#e97588")
            elif self.temperature >= 31:
                self.block(-13, 4.7, 4.2, .8, "#557893")
                self.block(-11.2, 1.4, .7, 3.7, "#557893")
                cx,cy = self.tf(-11*P, P)
                r = 2.25*P
                self.c.create_oval(cx-r,cy-r,cx+r,cy+r,fill="#92cadd",outline="#557893")
                for i in range(3):
                    a = self.t*18 + i*math.tau/3
                    self.c.create_line(cx,cy,cx+r*.8*math.cos(a),cy+r*.8*math.sin(a),
                                       width=3,fill="#557893")
        if self.state not in ("sleep", "held") and self.on_ground():
            if self.t < self.extras_tools:
                if self.extras_tool == "cake":
                    self.block(-3.7, 1.7, 7.4, 3.4, "#c88260")
                    self.block(-3.7, 1.6, 7.4, 1.0, "#f4a5be")
                    for x in (-2.2, 0, 2.2):
                        self.block(x, .1, .4, 1.7, "#faf3d2")
                        self.block(x, -.65, .5, .75, "#ffc55b")
                else:
                    self.block(5.8, 1.1, 4, 1, "#596473")
                    self.block(9.7, 1.4, 2.1, .35, "#e7a457")
                    self.block(10.6, .6-math.sin(self.t*8), .5, .5, "#f8d574")
            if self.t < self.extras_study_until or (self.extras_focus and self.extras_focus[0] == "Çalışma"):
                self.block(-7, 3.4, 14, 1.1, "#835951")
                self.block(-5, 4.2, 1, 2.1, "#835951")
                self.block(4, 4.2, 1, 2.1, "#835951")
                self.block(-3.2, 2.8, 6.4, .7, "#faf2da")
                self.block(1.7 + math.sin(self.t*11), 2.4, 1.3, .35, "#393143")

    # ---------------- house, weather and cat extensions ----------------
    def ag_defaults(self):
        self.options.update(
            ag_night_routine_day="",
            ag_night_woke_day="",
            ag_kitchen_day="",
            ag_weather_snow=0,
            ag_cat_roam_enabled=True,
            ag_scenes_auto=True,
        )

    def ag_init(self):
        self.ag_scene = ""
        self.ag_scene_t = 0.0
        self.ag_scene_dur = 0.0
        self.ag_scene_manual = False
        self.ag_scene_meta = {}
        self.ag_next_auto = self.t + random.uniform(80, 140)
        self.ag_second_t = 0.0
        self.ag_night_phase = ""
        self.ag_night_t = 0.0
        self.ag_night_manual = False
        self.ag_pajamas = False
        self.ag_lights_off = False
        self.ag_weather_code = 0
        self.ag_weather_preview = ("", 0.0)
        self.ag_snow_accum_t = 0.0
        self.ag_storm_hiding = False
        self.ag_pool_splash_until = 0.0
        self.ag_tucked = False
        self.ag_tuck_sleep_t = 0.0
        self.ag_tuck_done_for_sleep = False
        self.ag_cat_state = "home"
        self.ag_cat_window = None
        self.ag_cat_canvas = None
        self.ag_cat_visible = False
        self.ag_cat_x = 0.0
        self.ag_cat_y = 0.0
        self.ag_cat_dir = -1
        self.ag_cat_phase = 0.0
        self.ag_cat_until = 0.0
        self.ag_cat_next_roam = self.t + random.uniform(70, 130)
        self.ag_cat_pause_until = 0.0
        self.ag_cat_want_nap = False
        self.ag_cat_frame_t = 0.0
        self.ag_cat_geom = None
        self.options["ag_weather_snow"] = clamp(int(self.options["ag_weather_snow"]), 0, 6)

    def ag_close(self):
        self.v5_bot_close()
        self.v6_close()
        if self.ag_cat_window is not None:
            try:
                self.ag_cat_window.destroy()
            except tk.TclError:
                pass
            self.ag_cat_window = self.ag_cat_canvas = None
            self.ag_cat_visible = False

    def ag_hide_windows(self):
        if self.ag_cat_window is not None and self.ag_cat_visible:
            try:
                self.ag_cat_window.withdraw()
            except tk.TclError:
                pass
            self.ag_cat_visible = False

    def ag_buy_lock_reason(self, name):
        items = self.options["furnishings"]
        if name in ("Balkon", "Üçüncü kat") and "İkinci kat" not in items:
            return "İkinci kat gerekli"
        if name == "Çatı katı" and "Üçüncü kat" not in items:
            return "Üçüncü kat gerekli"
        return ""

    def ag_can_buy(self, name):
        return not self.ag_buy_lock_reason(name)

    def ag_home_rise(self):
        items = self.options["furnishings"]
        if "Çatı katı" in items:
            return 180
        if "Üçüncü kat" in items:
            return 128
        if "İkinci kat" in items:
            return 64
        return 0

    def ag_house_left_pad(self):
        return 48 if "Küçük havuz" in self.options["furnishings"] else 0

    def ag_house_metrics(self):
        wl, wt, wr, wb = work_area()
        rise = self.ag_home_rise()
        left_pad = self.ag_house_left_pad()
        bottom_pad = self.v3_house_bottom_pad()
        raw_w = 168 + left_pad
        raw_h = 120 + rise + bottom_pad
        avail_w = max(84, wr - wl - 12)
        avail_h = max(84, wb - wt - 12)
        scale = min(self.HOUSE_SIZES[self.options["house_size"]][1], avail_w / raw_w, avail_h / raw_h)
        win_w = max(42, round(raw_w * scale))
        win_h = max(42, round(raw_h * scale))
        side = self.options.get("v3_house_side", "right")
        if scale >= 0.9999:
            scale = 1.0
            base_x = (wl + 8 + left_pad) if side == "left" else max(wl, wr - 176)
            base_y = max(wt, wb - 126 - bottom_pad)
            win_x = max(wl, min(wr - win_w, base_x - left_pad))
            win_y = max(wt, min(wb - win_h, base_y - rise))
        else:
            win_x = (wl + 6) if side == "left" else max(wl, wr - win_w - 6)
            win_y = max(wt, wb - win_h - 6)
        return win_x, win_y, win_w, win_h, rise, left_pad, scale

    def ag_place_in_bed(self):
        if self.v9_away:
            self.v9_set(work_area())
            self.x = clamp(self.x, self.xmin, self.xmax)
        if self.house_mini_bed():
            self.y = self.ground
            return
        win_x, win_y, _, _, rise, left_pad, scale = self.ag_house_metrics()
        if scale == 1.0 and self.house_position is not None:
            bx, by = self.house_position
            if win_x + left_pad == bx and win_y + rise == by:
                self.x = bx + 47 * 2 - CX
                self.y = by + 54 * 2 - BODY_Y - FEET
                return
        self.x = clamp(win_x + (left_pad + 47 * 2) * scale - CX, self.xmin, self.xmax)
        self.y = clamp(win_y + (rise + 54 * 2) * scale - BODY_Y - FEET, self.ymin, self.ground)

    def ag_house_event_coords(self, event):
        _, _, _, _, rise, left_pad, scale = self.ag_house_metrics()
        cx = event.x / scale - left_pad
        cy = event.y / scale - rise
        return cx / 2, cy / 2, cx, cy

    def ag_floor_bounds(self, hy, width, height):
        items = self.options["furnishings"]
        if "Çatı katı" in items and hy < -46:
            return 20, max(20, 64 - width), -66, max(-66, -48 - height)
        if "Üçüncü kat" in items and hy < -14:
            return 13, max(13, 72 - width), -44, max(-44, -17 - height)
        if "İkinci kat" in items and hy < 18:
            return 9, max(9, 75 - width), -12, max(-12, 16 - height)
        return 9, max(9, 75 - width), 20, max(20, 56 - height)

    def ag_house_click(self, cx, cy):
        if self.world_house_click(cx, cy) or self.v3_house_click(cx, cy):
            return True
        items = self.options["furnishings"]
        if "Küçük havuz" in items and -46 <= cx <= 4 and 90 <= cy <= 118:
            self.ag_pool_splash_until = self.t + 3.0
            self.tell("Şıp şıp! Havuz çok serin!", 2.5)
            self.extras_repaint_home()
            return True
        if "Mutfak" in items:
            if "Üçüncü kat" in items and 42 <= cx <= 72 and -62 <= cy <= -32:
                self.ag_start_scene("kitchen", manual=True)
                return True
            if "Üçüncü kat" not in items and "İkinci kat" in items and 26 <= cx <= 44 and 2 <= cy <= 28:
                self.ag_start_scene("kitchen", manual=True)
                return True
        return False

    def ag_house_signature(self):
        kind = self.ag_weather_kind()
        items = self.options["furnishings"]
        w_sig = self.world_house_signature()
        v3_sig = self.v3_house_signature()
        animated = (
            kind in ("rain", "snow", "storm")
            or "Küçük havuz" in items
            or self.ag_scene in ("kitchen", "movie")
            or self.t < self.ag_pool_splash_until
            or w_sig[0]
            or v3_sig[0]
        )
        return (
            animated,
            kind,
            self.options["ag_weather_snow"],
            self.ag_lights_off,
            self.ag_cat_is_away(),
            self.ag_scene,
            tuple(items),
            self.t < self.ag_pool_splash_until,
            w_sig,
            v3_sig,
        )

    def ag_weather_updated(self, code):
        try:
            self.ag_weather_code = int(code or 0)
        except (TypeError, ValueError):
            self.ag_weather_code = 0
        if self.ag_weather_code in (71, 73, 75, 77, 85, 86) and self.options["ag_weather_snow"] < 1:
            self.options["ag_weather_snow"] = 1
        self.extras_repaint_home()

    def ag_weather_reset(self):
        self.ag_weather_code = 0
        self.ag_weather_preview = ("", 0.0)
        self.ag_storm_hiding = False
        self.extras_repaint_home()

    def ag_weather_preview_set(self, kind, duration=14.0):
        if not kind:
            self.ag_weather_preview = ("", 0.0)
            self.ag_storm_hiding = False
            self.tell("Hava önizlemesi kapatıldı.", 2.0)
            self.extras_repaint_home()
            return
        self.ag_weather_preview = (kind, self.t + duration)
        if kind == "snow":
            self.options["ag_weather_snow"] = max(2, min(6, self.options["ag_weather_snow"] + 2))
            self.tell("Kar yağıyor ve birikiyor!", 3.0)
        elif kind == "rain":
            self.tell("Camda yağmur damlaları…", 3.0)
        elif kind == "storm":
            self.ag_enter_storm_shelter(manual=True)
        self.extras_repaint_home()

    def ag_weather_kind(self):
        preview, until = self.ag_weather_preview
        if preview and self.t < until:
            return preview
        if preview and self.t >= until:
            self.ag_weather_preview = ("", 0.0)
            self.ag_storm_hiding = False
        if not self.options["weather"]:
            return "clear"
        code = self.ag_weather_code
        if code in (95, 96, 99):
            return "storm"
        if code in (71, 73, 75, 77, 85, 86):
            return "snow"
        if self.rain or code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
            return "rain"
        return "clear"

    def ag_enter_storm_shelter(self, manual=False):
        if not manual and not self.ag_can_start_auto():
            return False
        if self.extras_focus or self.state == "held":
            return False
        if not self.on_ground():
            return False
        if self.perch:
            self.leave_perch()
            self.y = self.ground
        self.ag_storm_hiding = True
        self.state, self.act, self.following, self.timer = "sit", None, None, 4.0
        self.tell("Gök gürledi… saklanıyorum!", 3.2)
        return True

    def ag_house_draw(self, p):
        items = self.options["furnishings"]
        kind = self.ag_weather_kind()
        snow_on = self.options["weather"] or self.ag_weather_preview[0] == "snow"
        snow_depth = clamp(int(self.options["ag_weather_snow"]), 0, 6) if snow_on else 0
        clock = time.localtime()
        night = clock.tm_hour >= 19 or clock.tm_hour < 7
        dim_window = self.ag_lights_off or self.state == "sleep"
        has_second = "İkinci kat" in items
        has_third = "Üçüncü kat" in items
        has_attic = "Çatı katı" in items
        has_kitchen = "Mutfak" in items

        if has_third:
            # 3rd floor shell
            p(11, -46, 63, 32, "#674457")
            p(13, -44, 59, 27, "#edd0b3")
            p(13, -19, 59, 3, "#a47363")
            p(8, -16, 68, 3, "#80546a")
            wx = 52 if has_kitchen else 21
            p(wx, -41, 16, 13, "#795269")
            win_col = "#2b354b" if kind == "storm" else ("#1a233b" if (night and dim_window) else ("#293c5e" if night else "#90bdd3"))
            p(wx + 1, -40, 14, 11, win_col)
            p(wx + 7, -40, 1, 11, "#f3d4b7")
            p(wx + 1, -35, 14, 1, "#f3d4b7")
            if not has_kitchen:
                # Cozy 3rd floor bookshelf and wall clock
                p(46, -34, 16, 15, "#875a53")
                p(48, -32, 12, 4, "#f4e0c2")
                p(48, -26, 12, 4, "#f4e0c2")
                for i, col in enumerate(("#d96b6b", "#6ea8c9", "#e6b85c", "#7cb585")):
                    p(49 + i * 3, -32, 2, 4, col)
                    p(49 + i * 3, -26, 2, 4, ("#9d7bc4", "#e69a6e", "#6ea8c9", "#d96b6b")[i])
                p(16, -38, 4, 4, "#f7e8ca")
                p(17, -37, 2, 2, "#59455e")
            if not has_attic:
                # 3rd floor roof
                p(60, -59, 8, 11, "#704651")
                p(59, -60, 10, 2, "#a95c65")
                cold = clock.tm_mon in (12, 1, 2) or snow_depth > 0
                for row in range(15):
                    x = 36 - row * 2
                    p(x, -61 + row, 84 - 2 * x, 1, "#713947")
                    if row > 1:
                        color = "#e0edf1" if cold and row < 4 + snow_depth else "#cb6f70" if row % 4 else "#a9555a"
                        p(x + 2, -61 + row, 80 - 2 * x, 1, color)

        if has_kitchen:
            if has_third:
                # Full pixel kitchen on 3rd floor
                # Fridge
                p(14, -35, 8, 16, "#dce6ee")
                p(15, -34, 6, 6, "#eef4f8")
                p(15, -27, 6, 7, "#e5eef4")
                p(20, -32, 1, 3, "#8a98a8")
                p(20, -25, 1, 3, "#8a98a8")
                # Stove + oven
                p(23, -27, 12, 8, "#6f7785")
                p(24, -25, 10, 5, "#3d424e")
                p(25, -24, 8, 3, "#f2a950" if self.ag_scene == "kitchen" else "#586070")
                p(24, -28, 4, 1, "#333742")
                p(30, -28, 4, 1, "#333742")
                # Frying pan + egg on stove
                p(25, -30, 6, 2, "#3a3846")
                p(31, -29, 3, 1, "#5c586b")
                p(26, -31, 4, 1, "#fffaf0")
                p(27, -31, 2, 1, "#ffd24c")
                # Counter + sink + kettle
                p(36, -27, 13, 8, "#c28765")
                p(36, -28, 13, 2, "#e8d8c3")
                p(38, -28, 5, 1, "#85a8ba")
                p(40, -31, 1, 3, "#9aa6b4")
                p(44, -31, 4, 3, "#d96f73")
                # Upper shelf & mugs
                p(24, -40, 22, 2, "#9a6654")
                p(26, -42, 3, 2, "#f7e097")
                p(31, -42, 3, 2, "#87c5d6")
                p(37, -42, 4, 2, "#df8282")
                if self.ag_scene == "kitchen":
                    phase = int(self.t * 8) % 3
                    burnt = self.ag_scene_meta.get("burnt") and 3.0 <= self.ag_scene_t < 6.2
                    puff_col = "#6d6a75" if burnt else "#f4f0e8"
                    p(27 + phase % 2, -34 - phase, 2, 2, puff_col)
                    p(29, -36 - (phase + 1) % 3, 2, 2, puff_col)
            elif has_second:
                # Cozy kitchenette on 2nd floor left
                p(13, 4, 8, 9, "#c28765")
                p(13, 3, 8, 2, "#e8d8c3")
                p(14, 1, 5, 2, "#3a3846")
                p(15, 0, 3, 1, "#ffd24c")
            else:
                # Ground floor mini kitchen corner shelf
                p(65, 24, 9, 2, "#9a6654")
                p(66, 22, 4, 2, "#3a3846")
                p(71, 22, 3, 2, "#d96f73")

        if has_attic:
            # Gabled attic room above 3rd floor
            for row in range(26):
                inset = max(0, (25 - row) // 2)
                x = 12 + inset
                w = max(8, 60 - 2 * inset)
                p(x, -72 + row, w, 1, "#5c3b4c")
                if row > 1 and w > 4:
                    p(x + 2, -72 + row, w - 4, 1, "#d9b08e")
            p(10, -47, 64, 2, "#80546a")
            # Round porthole window
            p(37, -64, 10, 10, "#744c5c")
            port_col = "#2b354b" if kind == "storm" else ("#1a233b" if (night and dim_window) else ("#26385a" if night else "#90bdd3"))
            p(38, -63, 8, 8, port_col)
            p(41, -63, 2, 8, "#f0d3b5")
            p(38, -60, 8, 2, "#f0d3b5")
            if night and kind not in ("storm", "rain"):
                p(39, -62, 1, 1, "#ffe99e")
                p(44, -57, 1, 1, "#ffe99e")
            # Attic fairy lights, beanbag & stacked books
            for i, col in enumerate(("#ffe484", "#f5a3be", "#8ad8cc", "#ffe484", "#b9a0e6")):
                p(27 + i * 7, -65 + (i % 2), 2, 2, "#4f404d" if self.ag_lights_off else col)
            p(24, -52, 9, 5, "#8f67a8")
            p(25, -53, 7, 2, "#ad85c6")
            p(52, -51, 8, 4, "#b86b58")
            p(53, -53, 6, 2, "#5b89a8")
            # Top pitched roof & chimney above attic
            p(57, -85, 7, 11, "#704651")
            p(56, -86, 9, 2, "#a95c65")
            cold = clock.tm_mon in (12, 1, 2) or snow_depth > 0
            for row in range(15):
                x = 36 - row * 2
                p(x, -86 + row, 84 - 2 * x, 1, "#713947")
                if row > 1:
                    color = "#e0edf1" if cold and row < 4 + snow_depth else "#cb6f70" if row % 4 else "#a9555a"
                    p(x + 2, -86 + row, 80 - 2 * x, 1, color)

        if "Küçük havuz" in items:
            # Side garden pool at x=-22..2, y=47..58
            p(-23, 56, 27, 2, "#8f7872")
            p(-22, 48, 25, 9, "#c4bab0")
            p(-21, 49, 23, 7, "#52b4cf")
            p(-20, 50, 21, 5, "#69cce2")
            shift = int(self.t * 4) % 4
            p(-19 + shift, 51, 5, 1, "#b4f2fc")
            p(-10 - shift // 2, 53, 6, 1, "#b4f2fc")
            # Mini pool ladder
            p(-1, 46, 1, 5, "#d8dee6")
            p(2, 46, 1, 5, "#d8dee6")
            p(-1, 48, 4, 1, "#d8dee6")
            # Floating rubber duck
            bob = int(math.sin(self.t * 4) > 0)
            p(-15, 50 - bob, 4, 2, "#ffe066")
            p(-12, 49 - bob, 2, 2, "#ffe066")
            p(-10, 50 - bob, 1, 1, "#f0853e")
            if self.t < self.ag_pool_splash_until:
                for i in range(4):
                    sy = 46 - (int(self.t * 10) + i * 2) % 5
                    p(-18 + i * 5, sy, 2, 2, "#d6f8ff")

        # Lights-off dim interior window tint
        if self.ag_lights_off:
            p(14, 26, 14, 11, "#171d30")
            if has_second:
                p(22, -8, 16, 12, "#171d30")

        # Weather overlays on windows & snow accumulation
        if kind in ("rain", "storm"):
            if kind == "storm":
                p(14, 26, 14, 11, "#2a334a")
                if has_second:
                    p(22, -8, 16, 12, "#2a334a")
                # Subtle distant lightning twig inside pane (no bright screen flash)
                if int(self.t * 2) % 7 == 0:
                    p(23, 27, 1, 3, "#c6c198")
                    p(22, 30, 2, 1, "#c6c198")
                    p(22, 31, 1, 3, "#c6c198")
            step = int(self.t * 10)
            # Ground window rain streaks
            for i in range(5):
                rx = 15 + (i * 3) % 12
                ry = 26 + (step + i * 2) % 9
                p(rx, ry, 1, 2, "#cdeeff")
            if has_second:
                for i in range(5):
                    rx = 23 + (i * 3) % 14
                    ry = -8 + (step + i * 3) % 10
                    p(rx, ry, 1, 2, "#cdeeff")
            if has_third:
                wx = 52 if has_kitchen else 21
                for i in range(4):
                    rx = wx + 2 + (i * 3) % 12
                    ry = -40 + (step + i * 2) % 9
                    p(rx, ry, 1, 2, "#cdeeff")
            if has_attic:
                for i in range(3):
                    p(39 + i * 2, -63 + (step + i * 2) % 6, 1, 2, "#cdeeff")

        if kind == "snow" or snow_depth > 0:
            # Accumulated snow on sills, ground, balcony & top roof
            cap = min(3, max(1, (snow_depth + 1) // 2))
            p(12, 38 - min(1, cap - 1), 18, min(2, cap), "#ebf6fa")
            p(75, 43, 7, min(2, cap), "#ebf6fa")
            p(4, 57 - min(1, cap - 1), 76, min(2, cap), "#dceef5")
            if has_second:
                p(21, 4, 18, min(2, cap), "#ebf6fa")
            if "Balkon" in items:
                p(67, 2, 16, min(2, cap), "#ebf6fa")
            if has_third:
                wx = 52 if has_kitchen else 21
                p(wx, -28, 16, min(2, cap), "#ebf6fa")
            if not has_second:
                for row in range(min(7, 2 + snow_depth)):
                    x = 35 - 2 * row
                    p(x + 1, 5 + row, max(4, 82 - 2 * x), 1, "#ebf6fa")
            if kind == "snow":
                step = int(self.t * 4)
                for i in range(6):
                    sx = 14 + (i * 3 + step) % 13
                    sy = 26 + (step + i * 3) % 10
                    p(sx, sy, 1, 1, "#ffffff")
                if has_second:
                    for i in range(5):
                        sx = 22 + (i * 3 + step) % 15
                        sy = -8 + (step + i * 2) % 11
                        p(sx, sy, 1, 1, "#ffffff")

    # ---------------- night routine (#1) ----------------
    def ag_night_key(self, local=None):
        local = local or time.localtime()
        day = date(local.tm_year, local.tm_mon, local.tm_mday)
        if local.tm_hour < 7:
            day = day - timedelta(days=1)
        return day.isoformat()

    def ag_woke_tonight(self):
        local = time.localtime()
        night = local.tm_hour >= 22 or local.tm_hour < 7
        return night and self.options["ag_night_woke_day"] == self.ag_night_key(local)

    def ag_on_manual_wake(self):
        night_key = self.ag_night_key()
        changed = False
        if self.ag_night_phase or self.ag_pajamas or self.ag_lights_off or self.state == "sleep":
            if self.options["ag_night_woke_day"] != night_key:
                self.options["ag_night_woke_day"] = night_key
                changed = True
        self.ag_night_phase = ""
        self.ag_night_t = 0.0
        self.ag_pajamas = False
        self.ag_lights_off = False
        self.ag_tucked = False
        self.ag_tuck_sleep_t = 0.0
        self.ag_tuck_done_for_sleep = False
        self.extras_repaint_home()
        if changed:
            self.save()

    def ag_start_night_routine(self, manual=False):
        if not manual and not self.ag_can_start_auto():
            return False
        if self.extras_focus or self.state == "held":
            if manual:
                self.tell("Önce mevcut etkinliği bitirelim.", 2.5)
            return False
        if not self.on_ground():
            return False
        if self.options["house_enabled"] and self.v9_go_home(lambda: self.ag_start_night_routine(True) if manual else None):
            return manual
        if self.perch:
            self.leave_perch()
            self.y = self.ground
        night_key = self.ag_night_key()
        self.ag_scene = ""
        self.ag_storm_hiding = False
        self.ag_night_phase = "pajama"
        self.ag_night_t = 0.0
        self.ag_night_manual = manual
        self.ag_pajamas = True
        self.ag_lights_off = False
        self.state = "idle"
        self.act = None
        self.following = None
        self.timer = 12.0
        if not manual:
            self.options["ag_night_routine_day"] = night_key
            self.save()
        else:
            if self.options["ag_night_woke_day"] == night_key:
                self.options["ag_night_woke_day"] = ""
        self.tell("Pijamalarımı giydim, uyku vakti…", 2.8)
        self.extras_repaint_home()
        return True

    def ag_step_night_routine(self, dt):
        if not self.ag_night_phase:
            return
        if self.state == "held" or self.extras_focus:
            self.ag_night_phase = ""
            return
        self.ag_night_t += dt
        if self.ag_night_phase == "pajama":
            if self.options["house_enabled"] and self.house_position and not self.v9_away:
                target = clamp(self.house_spot(47 * 2) - CX, self.xmin, self.xmax)
                self.x += clamp(target - self.x, -110 * dt, 110 * dt)
            if self.ag_night_t >= 2.8:
                self.ag_night_phase = "brush"
                self.tell("Fırç fırç… dişler tertemiz!", 3.2)
        elif self.ag_night_phase == "brush":
            if self.ag_night_t >= 6.4:
                self.ag_night_phase = "lights"
                self.ag_lights_off = True
                self.tell("Işıkları kapattım, iyi geceler!", 2.5)
                self.extras_repaint_home()
        elif self.ag_night_phase == "lights":
            if self.ag_night_t >= 8.6:
                self.ag_night_phase = ""
                self.state = "sleep"
                self.act = None
                self.following = None
                self.timer = 45.0
                if self.options["house_enabled"]:
                    self.house_manual_bed = True
                self.say("zzz", 2.2, True)
                self.extras_repaint_home()

    # ---------------- independent cat (#4) ----------------
    def ag_monitor_areas(self):
        return screens()

    def ag_active_monitor_area(self, px, py):
        areas = self.ag_monitor_areas()
        for area in areas:
            if area[0] <= px <= area[2] and area[1] <= py <= area[3]:
                return area
        return min(
            areas,
            key=lambda a: abs(px - (a[0] + a[2]) / 2) + abs(py - (a[1] + a[3]) / 2),
        )

    def ag_cat_is_away(self):
        return (
            self.ag_cat_state in ("roam", "nap_on_pet")
            or self.ag_scene in ("movie", "cat_keyboard")
            or self.buddy_scene == "break_cat"
            or (self.state == "act" and self.act == "kitten")
            or self.world_cat_override()
            or self.v3_cat_override()
        )

    def ag_cat_start_roam(self, manual=False, want_nap=None):
        if not self.options["pet_cat"]:
            if manual:
                self.tell("Önce bir kedi sahiplen.", 2.5)
            return False
        if not manual and (not self.options["ag_cat_roam_enabled"] or self.hidden or self.extras_focus):
            return False
        if self.total_cat_on_stage():
            if manual:
                self.tell("Kedi şu an başka bir sahnede.", 2.5)
            return False
        area = self.ag_active_monitor_area(self.x + CX, self.y + BODY_Y)
        start_x = (self.house_spot(64)) if (self.options["house_enabled"] and self.house_position) else (self.x + CX)
        self.ag_cat_x = clamp(start_x, area[0] + 4, max(area[0] + 4, area[2] - 76))
        self.ag_cat_y = area[3] - 58
        self.ag_cat_dir = -1 if self.ag_cat_x > (area[0] + area[2]) / 2 else 1
        self.ag_cat_state = "roam"
        self.ag_cat_phase = 0.0
        self.ag_cat_pause_until = 0.0
        self.ag_cat_until = self.t + random.uniform(10, 15)
        self.ag_cat_want_nap = (random.random() < 0.45) if want_nap is None else bool(want_nap)
        if manual:
            self.tell(f"{self.options['pet_cat']} masaüstünde gezintiye çıktı!", 2.8)
        self.extras_repaint_home()
        return True

    def ag_cat_start_nap(self, manual=False):
        if not self.options["pet_cat"]:
            if manual:
                self.tell("Önce bir kedi sahiplen.", 2.5)
            return False
        if not self.on_ground() or self.house_bed or self.total_cat_on_stage():
            if manual:
                self.tell("Kedi şimdi üstümde uyuyamıyor.", 2.5)
            return False
        if not manual and self.v6_who() == "cat":
            self.v5_do_gesture("huff")  # not today
            self.ag_cat_return_home()
            return False
        self.ag_cat_state = "nap_on_pet"
        self.ag_cat_until = self.t + 10.0
        self.ag_hide_windows()
        self.tell(f"{self.options['pet_cat']} üstümde uyuyor ♥", 2.8)
        self.extras_repaint_home()
        return True

    def ag_cat_return_home(self):
        if self.ag_cat_state != "home":
            self.ag_cat_state = "home"
            self.ag_cat_want_nap = False
            self.ag_hide_windows()
            self.extras_repaint_home()

    def ag_cat_click(self, _event=None):
        cat = self.options["pet_cat"] or "Kedi"
        self.tell(f"{cat} mırlıyor ♥", 2.2)

    def ag_cat_ensure_window(self):
        if not self.live or self.ag_cat_window is not None:
            return
        win = tk.Toplevel(self.root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", TRANS)
        canvas = tk.Canvas(win, width=72, height=56, bg=TRANS, highlightthickness=0)
        canvas.pack()
        canvas.bind("<ButtonPress-1>", self.ag_cat_click)
        win.update_idletasks()
        hwnd = user32.GetParent(win.winfo_id())
        if hwnd:
            style = user32.GetWindowLongW(hwnd, -20)
            user32.SetWindowLongW(hwnd, -20, style | 0x08000000)
        self.ag_cat_window = win
        self.ag_cat_canvas = canvas
        self.ag_cat_visible = False

    def ag_cat_draw_window(self):
        c = self.ag_cat_canvas
        if c is None:
            return
        c.delete("all")
        d = self.ag_cat_dir
        paused = self.t < self.ag_cat_pause_until
        step = 0 if paused else int(math.sin(self.ag_cat_phase * 8) * 3)
        tail = int(math.sin(self.ag_cat_phase * 5) * 3)

        def px(x, y, w, h, fill):
            x0 = x if d >= 0 else 72 - (x + w)
            c.create_rectangle(x0, y, x0 + w, y + h, fill=fill, width=0)

        # Tail
        px(10, 26 + tail, 10, 4, "#69505f")
        px(6, 22 + tail, 6, 4, "#69505f")
        # Body
        px(18, 28, 26, 12, "#69505f")
        # Legs
        px(20 + step, 39, 5, 8, "#56404e")
        px(36 - step, 39, 5, 8, "#56404e")
        # Head + ears
        px(38, 18, 16, 14, "#806476")
        px(39, 13, 4, 6, "#806476")
        px(49, 13, 4, 6, "#806476")
        px(40, 15, 2, 3, "#d99ea7")
        px(50, 15, 2, 3, "#d99ea7")
        # Eyes + nose
        blink = self.t % 4.5 < 0.16
        px(43, 23, 3, 1 if blink else 3, "#f4ce83")
        px(49, 23, 3, 1 if blink else 3, "#f4ce83")
        px(47, 27, 2, 2, "#e89ca8")

    def ag_cat_step(self, dt):
        if not self.options["pet_cat"]:
            self.ag_cat_return_home()
            return
        if self.total_cat_on_stage() or self.t < self.extras_cat_until:
            if self.ag_cat_state != "home":
                self.ag_cat_return_home()
            return
        if self.ag_cat_state == "home":
            if (self.options["ag_cat_roam_enabled"] and not self.hidden and not self.house_fullscreen
                    and self.t >= self.ag_cat_next_roam and not self.extras_focus):
                self.ag_cat_next_roam = self.t + random.uniform(75, 140)
                self.ag_cat_start_roam(manual=False)
            return
        if self.ag_cat_state == "nap_on_pet":
            if (self.t >= self.ag_cat_until or not self.on_ground() or self.state == "held"
                    or self.house_bed or self.hidden):
                self.ag_cat_return_home()
            return
        # Roaming across monitors
        if self.t >= self.ag_cat_until:
            self.ag_cat_return_home()
            return
        area = self.ag_active_monitor_area(self.ag_cat_x + 36, self.ag_cat_y + 28)
        min_x = area[0] + 4
        max_x = max(min_x, area[2] - 76)
        self.ag_cat_y = clamp(area[3] - 58, area[1], max(area[1], area[3] - 56))
        if self.t >= self.ag_cat_pause_until:
            if self.ag_cat_want_nap and self.on_ground() and not self.house_bed:
                pet_cx = self.x + CX - 36
                if abs(pet_cx - self.ag_cat_x) < 26 and area[0] <= pet_cx <= area[2]:
                    self.ag_cat_start_nap(manual=False)
                    return
                self.ag_cat_dir = 1 if pet_cx >= self.ag_cat_x else -1
            self.ag_cat_x += self.ag_cat_dir * 62 * dt
            self.ag_cat_phase += dt
            if self.ag_cat_x <= min_x:
                self.ag_cat_x = min_x
                self.ag_cat_dir = 1
                self.ag_cat_pause_until = self.t + 1.0
            elif self.ag_cat_x >= max_x:
                self.ag_cat_x = max_x
                self.ag_cat_dir = -1
                self.ag_cat_pause_until = self.t + 1.0
        if self.hidden or self.house_fullscreen or not self.live:
            self.ag_hide_windows()
            return
        self.ag_cat_ensure_window()
        geom = (int(self.ag_cat_x), int(self.ag_cat_y))
        if geom != self.ag_cat_geom:
            self.ag_cat_geom = geom
            self.ag_cat_window.geometry(f"72x56{geom[0]:+d}{geom[1]:+d}")
        if not self.ag_cat_visible:
            self.ag_cat_window.deiconify()
            self.ag_cat_window.attributes("-topmost", True)
            self.ag_cat_visible = True
        if self.t >= self.ag_cat_frame_t:
            self.ag_cat_frame_t = self.t + 0.08
            self.ag_cat_draw_window()

    # ---------------- scene controller & guards ----------------
    def ag_can_start_auto(self, allow_sleep=False):
        if not self.options["ag_scenes_auto"] or self.hidden or self.buddy_closing:
            return False
        if self.extras_focus:
            return False
        allowed = ("idle", "sit", "sleep") if allow_sleep else ("idle", "sit")
        if self.state not in allowed:
            return False
        if self.t < self.manual_end or self.t < self.extras_study_until or self.t < self.extras_shelter:
            return False
        if self.t < max(self.cl_welcome_until, self.cl_broom_until, self.cl_sign_until):
            return False
        if self.v8_show or self.v10_show or self.v10_plan or self.v8_sign or self.v5_bot or self.v6_guest or self.perch or self.buddy_scene or self.ag_scene or self.ag_night_phase or self.world_scene or self.world_menu_open or self.v3_scene:
            return False
        if self.extras_drag_cookie or self.magic_star_drag or self.house_drag:
            return False
        return True

    def ag_abort_auto_scene(self):
        if self.ag_scene and not self.ag_scene_manual:
            self.ag_end_scene()
        if self.ag_night_phase and not self.ag_night_manual:
            self.ag_night_phase = ""
        if self.ag_storm_hiding:
            self.ag_storm_hiding = False

    def ag_on_press(self):
        self.world_on_user_action()
        self.v3_on_user_action()
        if self.ag_night_phase:
            self.ag_on_manual_wake()
        if self.ag_scene:
            self.ag_end_scene()
        if self.ag_storm_hiding:
            self.ag_storm_hiding = False
        if self.ag_cat_state == "nap_on_pet":
            self.ag_cat_return_home()

    def ag_blocks_pick(self):
        return bool(self.ag_scene or self.ag_night_phase or self.ag_storm_hiding or self.world_scene or self.v3_scene or self.v10_show)

    def ag_blocks_follow(self, target):
        if self.ag_scene or self.ag_night_phase or self.ag_storm_hiding:
            return True
        if target == "sleep" and self.ag_woke_tonight():
            return True
        return False

    def ag_needs_fast_tick(self):
        return bool(self.ag_scene or self.ag_night_phase or self.ag_cat_state == "roam")

    def ag_handles_buddy(self):
        return self.ag_scene in ("movie", "car", "camp", "blanket", "charge", "cat_keyboard", "whisper")

    def ag_end_scene(self):
        was = self.ag_scene
        self.ag_scene = ""
        self.ag_scene_t = 0.0
        self.ag_scene_dur = 0.0
        self.ag_scene_manual = False
        self.ag_scene_meta = {}
        if was in ("movie", "cat_keyboard", "kitchen"):
            self.extras_repaint_home()

    def ag_start_scene(self, kind, manual=False, **kwargs):
        if not manual and not self.ag_can_start_auto(allow_sleep=(kind == "blanket")):
            return False
        if self.buddy_closing:
            return False
        if manual and (self.state == "held"):
            self.tell("Önce mevcut etkileşimi bitirelim.", 2.4)
            return False
        if not manual and (self.extras_focus):
            return False
        if kind != "blanket" and not self.on_ground():
            return False
        if manual and self.v3_scene:
            self.v3_end_scene(completed=False)
        if self.perch:
            self.leave_perch()
            self.y = self.ground
        self.ag_night_phase = ""
        self.ag_storm_hiding = False
        self.buddy_scene = ""
        self.ag_scene = kind
        self.ag_scene_t = 0.0
        self.ag_scene_manual = manual
        self.ag_scene_meta = dict(kwargs)
        buddy = self.options["buddy_enabled"]
        if kind in self.CL_SHARED_SCENES:
            self.ag_scene_meta["together"] = buddy
        has_cat = bool(self.options["pet_cat"])

        if kind == "kitchen":
            burnt = kwargs.get("burnt")
            if burnt is None:
                burnt = random.random() < 0.42
            self.ag_scene_meta["burnt"] = bool(burnt)
            self.ag_scene_meta["phase"] = "cook"
            self.ag_scene_dur = 9.5 if burnt else 7.2
            self.state, self.act, self.following, self.timer = "idle", None, None, self.ag_scene_dur
            self.tell("Sabah kahvaltısı! Yumurta pişiyor…", 2.8)
            if not manual:
                self.options["ag_kitchen_day"] = time.strftime("%Y-%m-%d", time.localtime())
                self.save()
            self.extras_repaint_home()
        elif kind == "movie":
            self.ag_scene_dur = 9.0
            self.state, self.act, self.following, self.timer = "sit", None, None, self.ag_scene_dur
            if self.ag_cat_state != "home":
                self.ag_cat_return_home()
            if buddy and has_cat:
                self.tell(f"Film gecesi! {self.options['pet_cat']} de patlamış mısırda!", 3.2)
            elif buddy:
                self.tell("Film gecesi! Patlamış mısır hazır!", 3.0)
            else:
                self.tell("Kendi kendime film gecesi!", 3.0)
            self.extras_repaint_home()
        elif kind == "car":
            self.ag_scene_dur = 8.0
            self.state, self.act, self.following, self.timer = "idle", None, None, self.ag_scene_dur
            self.dir = 1 if self.x < (self.xmin + self.xmax) / 2 else -1
            self.tell("Vın vın! İkili sahil turu!" if buddy else "Vın vın! Solo mini tur!", 3.0)
        elif kind == "camp":
            self.ag_scene_dur = 9.5
            self.state, self.act, self.following, self.timer = "sit", None, None, self.ag_scene_dur
            self.tell("Gece kampı ve marshmallow!" if buddy else "Kamp ateşi başında keyif!", 3.0)
        elif kind == "blanket":
            self.ag_scene_dur = 5.5
            if self.state != "sleep":
                if not self.on_ground():
                    self.ag_end_scene()
                    return False
                self.state = "sleep"
                self.act = None
                self.following = None
                self.timer = 18.0
            self.ag_tuck_done_for_sleep = True
            self.ag_scene_meta["solo"] = not buddy
            if buddy:
                self.tell("Mini Codex üstümü örtüyor… ♥", 3.0)
            else:
                self.ag_tucked = True
                self.tell("Battaniyeme sarıldım…", 2.8)
        elif kind == "charge":
            self.ag_scene_dur = 8.5 if buddy else 5.5
            self.ag_scene_meta["phase"] = "drained" if buddy else "solo"
            self.state, self.act, self.following, self.timer = "idle", None, None, self.ag_scene_dur
            if buddy:
                self.tell("Mini Codex'in şarjı bitti!", 2.6)
            else:
                self.tell("Kendi şarj kablomu kontrol ediyorum!", 2.8)
        elif kind == "cursor_heist":
            self.ag_scene_dur = 6.5
            self.state, self.act, self.following, self.timer = "idle", None, None, self.ag_scene_dur
            self.dir = 1 if self.x < (self.xmin + self.xmax) / 2 else -1
            self.tell("İmleci kaptım, yakala bakalım!", 2.8)
        elif kind == "cat_keyboard":
            self.ag_scene_dur = 7.5
            self.state, self.act, self.following, self.timer = "idle", None, None, self.ag_scene_dur
            if self.ag_cat_state != "home":
                self.ag_cat_return_home()
            self.ag_scene_meta["has_cat"] = has_cat
            if has_cat:
                self.tell(f"{self.options['pet_cat']} klavyeye yattı! asdfghjkl…", 3.2)
            else:
                self.tell("Kedi yok ama klavyeye ben bastım! asdfg…", 3.0)
            self.extras_repaint_home()
        elif kind == "whisper":
            self.ag_scene_dur = 9.0
            self.ag_scene_meta["phase"] = "whisper"
            self.ag_scene_meta["scatter_t"] = 0.0
            self.state, self.act, self.following, self.timer = "idle", None, None, self.ag_scene_dur
            self.tell("Psst… fıs fıs…" if buddy else "Hmm… gizli plan…", 2.6)
        else:
            self.ag_end_scene()
            return False
        if manual:
            self.manual_end = max(self.manual_end, self.t + self.ag_scene_dur)
        return True

    def ag_step(self, dt):
        # 1. Step active night routine
        if self.ag_night_phase:
            self.ag_step_night_routine(dt)

        # 2. Clear sleep-only visuals when awake
        if self.state != "sleep":
            if self.ag_tucked:
                self.ag_tucked = False
            self.ag_tuck_sleep_t = 0.0
            self.ag_tuck_done_for_sleep = False
            if self.ag_pajamas and not self.ag_night_phase:
                self.ag_pajamas = False
            if self.ag_lights_off and not self.ag_night_phase:
                self.ag_lights_off = False
                self.extras_repaint_home()
        else:
            # Automatic blanket tuck by Mini Codex while Clawd sleeps (#9)
            self.ag_tuck_sleep_t += dt
            if (self.options["buddy_enabled"] and self.options["ag_scenes_auto"]
                    and not self.ag_tuck_done_for_sleep and not self.ag_scene
                    and not self.extras_focus
                    and self.ag_tuck_sleep_t >= 5.0):
                self.ag_tuck_done_for_sleep = True
                if random.random() < 0.55:
                    self.ag_start_scene("blanket", manual=False)

        # 3. Step active scene
        if self.ag_scene:
            self.ag_step_scene(dt)

        # 4. Storm shelter scoot near house (#5)
        if (self.ag_storm_hiding and not self.ag_scene and self.options["house_enabled"]
                and self.house_position and not self.v9_away and self.on_ground() and not self.extras_focus):
            target = clamp(self.house_spot(84) - CX, self.xmin, self.xmax)
            self.x += clamp(target - self.x, -180 * dt, 180 * dt)

        # 5. Step independent cat (#4)
        self.ag_cat_step(dt)

        # 5. Once-per-second checks (weather accumulation, storm shelter, scheduled routines, rare auto scenes)
        if self.t >= self.ag_second_t:
            self.ag_second_t = self.t + 1.0
            self.ag_step_periodic()

    def ag_step_scene(self, dt):
        if self.state == "held" or (not self.ag_scene_manual and (self.extras_focus)):
            self.ag_end_scene()
            return
        self.ag_scene_t += dt
        kind = self.ag_scene
        age = self.ag_scene_t

        if kind == "kitchen":
            burnt = self.ag_scene_meta.get("burnt", False)
            if burnt:
                if age >= 6.0 and self.ag_scene_meta.get("phase") != "recover":
                    self.ag_scene_meta["phase"] = "recover"
                    self.happy = 2.0
                    self.tell("Toparladım! Yeni yumurta hazır!", 2.8)
                    self.extras_repaint_home()
                elif age >= 3.0 and self.ag_scene_meta.get("phase") == "cook":
                    self.ag_scene_meta["phase"] = "panic"
                    self.say("!", 1.8, True)
                    self.tell("Eyvah! Biraz yandı galiba!", 2.6)
                    self.extras_repaint_home()
            elif age >= 3.5 and self.ag_scene_meta.get("phase") == "cook":
                self.ag_scene_meta["phase"] = "serve"
                self.happy = 2.0
                self.tell("Tam kıvamında pişti!", 2.6)

        elif kind == "car":
            self.x += self.dir * 155 * dt
            if self.x <= self.xmin:
                self.x, self.dir = self.xmin, 1
            elif self.x >= self.xmax:
                self.x, self.dir = self.xmax, -1
            if random.random() < dt * 8:
                self.puff(-self.dir * 9 * P, 4.2 * P, -self.dir * 55, -20)

        elif kind == "camp":
            if random.random() < dt * 5:
                self.spark(8 * P + random.uniform(-6, 6), 2.5 * P,
                           random.uniform(-14, 14), random.uniform(-75, -40), "spark")

        elif kind == "blanket":
            if self.state != "sleep":
                self.ag_end_scene()
                return
            if age >= 2.2 and not self.ag_tucked:
                self.ag_tucked = True
                self.say("heart", 1.8, True)

        elif kind == "charge":
            if self.options["buddy_enabled"]:
                if age >= 5.5 and self.ag_scene_meta.get("phase") != "charged":
                    self.ag_scene_meta["phase"] = "charged"
                    self.happy = 2.0
                    self.say("sparkle", 2.0, True)
                    self.tell("%100! Teşekkürler Clawd!", 2.6)
                elif age >= 2.6 and self.ag_scene_meta.get("phase") == "drained":
                    self.ag_scene_meta["phase"] = "cable"
                    self.tell("Hemen kablo getiriyorum!", 2.6)

        elif kind == "cursor_heist":
            self.x += self.dir * 230 * dt
            self.phase += dt * 20
            if self.x <= self.xmin:
                self.x, self.dir = self.xmin, 1
            elif self.x >= self.xmax:
                self.x, self.dir = self.xmax, -1
            if random.random() < dt * 10:
                self.puff(-self.dir * HW * 0.6, FEET, -self.dir * 60, -25)

        elif kind == "whisper":
            phase = self.ag_scene_meta.get("phase", "whisper")
            if phase == "whisper":
                cx, cy = self.world_center()
                dist = math.hypot(self.ptr[0] - cx, self.ptr[1] - cy)
                if age >= 0.45 and dist < 130:
                    self.ag_scene_meta["phase"] = "scatter"
                    self.ag_scene_meta["scatter_t"] = age
                    self.ag_scene_dur = min(self.ag_scene_dur, age + 2.6)
                    self.say("!", 1.2, True)
                    self.squish = 0.25
                    msg = ("Hiiç! Sadece hava durumunu konuşuyorduk!"
                           if self.options["buddy_enabled"]
                           else "Ay! Hiçbir şey yapmıyordum!")
                    self.tell(msg, 2.5)
            else:
                # Scatter apart slightly
                self.x = clamp(self.x - 90 * dt, self.xmin, self.xmax)

        if self.ag_scene_t >= self.ag_scene_dur:
            if kind == "cursor_heist":
                self.tell("Şaka yaptım, imleç sende!", 2.2)
            if (kind in self.CL_SHARED_SCENES and self.ag_scene_meta.get("together")
                    and self.options["buddy_enabled"]):
                self.cl_save_shared_scene(kind)
            self.v3_on_scene_finished(kind, self.ag_scene_manual, completed=True)
            self.ag_end_scene()

    def ag_step_periodic(self):
        local = time.localtime()
        today = time.strftime("%Y-%m-%d", local)
        hour = local.tm_hour

        # Snow accumulation / gentle melt (#5)
        kind = self.ag_weather_kind()
        if kind == "snow":
            self.ag_snow_accum_t += 1.0
            if self.ag_snow_accum_t >= 12.0 and self.options["ag_weather_snow"] < 6:
                self.ag_snow_accum_t = 0.0
                self.options["ag_weather_snow"] += 1
                self.extras_repaint_home()
        elif self.options["ag_weather_snow"] > 0 and not (self.ag_weather_preview[0] == "snow"):
            self.ag_snow_accum_t += 1.0
            if self.ag_snow_accum_t >= 25.0:
                self.ag_snow_accum_t = 0.0
                self.options["ag_weather_snow"] -= 1
                self.extras_repaint_home()

        # Storm hiding (#5)
        if kind == "storm":
            if not self.ag_storm_hiding and self.ag_can_start_auto():
                self.ag_enter_storm_shelter(manual=False)
        elif self.ag_storm_hiding:
            self.ag_storm_hiding = False

        if not self.ag_can_start_auto():
            return

        # Scheduled once-a-day night routine (#1)
        night_key = self.ag_night_key(local)
        if (hour >= 22 or hour < 5) and self.options["ag_night_routine_day"] != night_key and not self.ag_woke_tonight():
            if self.ag_start_night_routine(manual=False):
                return

        # Scheduled once-a-day morning egg cooking (#2)
        if 6 <= hour < 11 and self.options["ag_kitchen_day"] != today and "Mutfak" in self.options["furnishings"]:
            if self.ag_start_scene("kitchen", manual=False):
                return

        # Rare automatic short scenes
        if self.t < self.ag_next_auto:
            return
        self.ag_next_auto = self.t + random.uniform(95, 165)
        pool = ["car", "cursor_heist", "whisper"]
        if hour >= 19 or hour < 5:
            pool.extend(("movie", "camp"))
        if self.options["buddy_enabled"]:
            pool.append("charge")
        if self.options["pet_cat"]:
            pool.append("cat_keyboard")
        if self.options["life_enabled"]:
            if self.options["buddy_enabled"]:
                pool.extend(("v3_hide_seek", "v3_mimic", "v3_paint_duo"))
                if hour >= 19 or hour < 5:
                    pool.append("v3_pillow_fight")
                if self.rain and self.options["weather"]:
                    pool.append("v3_umbrella_duo")
            if self.options["pet_cat"] and self.ag_cat_state == "home":
                pool.append("v3_cookie_theft")
            pool.extend(self.v4_pool(local.tm_mon, hour, kind))
        pool = [name for name in pool if name not in self.v4_recent] or pool
        selected = random.choice(pool)
        if selected in self.V3_SCENES:
            self.v3_play(selected)
        else:
            self.ag_start_scene(selected, manual=False)

    # ---------------- pixel drawing helpers for scenes ----------------
    def ag_draw_buddy(self, x, y, unit, eye_color="#9EF8FF", blink=False, arm_lift=0.0, typing=False, antenna_color=None):
        c = self.c
        dark, shade, shell = "#30344C", "#9CA9BC", "#F4F8FB"
        ant = antenna_color or (eye_color if int(self.t * 3) % 2 else "#72A5D0")

        def px(dx, dy, w, h, color):
            c.create_rectangle(round(x + dx * unit), round(y + dy * unit),
                               round(x + (dx + w) * unit), round(y + (dy + h) * unit),
                               fill=color, width=0)

        px(-5, -9, 10, 7, shade)
        px(-4, -10, 8, 8, shell)
        px(-4, -8, 8, 5, dark)
        px(-6, -7, 1, 3, shell)
        px(5, -7, 1, 3, shell)
        px(2, -12, 1, 2, shade)
        px(2, -13, 2, 1, ant)
        for ex in (-3, 1):
            px(ex, -7, 2, 1 if blink else 2, eye_color)
        px(-1, -4.5, 2, 0.65, eye_color)
        px(-3, -2, 6, 4, shade)
        px(-2, -2, 4, 3, shell)
        px(0, -1, 1, 1, "#7794DC")
        for foot in (-3, 1):
            px(foot, 2, 2, 1.5, shell)
        for arm in (-5, 4):
            lift = arm_lift + (abs(math.sin(self.t * 13 + arm)) * 2.0 if typing else 0)
            px(arm, -1.5 - lift, 1.5, 2.6, shell)
        if typing:
            px(-4, -0.6, 8, 3.8, dark)
            px(-3.5, 0, 7, 2, "#557C99")
            px(-2.8, 0.4, 2 + int(self.t * 8) % 4, 0.5, "#9EF8FF")
            px(-4.5, 2.8, 9, 0.7, shade)

    def ag_draw_mini_cat(self, bx, by, unit, sleeping=False):
        c = self.c

        def px(dx, dy, w, h, color):
            c.create_rectangle(round(bx + dx * unit), round(by + dy * unit),
                               round(bx + (dx + w) * unit), round(by + (dy + h) * unit),
                               fill=color, width=0)

        px(-4, 0, 8, 3.2, "#69505f")
        px(2.5, -2.4, 4.4, 4.2, "#806476")
        px(2.8, -3.6, 1.1, 1.4, "#806476")
        px(5.5, -3.6, 1.1, 1.4, "#806476")
        px(-6.2, -0.4, 2.4, 1.1, "#69505f")
        if sleeping:
            px(3.5, -0.8, 1.1, 0.5, "#2f222d")
            px(5.2, -0.8, 1.1, 0.5, "#2f222d")
            z = math.sin(self.t * 3) * 1.2
            c.create_text(bx + 8 * unit, by - 5 * unit + z, text="z", fill="#e6d0ed", font=("Segoe UI", 8, "bold"))
        else:
            px(3.6, -1.2, 0.9, 1.0, "#f4ce83")
            px(5.3, -1.2, 0.9, 1.0, "#f4ce83")

    def ag_back(self):
        kind = self.ag_scene
        c = self.c
        bx, by = self._bx, self._by
        if kind == "movie":
            # Cozy sofa backrest behind Clawd & friends
            self.block(-12, -1.5, 24, 6.5, "#93475a")
            self.block(-10.5, -0.5, 21, 5.2, "#c86d80")
            self.block(-13, 0.5, 2.4, 5.0, "#823c4e")
            self.block(10.6, 0.5, 2.4, 5.0, "#823c4e")
        elif kind == "camp":
            # A-frame pixel tent behind Clawd + twinkling night stars
            tx, ty = bx - 8.5 * P, by + 4.8 * P
            c.create_polygon(tx - 6 * P, ty, tx, ty - 11 * P, tx + 6 * P, ty, fill="#447e6c", outline="#2d574b", width=2)
            c.create_polygon(tx - 2.4 * P, ty, tx, ty - 6.8 * P, tx + 2.4 * P, ty, fill="#f4d58d", outline="")
            for i, (sx, sy) in enumerate(((-12, -12), (-3, -14), (7, -13), (13, -10))):
                if (int(self.t * 4) + i) % 3 != 0:
                    self.block(sx, sy, 0.7, 0.7, "#ffe68a")
        elif kind == "car":
            # Car rear interior + windshield
            d = self.dir
            self.block(-9.5, 1.5, 19, 3.2, "#c94b4b")
            wx = 3.5 if d >= 0 else -6.5
            self.block(wx, -1.6, 3.0, 3.2, "#9adcf5")
            self.block(wx + (2.3 if d >= 0 else 0), -1.6, 0.7, 3.2, "#596b7d")
        elif self.ag_storm_hiding:
            # Soft dark storm cloud overhead (no bright flash)
            self.block(-8, -11.5, 16, 3.2, "#4a5368")
            self.block(-5.5, -13, 11, 2.2, "#5c667d")
            for i in range(4):
                ry = -8.0 + (self.t * 10 + i * 1.7) % 6.0
                self.block(-6 + i * 4, ry, 0.35, 1.2, "#87b5d8")

    def ag_on_body(self):
        # Pajamas & nightcap (#1)
        if self.ag_pajamas:
            self.block(-5.5, 0.6, 11, 2.9, "#6a8ec4")
            for sx in (-4.5, -2.0, 0.5, 3.0):
                self.block(sx, 0.6, 1.0, 2.9, "#9ec0eb")
            self.block(-4.2, -4.4, 8.4, 1.1, "#6a8ec4")
            self.block(-2.6, -5.6, 5.2, 1.2, "#7fa3d9")
            self.block(2.4, -5.1, 1.3, 1.3, "#fff6dc")
        # Tucked blanket over sleeping Clawd (#9)
        if self.ag_tucked and self.state == "sleep":
            self.block(-6.3, 1.0, 12.6, 4.5, "#7496c2")
            self.block(-6.3, 1.0, 12.6, 0.7, "#fff3d6")
            for sx in (-4.5, -1.2, 2.1):
                self.block(sx, 2.1, 1.7, 2.5, "#a3c0e3")
        # Storm shelter cozy hood/blanket (#5)
        if self.ag_storm_hiding and not self.ag_scene:
            self.block(-6.4, -4.1, 12.8, 1.3, "#7a86a8")
            self.block(-6.4, -2.8, 1.4, 5.5, "#657191")
            self.block(5.0, -2.8, 1.4, 5.5, "#657191")
        # Kitchen chef hat (#2)
        if self.ag_scene == "kitchen":
            self.block(-3.6, -4.3, 7.2, 1.0, "#f2eee6")
            self.block(-4.2, -6.4, 8.4, 2.2, "#ffffff")
            self.block(-2.8, -7.2, 5.6, 1.0, "#ffffff")
        # Solo car sunglasses (#7)
        if self.ag_scene == "car" and not self.options["buddy_enabled"]:
            self.block(-4.4, -1.3, 3.4, 1.5, "#232533")
            self.block(1.0, -1.3, 3.4, 1.5, "#232533")
            self.block(-1.0, -0.9, 2.0, 0.5, "#232533")

    def ag_front(self):
        c = self.c
        bx, by = self._bx, self._by
        unit = max(2, round(P * 0.48))
        age = self.ag_scene_t
        kind = self.ag_scene
        buddy = self.options["buddy_enabled"]

        # Night routine brushing teeth (#1)
        if self.ag_night_phase == "brush":
            scrub = math.sin(self.ag_night_t * 18) * 1.1
            self.block(-1.5 + scrub, 1.1, 4.5, 0.6, "#5bb8d4")
            self.block(-2.2 + scrub, 0.6, 1.3, 1.1, "#ffffff")
            for i in range(3):
                self.block(-1.8 + i * 1.2 + scrub * 0.4, 1.9 + (self.ag_night_t * 3 + i) % 1.2, 0.6, 0.6, "#eefaff")

        # Gentle snow particles on Clawd canvas when snowing (#5)
        if self.ag_weather_kind() == "snow":
            for i in range(6):
                fx = CX - 90 + (i * 37 + int(self.t * 14)) % 180
                fy = BODY_Y - 75 + (int(self.t * 28) + i * 21) % 115
                c.create_rectangle(fx, fy, fx + 3, fy + 3, fill="#f4fbff", outline="")

        # Independent cat napping on Clawd's head (#4)
        if self.ag_cat_state == "nap_on_pet" and self.options["pet_cat"]:
            self.ag_draw_mini_cat(bx - 1.0 * unit, by - 5.2 * P, unit * 1.25, sleeping=True)

        if not kind:
            return

        if kind == "kitchen":
            phase = self.ag_scene_meta.get("phase", "cook")
            # Mini stove + frying pan beside Clawd
            self.block(6.5, 3.6, 7.2, 2.0, "#5c6270")
            self.block(7.5, 3.1, 5.2, 0.6, "#ff9340" if phase != "recover" else "#7b8291")
            pan_y = 2.0 - (0.6 * abs(math.sin(age * 9)) if phase == "panic" else 0.0)
            self.block(6.8, pan_y, 6.6, 1.1, "#353340")
            self.block(4.8, pan_y + 0.3, 2.2, 0.5, "#5c586b")
            if phase == "panic":
                self.block(7.6, pan_y - 0.7, 4.8, 0.8, "#6e4e3a")
                self.block(9.2, pan_y - 0.9, 1.8, 0.6, "#d49b3d")
                for i in range(4):
                    sy = pan_y - 2.0 - (age * 6 + i * 1.3) % 4.0
                    self.block(8.0 + i * 1.2, sy, 1.1, 1.0, "#757280")
                for side in (-1, 1):
                    self.arm(side, -2.0 + math.sin(age * 20 + side) * 0.9)
            elif phase in ("recover", "serve"):
                self.block(7.5, pan_y - 0.8, 5.0, 0.9, "#fffdf5")
                self.block(9.1, pan_y - 1.1, 2.0, 0.8, "#ffd24c")
                self.magic_draw_star(*self.tf(10.0 * P, (pan_y - 2.8) * P), P * 0.7)
            else:
                self.block(7.8, pan_y - 0.7, 4.6, 0.8, "#fffdf5")
                self.block(9.2, pan_y - 1.0, 1.9, 0.8, "#ffd24c")
                for i in range(2):
                    sy = pan_y - 1.8 - (age * 4 + i * 1.4) % 3.0
                    self.block(8.6 + i * 2.0, sy, 0.7, 0.7, "#f0ece4")

        elif kind == "movie":
            # Mini Codex on sofa right side if enabled
            if buddy:
                self.ag_draw_buddy(bx + 7.2 * P, by + 2.4 * P, unit, blink=(int(age * 2) % 5 == 0))
            # Adopted cat curled on left sofa arm if adopted
            if self.options["pet_cat"]:
                self.ag_draw_mini_cat(bx - 10.6 * P, by + 0.2 * P, unit * 1.15, sleeping=True)
            # Striped popcorn bucket in the middle
            px_b = 2.6 if buddy else 4.2
            self.block(px_b - 1.6, 2.2, 3.2, 2.9, "#fff6e5")
            for sx in (-1.2, 0.0, 1.0):
                self.block(px_b + sx, 2.2, 0.6, 2.9, "#e05353")
            for i, (dx, dy) in enumerate(((-1.3, 1.4), (-0.4, 1.1), (0.5, 1.3), (1.1, 1.5), (0.0, 1.7))):
                pop = -0.6 * abs(math.sin(age * 6 + i)) if i == 1 else 0
                self.block(px_b + dx, dy + pop, 0.9, 0.8, "#ffe88a" if i % 2 else "#fff9dc")
            # Retro pixel TV in front-left
            tv_x, tv_y = -11.5, 3.2
            self.block(tv_x, tv_y, 7.6, 5.4, "#3d3347")
            flicker = ("#6aa8d6", "#7cb8cf", "#9a82c9", "#d69e6a")[int(age * 3) % 4]
            self.block(tv_x + 0.7, tv_y + 0.7, 5.2, 4.0, flicker)
            # Animated movie pixel scene inside TV
            dot = (age * 3) % 3.5
            self.block(tv_x + 1.1 + dot, tv_y + 2.0, 1.1, 1.1, "#fff6c2")
            self.block(tv_x + 6.2, tv_y + 1.0, 0.8, 0.8, "#d9826c")
            self.block(tv_x + 6.2, tv_y + 2.4, 0.8, 0.8, "#94a6b8")
            c.create_line(*self.tf((tv_x + 2.5) * P, tv_y * P), *self.tf((tv_x + 1.0) * P, (tv_y - 2.0) * P), fill="#5b5466", width=2)
            c.create_line(*self.tf((tv_x + 4.5) * P, tv_y * P), *self.tf((tv_x + 6.0) * P, (tv_y - 2.0) * P), fill="#5b5466", width=2)

        elif kind == "car":
            d = self.dir
            if buddy:
                self.ag_draw_buddy(bx - d * 5.2 * P, by + 1.8 * P, unit * 0.92, arm_lift=1.6)
            # Convertible chassis foreground
            self.block(-10.5, 2.3, 21.0, 2.9, "#e05d5d")
            self.block(-9.5, 3.2, 19.0, 0.7, "#f2948a")
            # Headlight & bumper
            hl = 9.8 if d >= 0 else -10.8
            self.block(hl, 2.6, 1.1, 1.3, "#ffe47a")
            # Rotating wheels
            spin = int(age * 16) % 2
            for wx in (-6.8, 4.2):
                self.block(wx, 4.0, 3.0, 2.8, "#2c2b36")
                self.block(wx + (0.8 if spin else 1.2), 4.8, 1.1, 1.1, "#c9d1dc")

        elif kind == "camp":
            # Campfire + logs + animated flames
            fx = 6.8
            self.block(fx - 2.6, 4.6, 5.2, 0.9, "#7c4e30")
            self.block(fx - 1.8, 4.0, 3.6, 0.9, "#99653f")
            self.block(fx - 3.0, 5.0, 1.2, 0.8, "#7e828f")
            self.block(fx + 1.8, 5.0, 1.2, 0.8, "#7e828f")
            fl = 0.6 * math.sin(age * 14)
            self.block(fx - 1.6, 2.0 - fl, 3.2, 2.4 + fl, "#ff7b3a")
            self.block(fx - 1.0, 2.5 - fl * 0.7, 2.0, 1.7 + fl * 0.7, "#ffbe43")
            self.block(fx - 0.5, 3.2, 1.0, 1.0, "#fff2a6")
            # Marshmallow stick from Clawd
            toast = "#e8b878" if age > 5.0 else "#fff9ee"
            c.create_line(*self.tf(5.0 * P, 1.5 * P), *self.tf((fx - 0.8) * P, 2.0 * P), fill=WOOD, width=2)
            self.block(fx - 1.4, 1.4, 1.2, 1.1, toast)
            # Mini Codex on the opposite side of campfire
            if buddy:
                mx = min(W - 7 * unit, bx + 13.5 * P)
                self.ag_draw_buddy(mx, by + 3.0 * P, unit * 0.95)
                c.create_line(mx - 2.2 * P, by + 1.5 * P, *self.tf((fx + 0.8) * P, 2.2 * P), fill=WOOD, width=2)
                self.block(fx + 0.4, 1.6, 1.2, 1.1, toast)

        elif kind == "blanket":
            if buddy:
                # Mini Codex slides in, tucks blanket, then tiptoes back
                prog = min(1.0, age / 1.8) if age < 3.4 else max(0.0, (5.2 - age) / 1.8)
                mx = bx + (13.5 - 4.8 * prog) * P
                my = by + 3.2 * P
                self.ag_draw_buddy(mx, my, unit, arm_lift=1.8 if 1.6 <= age <= 3.0 else 0.0)
                if age < 2.2:
                    # Carrying folded blanket before draping
                    c.create_rectangle(mx - 6 * unit, my - 2 * unit, mx - 1 * unit, my + 2 * unit,
                                       fill="#7496c2", outline="#fff3d6", width=1)

        elif kind == "charge":
            phase = self.ag_scene_meta.get("phase", "drained")
            if buddy:
                mx, my = bx + 9.8 * P, by + 3.2 * P
                if phase == "drained":
                    eye_col = "#e85a5a" if int(age * 5) % 2 else "#66343c"
                    self.ag_draw_buddy(mx, my, unit, eye_color=eye_col, blink=True, antenna_color="#e85a5a")
                    # Red low battery icon above Mini Codex
                    c.create_rectangle(mx - 12, my - 17 * unit, mx + 12, my - 14 * unit, fill="#2b2d3b", outline="#d8dee9")
                    c.create_rectangle(mx - 10, my - 16.5 * unit, mx - 4, my - 14.5 * unit, fill="#e85a5a", outline="")
                elif phase == "cable":
                    self.ag_draw_buddy(mx, my, unit, eye_color="#f5c451", blink=False, antenna_color="#f5c451")
                    # Clawd holds pixel charger cable + plug reaching to Mini Codex
                    p0 = self.tf(5.5 * P, 1.2 * P)
                    p1 = (bx + 7.2 * P, by + 3.6 * P)
                    p2 = (mx - 4.5 * unit, my - 0.5 * unit)
                    c.create_line(*p0, *p1, *p2, fill="#9da6b5", width=3, smooth=True)
                    c.create_rectangle(p2[0] - 4, p2[1] - 4, p2[0] + 4, p2[1] + 4, fill="#58c472", outline="#e4e0de")
                else:
                    hop = -abs(math.sin(age * 10)) * 6
                    self.ag_draw_buddy(mx, my + hop, unit, eye_color="#9EF8FF", arm_lift=2.2, antenna_color="#66d98a")
                    c.create_rectangle(mx - 12, my + hop - 17 * unit, mx + 12, my + hop - 14 * unit, fill="#2b2d3b", outline="#d8dee9")
                    c.create_rectangle(mx - 10, my + hop - 16.5 * unit, mx + 10, my + hop - 14.5 * unit, fill="#66d98a", outline="")
                    self.magic_draw_star(mx, my + hop - 20 * unit, unit * 1.4)
            else:
                # Solo fallback: Clawd checks own cable
                c.create_line(*self.tf(5.5 * P, 1.0 * P), *self.tf(10.5 * P, 3.0 * P), *self.tf(11.0 * P, -1.0 * P),
                              fill="#a4a9b8", width=3)
                self.block(9.8, -2.5, 2.4, 2.0, "#e4e0de")
                self.block(10.3, -3.5, 0.5, 1.0, METAL)
                self.block(11.3, -3.5, 0.5, 1.0, METAL)

        elif kind == "cursor_heist":
            # Fake drawn pixel arrow cursor (NEVER touches real OS pointer)
            bob = math.sin(age * 14) * 0.5
            ax, ay = self.tf((self.dir * 6.5) * P, (-3.6 + bob) * P)
            arrow = [
                ax, ay,
                ax, ay + 24,
                ax + 6, ay + 18,
                ax + 10, ay + 26,
                ax + 14, ay + 24,
                ax + 10, ay + 16,
                ax + 18, ay + 16,
            ]
            c.create_polygon(arrow, fill="#ffffff", outline="#111111", width=2)

        elif kind == "cat_keyboard":
            has_cat = self.ag_scene_meta.get("has_cat", False)
            # Clawd's pixel laptop
            self.block(-4.2, 1.6, 8.4, 3.2, "#41434D")
            self.block(-3.8, 1.9, 7.6, 2.6, "#557C99")
            self.block(-4.8, 4.6, 9.6, 0.8, METAL)
            # Surprised raised arms
            self.arm(-1, -1.6 + math.sin(age * 12) * 0.4)
            self.arm(1, -1.6 - math.sin(age * 12) * 0.4)
            if buddy:
                self.ag_draw_buddy(bx + 9.2 * P, by + 3.2 * P, unit, arm_lift=2.2, typing=False)
            if has_cat:
                # Adopted cat sprawled playfully across the keyboard
                self.ag_draw_mini_cat(bx - 1.0 * P, by + 3.4 * P, unit * 1.25, sleeping=False)
            # Visual gibberish joke bubble (purely cosmetic)
            gib = ("asdfghjkl;;;" if int(age * 2) % 2 == 0 else "miyavvvvvv!!")
            c.create_rectangle(bx - 42, by - 9.2 * P, bx + 42, by - 6.6 * P, fill="#fff8e8", outline="#9c7a88", width=2)
            c.create_text(bx, by - 7.9 * P, text=gib, fill="#453242", font=("Consolas", 8, "bold"))

        elif kind == "whisper":
            phase = self.ag_scene_meta.get("phase", "whisper")
            if buddy:
                if phase == "whisper":
                    # Leaning close together whispering
                    mx = bx + 6.4 * P + math.sin(age * 6) * 1.5
                    my = by + 3.0 * P
                    self.ag_draw_buddy(mx, my, unit, arm_lift=1.2)
                    c.create_oval(bx + 1.5 * P, by - 6.2 * P, bx + 8.5 * P, by - 3.4 * P,
                                  fill="#eef4ff", outline="#7c8fb8", width=1)
                    c.create_text(bx + 5.0 * P, by - 4.8 * P,
                                  text="psst…" if int(age * 2) % 2 == 0 else "fıs fıs",
                                  fill="#333c57", font=("Segoe UI", 8, "italic"))
                else:
                    # Scattered away whistling innocently
                    st = max(0.0, age - self.ag_scene_meta.get("scatter_t", 0.0))
                    mx = min(W - 22, bx + (9.0 + st * 42) * P * 0.18 + 6.5 * P)
                    my = by + 3.0 * P - abs(math.sin(st * 12)) * 4
                    self.ag_draw_buddy(mx, my, unit, arm_lift=2.0)
                    c.create_text(mx, my - 15 * unit, text="♪", fill="#6C5CE7", font=("Segoe UI", 10, "bold"))
            else:
                # Solo secret muttering / startled
                if phase == "whisper":
                    c.create_text(bx + 5 * P, by - 5 * P, text="psst…", fill="#5b6580", font=("Segoe UI", 8, "italic"))
                else:
                    c.create_text(bx + 5 * P, by - 6 * P, text="♪", fill="#6C5CE7", font=("Segoe UI", 10, "bold"))

    # ================= Kişilik ve hafıza (cl_) =================
    # Kişilik, kalıcı hafıza, çalışma istatistikleri, sınav modu,
    # ekonomi, keşif, günlük ve kısa otomatik sahneler. Kayıt anahtarları cl_ ile başlar.
    CL_TRAITS = ("Meraklı", "Çalışkan", "Oyuncu", "Sakin", "Cesur", "Şefkatli")
    CL_TRAIT_WORDS = {
        "Meraklı": ("kitap", "oku", "düşün", "teleskop", "yıldız izle", "laboratuvar", "not al",
                    "sınav", "balık", "akvaryum"),
        "Çalışkan": ("pomodoro", "kod", "laptop", "inşa", "commit", "test", "çalış"),
        "Oyuncu": ("oyna", "oyun", "penaltı", "taş, kâğıt", "uçurtma", "takla", "hokkabaz", "dans",
                   "blok", "basket", "hazine", "hafıza", "ip atlama", "yıldız yağmuru", "oyuncak"),
        "Sakin": ("uyku", "kahve", "çay", "bahçe", "çiçek", "resim", "esne", "sera"),
        "Cesur": ("roket", "paraşüt", "zıpla", "tırman", "pencere", "kovala", "keşfe", "yere in"),
        "Şefkatli": ("kedi", "mama", "kurabiye", "barış", "hatıra", "mini codex", "karşıla"),
    }
    CL_TRAIT_STEP = 0.6
    CL_TRAIT_DAILY = 3.0
    CL_COSMETICS = (("Papyon", 6, "Nadir"), ("Yaprak şapka", 7, "Nadir"),
                    ("Gökkuşağı atkısı", 9, "Nadir"), ("Yıldız gözlüğü", 12, "Çok nadir"),
                    ("Kar pelerini", 14, "Çok nadir"), ("Uzay kaskı", 18, "Çok nadir"),
                    ("Altın kulaklık", 20, "Efsanevi"), ("Kristal taç", 24, "Efsanevi"))
    CL_GIFTS = ("bir deniz kabuğu", "parlak bir taş", "bir çam kozalağı", "kayıp bir vida",
                "dört yapraklı bir yonca", "eski bir direnç", "minik bir LED", "bir avuç yıldız tozu",
                "renkli bir tüy", "kalp şeklinde bir çakıl")
    CL_TRIPS = (15, 30, 60)
    CL_MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
                 "Eylül", "Ekim", "Kasım", "Aralık")
    CL_MONTHS_AT = ("Ocak'ta", "Şubat'ta", "Mart'ta", "Nisan'da", "Mayıs'ta", "Haziran'da",
                    "Temmuz'da", "Ağustos'ta", "Eylül'de", "Ekim'de", "Kasım'da", "Aralık'ta")
    CL_WEEKDAYS = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")
    CL_RECALL = ("Hatırlıyor musun? {when} {t}.", "Aklıma geldi: {when} {t}.",
                 "{when} {t}… güzel gündü.", "Defterime yazmıştım: {when} {t}.",
                 "Bunu unutmadım: {when} {t}.", "{when} {t}. Yine yapalım mı?")
    CL_BANTER = (
        ("Clawd: Noktalı virgülü sen sildin!", "Mini Codex: Ben mi? 42. satır senin eserin!"),
        ("Clawd: Hata bende değil, derleyicide!", "Mini Codex: Derleyici hiç yalan söylemez…"),
        ("Clawd: Yine mi undefined?", "Mini Codex: Tanımlamayı unutan kimdi acaba?"),
        ("Clawd: Bu testi kim yazdı?", "Mini Codex: Sen. Dün gece. Saat 03.00'te."),
        ("Clawd: Girinti kaymış, sekme senin!", "Mini Codex: Dört boşluk da benim, haberin olsun!"),
    )
    CL_EXAM_LINES = ("Sınava {n} gün kaldı. Birlikte bir konu daha bitirelim mi?",
                     "Kitaplar hazır! Sınava {n} gün var, kısa bir tekrar yapalım.",
                     "{n} gün sonra sınav. Ben not tutayım, sen anlat!")
    CL_STATS_DAYS = 14
    CL_DIARY_DAYS = 14
    CL_MEMORY_LIMIT = 40

    def cl_defaults(self):
        self.options.update(
            cl_traits={name: 0.0 for name in self.CL_TRAITS}, cl_trait_day={},
            cl_memories=[], cl_seen=[], cl_stats={}, cl_records={}, cl_exam_mode=True,
            cl_daily={}, cl_owned=[], cl_wear="", cl_trip={}, cl_trip_done="", cl_gifts=[],
            cl_diary={}, cl_last_seen=0.0, cl_bedtime="", cl_banter_i=0, cl_said=[])

    def cl_init(self):
        self.cl_sanitize()
        self.cl_next = self.cl_diary_next = 0.0
        self.cl_code_mark = None
        self.cl_frac = self.cl_run = self.cl_quiet = 0.0
        self.cl_run_record = False
        self.cl_signal = self.last_signal
        self.cl_banter_at = self.cl_banter_cd = 0.0
        self.cl_banter_step = self.cl_banter_pair = None
        self.cl_welcome_pending = self.cl_long_idle = False
        self.cl_welcome_until = 0.0
        self.cl_welcome_door = None
        self.cl_broom_until = self.cl_ram_next = self.cl_ram_cd = 0.0
        self.cl_ram = None
        self.cl_sign_until = 0.0
        self.cl_exam_next = self.t + 120
        self.cl_exam_count = ("", 0)
        self.cl_recall_next = self.t + 360
        self.cl_seen_next = 0.0
        self.cl_level = self.friend_level()
        if self.live:
            self.cl_on_open()

    def cl_sanitize(self):
        o = self.options
        number = (int, float)
        traits = o["cl_traits"]
        o["cl_traits"] = {name: float(clamp(traits.get(name, 0.0), 0, 100))
                          if isinstance(traits.get(name), number) and not isinstance(traits.get(name), bool)
                          else 0.0 for name in self.CL_TRAITS}
        o["cl_memories"] = [m for m in o["cl_memories"] if isinstance(m, dict)
                            and isinstance(m.get("t"), str) and isinstance(m.get("d"), str)][-self.CL_MEMORY_LIMIT:]
        o["cl_seen"] = [s for s in o["cl_seen"] if isinstance(s, str)][-200:]
        stats = {}
        for day, row in o["cl_stats"].items():
            if isinstance(day, str) and isinstance(row, dict):
                stats[day] = {k: int(row.get(k, 0)) if isinstance(row.get(k, 0), int) else 0
                              for k in ("code", "best", "err", "ok", "commit")}
        o["cl_stats"] = stats
        self.cl_trim(o["cl_stats"], self.CL_STATS_DAYS)
        o["cl_records"] = {k: v for k, v in o["cl_records"].items()
                           if k in ("focus", "day") and type(v) is int and v >= 0}
        names = [c[0] for c in self.CL_COSMETICS]
        owned = []
        for name in o["cl_owned"]:
            if name in names and name not in owned:
                owned.append(name)
        o["cl_owned"] = owned
        if o["cl_wear"] not in owned:
            o["cl_wear"] = ""
        trip = o["cl_trip"]
        if not (isinstance(trip.get("id"), str) and isinstance(trip.get("end"), number)
                and trip.get("min") in self.CL_TRIPS):
            o["cl_trip"] = {}
        o["cl_gifts"] = [g for g in o["cl_gifts"] if isinstance(g, dict) and isinstance(g.get("g"), str)][-30:]
        o["cl_diary"] = {d: text for d, text in o["cl_diary"].items()
                         if isinstance(d, str) and isinstance(text, str)}
        self.cl_trim(o["cl_diary"], self.CL_DIARY_DAYS)
        o["cl_said"] = [s for s in o["cl_said"] if isinstance(s, str)][-12:]
        daily = o["cl_daily"]
        if not (isinstance(daily.get("date"), str) and type(daily.get("streak")) is int):
            o["cl_daily"] = {}
        if not isinstance(o["cl_trait_day"].get("gain", {}), dict):
            o["cl_trait_day"] = {}

    @staticmethod
    def cl_trim(table, keep):
        for day in sorted(table)[:-keep]:
            del table[day]

    def cl_today(self):
        return time.strftime("%Y-%m-%d", time.localtime(time.time()))

    @staticmethod
    def cl_shift(day, offset):
        return (date.fromisoformat(day) + timedelta(days=offset)).isoformat()

    def cl_busy(self):
        """Automatic scenes wait for Pomodoro, breaks, games and manual interactions."""
        return bool(self.ag_blocks_pick() or self.house_drag
                    or self.extras_focus or self.buddy_closing
                    or self.hidden or self.t < self.manual_end or self.magic_star
                    or self.state not in ("idle", "walk", "sit", "act")
                    or (self.state == "act" and self.act not in FREE_ACTS and self.act != "laptop")
                    or time.monotonic() - self.last_contact < 20)

    # ---- 1. kişilik ----
    def cl_on_bond(self, label):
        if not hasattr(self, "cl_level"):
            return
        text = str(label)[:60]
        low = text.casefold()
        for name, words in self.CL_TRAIT_WORDS.items():
            if any(word in low for word in words):
                self.cl_grow(name)
        seen = self.options["cl_seen"]
        if text not in seen:
            seen.append(text)
            del seen[:-200]
            self.cl_remember(f"“{text}” ilk kez günlüğümüze girdi")
        level = self.friend_level()
        if level > self.cl_level:
            self.cl_remember(f"arkadaşlık seviyemiz {level} oldu")
        self.cl_level = level

    def cl_grow(self, name, amount=None):
        today = self.cl_today()
        day = self.options["cl_trait_day"]
        if day.get("date") != today:
            day.clear()
            day.update(date=today, gain={})
        gain = day.setdefault("gain", {})
        room = self.CL_TRAIT_DAILY - float(gain.get(name, 0))
        if room <= 0:
            return False
        step = min(self.CL_TRAIT_STEP if amount is None else amount, room)
        gain[name] = round(float(gain.get(name, 0)) + step, 3)
        traits = self.options["cl_traits"]
        traits[name] = round(min(100.0, traits.get(name, 0.0) + step), 3)
        return True

    def cl_trait_top(self):
        traits = self.options["cl_traits"]
        name = max(self.CL_TRAITS, key=lambda n: traits.get(n, 0))
        return name if traits.get(name, 0) >= 1 else None

    @staticmethod
    def cl_trait_word(value):
        for limit, word in ((5, "tohum"), (20, "filizleniyor"), (45, "belirgin"), (75, "güçlü")):
            if value < limit:
                return word
        return "tam bir uzman"

    @staticmethod
    def cl_bar(value, width=10):
        full = int(round(clamp(value, 0, 100) / 100 * width))
        return "■" * full + "□" * (width - full)

    # ---- 2. kalıcı hafıza ----
    CL_SHARED_SCENES = {
        "camp": ("Birlikte kamp yaptık", "Marshmallow'u kim yaktı?", "Ben ona karamelize diyorum."),
        "movie": ("Birlikte film izledik", "Filmin sonu nasıldı?", "Sen de mi uyuyakaldın?"),
        "car": ("Birlikte arabayla gezdik", "Yolu hatırladın mı?", "Evet, ekranın sonundan sağa!"),
    }

    def cl_save_shared_scene(self, kind):
        memories = self.options["cl_memories"]
        if any(m.get("scene") == kind for m in memories):
            return
        if self.cl_remember(self.CL_SHARED_SCENES[kind][0]):
            memories[-1]["scene"] = kind
            self.save()

    def cl_share_memory(self, memory):
        scene = memory.get("scene")
        dialogue = self.CL_SHARED_SCENES.get(scene) if isinstance(scene, str) else None
        if dialogue and self.options["buddy_enabled"]:
            self.tell(f"Clawd — {dialogue[1]}\nMini Codex — {dialogue[2]}", 7)
        else:
            when = self.cl_when(memory["d"], date.fromisoformat(self.cl_today()))
            self.tell(f"{when.capitalize()} · {memory['t']}", 6)

    def cl_remember(self, text):
        memories = self.options["cl_memories"]
        if any(m["t"] == text for m in memories[-12:]):
            return False
        memories.append({"d": self.cl_today(), "t": text[:90], "lv": self.friend_level(),
                         "days": len(self.options["friend_days"]), "m": ""})
        del memories[:-self.CL_MEMORY_LIMIT]
        return True

    def cl_when(self, day, today):
        try:
            then = date.fromisoformat(day)
        except ValueError:
            return "bir gün"
        gap = (today - then).days
        if gap <= 0:
            return "bugün"
        if gap == 1:
            return "dün"
        if gap < 14:
            return f"{gap} gün önce"
        return f"{then.day} {self.CL_MONTHS_AT[then.month - 1]}"

    def cl_recall(self):
        today_text = self.cl_today()
        today = date.fromisoformat(today_text)

        def rested(memory):
            try:
                return not memory.get("m") or (today - date.fromisoformat(memory["m"])).days >= 3
            except (TypeError, ValueError):
                return True

        candidates = [m for m in self.options["cl_memories"] if m["d"] != today_text and rested(m)]
        if not candidates:
            return None
        memory = min(candidates, key=lambda m: (m.get("m") or "", m["d"]))
        said = self.options["cl_said"]
        choices = [i for i in range(len(self.CL_RECALL)) if f"r{i}" not in said[-3:]]
        index = random.choice(choices)
        line = self.CL_RECALL[index].format(when=self.cl_when(memory["d"], today), t=memory["t"])
        line = line[:1].upper() + line[1:]
        then, now = memory.get("lv"), self.friend_level()
        if type(then) is int and then < now and "seviye" not in memory["t"]:
            line += f" O zaman seviye {then} idik, şimdi {now}!"
        memory["m"] = today_text
        said.append(f"r{index}")
        del said[:-12]
        self.tell(line, 6)
        return line

    # ---- 3. çalışma istatistikleri ----
    def cl_stats_day(self, day):
        stats = self.options["cl_stats"]
        if day not in stats:
            stats[day] = {"code": 0, "best": 0, "err": 0, "ok": 0, "commit": 0}
            self.cl_trim(stats, self.CL_STATS_DAYS)
        return stats[day]

    def cl_activity(self, target, now=None):
        """Count estimated coding time: an editor is in front and Windows saw input in the last minute."""
        now = time.monotonic() if now is None else now
        last = self.cl_code_mark
        if last is not None and now - last < 1.0:
            return
        self.cl_code_mark = now
        if last is None:
            return
        delta = min(now - last, 2.0)  # a sleeping PC or a stalled loop never adds a gap
        active = bool(self.activity.listening) and target != "sleep" and idle_seconds() < 60
        row = self.cl_stats_day(self.cl_today())
        records = self.options["cl_records"]
        if active:
            before = row["code"]
            self.cl_frac += delta
            whole = int(self.cl_frac)
            self.cl_frac -= whole
            row["code"] += whole
            self.cl_run += delta
            self.cl_quiet = 0.0
            run = int(self.cl_run)
            row["best"] = max(row["best"], run)
            if run > records.get("focus", 0):
                if records.get("focus", 0) > 0 or run >= 1200:
                    self.cl_run_record = True
                records["focus"] = run
            records["day"] = max(records.get("day", 0), row["code"])
            if row["code"] // 1800 > before // 1800:
                self.cl_grow("Çalışkan", .5)
        else:
            self.cl_quiet += delta
            if self.cl_quiet > 90 and self.cl_run:
                if self.cl_run_record and self.cl_run >= 1200:
                    self.cl_remember(f"{int(self.cl_run // 60)} dakikalık yeni odak rekoru kırdın")
                self.cl_run = 0.0
                self.cl_run_record = False

    def cl_week(self):
        today = date.fromisoformat(self.cl_today())
        rows = []
        for offset in range(6, -1, -1):
            day = today - timedelta(days=offset)
            key = day.isoformat()
            code = self.options["cl_stats"].get(key, {}).get("code", 0)
            rounds = self.options["focus_log"].get(key, 0)
            rounds = rounds if type(rounds) is int and rounds > 0 else 0
            rows.append((day, code // 60, rounds))
        return rows

    def cl_stats_lines(self):
        today = self.cl_today()
        row = self.options["cl_stats"].get(today, {})
        rounds = self.options["focus_log"].get(today, 0)
        rounds = rounds if type(rounds) is int and rounds > 0 else 0
        minutes = self.POMODORO_WORK_SECONDS // 60
        week = self.cl_week()
        records = self.options["cl_records"]
        return [
            f"Bugün aktif kodlama: {row.get('code', 0) // 60} dk (tahmini)",
            f"Bugün Pomodoro: {rounds} tur · {rounds * minutes} dk (tamamlanan turlar)",
            f"Bugünkü en uzun odak: {row.get('best', 0) // 60} dk (tahmini)",
            f"Odak rekoru: {records.get('focus', 0) // 60} dk · En yoğun gün: {records.get('day', 0) // 60} dk",
            f"Son 7 gün: {sum(r[1] for r in week)} dk kodlama · {sum(r[2] for r in week)} Pomodoro turu",
            f"VS Code bugün: {row.get('err', 0)} hata · {row.get('ok', 0)} geçen test · {row.get('commit', 0)} commit",
            "Tahmin: editör öndeyken ve son 60 saniyede giriş varken sayılır; boşta geçen süre çıkarılır.",
            "Pomodoro süresi kodlamaya eklenmez, her tur bir kez sayılır.",
        ]

    def cl_stats_open(self):
        win = tk.Toplevel(self.root)
        win.title("Clawd · Çalışma istatistikleri")
        win.resizable(False, False)
        win.configure(bg="#2b2438")
        c = tk.Canvas(win, width=380, height=200, bg="#2b2438", highlightthickness=0)
        c.pack(padx=10, pady=(10, 4))
        week = self.cl_week()
        top = max([30] + [code + rounds * 25 for _, code, rounds in week] + [code for _, code, _ in week])
        c.create_line(24, 165, 366, 165, fill="#77698f")
        for i, (day, code, rounds) in enumerate(week):
            x = 34 + i * 48
            pomodoro = rounds * (self.POMODORO_WORK_SECONDS // 60)
            for dx, value, color in ((0, code, "#de886d"), (17, pomodoro, "#7aa7e0")):
                height = 130 * value / top
                c.create_rectangle(x + dx, 165 - height, x + dx + 15, 165, fill=color, outline="")
                if value:
                    c.create_text(x + dx + 7, 158 - height, text=str(value), fill="#f6ead8", font=("Segoe UI", 7))
            c.create_text(x + 16, 180, text=self.CL_WEEKDAYS[day.weekday()], fill="#f6ead8", font=("Segoe UI", 8))
        c.create_rectangle(26, 10, 36, 20, fill="#de886d", outline="")
        c.create_text(40, 15, text="Kodlama dk (tahmini)", anchor="w", fill="#f6ead8", font=("Segoe UI", 8))
        c.create_rectangle(196, 10, 206, 20, fill="#7aa7e0", outline="")
        c.create_text(210, 15, text="Pomodoro dk", anchor="w", fill="#f6ead8", font=("Segoe UI", 8))
        tk.Label(win, text="\n".join(self.cl_stats_lines()), justify="left", bg="#2b2438", fg="#f6ead8",
                 font=("Segoe UI", 9), wraplength=380).pack(padx=10, pady=4, anchor="w")
        tk.Button(win, text="Kapat", command=win.destroy).pack(pady=(0, 10))
        return win

    # ---- 4. sınav modu ----
    def cl_exam_left(self):
        if not self.options["cl_exam_mode"]:
            return None
        today = date.fromisoformat(self.cl_today())
        best = None
        for raw in self.options["exams"]:
            try:
                left = (date.fromisoformat(raw) - today).days
            except (TypeError, ValueError):
                continue
            if 0 <= left <= 7 and (best is None or left < best):
                best = left
        return best

    def cl_set_exam_mode(self, enabled):
        self.options["cl_exam_mode"] = bool(enabled)
        self.save()

    def cl_step_exam(self):
        left = self.cl_exam_left()
        if left is None or self.t < self.cl_exam_next or self.cl_busy() or self.caption_end > self.t:
            return False
        today = self.cl_today()
        count = self.cl_exam_count[1] if self.cl_exam_count[0] == today else 0
        if count >= 4 or not self.on_ground() or self.state not in ("idle", "sit"):
            return False
        self.cl_exam_count = (today, count + 1)
        self.cl_exam_next = self.t + random.uniform(2400, 3600)
        if left == 0:
            line = "Sınav günü! Kitapları son bir kez karıştıralım."
        elif left == 1:
            line = "Yarın sınav var. Kısa bir tekrar, sonra erken yatalım!"
        else:
            line = random.choice(self.CL_EXAM_LINES).format(n=left)
        self.start_act("read")
        self.timer = 8.0
        self.tell(line, 5)
        return True

    # ---- 6. ekonomi ----
    def cl_budget(self):
        return max(0, self.options["friend_xp"] - self.options["spent_xp"])

    def cl_daily_amount(self):
        today = self.cl_today()
        info = self.options["cl_daily"]
        if info.get("date") == today:
            return 0, info.get("streak", 1)
        streak = info.get("streak", 0) + 1 if info.get("date") == self.cl_shift(today, -1) else 1
        return min(3, 1 + (streak - 1) // 3), streak

    def cl_claim_daily(self):
        amount, streak = self.cl_daily_amount()
        if not amount:
            self.tell("Bugünkü kazancını zaten aldın.")
            return 0
        self.options["cl_daily"] = {"date": self.cl_today(), "streak": streak}
        self.options["friend_xp"] += amount
        if streak in (7, 30, 100):
            self.cl_remember(f"{streak} günlük kazanç serisine ulaştık")
        self.save()
        self.tell(f"Günlük kazanç · +{amount} puan · {streak} günlük seri", 4)
        return amount

    def cl_store_today(self):
        seed = date.fromisoformat(self.cl_today()).toordinal() * 7919 + 17
        return random.Random(seed).sample(self.CL_COSMETICS, 3)

    def cl_buy(self, name):
        item = next((c for c in self.cl_store_today() if c[0] == name), None)
        owned = self.options["cl_owned"]
        if item is None or name in owned:
            return False
        _, price, rarity = item
        if self.options["friend_xp"] - self.options["spent_xp"] < price:
            self.tell("Bu kozmetik için puan yetmiyor.")
            return False
        self.options["spent_xp"] += price
        owned.append(name)
        self.options["cl_wear"] = name
        self.cl_remember(f"günün mağazasından {rarity.lower()} {name.lower()} aldık")
        self.save()
        self.tell(f"{name} alındı ve giyildi!", 4)
        return True

    def cl_put_on(self, name):
        if name == "" or name in self.options["cl_owned"]:
            self.options["cl_wear"] = name
            self.save()

    # ---- 7. keşif ----
    def cl_trip_start(self, minutes):
        if self.options["cl_trip"]:
            self.cl_trip_status()
            return False
        if minutes not in self.CL_TRIPS:
            return False
        now = time.time()
        self.options["cl_trip"] = {"id": uuid.uuid4().hex[:12], "start": now,
                                   "end": now + minutes * 60, "min": minutes}
        self.save()
        self.bond("Keşfe çıktı")
        self.tell(f"Çantamı aldım! {minutes} dakikalık keşfe çıkıyorum.", 4)
        if (self.on_ground() and self.state in ("idle", "walk", "sit", "act")
                and not self.extras_focus and not self.ag_blocks_pick()):
            self.state, self.act, self.following = "walk", None, None
            self.dir, self.speed, self.timer = random.choice((-1, 1)), 140, 2.5
        return True

    def cl_trip_left(self):
        trip = self.options["cl_trip"]
        return max(0, math.ceil(trip["end"] - time.time())) if trip else 0

    def cl_trip_status(self):
        if not self.options["cl_trip"]:
            self.tell("Şu an keşifte değilim.")
            return
        minutes, seconds = divmod(self.cl_trip_left(), 60)
        self.tell(f"Keşifteyim · dönüşe {minutes:02}:{seconds:02}", 4)

    def cl_trip_check(self):
        trip = self.options["cl_trip"]
        if not trip or time.time() < trip["end"]:
            return None
        self.options["cl_trip"] = {}
        if trip["id"] == self.options["cl_trip_done"]:
            self.save()
            return None
        rng = random.Random(trip["id"])
        gift = rng.choice(self.CL_GIFTS)
        owned = self.options["cl_owned"]
        unowned = [name for name, _, _ in self.CL_COSMETICS if name not in owned]
        rare = rng.choice(unowned) if unowned and rng.random() < .1 + trip["min"] / 600 else ""
        if rare:
            owned.append(rare)
        self.options["cl_trip_done"] = trip["id"]
        self.options["cl_gifts"].append({"d": self.cl_today(), "g": gift, "r": rare})
        del self.options["cl_gifts"][:-30]
        self.cl_remember(f"keşiften sana {gift} getirdim")
        self.save()
        self.v7_tell(f"Keşiften döndüm! Sana {gift} getirdim." + (f" Bir de nadir {rare.lower()} buldum!" if rare else ""), 6)
        self.happy = 2.5
        self.say("star", 2, True)
        return gift

    # ---- 8. günlük ----
    def cl_has_data(self, day):
        row = self.options["cl_stats"].get(day, {})
        return bool(self.options["friend_memory"].get(day) or row.get("code", 0) >= 60
                    or self.options["focus_log"].get(day) or any(g.get("d") == day for g in self.options["cl_gifts"]))

    def cl_diary_entry(self, day):
        rng = random.Random(day)
        parts = [rng.choice(("Sevgili günlük,", "Günlüğüme not:", "Bugün yine birlikteydik."))]
        actions = [a for a in self.options["friend_memory"].get(day, []) if isinstance(a, str)]
        if len(actions) > 1:
            shown = ", ".join(f"“{a}”" for a in actions[-4:])
            parts.append(f"Birlikte {len(actions)} farklı şey yaptık; aklımda en çok {shown} kaldı.")
        elif actions:
            parts.append(f"Bugünün anısı “{actions[0]}” oldu.")
        else:
            parts.append("Bugün çoğunlukla sessizce yan yana takıldık.")
        row = self.options["cl_stats"].get(day, {})
        if row.get("code", 0) >= 60:
            parts.append(f"{AD} yaklaşık {row['code'] // 60} dakika kod yazdı (tahmini), ben de klavye tıkırtılarını dinledim.")
        if row.get("best", 0) >= 600:
            parts.append(f"En uzun odak serimiz {row['best'] // 60} dakika sürdü.")
        rounds = self.options["focus_log"].get(day, 0)
        if type(rounds) is int and rounds > 0:
            parts.append(f"{rounds} Pomodoro turu tamamladık; toplam {rounds * (self.POMODORO_WORK_SECONDS // 60)} dakika odak.")
        if row.get("err"):
            parts.append(f"VS Code {row['err']} kez kırmızıya boyandı ama pes etmedik."
                         + (" Sonunda testler geçti!" if row.get("ok") else ""))
        elif row.get("ok"):
            parts.append("Testler yeşil yandı, konfeti attım!")
        if row.get("commit"):
            parts.append(f"{row['commit']} commit gönderildi, kutlamayı ben yaptım.")
        gifts = [g for g in self.options["cl_gifts"] if g.get("d") == day]
        if gifts:
            parts.append(f"Keşfe çıktım ve {gifts[-1]['g']} buldum.")
        top = self.cl_trait_top()
        if top:
            parts.append(f"Sanırım gün geçtikçe daha {top.lower()} oluyorum.")
        parts.append(rng.choice(("Yarın görüşürüz.", "Şimdi biraz uyuyayım.", "Güzel bir gündü.",
                                 "Yarın yine birlikteyiz.")))
        return " ".join(parts)[:900]

    def cl_diary_due(self):
        diary = self.options["cl_diary"]
        today = self.cl_today()
        written = []
        days = [self.cl_shift(today, -1)]
        local = time.localtime(time.time())
        if (local.tm_hour, local.tm_min) >= (23, 30):
            days.append(today)
        for day in days:
            if day not in diary and self.cl_has_data(day):
                diary[day] = self.cl_diary_entry(day)
                written.append(day)
        if written:
            self.cl_trim(diary, self.CL_DIARY_DAYS)
            self.save()
        return written

    def cl_diary_text(self, limit=7):
        diary = self.options["cl_diary"]
        if not diary:
            return "Günlük henüz boş. Gün sonunda ilk sayfayı ben yazacağım."
        pages = []
        for day in sorted(diary, reverse=True)[:limit]:
            try:
                d = date.fromisoformat(day)
                title = f"{d.day} {self.CL_MONTHS[d.month - 1]} {d.year}"
            except ValueError:
                title = day
            pages.append(f"{title}\n{diary[day]}")
        return "\n\n".join(pages)

    def cl_diary_open(self):
        self.cl_diary_due()
        win = tk.Toplevel(self.root)
        win.title("Clawd'un günlüğü")
        win.configure(bg="#f7efe0")
        text = tk.Text(win, width=58, height=20, wrap="word", bg="#fffaf0", fg="#3b2f2f",
                       font=("Segoe UI", 10), padx=12, pady=10, relief="flat")
        scroll = tk.Scrollbar(win, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.insert("1.0", self.cl_diary_text())
        text.configure(state="disabled")
        text.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 6))
        return win

    # ---- 9–12. kısa otomatik sahneler ----
    def cl_schedule_banter(self):
        if not self.options["buddy_enabled"] or self.t < self.cl_banter_cd or self.cl_banter_step is not None:
            return False
        self.cl_banter_at = self.t + 3.7
        self.cl_banter_step = 0
        return True

    def cl_step_banter(self):
        step = self.cl_banter_step
        if step is None or self.t < self.cl_banter_at:
            return
        if (self.ag_blocks_pick() or self.house_drag or self.extras_focus
                or self.buddy_closing
                or not self.options["buddy_enabled"] or self.state in ("held", "sleep")):
            self.cl_banter_step = None
            return
        if step == 0:
            if self.state == "act" and self.act == "error":
                return  # let the existing error reaction finish first
            index = self.options["cl_banter_i"] % len(self.CL_BANTER)
            self.options["cl_banter_i"] = (index + 1) % len(self.CL_BANTER)
            self.cl_banter_pair = self.CL_BANTER[index]
            self.buddy_play("argue")  # buddy_step turns this into "peace" three seconds later
            self.tell(self.cl_banter_pair[0], 1.5)
            self.cl_banter_step, self.cl_banter_at = 1, self.t + 1.5
            self.cl_banter_cd = self.t + 90
        else:
            self.tell(self.cl_banter_pair[1], 1.5)
            self.cl_banter_step = None

    def cl_start_welcome(self):
        self.cl_welcome_pending = False
        self.cl_welcome_until = self.t + 7
        self.cl_welcome_door = None
        if self.house_position and self.options["house_enabled"] and not self.v9_away:
            self.cl_welcome_door = self.house_spot(84) - CX
        self.state, self.act, self.following, self.timer = "idle", None, None, 7.5
        self.wave = self.happy = 3.0
        self.say("heart", 2, True)
        if self.options["buddy_enabled"]:
            self.v7_tell(f"Hoş geldin {AD}! Mini Codex'le kapıda seni bekliyorduk.", 6)
        else:
            self.v7_tell(f"Hoş geldin {AD}! Seni çok özledim.", 6)

    def cl_memory_load(self):
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", wt.DWORD), ("load", wt.DWORD)] + [
                (name, ctypes.c_ulonglong) for name in
                ("total", "avail", "page_total", "page_avail", "virtual_total", "virtual_avail", "extended")]
        status = MemoryStatus()
        status.length = ctypes.sizeof(MemoryStatus)
        if not kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return int(status.load)  # read only: no process or memory is touched

    def cl_on_open(self):
        self.cl_trip_check()
        self.cl_diary_due()
        last = self.options["cl_last_seen"]
        if last and time.time() - last >= 4 * 3600:
            self.cl_welcome_pending = True
        self.options["cl_last_seen"] = float(time.time())

    def cl_step(self, dt):
        if self.ag_blocks_pick() or self.extras_focus or self.house_drag:
            self.cl_welcome_until = self.cl_broom_until = self.cl_sign_until = 0
        if self.t < self.cl_welcome_until and self.cl_welcome_door is not None and self.state in ("idle", "walk", "sit"):
            self.x += clamp(self.cl_welcome_door - self.x, -420 * dt, 420 * dt)
        self.cl_step_banter()
        if self.t < self.cl_next:
            return
        self.cl_next = self.t + 1.0
        if self.last_signal != self.cl_signal:
            self.cl_signal = self.last_signal
            kind = self.pending[0] if self.pending else self.act
            key = {"error": "err", "celebrate": "ok", "commit": "commit"}.get(kind)
            if key:
                self.cl_stats_day(self.cl_today())[key] += 1
            if kind == "error":
                self.cl_schedule_banter()
        self.cl_trip_check()
        if self.t >= self.cl_diary_next:
            self.cl_diary_next = self.t + 60
            self.cl_diary_due()
        idle = idle_seconds() if self.live else 0.0
        if self.live and self.t >= self.cl_seen_next and idle < 600:
            self.cl_seen_next = self.t + 60
            self.options["cl_last_seen"] = float(time.time())
        if idle >= 3 * 3600:
            self.cl_long_idle = True
        elif self.cl_long_idle and idle < 10:
            self.cl_long_idle = False
            self.cl_welcome_pending = True
        local = time.localtime(time.time())
        today = self.cl_today()
        quiet = not self.cl_busy() and self.caption_end <= self.t
        if self.cl_welcome_pending and quiet and self.state in ("idle", "walk", "sit"):
            if not (5 <= local.tm_hour < 12 and self.options["greeted"] != today):
                self.cl_start_welcome()
                return
        if self.live and self.t >= self.cl_ram_next:
            self.cl_ram_next = self.t + 45
            self.cl_ram = self.cl_memory_load()
        if (self.cl_ram is not None and self.cl_ram >= 88 and self.options["buddy_enabled"]
                and self.t >= self.cl_ram_cd and quiet and not self.buddy_scene):
            self.cl_broom_until = self.t + 6
            self.cl_ram_cd = self.t + 1800
            self.happy = 2.0
            self.tell(f"Mini Codex RAM'i süpürüyor… Şaka! Hiçbir şeye dokunmadı. (RAM %{self.cl_ram})", 5)
            return
        minute = local.tm_hour * 60 + local.tm_min
        if (165 <= minute < 225 and self.options["cl_bedtime"] != today and quiet
                and idle < 120 and self.state != "sleep"):
            self.options["cl_bedtime"] = today
            self.cl_sign_until = self.t + 12
            self.say("zzz", 2, True)
            self.save()
            return
        if self.cl_step_exam():
            return
        if self.t >= self.cl_recall_next and quiet and self.state in ("idle", "sit"):
            self.cl_recall_next = self.t + (random.uniform(1100, 1800) if self.cl_recall() else 600)

    # ---- menü ----
    def cl_menu(self, menu):
        panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10), postcommand=lambda: self.cl_refresh(panel))
        self.cl_panel = panel
        menu.add_cascade(label="Kişilik, günlük ve keşif", menu=panel)

    def cl_refresh(self, panel):
        self.cl_trip_check()
        panel.delete(0, "end")
        for child in panel.winfo_children():
            child.destroy()
        traits = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Kişiliği", menu=traits)
        top = self.cl_trait_top()
        traits.add_command(label=f"En belirgin özelliği: {top}" if top else "Kişiliği yeni filizleniyor",
                           state="disabled")
        for name in self.CL_TRAITS:
            value = self.options["cl_traits"][name]
            traits.add_command(label=f"{name} · {self.cl_bar(value)} {value:.0f} · {self.cl_trait_word(value)}",
                               state="disabled")
        traits.add_command(label="Birlikte yaptıklarınızla yavaşça gelişir (günde en fazla +3)", state="disabled")
        memories = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Anılarımız", menu=memories)
        today = date.fromisoformat(self.cl_today())
        stored = self.options["cl_memories"]
        for memory in reversed(stored[-10:]):
            memories.add_command(label=f"{self.cl_when(memory['d'], today).capitalize()} · {memory['t']}",
                                 command=lambda item=memory: self.cl_share_memory(item))
        if not stored:
            memories.add_command(label="Henüz birlikte anı biriktirmedik", state="disabled")
        panel.add_command(label="Çalışma istatistikleri…", command=self.cl_stats_open)
        panel.add_command(label="Günlüğü oku…", command=self.cl_diary_open)
        panel.add_separator()
        left = self.cl_exam_left()
        if left is not None:
            panel.add_command(label=f"Sınava {left} gün kaldı" if left else "Bugün sınav günü", state="disabled")
        panel.add_separator()
        amount, streak = self.cl_daily_amount()
        panel.add_command(label=f"Günlük kazancı al · +{amount} puan" if amount else
                          f"Günlük kazanç alındı · {streak} günlük seri",
                          state="normal" if amount else "disabled", command=self.cl_claim_daily)
        shop = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Günün mağazası", menu=shop)
        budget = self.cl_budget()
        shop.add_command(label=f"Harcayabileceğin puan: {budget} · liste gece yenilenir", state="disabled")
        owned = self.options["cl_owned"]
        for name, price, rarity in self.cl_store_today():
            have = name in owned
            shop.add_command(label=f"{name} · {rarity} · " + ("Alındı" if have else f"{price} puan"),
                             state="disabled" if have or budget < price else "normal",
                             command=lambda n=name: self.cl_buy(n))
        if owned:
            shop.add_separator()
            for name in owned:
                worn = " · Giyili" if self.options["cl_wear"] == name else ""
                shop.add_command(label=f"Giy · {name}{worn}", command=lambda n=name: self.cl_put_on(n))
            shop.add_command(label="Kozmetiği çıkar", command=lambda: self.cl_put_on(""))
        trip = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Keşif", menu=trip)
        if self.options["cl_trip"]:
            minutes, seconds = divmod(self.cl_trip_left(), 60)
            trip.add_command(label=f"Keşifte · dönüşe {minutes:02}:{seconds:02}", state="disabled")
            trip.add_command(label="Durumunu sor", command=self.cl_trip_status)
        else:
            for minutes in self.CL_TRIPS:
                trip.add_command(label=f"{minutes} dakikalık keşfe çıkar",
                                 command=lambda m=minutes: self.cl_trip_start(m))
        gifts = self.options["cl_gifts"]
        if gifts:
            trip.add_separator()
            trip.add_command(label="Getirdiği hediyeler", state="disabled")
            for gift in reversed(gifts[-6:]):
                extra = f" + {gift['r']}" if gift.get("r") else ""
                trip.add_command(label=f"{gift['g']}{extra}", state="disabled")

    # ---- çizim katmanı ----
    def cl_draw(self):
        c = self.c
        grounded = self.on_ground() and self.state not in ("sleep", "held")
        name = self.options["cl_wear"]
        if name and self.state != "sleep":
            self.cl_draw_cosmetic(name)
        if self.options["cl_trip"]:
            self.block(-7.4, -1.8, 2.2, 4, "#7a5a3a")
            self.block(-7.4, -1.8, 2.2, .9, "#9c7650")
            self.block(-5.6, -2.6, .5, 4.4, "#5a3f28")
        if (grounded and self.cl_exam_left() is not None
                and self.state in ("idle", "sit", "act")):
            for i, color in enumerate(("#4a78c2", "#c25b4a", "#5f9e6e")):
                self.block(7 + i * .2, 3.9 - i * 1.05, 4.2 - i * .3, 1, color)
                self.block(7.3 + i * .2, 4.2 - i * 1.05, 3.4 - i * .3, .25, "#f6ead8")
            left = self.cl_exam_left()
            x, y = self.tf(9.2 * P, -.6 * P)
            c.create_text(x, y, text="Bugün!" if left == 0 else f"{left} gün",
                          fill="#3b2f5a", font=("Segoe UI", max(7, int(P * 1.2)), "bold"))
        if self.t < self.cl_welcome_until:
            self.cl_draw_welcome()
        if self.t < self.cl_broom_until and self.options["buddy_enabled"] and self.buddy_box:
            left, top, right, bottom = self.buddy_box
            swing = math.sin(self.t * 9) * 9
            x = right + 4
            c.create_line(x, top + 6, x + swing, bottom + 2, fill="#9a6a3f", width=3, tags="cl_broom")
            c.create_polygon(x + swing - 7, bottom, x + swing + 7, bottom, x + swing + 10, bottom + 8,
                             x + swing - 10, bottom + 8, fill="#e0b34a", outline="#a57a24", tags="cl_broom")
            for i in range(3):
                r = 2 + (self.t * 6 + i) % 3
                dx = x + swing + 14 + i * 7
                c.create_oval(dx - r, bottom + 2 - r, dx + r, bottom + 2 + r, fill="#d9d2c8", outline="")
        if self.t < self.cl_sign_until:
            self.arm(1, -1.6)
            post_x, post_y = self.tf(7 * P, -1.5 * P)
            board = [self.tf(-9 * P, -13 * P), self.tf(9 * P, -7.4 * P)]
            c.create_line(post_x, post_y, post_x, board[1][1], fill="#6e4927", width=3, tags="cl_sign")
            c.create_rectangle(board[0][0], board[0][1], board[1][0], board[1][1],
                               fill="#c89a62", outline="#6e4927", width=3, tags="cl_sign")
            c.create_text((board[0][0] + board[1][0]) / 2, (board[0][1] + board[1][1]) / 2,
                          text=f"{AD} yat artık", fill="#3a2414",
                          font=("Segoe UI", max(8, int(P * 1.5)), "bold"), tags="cl_sign")

    def cl_draw_welcome(self):
        c = self.c
        ground = BODY_Y + FEET
        door = CX
        if self.house_position and self.options["house_enabled"]:
            door = clamp(self.house_spot(84) - self.x, 40, W - 40)
        else:
            c.create_rectangle(door - 78, ground - 92, door - 40, ground, fill="#8a5a3c",
                               outline="#5c3a26", width=3, tags="cl_welcome")
            c.create_oval(door - 49, ground - 50, door - 44, ground - 45, fill="#f2c14e", outline="", tags="cl_welcome")
        c.create_rectangle(door - 44, ground + 1, door + 44, ground + 7, fill="#c8574d", outline="", tags="cl_welcome")
        c.create_text(door, ground + 4, text="HOŞ GELDİN", fill="#fff1d6", font=("Segoe UI", 6, "bold"), tags="cl_welcome")
        bob = math.sin(self.t * 4) * 2
        c.create_rectangle(door - 62, BODY_Y - 108 + bob, door + 62, BODY_Y - 86 + bob, fill="#fff4dd",
                           outline="#e58fa0", width=2, tags="cl_welcome")
        c.create_text(door, BODY_Y - 97 + bob, text=f"♥ Hoş geldin {AD} ♥", fill="#c94d6b",
                      font=("Segoe UI Symbol", 9, "bold"), tags="cl_welcome")

    def cl_draw_cosmetic(self, name):
        if name == "Papyon":
            self.block(-1.4, 3.1, 1.2, 1, "#d8475d")
            self.block(.2, 3.1, 1.2, 1, "#d8475d")
            self.block(-.3, 3.3, .6, .6, "#a52f44")
        elif name == "Yaprak şapka":
            self.block(-2.5, -4.4, 5, .9, "#5f9e4e")
            self.block(-.4, -5.6, .8, 1.3, "#3f7a35")
            self.block(.4, -5.9, 2, 1, "#7cc062")
        elif name == "Gökkuşağı atkısı":
            for i, color in enumerate(("#e5484d", "#f4b400", "#5fb35f", "#4a78c2")):
                self.block(-5.5, 2.0 + i * .3, 11, .3, color)
            self.block(3, 3.2, 1.1, 1.6, "#e5484d")
        elif name == "Yıldız gözlüğü":
            for x in (-3.6, 1.4):
                self.block(x, -1.9, 2.2, 1.6, "#f4b400")
                self.block(x + .4, -1.5, 1.4, .8, "#fff3b0")
            self.block(-1.4, -1.3, 2.8, .3, "#c98f00")
        elif name == "Kar pelerini":
            self.block(-6.8, -1.5, 1.3, 5, "#dceefc")
            self.block(5.5, -1.5, 1.3, 5, "#dceefc")
            self.block(-5.5, -1.7, 11, .5, "#a9cdef")
        elif name == "Uzay kaskı":
            x0, y0 = self.tf(-7 * P, -5.4 * P)
            x1, y1 = self.tf(7 * P, 4.2 * P)
            self.c.create_oval(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), outline="#bfe6ff", width=3)
        elif name == "Altın kulaklık":
            self.block(-4.8, -4.1, 9.6, .7, "#b88a1b")
            self.block(-5.6, -2.8, 1.4, 2, "#f2c14e")
            self.block(4.2, -2.8, 1.4, 2, "#f2c14e")
        elif name == "Kristal taç":
            self.block(-3, -4.2, 6, .8, "#8fd3e8")
            for x in (-2.4, -.4, 1.6):
                self.block(x, -5.4, .8, 1.3, "#c8f1ff")

    # ---------------- world visual & games integration (world_) ----------------
    WORLD_EVENTS = (
        "hug", "jealous", "soup", "nightmare", "art_gift", "family_photo",
        "dream", "fridge", "book_added", "aquarium_clean", "blackout",
        "elevator", "swing", "solar_charge", "dinner_call", "plug_in",
        "pdf_read", "dj", "delivery", "router", "recycle", "screenshot_pose",
    )
    WORLD_SLEEP_EVENTS = ("nightmare", "dream")
    WORLD_HOUSE_EVENTS = ("aquarium_clean", "blackout", "elevator", "solar_charge", "dinner_call", "book_added")

    def world_defaults(self):
        self.options.update(
            world_family_photo={"shown": False, "bot": False, "cat": False},
            world_books=0,
            world_fridge_food="",
        )

    def world_init(self):
        self.world_scene = ""
        self.world_scene_t = 0.0
        self.world_scene_dur = 0.0
        self.world_scene_manual = False
        self.world_scene_meta = {}
        self.world_last_event_id = 0
        self.world_seen_ids = []
        self.world_snap = None
        self.world_snap_next = 0.0
        self.world_menu_open = False
        self.world_fridge_menu = None
        self.world_pet_called_until = 0.0
        # Normalize persisted family photo & books
        photo = self.options.get("world_family_photo")
        if not isinstance(photo, dict):
            self.options["world_family_photo"] = {"shown": False, "bot": False, "cat": False}
        else:
            self.options["world_family_photo"] = {
                "shown": bool(photo.get("shown", False)),
                "bot": bool(photo.get("bot", False)),
                "cat": bool(photo.get("cat", False)),
            }
        books = self.options.get("world_books", 0)
        self.options["world_books"] = max(0, int(books)) if type(books) is int else 0

    def world_on_user_action(self):
        self.world_pet_called_until = self.t + 15.0
        if self.world_scene and not self.world_scene_manual:
            self.world_end_scene()

    def world_busy(self) -> bool:
        return bool(
            self.world_scene
            or self.v3_scene
            or self.world_menu_open
            or self.ag_blocks_pick()
            or self.buddy_scene
            or self.buddy_closing
            or self.house_drag
            or self.extras_drag_cookie
            or self.magic_star_drag
            or self.hidden
            or self.state == "held"
            or self.t < self.manual_end
            or self.t < max(self.cl_welcome_until, self.cl_broom_until, self.cl_sign_until)
        )

    def world_needs_fast_tick(self):
        return bool(self.world_scene)

    def world_poll_snapshot(self, force=False):
        if not force and self.t < self.world_snap_next:
            return self.world_snap
        self.world_snap_next = self.t + 0.45
        fn = getattr(self, "life_snapshot", None)
        if not callable(fn):
            self.world_snap = None
            return None
        try:
            data = fn()
            self.world_snap = data if isinstance(data, dict) else None
        except Exception:
            self.world_snap = None
        return self.world_snap

    def world_snap_actors(self):
        if not self.options["house_enabled"]:
            return {}
        snap = self.world_snap
        if not isinstance(snap, dict) or not snap.get("enabled", True):
            return {}
        raw = snap.get("actors")
        if not isinstance(raw, dict):
            return {}
        out = {}
        for key in ("pet", "bot", "cat"):
            if key == "bot" and not self.options["buddy_enabled"]:
                continue
            if key == "cat" and not self.options["pet_cat"]:
                continue
            info = raw.get(key)
            if isinstance(info, dict):
                out[key] = (str(info.get("action", "idle")), str(info.get("place", "living")))
        return out

    def world_pet_in_house(self):
        if not self.options["house_enabled"] or self.hidden or self.v3_scene:
            return False
        if self.house_bed:
            return self.house_mini_bed() and self.house_visible and not self.ag_night_phase
        if (self.buddy_scene or self.ag_scene or self.ag_night_phase
                or self.ag_storm_hiding or self.state not in ("idle", "sit", "walk")
                or self.t < self.world_pet_called_until or self.t < self.manual_end
                or self.extras_cookie or self.magic_star or self.album_pending is not None
                or self.t < self.extras_study_until
                or (self.t < self.extras_cat_until and self.extras_cat_mood in ("kavga", "barış"))):
            return False
        if self.world_scene:
            return self.world_scene in ("dinner_call", "elevator")
        actors = self.world_snap_actors()
        pet = actors.get("pet")
        return bool(pet and pet[1] != "desktop")

    def world_bot_in_house(self):
        if self.v5_bot:
            return False
        if not self.options["buddy_enabled"] or not self.options["house_enabled"] or self.v3_hides_desktop_buddy():
            return False
        if self.ag_scene or self.buddy_scene:
            return False
        if self.world_scene in ("aquarium_clean", "solar_charge", "dinner_call", "elevator"):
            return True
        if self.world_scene:
            return False
        actors = self.world_snap_actors()
        bot = actors.get("bot")
        return bool(bot and bot[1] != "desktop")

    def world_cat_in_house(self):
        if not self.options["pet_cat"] or not self.options["house_enabled"]:
            return False
        if self.ag_cat_state != "home" or self.t < self.extras_cat_until:
            return False
        if self.world_scene in ("nightmare", "family_photo"):
            return False
        if self.world_scene in ("dinner_call", "swing"):
            return True
        actors = self.world_snap_actors()
        cat = actors.get("cat")
        return bool(cat and cat[1] != "desktop")

    def world_cat_override(self):
        return bool(self.world_cat_in_house() or self.world_scene in ("nightmare", "swing", "family_photo"))

    def world_hides_desktop_buddy(self):
        return bool(
            self.world_bot_in_house()
            or self.world_scene in (
                "hug", "jealous", "soup", "art_gift", "family_photo", "plug_in",
                "dj", "router", "dinner_call", "aquarium_clean", "solar_charge", "elevator",
            )
        )

    def world_end_scene(self):
        was = self.world_scene
        was_manual = self.world_scene_manual
        self.world_scene = ""
        self.world_scene_t = 0.0
        self.world_scene_dur = 0.0
        self.world_scene_manual = False
        self.world_scene_meta = {}
        if was_manual and self.manual_end > self.t:
            self.manual_end = self.t
        if was:
            self.extras_repaint_home()

    def world_play(self, event, event_id, *, manual=False) -> bool:
        if event not in self.WORLD_EVENTS:
            return False
        if self.buddy_closing or self.state == "held":
            return False
        if not manual:
            # Strict monotonic/duplicate rejection for automatic events
            if event_id in self.world_seen_ids:
                return False
            if isinstance(event_id, int) and event_id > 0 and event_id <= self.world_last_event_id:
                return False
            # Sleep-only vs awake-only separation (never wake sleeping Clawd)
            if event in self.WORLD_SLEEP_EVENTS:
                if self.state != "sleep":
                    return False
                if self.world_scene or self.world_menu_open or self.hidden:
                    return False
            else:
                if self.state == "sleep":
                    return False
                if self.extras_focus and event != "book_added":
                    return False
                if event != "book_added" and self.world_busy():
                    return False
                if event != "book_added" and self.state not in ("idle", "sit", "walk", "act"):
                    return False
            # Avoid duplicating existing reactions for the same cue
            if event == "hug" and (self.act == "welcome" or self.t < self.cl_welcome_until):
                return False
            if event == "delivery" and self.buddy_scene == "parcel":
                return False
            if event == "plug_in" and (self.act == "plug" or self.ag_scene == "charge"):
                return False
            self.world_seen_ids.append(event_id)
            del self.world_seen_ids[:-64]
            if isinstance(event_id, int) and event_id > self.world_last_event_id:
                self.world_last_event_id = event_id
        else:
            # Manual preview runs cleanly without consuming the life event_id
            if self.v3_scene:
                self.v3_end_scene(completed=False)
            if self.world_scene:
                self.world_end_scene()
            if self.ag_scene:
                self.ag_end_scene()
            if self.ag_night_phase:
                self.ag_night_phase = ""

        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])
        durations = {
            "hug": 5.5, "jealous": 7.0, "soup": 7.5, "nightmare": 7.5,
            "art_gift": 7.0, "family_photo": 6.0, "dream": 8.0, "fridge": 5.0,
            "book_added": 4.5, "aquarium_clean": 7.5, "blackout": 8.0,
            "elevator": 6.5, "swing": 7.5, "solar_charge": 6.5, "dinner_call": 8.5,
            "plug_in": 6.0, "pdf_read": 7.0, "dj": 7.0, "delivery": 6.5,
            "router": 7.0, "recycle": 6.5, "screenshot_pose": 5.0,
        }
        captions = {
            "hug": "Seni çok özledim! ♥",
            "jealous": "Hıh! Beni de sev!" if (buddy or has_cat) else "Ben de biraz ilgi isterim!",
            "soup": "Sıcak çorba ve termometre getirdim!" if buddy else "Sıcak çorba iyi gelecek!",
            "nightmare": f"{self.options['pet_cat']} yanına kıvrıldı…" if has_cat else "Yıldızlı yastıkla rahat uyku…",
            "art_gift": "Sana gizlice bir piksel resim çizdik!" if buddy else "Sana sürpriz bir resim çizdim!",
            "family_photo": "Aile fotoğrafımız duvara asıldı!",
            "dream": "Minik bir macera rüyası…",
            "fridge": "Buzdolabından taze atıştırmalık!",
            "book_added": "Kütüphaneye yeni bir kitap eklendi!",
            "aquarium_clean": "Mini Codex dalgıç olup akvaryumu temizliyor!" if buddy else "Akvaryum pırıl pırıl oldu!",
            "blackout": "Eyvah, elektrikler kesildi! Mum yakalım…",
            "elevator": "Minik asansör katlar arasında!",
            "swing": f"Bahçede {self.options['pet_cat']} ile salıncak!" if has_cat else "Bahçede salıncak keyfi!",
            "solar_charge": "Çatıdaki güneş paneli şarj ediyor!",
            "dinner_call": "Yemek hazır! Haydi sofraya!",
            "plug_in": "Fiş takıldı, Mini Codex de şarja geçti!" if buddy else "Güç geldi, enerji doluyor!",
            "pdf_read": "Gözlükleri taktım, PDF'i inceliyorum…",
            "dj": "DJ sahnesi! Yeni parça çalıyor ♪",
            "delivery": "Küçük kargo kamyonu yolda!",
            "router": "İnternet mi gitti? Modemi kontrol ediyorum!",
            "recycle": "Çöp kutusunu toparlıyormuş gibi yapıyorum…",
            "screenshot_pose": "Peynir! Ekran görüntüsü pozu!",
        }

        if event in ("nightmare", "swing", "family_photo", "dinner_call") and self.ag_cat_state != "home":
            self.ag_cat_return_home()
        if event == "family_photo":
            self.options["world_family_photo"] = {"shown": True, "bot": bool(buddy), "cat": bool(has_cat)}
            self.save()
        if event == "book_added" and not callable(getattr(self, "life_snapshot", None)):
            self.options["world_books"] = min(999, self.options["world_books"] + 1)
            self.save()

        self.world_scene = event
        self.world_scene_t = 0.0
        self.world_scene_dur = durations[event]
        self.world_scene_manual = bool(manual)
        self.world_scene_meta = {"food": self.options.get("world_fridge_food", "apple") or "apple"}
        if event not in self.WORLD_SLEEP_EVENTS and event != "book_added" and self.on_ground():
            if self.perch:
                self.leave_perch()
                self.y = self.ground
            if event in ("pdf_read", "dj", "art_gift", "family_photo", "dinner_call"):
                self.state, self.act, self.following = "sit", None, None
            elif self.state != "sleep":
                self.state, self.act, self.following = "idle", None, None
            self.timer = max(self.timer, self.world_scene_dur)
        if manual and event not in self.WORLD_SLEEP_EVENTS:
            self.manual_end = max(self.manual_end, self.t + self.world_scene_dur)
        self.tell(captions[event], 3.0)
        self.extras_repaint_home()
        return True

    def world_step(self, dt):
        prev_snap = self.world_snap
        snap = self.world_poll_snapshot()
        if snap != prev_snap:
            self.extras_repaint_home()
        if not self.world_scene:
            return
        if self.state == "held":
            self.world_end_scene()
            return
        self.world_scene_t += dt
        ev = self.world_scene
        age = self.world_scene_t
        if ev == "hug" and age < 2.2:
            gap = clamp(self.ptr[0] - CX, self.xmin, self.xmax) - self.x
            self.x += clamp(gap, -220 * dt, 220 * dt)
            if abs(gap) < 20:
                self.happy = 1.5
        elif ev == "jealous" and age >= 3.8 and not self.world_scene_meta.get("made_up"):
            self.world_scene_meta["made_up"] = True
            self.happy = 2.0
            self.say("heart", 2.0, True)
            self.tell("Tamam, barıştık! ♥", 2.4)
        elif ev == "blackout" and age >= 6.0 and not self.world_scene_meta.get("restored"):
            self.world_scene_meta["restored"] = True
            self.happy = 1.8
            self.tell("Elektrikler geldi!", 2.2)
            self.extras_repaint_home()
        elif ev == "router" and age >= 4.2 and not self.world_scene_meta.get("fixed"):
            self.world_scene_meta["fixed"] = True
            self.happy = 1.8
            self.tell("Modemi açıp kapattım, yeşil ışık yandı!", 2.5)
        elif ev == "dinner_call" and age >= 3.0 and not self.world_scene_meta.get("seated"):
            self.world_scene_meta["seated"] = True
            self.tell("Herkes sofrada, afiyet olsun!", 2.8)
            self.extras_repaint_home()
        if self.world_scene_t >= self.world_scene_dur:
            self.v3_on_scene_finished(ev, self.world_scene_manual, completed=True)
            self.world_end_scene()

    # ---------------- menus & refrigerator interaction ----------------
    def world_menu(self, menu):
        """Bütün sahneler tek başlıkta: (başlık, başlatan, (kod, ad)…)."""
        panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10))
        def section(title):
            sub = tk.Menu(panel, tearoff=0, font=("Segoe UI", 10))
            panel.add_cascade(label=title, menu=sub)
            return sub
        def world(sub, *rows):
            for code, label in rows:
                sub.add_command(label=label, command=lambda c=code: self.world_play(c, 0, manual=True))
        stories = section("Kısa hikâyeler")
        for code, row in self.V4_STORIES.items():
            stories.add_command(label=row[0], command=lambda c=code: self.v3_play(c, manual=True))
        world(section("Duygular"), ("hug", "Ayrılık sonrası sarılma"), ("jealous", "Tatlı kıskançlık ve barışma"),
              ("soup", "Hapşırıkta çorba ve termometre"), ("art_gift", "Gizli piksel resim hediyesi"),
              ("family_photo", "Aile fotoğrafını duvara as"), ("dream", "Macera rüya baloncuğu"))
        home = section("Evde")
        home.add_command(label="Gece rutini", command=lambda: self.ag_start_night_routine(manual=True))
        home.add_command(label="Yumurta pişir", command=lambda: self.ag_start_scene("kitchen", manual=True, burnt=False))
        home.add_command(label="Yumurta yakıp toparla", command=lambda: self.ag_start_scene("kitchen", manual=True, burnt=True))
        home.add_command(label="Film gecesi", command=lambda: self.ag_start_scene("movie", manual=True))
        world(home, ("dinner_call", "Akşam yemeği çağrısı ve sofra"), ("book_added", "Kütüphaneye kitap ekle"),
              ("aquarium_clean", "Dalgıç akvaryum temizliği"), ("blackout", "Elektrik kesintisi ve mum"),
              ("elevator", "Minik asansör turu"), ("solar_charge", "Çatı güneş paneli şarjı"))
        out = section("Dışarıda")
        for code, label in (("car", "Minik arabayla gezinti"), ("camp", "Gece kampı ve marshmallow"),
                            ("cursor_heist", "Sahte imleci kapıp kaç")):
            out.add_command(label=label, command=lambda c=code: self.ag_start_scene(c, manual=True))
        world(section("Bilgisayar"), ("plug_in", "Fişe takılınca şarj"), ("pdf_read", "Gözlükle PDF okuma"),
              ("dj", "Spotify DJ sahnesi"), ("delivery", "Küçük kargo kamyonu"), ("router", "Modem tamir şakası"),
              ("recycle", "Çöp kutusu toplama şakası"), ("screenshot_pose", "Ekran görüntüsü pozu"))
        sky = section("Hava")
        for code, label in (("rain", "Camda yağmur"), ("snow", "Kar yağışı ve birikme"),
                            ("storm", "Fırtınada saklanma"), ("", "Önizlemeyi kapat")):
            sky.add_command(label=label, command=lambda c=code: self.ag_weather_preview_set(c))
        panel.add_separator()
        panel.add_command(label="Clawd'ın kendi projesi", command=lambda: self.v3_play("v5_project", manual=True))
        panel.add_command(label="Büyük projesi", command=lambda: self.v8_big_play(manual=True))
        panel.add_command(label="Bana bir not bıraksın", command=lambda: self.v7_leave_note(manual=True))
        panel.add_command(label="Bir ziyaretçi gelsin", command=lambda: self.v6_guest_start(manual=True))
        menu.add_cascade(label="Sahneler", menu=panel)

    def world_open_main_menu(self):
        self.world_menu_open = True
        try:
            px, py = self.root.winfo_pointerxy()
            self.menu.tk_popup(px, py)
        except tk.TclError:
            pass
        finally:
            self.world_menu_open = False
            try:
                self.menu.grab_release()
            except tk.TclError:
                pass

    def world_fridge_box(self):
        items = self.options["furnishings"]
        if "Üçüncü kat" in items and "Mutfak" in items:
            return (14, -35, 22, -19)
        if "İkinci kat" in items:
            return (13, 3, 20, 14)
        return (2, 35, 8, 45)

    def world_fridge_choose(self, food):
        if food not in ("apple", "soup", "milk"):
            return False
        self.options["world_fridge_food"] = food
        self.v3_learn_pref("pet", "food", food)
        if self.options["buddy_enabled"]:
            self.v3_learn_pref("bot", "food", food)
        if self.options["pet_cat"] and food == "milk":
            self.v3_learn_pref("cat", "food", food)
        fn = getattr(self, "life_feed", None)
        if callable(fn):
            try:
                fn(food)
            except Exception:
                pass
        ok = self.world_play("fridge", 0, manual=True)
        if ok:
            self.world_scene_meta["food"] = food
            names = {"apple": "Kıtır elma seçildi!", "soup": "Sıcak çorba seçildi!", "milk": "Taze süt seçildi!"}
            self.tell(names[food], 2.8)
        return ok

    def world_house_click(self, cx, cy):
        hx, hy = cx / 2.0, cy / 2.0
        # 1. Clickable refrigerator
        x0, y0, x1, y1 = self.world_fridge_box()
        if x0 <= hx <= x1 and y0 <= hy <= y1:
            if self.world_fridge_menu is not None and self.live:
                self.world_menu_open = True
                try:
                    px, py = self.root.winfo_pointerxy()
                    self.world_fridge_menu.tk_popup(px, py)
                except tk.TclError:
                    pass
                finally:
                    self.world_menu_open = False
                    try:
                        self.world_fridge_menu.grab_release()
                    except tk.TclError:
                        pass
            else:
                self.world_fridge_choose("apple")
            return True
        # 2. Clicking Clawd inside house calls Clawd back to desktop
        if self.world_pet_in_house():
            actors = self.world_snap_actors()
            place = actors.get("pet", ("idle", "living"))[1]
            ax, ay = self.world_room_anchor(place, "pet")
            if ax - 6 <= hx <= ax + 8 and ay - 6 <= hy <= ay + 8:
                self.world_pet_called_until = self.t + 15.0
                self.tell("Masaüstüne geldim!", 2.0)
                self.extras_repaint_home()
                return True
        return False

    def world_house_signature(self):
        snap = self.world_snap
        actors = tuple(sorted(self.world_snap_actors().items()))
        books = self.world_book_count()
        solar = self.world_solar_active()
        photo = self.options["world_family_photo"]
        ev = self.world_scene
        animated = ev in ("aquarium_clean", "blackout", "elevator", "swing", "solar_charge", "dinner_call", "book_added")
        return (
            animated,
            ev,
            bool(self.world_scene_meta.get("restored")) if ev == "blackout" else False,
            bool(self.world_scene_meta.get("seated")) if ev == "dinner_call" else False,
            actors,
            books,
            solar,
            (photo.get("shown"), photo.get("bot"), photo.get("cat")),
            self.world_pet_in_house(),
            self.world_bot_in_house(),
        )

    def world_book_count(self):
        snap = self.world_snap
        if isinstance(snap, dict) and isinstance(snap.get("library_books"), int):
            return max(0, snap["library_books"])
        return max(0, int(self.options.get("world_books", 0)))

    def world_solar_active(self):
        if self.world_scene == "solar_charge":
            return True
        snap = self.world_snap
        if isinstance(snap, dict) and snap.get("solar"):
            return True
        return False

    # ---------------- living house drawing ----------------
    def world_room_anchor(self, place, actor):
        items = self.options["furnishings"]
        has2 = "İkinci kat" in items
        has3 = "Üçüncü kat" in items
        has_bal = "Balkon" in items
        has_kit = "Mutfak" in items
        has_attic = "Çatı katı" in items
        has_pool = "Küçük havuz" in items
        anchors = {
            "aquarium": (18, 43),
            "bed": (45, 42),
            "living": (28, 7) if has2 else (36, 48),
            "table": (46, -23) if has3 else ((50, 7) if has2 else (46, 47)),
            "kitchen": (30, -23) if (has3 and has_kit) else ((19, 7) if has2 else (60, 48)),
            "balcony": (71, 7) if has_bal else ((26, 7) if has2 else (20, 34)),
            "garden": (-11, 47) if has_pool else (5, 51),
            "roof": (41, -77) if has_attic else ((41, -52) if has3 else ((41, -20) if has2 else (41, 12))),
            "desktop": (42, 48),
        }
        ax, ay = anchors.get(place, anchors["living"])
        shift = {"pet": -3, "bot": 3, "cat": 6}.get(actor, 0)
        return ax + shift, ay

    def world_draw_house_actor(self, p, actor, action, ax, ay):
        if actor == "pet":
            # Small readable Clawd (7x5) + tiny action prop
            p(ax - 3, ay - 3, 7, 4, CLAY)
            p(ax - 2, ay + 1, 1, 2, CLAY)
            p(ax + 2, ay + 1, 1, 2, CLAY)
            p(ax - 2, ay - 2, 1, 1, INK)
            p(ax + 1, ay - 2, 1, 1, INK)
            if action == "read":
                p(ax - 2, ay, 4, 2, "#fffdf6")
                p(ax, ay, 1, 2, "#5b7db1")
            elif action == "cook":
                p(ax - 2, ay - 5, 5, 2, "#ffffff")
                p(ax + 4, ay - 1, 3, 1, "#3a3846")
            elif action == "eat":
                p(ax - 2, ay + 1, 4, 1, "#fff6dc")
            elif action == "sleep":
                p(ax + 4, ay - 5, 2, 1, "#9cc2ff")
            elif action == "invite":
                p(ax + 4, ay - 5, 3, 2, "#ffe066")
        elif actor == "bot":
            # Small readable Mini Codex (6x6) + action prop
            p(ax - 3, ay - 4, 6, 4, "#f4f8fb")
            p(ax - 2, ay - 3, 4, 2, "#30344c")
            p(ax - 1, ay - 3, 1, 1, "#9ef8ff")
            p(ax + 1, ay - 3, 1, 1, "#9ef8ff")
            p(ax - 2, ay, 4, 2, "#9ca9bc")
            p(ax + 1, ay - 6, 1, 2, "#72a5d0")
            if action == "cook":
                p(ax + 3, ay - 1, 3, 1, "#3a3846")
                p(ax + 4, ay - 2, 2, 1, "#ffd24c")
            elif action == "charge":
                p(ax - 1, ay - 7, 3, 1, "#66d98a")
            elif action == "read":
                p(ax - 2, ay, 4, 2, "#fffdf6")
            elif action == "invite":
                p(ax + 3, ay - 6, 3, 2, "#ffe066")
        elif actor == "cat":
            # Small readable Cat (6x4) + action cue
            p(ax - 3, ay, 6, 2, "#69505f")
            p(ax + 1, ay - 2, 3, 3, "#806476")
            p(ax + 1, ay - 3, 1, 1, "#806476")
            p(ax + 3, ay - 3, 1, 1, "#806476")
            if action != "sleep":
                p(ax + 2, ay - 1, 1, 1, "#f4ce83")
            else:
                p(ax + 4, ay - 4, 2, 1, "#e6d0ed")
            if action == "watch_fish":
                p(ax - 4, ay - 2, 1, 1, "#86cacc")

    def world_house_draw(self, p):
        items = self.options["furnishings"]
        has2 = "İkinci kat" in items
        has3 = "Üçüncü kat" in items
        has_attic = "Çatı katı" in items
        has_kit = "Mutfak" in items
        ev = self.world_scene
        age = self.world_scene_t

        # 1. Clickable compact mini-fridge when 3rd-floor kitchen isn't built yet (#8)
        if not (has3 and has_kit):
            fx0, fy0, fx1, fy1 = self.world_fridge_box()
            fw, fh = fx1 - fx0, fy1 - fy0
            p(fx0, fy0, fw, fh, "#dce6ee")
            p(fx0 + 1, fy0 + 1, fw - 2, fh // 2 - 1, "#eef4f8")
            p(fx0 + 1, fy0 + fh // 2 + 1, fw - 2, fh - fh // 2 - 2, "#e5eef4")
            p(fx1 - 2, fy0 + 2, 1, 2, "#8a98a8")
            p(fx1 - 2, fy0 + fh // 2 + 2, 1, 2, "#8a98a8")

        # 2. Persistent Family Photo on wall (#6)
        photo = self.options["world_family_photo"]
        if photo.get("shown"):
            px, py = (41, -10) if has2 else (65, 22)
            p(px, py, 9, 8, "#d9a44a")
            p(px + 1, py + 1, 7, 6, "#fff2d4")
            p(px + 2, py + 3, 2, 3, CLAY)
            if photo.get("bot"):
                p(px + 5, py + 3, 2, 3, "#9ef8ff")
            if photo.get("cat"):
                p(px + 3, py + 5, 2, 1, "#69505f")

        # 3. Bookshelf with bounded book spines (#9)
        books = self.world_book_count()
        if books > 0 or ev == "book_added":
            bx, by = (51, -10) if has2 else (50, 35)
            p(bx, by + 4, 15, 1, "#875a53")
            p(bx, by + 9, 15, 1, "#875a53")
            palette = ("#d96b6b", "#6ea8c9", "#e6b85c", "#7cb585", "#9d7bc4", "#e69a6e")
            shown = min(14, books)
            for idx in range(shown):
                row = idx // 7
                col = idx % 7
                p(bx + 1 + col * 2, by + 1 + row * 5, 1, 3, palette[idx % len(palette)])
            if ev == "book_added":
                spark = int(age * 6) % 2
                p(bx + 6, by - 2 - spark, 3, 1, "#ffe066")
                p(bx + 7, by - 3 - spark, 1, 3, "#ffe066")

        # 4. Roof Solar Panel (#14)
        solar = self.world_solar_active()
        if solar:
            ry = -83 if has_attic else (-58 if has3 else (-26 if has2 else 8))
            p(24, ry, 18, 5, "#2c4c7a")
            p(25, ry + 1, 16, 3, "#4980ba")
            for sx in (29, 33, 37):
                p(sx, ry + 1, 1, 3, "#8dc6ef")
            if self.options["buddy_enabled"] and ev == "solar_charge":
                bx, by = self.world_room_anchor("roof", "bot")
                self.world_draw_house_actor(p, "bot", "charge", bx, by)
                beam = int(age * 8) % 3
                p(35 + beam * 2, ry + 2, 2, 1, "#ffe066")

        # 5. Mini Elevator between unlocked floors (#12)
        if ev == "elevator":
            stops = [46]
            if has2:
                stops.append(8)
            if has3:
                stops.append(-24)
            if has_attic:
                stops.append(-54)
            if len(stops) == 1:
                stops = [48, 12]
            prog = (math.sin(age * 1.4 - math.pi / 2) + 1) / 2
            ey = round(stops[0] + (stops[-1] - stops[0]) * prog)
            top_y = min(stops) - 4
            bot_y = max(stops) + 8
            p(6, top_y, 7, bot_y - top_y, "#4d3e54")
            p(7, top_y + 1, 5, bot_y - top_y - 2, "#6c5973")
            p(7, ey, 5, 7, "#e5b869")
            p(8, ey + 1, 3, 4, "#fff2cc")
            p(9, ey + 2, 2, 2, CLAY)

        # 6. Scuba Aquarium Cleaning (#10)
        if ev == "aquarium_clean":
            sw = int(math.sin(age * 6) * 3)
            ax = 16 + sw
            if self.options["buddy_enabled"]:
                p(ax, 45, 5, 4, "#f4f8fb")
                p(ax + 1, 46, 3, 2, "#59c4d6")  # scuba mask
                p(ax + 4, 43, 1, 3, "#f2c14e")  # snorkel
            else:
                p(ax, 45, 5, 4, CLAY)
            for i in range(3):
                p(13 + i * 4, 45 + (int(age * 8) + i) % 5, 1, 1, "#e6ffff")

        # 7. Garden Swing with Cat (#13)
        if ev == "swing":
            sx = -14 if "Küçük havuz" in items else 2
            p(sx, 36, 1, 20, "#7c4e30")
            p(sx + 10, 36, 1, 20, "#7c4e30")
            p(sx, 36, 11, 2, "#9a6a3f")
            sway = int(math.sin(age * 4) * 2)
            p(sx + 4 + sway, 38, 1, 11, "#d4c3a3")
            p(sx + 7 + sway, 38, 1, 11, "#d4c3a3")
            p(sx + 2 + sway, 49, 7, 2, "#b5744a")
            if self.options["pet_cat"]:
                p(sx + 3 + sway, 46, 5, 3, "#806476")

        # 8. Dinner Table & Gathering (#15)
        if ev == "dinner_call":
            tx, ty = self.world_room_anchor("table", "pet")
            p(tx - 6, ty + 3, 14, 2, "#9a6a3f")
            p(tx - 5, ty + 5, 2, 4, "#6e4927")
            p(tx + 5, ty + 5, 2, 4, "#6e4927")
            p(tx - 3, ty + 2, 3, 1, "#fff6dc")
            p(tx + 2, ty + 2, 3, 1, "#fff6dc")
            if age >= 3.0:
                self.world_draw_house_actor(p, "pet", "eat", tx - 3, ty)
                if self.options["buddy_enabled"]:
                    self.world_draw_house_actor(p, "bot", "eat", tx + 4, ty)
                if self.options["pet_cat"]:
                    self.world_draw_house_actor(p, "cat", "eat", tx + 9, ty + 4)
            else:
                self.world_draw_house_actor(p, "pet", "invite", tx - 3, ty)
                if self.options["buddy_enabled"]:
                    bx, by = self.world_room_anchor("kitchen", "bot")
                    self.world_draw_house_actor(p, "bot", "cook", bx, by)
                if self.options["pet_cat"]:
                    cx, cy = self.world_room_anchor("aquarium", "cat")
                    self.world_draw_house_actor(p, "cat", "watch_fish", cx, cy)

        # 9. Living House Independent Actors from life_snapshot (up to 3 simultaneous rooms!)
        if ev not in ("dinner_call", "elevator", "aquarium_clean", "solar_charge"):
            actors = self.world_snap_actors()
            for who, (action, place) in actors.items():
                if place == "desktop":
                    continue
                if who == "pet" and (self.house_mini_bed() or not self.world_pet_in_house()):
                    continue
                if who == "bot" and not self.world_bot_in_house():
                    continue
                if who == "cat" and not self.world_cat_in_house():
                    continue
                ax, ay = self.world_room_anchor(place, who)
                self.world_draw_house_actor(p, who, action, ax, ay)

        # 10. Blackout dim + warm candle glow (#11)
        if ev == "blackout" and not self.world_scene_meta.get("restored"):
            p(14, 26, 14, 11, "#141626")
            if has2:
                p(22, -8, 16, 12, "#141626")
            # Warm candle inside living room
            flicker = int(age * 10) % 2
            p(44, 38, 2, 4, "#fff2cc")
            p(44, 36 - flicker, 2, 2, "#ffbe43")
            p(42, 34, 6, 2, "#ffe89e")

    def world_draw_desktop_badge(self):
        c = self.c
        # Compact clickable badge so user always has direct menu & call-back access
        x0, y0, x1, y1 = CX - 42, BODY_Y + 8, CX + 42, BODY_Y + 30
        c.create_rectangle(x0, y0, x1, y1, fill="#fff6e6", outline="#b57a67", width=2, tags="world_badge")
        c.create_text(CX, (y0 + y1) / 2, text="Evde · Çağır", fill="#4a312c",
                      font=("Segoe UI", 8, "bold"), tags="world_badge")
        if self.extras_focus:
            phase, deadline = self.extras_focus
            mins, secs = divmod(max(0, math.ceil(deadline - time.monotonic())), 60)
            c.create_rectangle(5, BODY_Y - 78, 129, BODY_Y - 58, fill="#524259", outline="")
            c.create_text(67, BODY_Y - 68, text=f"{phase}  {mins:02}:{secs:02}",
                          fill="#fff1da", font=("Segoe UI", 10, "bold"))
        if self.caption_end > self.t:
            self.draw_caption()

    # ---------------- desktop scene drawings for all 22 events ----------------
    def world_back(self):
        ev = self.world_scene
        if not ev:
            return
        c = self.c
        bx, by = self._bx, self._by
        age = self.world_scene_t
        if ev == "dj":
            # Pixel DJ desk behind/front with equalizer bars
            self.block(-10, 1.5, 20, 4.2, "#2f2c42")
            for i in range(7):
                h = 1.0 + abs(math.sin(age * 12 + i * 0.9)) * 3.0
                col = ("#73f0c8", "#ffe066", "#f0718d", "#79a9ed")[i % 4]
                self.block(-8.5 + i * 2.6, 1.4 - h, 1.8, h, col)
        elif ev == "swing" and not self.options["house_enabled"]:
            c.create_line(bx - 52, by - 75, bx - 52, by + 35, fill=WOOD, width=4)
            c.create_line(bx + 52, by - 75, bx + 52, by + 35, fill=WOOD, width=4)
            c.create_line(bx - 56, by - 75, bx + 56, by - 75, fill=WOOD_D, width=5)
        elif ev == "blackout" and not self.world_scene_meta.get("restored"):
            c.create_oval(bx - 62, by - 58, bx + 62, by + 48, fill="#222036", outline="#3c3757", width=2)

    def world_on_body(self):
        ev = self.world_scene
        if ev == "pdf_read":
            # Cute pixel reading glasses
            self.block(-4.4, -1.4, 3.2, 1.8, "#2c344a")
            self.block(-3.9, -1.0, 2.2, 1.0, "#c8e9fa")
            self.block(1.2, -1.4, 3.2, 1.8, "#2c344a")
            self.block(1.7, -1.0, 2.2, 1.0, "#c8e9fa")
            self.block(-1.2, -0.8, 2.4, 0.4, "#2c344a")
        elif ev == "dj":
            # DJ headphones
            self.block(-5.0, -4.1, 10.0, 0.8, "#2c2f42")
            self.block(-5.8, -2.8, 1.5, 2.2, "#73f0c8")
            self.block(4.3, -2.8, 1.5, 2.2, "#73f0c8")

    def world_front(self):
        ev = self.world_scene
        if not ev:
            return
        c = self.c
        bx, by = self._bx, self._by
        unit = max(2, round(P * 0.48))
        age = self.world_scene_t
        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])

        if ev == "hug":
            for side in (-1, 1):
                self.arm(side, -1.2 + math.sin(age * 10) * 0.3)
            if buddy:
                self.ag_draw_buddy(bx + 6.4 * P, by + 2.8 * P, unit, arm_lift=2.0)
            for i in range(3):
                hx = bx + (i - 1) * 26
                hy = by - 58 - (age * 18 + i * 10) % 24
                c.create_text(hx, hy, text="♥", fill="#f0617c", font=("Segoe UI Symbol", 12, "bold"))

        elif ev == "jealous":
            made_up = self.world_scene_meta.get("made_up", False)
            if buddy:
                mx = bx + (8.6 if not made_up else 6.8) * P
                self.ag_draw_buddy(mx, by + 3.0 * P, unit,
                                   eye_color="#ffb765" if not made_up else "#9ef8ff",
                                   arm_lift=2.0 if made_up else 0.0)
                c.create_text(mx, by - 14 * unit, text="♥" if made_up else "Hıh!",
                              fill="#f0617c" if made_up else "#ffb765", font=("Segoe UI", 9, "bold"))
            elif has_cat:
                self.ag_draw_mini_cat(bx + 7.2 * P, by + 3.4 * P, unit * 1.2, sleeping=made_up)
                c.create_text(bx + 8.5 * P, by - 18, text="♥" if made_up else "Hıh!",
                              fill="#f0617c" if made_up else "#ffb765", font=("Segoe UI", 9, "bold"))
            else:
                c.create_text(bx + 5 * P, by - 5 * P, text="♥" if made_up else "Hıh!",
                              fill="#f0617c" if made_up else "#ffb765", font=("Segoe UI", 9, "bold"))

        elif ev == "soup":
            # Thermometer + steaming soup bowl
            self.block(-2.2, 1.0, 4.4, 0.7, "#eef4f8")
            self.block(-2.0, 1.15, 2.2, 0.4, "#e85a5a")
            self.block(5.4, 2.2, 4.4, 2.4, "#e69a6e")
            self.block(5.8, 2.0, 3.6, 0.6, "#f4cf6a")
            for i in range(2):
                self.block(6.6 + i * 1.6, 0.5 - (age * 3 + i) % 1.8, 0.6, 0.8, "#f4f0e8")
            if buddy:
                self.ag_draw_buddy(bx + 10.6 * P, by + 3.0 * P, unit, arm_lift=1.8)

        elif ev == "nightmare":
            # Plays during sleep WITHOUT waking Clawd!
            calmed = age >= 3.2
            cx, cy = bx - 36, by - 56
            c.create_oval(cx - 28, cy - 16, cx + 28, cy + 16,
                          fill="#dce9ff" if calmed else "#3d425c",
                          outline="#738ab8" if calmed else "#686e8f", width=2)
            c.create_text(cx, cy, text="♥" if calmed else "⚡",
                          fill="#f0617c" if calmed else "#ffe066", font=("Segoe UI Symbol", 12, "bold"))
            if has_cat:
                self.ag_draw_mini_cat(bx + 6.4 * P, by + 3.6 * P, unit * 1.25, sleeping=True)
            else:
                self.block(5.6, 2.4, 4.2, 2.6, "#ffe494")
                self.magic_draw_star(*self.tf(7.7 * P, 3.7 * P), P * 0.55)

        elif ev == "art_gift":
            # Original pixel easel painting revealed with ribbon
            self.block(6.4, -3.4, 6.8, 6.4, WOOD_D)
            self.block(6.9, -2.9, 5.8, 5.4, "#fff8e8")
            self.block(7.3, -2.4, 5.0, 2.6, "#8ecbe6")
            self.block(7.3, 0.2, 5.0, 1.8, "#6ab072")
            self.block(8.4, -1.6, 1.2, 1.2, "#ffe066")
            self.block(10.0, 0.4, 1.4, 1.2, CLAY)
            self.block(9.2, -3.8, 1.2, 0.8, "#f0617c")
            if buddy:
                self.ag_draw_buddy(bx - 8.2 * P, by + 3.0 * P, unit, arm_lift=1.6)

        elif ev == "family_photo":
            # Soft golden star shutter + portrait preview frame
            if 0.6 < age < 1.2:
                self.magic_draw_star(bx, by - 46, P * 1.4)
            if buddy:
                self.ag_draw_buddy(bx + 7.4 * P, by + 3.0 * P, unit, arm_lift=1.5)
            if has_cat:
                self.ag_draw_mini_cat(bx - 8.2 * P, by + 3.6 * P, unit * 1.2, sleeping=False)
            c.create_rectangle(bx - 70, by - 58, bx + 70, by + 40, outline="#f4d06f", width=2, dash=(6, 4))

        elif ev == "dream":
            # Adventure dream bubble while sleeping (never wakes Clawd)
            cx, cy = bx - 36, by - 58 + math.sin(age * 2.4) * 3
            for ox, oy, r in ((22, 22, 3), (14, 15, 5)):
                c.create_oval(cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r, fill="#eef5ff", outline="#6c82b5")
            c.create_oval(cx - 38, cy - 20, cx + 38, cy + 20, fill="#eef5ff", outline="#6c82b5", width=2)
            # Pixel mini-rocket & star adventure icon inside dream cloud
            stage = int(age / 2.6) % 2
            if stage == 0:
                c.create_rectangle(cx - 10, cy - 6, cx + 8, cy + 4, fill="#e05d5d", outline="")
                c.create_polygon(cx + 8, cy - 6, cx + 16, cy - 1, cx + 8, cy + 4, fill="#ffe066", outline="")
                c.create_text(cx - 20, cy - 4, text="★", fill="#f4b400", font=("Segoe UI Symbol", 10, "bold"))
            else:
                c.create_rectangle(cx - 14, cy + 2, cx + 14, cy + 8, fill="#7c4e30", outline="")
                c.create_polygon(cx - 2, cy - 12, cx - 2, cy + 2, cx + 12, cy + 2, fill="#fffdf6", outline="#79a9ed")

        elif ev == "fridge":
            food = self.world_scene_meta.get("food", "apple")
            if food == "apple":
                self.block(5.6, 1.4, 2.6, 2.4, "#e04f58")
                self.block(6.6, 0.6, 0.6, 0.9, "#5fa35b")
            elif food == "soup":
                self.block(5.0, 2.0, 4.0, 2.2, "#e69a6e")
                self.block(5.4, 1.8, 3.2, 0.6, "#f4cf6a")
            else:
                self.block(5.8, 1.2, 2.4, 3.0, "#eef7fc")
                self.block(5.8, 2.0, 2.4, 0.8, "#7ab8e0")

        elif ev == "book_added":
            # Floating tiny pixel book + sparkle
            by_f = -6.4 - abs(math.sin(age * 4)) * 1.4
            self.block(-1.8, by_f, 3.6, 2.4, "#5b7db1")
            self.block(-1.3, by_f + 0.3, 2.6, 1.8, "#fffdf6")
            self.magic_draw_star(*self.tf(3.2 * P, (by_f - 0.5) * P), P * 0.65)

        elif ev == "blackout":
            if not self.world_scene_meta.get("restored"):
                # Flickering pixel candle held by Clawd
                self.block(6.0, 1.4, 1.6, 3.4, "#fff2cc")
                fl = int(age * 10) % 2
                self.block(6.2, -0.2 - fl * 0.4, 1.2, 1.6, "#ffbe43")
                self.block(6.4, 0.3, 0.7, 0.8, "#fff8d6")
            else:
                self.magic_draw_star(bx, by - 56, P * 1.1)

        elif ev == "swing" and not self.options["house_enabled"]:
            if has_cat:
                self.ag_draw_mini_cat(bx + 6.0 * P, by + 3.2 * P, unit * 1.15, sleeping=False)

        elif ev == "aquarium_clean" and not self.options["house_enabled"]:
            self.block(5.5, 0.8, 7.2, 4.4, "#466f8b")
            self.block(5.9, 1.2, 6.4, 3.6, "#86cacc")
            if buddy:
                self.ag_draw_buddy(bx + 9.2 * P, by + 2.8 * P, unit * 0.85, eye_color="#59c4d6")

        elif ev == "solar_charge" and not self.options["house_enabled"]:
            self.block(5.6, -2.4, 6.4, 2.8, "#2c4c7a")
            self.block(6.0, -2.0, 5.6, 2.0, "#4980ba")
            if buddy:
                self.ag_draw_buddy(bx + 8.8 * P, by + 3.0 * P, unit, eye_color="#73f0c8", antenna_color="#ffe066")

        elif ev == "dinner_call" and not self.options["house_enabled"]:
            self.block(-5.0, 3.2, 10.0, 1.4, WOOD)
            self.block(-3.2, 2.4, 2.6, 0.8, "#fff6dc")
            self.block(0.8, 2.4, 2.6, 0.8, "#fff6dc")
            if buddy:
                self.ag_draw_buddy(bx + 8.6 * P, by + 3.0 * P, unit)
            if has_cat:
                self.ag_draw_mini_cat(bx - 8.2 * P, by + 3.8 * P, unit * 1.15, sleeping=False)

        elif ev == "elevator" and not self.options["house_enabled"]:
            lift = math.sin(age * 2.0) * 2.5
            self.block(6.5, -3.5 + lift, 5.5, 6.5, "#6c5973")
            self.block(7.2, -2.8 + lift, 4.1, 5.1, "#e5b869")

        elif ev == "plug_in":
            if buddy:
                mx, my = bx + 9.2 * P, by + 3.0 * P
                self.ag_draw_buddy(mx, my, unit, eye_color="#73f0c8", antenna_color="#66d98a")
                c.create_rectangle(mx - 14, my - 17 * unit, mx + 14, my - 14 * unit, fill="#222536", outline="#d8dee9")
                fill_w = int(24 * min(1.0, (age % 2.4) / 2.0))
                c.create_rectangle(mx - 12, my - 16.5 * unit, mx - 12 + fill_w, my - 14.5 * unit, fill="#66d98a", outline="")
            else:
                self.block(6.4, 1.6, 3.2, 2.2, "#66d98a")

        elif ev == "pdf_read":
            # Open PDF page with tiny header, lines, yellow highlighter & note pad
            self.block(-3.6, 1.8, 7.2, 3.6, "#fffdf6")
            self.block(-3.2, 2.1, 2.2, 0.7, "#e05d5d")
            hi = min(2, int(age / 2.0))
            for row in range(3):
                if row <= hi:
                    self.block(-3.1, 3.0 + row * 0.7, 5.9, 0.5, "#fff07c")
                self.block(-3.0, 3.1 + row * 0.7, 5.8, 0.3, "#9ca9bc")
            # Pixel highlighter pen + mini sticky notebook on right
            hx = -2.2 + ((age * 3.5) % 4.6)
            self.block(hx, 2.5 + hi * 0.7, 1.4, 0.5, "#f5d742")
            self.block(hx + 1.2, 2.5 + hi * 0.7, 0.4, 0.5, "#3a3846")
            self.block(5.4, 2.6, 3.2, 2.6, "#ffe9a8")
            self.block(5.8, 3.2, 2.2, 0.3, "#6b5b4f")
            self.block(5.8, 3.9, 1.8, 0.3, "#6b5b4f")

        elif ev == "dj":
            # Turntable platter + floating musical notes
            self.block(-4.2, 2.4, 8.4, 2.2, "#46425e")
            self.block(-2.6, 2.7, 2.2, 1.6, "#1f1d2b")
            self.block(0.8, 2.7, 2.2, 1.6, "#1f1d2b")
            if buddy:
                self.ag_draw_buddy(bx + 9.4 * P, by + 3.0 * P - abs(math.sin(age * 10)) * 5, unit, arm_lift=2.2)
            for i in range(3):
                c.create_text(bx - 30 + i * 32, by - 58 - (age * 20 + i * 12) % 24,
                              text="♪", fill=("#73f0c8", "#ffe066", "#f0718d")[i], font=("Segoe UI", 12, "bold"))

        elif ev == "delivery":
            # Tiny pixel delivery truck driving smoothly across bottom of canvas
            tx = -12 + (age / max(0.1, self.world_scene_dur)) * 24
            self.block(tx - 4, 1.8, 5.6, 3.2, "#e0b36a")  # cargo box
            self.block(tx + 1.6, 2.6, 2.8, 2.4, "#5d92c9")  # cab
            self.block(tx + 2.4, 2.9, 1.4, 1.0, "#c8ecff")  # window
            self.block(tx - 3.0, 4.6, 1.6, 1.3, "#2b2a36")  # rear wheel
            self.block(tx + 2.2, 4.6, 1.6, 1.3, "#2b2a36")  # front wheel

        elif ev == "router":
            fixed = self.world_scene_meta.get("fixed", False)
            self.block(6.2, 3.2, 6.2, 2.4, "#3b4254")
            self.block(7.0, 0.8, 0.5, 2.4, "#67728a")
            self.block(11.0, 0.8, 0.5, 2.4, "#67728a")
            led = "#66d98a" if fixed else ("#e85a5a" if int(age * 6) % 2 else "#5c2a30")
            self.block(7.2, 4.0, 1.0, 0.8, led)
            self.block(9.0, 4.0, 1.0, 0.8, led)
            if buddy:
                self.ag_draw_buddy(bx - 8.4 * P, by + 3.0 * P, unit, arm_lift=1.5)

        elif ev == "recycle":
            # Purely visual pixel recycle bin + paper ball toss
            self.block(7.0, 1.6, 4.6, 4.0, "#639c73")
            self.block(6.6, 1.2, 5.4, 0.7, "#4b7d59")
            p_t = (age * 1.4) % 1.0
            px = 2.0 + 7.2 * p_t
            py = 1.0 - 4.2 * math.sin(math.pi * p_t)
            self.block(px, py, 1.2, 1.2, "#fffdf6")

        elif ev == "screenshot_pose":
            self.arm(-1, -1.6)
            self.arm(1, -1.8)
            self.happy = 1.2
            # Subtle camera viewfinder corner brackets
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                cx0, cy0 = bx + sx * 56, by + sy * 44
                c.create_line(cx0, cy0, cx0 - sx * 14, cy0, fill="#ffe066", width=2)
                c.create_line(cx0, cy0, cx0, cy0 - sy * 14, fill="#ffe066", width=2)

    # ================= Yaşam sistemi (life_) =================
    # Çok hafif yerel karar motoru: Clawd, Mini Codex ve kedi için ihtiyaç/eylem puanlaması,
    # ortak akşam yemeği akışı, 22 ortak olay kodu ve salt okunur bilgisayar sinyalleri.
    # Bu blok çizim yapmaz. Görseller life_snapshot() ve world_play() üzerinden world_ bölümündedir.
    LIFE_EVENTS = ("hug", "jealous", "soup", "nightmare", "art_gift", "family_photo", "dream", "fridge",
                   "book_added", "aquarium_clean", "blackout", "elevator", "swing", "solar_charge",
                   "dinner_call", "plug_in", "pdf_read", "dj", "delivery", "router", "recycle",
                   "screenshot_pose")
    LIFE_ACTIONS = ("idle", "read", "cook", "eat", "sleep", "play", "watch_fish", "charge", "rest",
                    "invite", "walk")
    LIFE_PLACES = ("desktop", "kitchen", "balcony", "aquarium", "bed", "garden", "roof", "table", "living")
    LIFE_COMPUTER = frozenset(("plug_in", "pdf_read", "dj", "delivery", "router", "screenshot_pose"))
    LIFE_QUIET = frozenset(("book_added", "aquarium_clean", "solar_charge", "elevator", "dinner_call"))
    LIFE_SLEEPY = frozenset(("nightmare", "dream"))
    LIFE_BOT_ONLY = frozenset(("soup", "jealous", "art_gift", "aquarium_clean", "solar_charge", "plug_in"))
    LIFE_HOUSE_ONLY = frozenset(("family_photo", "fridge", "book_added", "aquarium_clean", "blackout",
                                 "elevator", "swing", "solar_charge"))
    LIFE_CAT_ONLY = frozenset(("nightmare", "swing"))
    LIFE_COOLDOWN = dict(hug=3 * 3600, jealous=1800, soup=1200, nightmare=6 * 3600, art_gift=3600,
                         family_photo=3600, dream=2700, fridge=2700, book_added=0, aquarium_clean=2 * 86400,
                         blackout=3 * 86400, elevator=900, swing=4 * 3600, solar_charge=3 * 3600,
                         dinner_call=12 * 3600, plug_in=600, pdf_read=1800, dj=600, delivery=600,
                         router=900, recycle=20 * 3600, screenshot_pose=180)
    LIFE_EVENT_TR = dict(hug="Koşup sarılma", jealous="Tatlı kıskançlık", soup="Çorba ve termometre",
                         nightmare="Kâbus ve kedi", art_gift="Piksel resim hediyesi", family_photo="Aile fotoğrafı",
                         dream="Rüya baloncukları", fridge="Buzdolabı", book_added="Kütüphaneye kitap",
                         aquarium_clean="Akvaryum temizliği", blackout="Hayali elektrik kesintisi",
                         elevator="Minik asansör", swing="Bahçede salıncak", solar_charge="Güneş paneliyle şarj",
                         dinner_call="Akşam yemeği çağrısı", plug_in="Fişe takılınca şarj",
                         pdf_read="Gözlükle PDF okuma", dj="DJ sahnesi", delivery="Kargo kamyonu",
                         router="Modem tamiri şakası", recycle="Geri dönüşüm temizliği",
                         screenshot_pose="Ekran görüntüsü pozu")
    LIFE_SIGNALS = (("plug_in", "kesin", "Windows güç durumu: prize takıldı"),
                    ("router", "kesin", "Windows ağ bağlantı ipucu: internet gitti"),
                    ("delivery", "tahmini", "İndirilenler'de yeni yarım dosya (mevcut Mini Codex örneklemesi)"),
                    ("pdf_read", "tahmini", "Önde bir PDF okuyucu var (tarayıcıdaki PDF görülmez)"),
                    ("dj", "tahmini", "Spotify masaüstü uygulamasında parça değişti"),
                    ("screenshot_pose", "tahmini", "Panoya yeni görüntü geldi (içerik okunmaz)"))
    LIFE_ACTION_TR = dict(idle="Takılıyor", read="Kitap okuyor", cook="Yemek yapıyor", eat="Yemek yiyor",
                          sleep="Uyuyor", play="Oynuyor", watch_fish="Balıkları izliyor", charge="Şarj oluyor",
                          rest="Dinleniyor", invite="Birini çağırıyor", walk="Geziniyor")
    LIFE_PLACE_TR = dict(desktop="Masaüstü", kitchen="Mutfak", balcony="Balkon", aquarium="Akvaryum",
                         bed="Yatak", garden="Bahçe", roof="Çatı", table="Sofra", living="Salon")
    LIFE_SAY = dict(
        jealous="Mini Codex biraz kıskandı… Clawd sarılınca hemen barıştılar!",
        soup="Mini Codex çorba ve termometre getirdi: 36,6°. Geçmiş olsun!",
        nightmare="Kötü bir rüya… {cat} yanına kıvrıldı, şimdi rahat.",
        art_gift="Mini Codex'le gizlice bir piksel resim hazırladık. Bu senin için!",
        family_photo="Aile fotoğrafımızı evin duvarına astık!",
        dream="Rüyamda minik bir maceraya çıktım… zzz",
        fridge="Acıktım! Buzdolabında elma, çorba ve süt var. Ev menüsünden seçebilirsin.",
        book_added="Bir Pomodoro daha bitti, kütüphaneye yeni kitap koydum. ({books} kitap)",
        aquarium_clean="Mini Codex dalgıç kıyafetini giydi, akvaryumu temizliyor!",
        blackout="Hayali bir elektrik kesintisi! Mum yaktık… ve ışıklar geri geldi.",
        elevator="Minik asansörle kat değiştiriyoruz. Ding!",
        swing="{cat} ile bahçede salıncakta sallanıyoruz!",
        solar_charge="Mini Codex çatıda güneş paneliyle şarj oluyor.",
        dinner_call="Yemek hazır! Herkes sofraya!",
        plug_in="Fişe takıldın, Mini Codex de hemen şarja geçti.",
        pdf_read="PDF mi okuyoruz? Gözlüklerimi taktım.",
        dj="Yeni parça! Plakları ben çeviriyorum.",
        delivery="İndirme başladı, minik kargo kamyonu yolda!",
        router="İnternet gitti! Modemi tamir ediyormuş gibi yapıyoruz. (Ağa dokunmadık.)",
        recycle="Geri dönüşüm kutusunun yanını topluyormuş gibi yaptım. Dosyalara dokunmadım!",
        screenshot_pose="Çek çek! Poz verdim.")
    LIFE_POSE = dict(
        hug={"pet": ("invite", "desktop"), "bot": ("invite", "desktop"), "cat": ("walk", "desktop")},
        jealous={"bot": ("invite", "desktop")}, soup={"bot": ("invite", "desktop"), "pet": ("rest", "desktop")},
        nightmare={"cat": ("sleep", "bed")}, art_gift={"pet": ("play", "living"), "bot": ("play", "living")},
        family_photo={"pet": ("idle", "living"), "bot": ("idle", "living"), "cat": ("idle", "living")},
        fridge={"pet": ("eat", "kitchen")}, book_added={"pet": ("read", "living")},
        aquarium_clean={"bot": ("watch_fish", "aquarium")},
        blackout={"pet": ("rest", "living"), "bot": ("rest", "living"), "cat": ("rest", "living")},
        swing={"pet": ("play", "garden"), "cat": ("play", "garden")}, solar_charge={"bot": ("charge", "roof")},
        plug_in={"bot": ("charge", "desktop")}, pdf_read={"pet": ("read", "desktop")},
        dj={"bot": ("play", "desktop"), "pet": ("play", "desktop")}, delivery={"pet": ("walk", "desktop")},
        router={"bot": ("walk", "desktop"), "pet": ("walk", "desktop")}, recycle={"pet": ("walk", "desktop")},
        screenshot_pose={"pet": ("idle", "desktop"), "bot": ("idle", "desktop")})
    LIFE_NEEDS = {"pet": {"social": 70.0},
                  "bot": {"charge": 80.0, "energy": 80.0, "social": 70.0, "mood": 75.0},
                  "cat": {"energy": 80.0, "hunger": 25.0, "social": 65.0, "mood": 75.0}}
    # Uyanıkken saniye başına değişim. Clawd'un enerji, açlık ve mutluluğu yalnız beat() içinde azalır.
    LIFE_DRIFT = {"pet": {"social": -.002},
                  "bot": {"charge": -.004, "energy": -.002, "social": -.002, "mood": -.001},
                  "cat": {"energy": -.003, "hunger": .004, "social": -.0025, "mood": -.001}}
    LIFE_EFFECT = {"sleep": {"energy": .03}, "rest": {"energy": .012}, "charge": {"charge": .1},
                   "eat": {"hunger": -.15, "mood": .01}, "play": {"social": .05, "mood": .03, "energy": -.01},
                   "read": {"mood": .02}, "watch_fish": {"mood": .03}, "invite": {"social": .08},
                   "walk": {"mood": .02, "energy": -.008}, "cook": {"energy": -.006, "mood": .01}, "idle": {}}
    LIFE_SPAN = dict(idle=(40, 90), read=(180, 420), cook=(90, 90), eat=(90, 180), sleep=(600, 1500),
                     play=(90, 240), watch_fish=(120, 300), charge=(300, 600), rest=(120, 300),
                     invite=(30, 60), walk=(60, 180))
    LIFE_REST_AFTER = dict(play=240, walk=180, invite=300, watch_fish=180, read=120, eat=600)
    LIFE_FALLBACK = dict(kitchen=("table", "living"), balcony=("garden", "living"), aquarium=("living",),
                         garden=("living",), roof=("living",), bed=("living",), table=("living",))
    LIFE_FOOD = {"apple": ("elma", {"hunger": -15.0, "mood": 4.0}),
                 "soup": ("çorba", {"hunger": -25.0, "mood": 3.0}),
                 "milk": ("süt", {"hunger": -10.0, "mood": 3.0})}
    LIFE_PDF_APPS = frozenset(("acrord32.exe", "acrobat.exe", "sumatrapdf.exe", "foxitpdfreader.exe",
                               "foxitreader.exe", "foxitphantompdf.exe", "pdfxedit.exe", "pdfxcview.exe",
                               "nitropdf.exe", "okular.exe", "pdfgear.exe"))
    LIFE_OFFLINE_CAP = 30.0
    LIFE_OFFLINE_SECONDS = 8 * 3600
    LIFE_DINNER = (18.0, 21.5)

    def life_defaults(self):
        self.options.update(life_enabled=True, life_reactions=True, life_needs={}, life_habits={},
                            life_state={}, life_books=0, life_books_seeded=False, life_photo=[], life_art=0,
                            life_art_mark=0, life_last={}, life_saved_at=0.0, life_dinner_day="")

    def life_init(self):
        self.life_sanitize()
        now = time.time()
        self.life_clock = now
        self.life_next = 0.0
        self.life_think_at = now + 12
        self.life_sense_at = now + 8
        self.life_events_from = now + 45
        self.life_queue = []
        self.life_event = ""
        self.life_event_id = self.life_shown_id = 0
        self.life_event_until = self.life_event_last = self.life_fed_at = 0.0
        self.life_retry = {}
        self.life_recent = {}
        self.life_rest = {}
        self.life_routine = None
        self.life_sig = None
        self.life_dirty = True
        self.life_snap = None
        self.life_welcome_seen = self.cl_welcome_until
        self.life_sneezed = False
        self.life_contact = self.last_contact
        self.life_contacts = []
        self.life_sleep_since = None
        self.life_dreamt = False
        self.life_night = ""
        self.life_signal = {}
        self.life_spotify = (None, -60.0)
        self.life_offline(now)
        if not self.options["life_books_seeded"]:
            # Existing users: the stored Pomodoro history is counted exactly once.
            rounds = sum(v for v in self.options["focus_log"].values() if type(v) is int and v > 0)
            self.options["life_books"] = min(100000, self.options["life_books"] + rounds)
            self.options["life_books_seeded"] = True

    @staticmethod
    def life_number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

    def life_sanitize(self):
        o, number = self.options, self.life_number
        needs = {}
        for actor, base in self.LIFE_NEEDS.items():
            stored = o["life_needs"].get(actor)
            stored = stored if isinstance(stored, dict) else {}
            needs[actor] = {k: float(clamp(stored[k], 0, 100)) if number(stored.get(k)) else v
                            for k, v in base.items()}
        o["life_needs"] = needs
        habits = {}
        for actor in self.LIFE_NEEDS:
            table = o["life_habits"].get(actor)
            if isinstance(table, dict):
                good = {k: float(clamp(v, 0, 1)) for k, v in table.items()
                        if isinstance(k, str) and len(k) <= 24 and number(v)}
                habits[actor] = dict(sorted(good.items(), key=lambda kv: -kv[1])[:24])
        o["life_habits"] = habits
        state = {}
        for actor, row in o["life_state"].items():
            if (actor in self.LIFE_NEEDS and isinstance(row, dict) and row.get("action") in self.LIFE_ACTIONS
                    and row.get("place") in self.LIFE_PLACES and number(row.get("until"))):
                state[actor] = {"action": row["action"], "place": row["place"], "until": float(row["until"]),
                                "why": str(row.get("why", ""))[:90]}
                if row.get("food") is True:
                    state[actor]["food"] = True
        o["life_state"] = state
        for key, top in (("life_books", 100000), ("life_art", 999), ("life_art_mark", 100000)):
            o[key] = int(clamp(o[key], 0, top)) if type(o[key]) is int else 0
        o["life_photo"] = list(dict.fromkeys(m for m in o["life_photo"] if m in ("pet", "bot", "cat")))
        now = time.time()
        o["life_last"] = {k: float(v) for k, v in o["life_last"].items()
                          if k in self.LIFE_EVENTS and number(v) and 0 < v <= now + 60}
        if not number(o["life_saved_at"]) or not 0 <= o["life_saved_at"] <= now + 60:
            o["life_saved_at"] = 0.0

    def life_offline(self, now):
        """Needs change while the app was closed, but only within a hard cap."""
        saved = self.options["life_saved_at"]
        gap = now - saved if saved else 0.0
        if gap > 0:
            span = min(gap, self.LIFE_OFFLINE_SECONDS)
            for actor, drift in self.LIFE_DRIFT.items():
                needs = self.options["life_needs"][actor]
                for key, rate in drift.items():
                    change = clamp(rate * span, -self.LIFE_OFFLINE_CAP, self.LIFE_OFFLINE_CAP)
                    needs[key] = round(clamp(needs[key] + change, 0.0, 100.0), 2)
        self.options["life_saved_at"] = float(now)

    # ---- veri yardımcıları ----
    def life_actor_names(self):
        names = ["pet"]
        if self.options["buddy_enabled"]:
            names.append("bot")
        if self.options["pet_cat"]:
            names.append("cat")
        return names

    def life_actor_name(self, actor):
        if actor == "cat":
            return self.options["pet_cat"] or "Kedi"
        return "Clawd" if actor == "pet" else "Mini Codex"

    def life_need(self, actor, key):
        if actor == "pet" and key in ("energy", "hunger", "mood"):
            return float(self.options["joy" if key == "mood" else key])
        return float(self.options["life_needs"][actor].get(key, 50.0))

    def life_add(self, actor, key, delta):
        if actor == "pet":
            if key == "energy":
                return  # beat() owns Clawd's energy; never change the same need twice
            if key in ("hunger", "mood"):
                name = "joy" if key == "mood" else key
                self.options[name] = clamp(float(self.options[name]) + delta, 0.0, 100.0)
                return
        needs = self.options["life_needs"][actor]
        if key in needs:
            needs[key] = round(clamp(needs[key] + delta, 0.0, 100.0), 3)

    def life_places(self):
        """Available places and their floor. Missing rooms are simply absent."""
        if not self.options["house_enabled"]:
            return {"desktop": 0}
        items = self.options["furnishings"]
        top = 3 if "Çatı katı" in items else 2 if "Üçüncü kat" in items else 1 if "İkinci kat" in items else 0
        places = dict(desktop=0, living=0, table=0, bed=0, aquarium=0, garden=0, roof=top)
        if "Mutfak" in items:
            places["kitchen"] = 2 if "Üçüncü kat" in items else 1 if "İkinci kat" in items else 0
        if "Balkon" in items:
            places["balcony"] = 1
        return places

    def life_where(self, want, places, rainy=False):
        for place in (want, *self.LIFE_FALLBACK.get(want, ()), "desktop"):
            if place in places and not (rainy and place in ("garden", "roof", "balcony")):
                return place
        return "desktop"

    def life_rainy(self):
        return bool(self.rain) or self.ag_weather_kind() in ("rain", "snow", "storm")

    def life_context(self, now):
        local = time.localtime(now)
        hour = local.tm_hour + local.tm_min / 60
        names = self.life_actor_names()
        slot = "gece" if hour < 5 or hour >= 22 else "sabah" if hour < 12 else "öğle" if hour < 17 else "akşam"
        focus = self.extras_focus
        return dict(now=now, hour=hour, slot=slot, night=hour >= 22 or hour < 7, day=8 <= hour < 18,
                    evening=17 <= hour < 22, rainy=self.life_rainy(), focus=bool(focus),
                    working=bool(focus and focus[0] == "Çalışma") or bool(self.activity.listening),
                    places=self.life_places(), traits=self.options.get("cl_traits", {}), names=names,
                    level=self.friend_level())

    def life_mirror(self, actor):
        """When a real scene already decides what a character does, life only reports it."""
        if actor == "pet":
            places = self.life_places()
            if self.state == "sleep":
                place = "bed" if self.house_bed and "bed" in places else "desktop"
                return "sleep", place, "Uyuyor, uykusunu bölmüyoruz"
            if self.extras_focus:
                if self.extras_focus[0] == "Çalışma":
                    return "read", "desktop", "Pomodoro çalışmasında sana eşlik ediyor"
                return "rest", "desktop", "Pomodoro molasında dinleniyor"
            if self.options["cl_trip"]:
                return "walk", "desktop", "Keşifte, çantasıyla geziyor"
            if self.state not in ("idle", "walk", "sit", "act") or self.t < self.manual_end:
                return "play", "desktop", "Seninle ilgileniyor"
            if self.state == "act" and self.act == "laptop":
                return "idle", "desktop", "Sen kod yazarken yanında bekliyor"
            return None
        if actor == "bot" and self.v5_bot:
            return "walk", "desktop", "Masaüstünde kendi işine bakıyor"
        if actor == "cat":
            if self.ag_cat_state == "nap_on_pet":
                return "sleep", "desktop", "Clawd'un üstünde uyuyor"
            if self.ag_cat_is_away() or self.t < self.extras_cat_until:
                return "play", "desktop", "Masaüstünde geziniyor"
        return None

    def life_set(self, actor, action, place, span, why, now, food=False, fast=False):
        state = self.options["life_state"]
        old = state.get(actor)
        row = {"action": action, "place": place, "until": float(now + span), "why": why[:90]}
        if food:
            row["food"] = True
        if fast:
            row["fast"] = True
        state[actor] = row
        if old is None or old["action"] != action or old["place"] != place:
            self.life_dirty = True
            recent = self.life_recent.setdefault(actor, [])
            recent.append(action)
            del recent[:-3]
            if old is not None and old["action"] != action:
                self.life_rest[(actor, old["action"])] = now + self.LIFE_REST_AFTER.get(old["action"], 0)
            if old is not None and actor in ("pet", "bot") and old["place"] != place:
                floors = self.life_places()
                if ("desktop" not in (old["place"], place) and old["place"] in floors and place in floors
                        and floors[old["place"]] != floors[place]):
                    self.life_emit("elevator")
        return row

    def life_habit(self, actor, slot, action):
        table = self.options["life_habits"].setdefault(actor, {})
        key = f"{slot}:{action}"
        table[key] = round(min(1.0, table.get(key, 0.0) + .05), 3)
        if len(table) > 24:
            del table[min(table, key=table.get)]

    # ---- karar motoru ----
    def life_advance(self, now):
        dt = clamp(now - self.life_clock, 0.0, 120.0)
        self.life_clock = now
        if dt <= 0:
            return
        level = self.friend_level()
        state = self.options["life_state"]
        for actor in self.life_actor_names():
            row = state.get(actor, {})
            action = row.get("action", "idle")
            for key, rate in self.LIFE_DRIFT[actor].items():
                if action == "sleep" and key != "hunger":
                    continue
                if key == "social":
                    rate *= max(.5, 1 - .05 * level)
                self.life_add(actor, key, rate * dt)
            for key, rate in self.LIFE_EFFECT.get(action, {}).items():
                if key == "hunger" and actor == "pet" and not row.get("food"):
                    continue
                self.life_add(actor, key, rate * (2.0 if row.get("fast") else 1.0) * dt)
        if time.monotonic() - self.last_contact < 60:
            self.life_add("pet", "social", .05 * dt)

    def life_option(self, actor, action, n, ctx, rows):
        """Score one candidate. Returns (score, reason, place) or None when it does not fit."""
        places, traits = ctx["places"], ctx["traits"]
        trait = lambda name: float(traits.get(name, 0.0)) if self.life_number(traits.get(name, 0.0)) else 0.0
        rainy, working, focus = ctx["rainy"], ctx["working"], ctx["focus"]
        home = len(places) > 1
        if action == "idle":
            return .18, "Acil bir ihtiyacı yok, keyif yapıyor", "desktop" if actor == "pet" else self.life_where("living", places)
        if action in ("cook", "eat") and actor != "cat" or action == "sleep" and actor != "cat":
            return None  # Clawd's sleep is mirrored, meals come from the dinner flow or the fridge
        if action == "charge":
            if actor != "bot":
                return None
            charge = n["charge"]
            score = (100 - charge) / 100 * 1.6 - .1 + (1.0 if charge < 15 else 0)
            place = self.life_where("roof", places, rainy) if ctx["day"] and not rainy else self.life_where("living", places)
            why = f"Şarjı azalmış (%{charge:.0f})" + (", çatıda güneş paneliyle" if place == "roof" else "")
            return score, why, place
        if action == "sleep":
            energy = n["energy"]
            score = (100 - energy) / 100 * 1.1 + (.5 if ctx["night"] else 0) + (.25 if 13 <= ctx["hour"] < 16 else 0)
            why = "Gece oldu, kıvrılıp uyuyor" if ctx["night"] else f"Enerjisi düşük (%{energy:.0f}), kestiriyor"
            return score, why, self.life_where("bed", places)
        if action == "eat":
            hunger = n["hunger"]
            if hunger < 45:
                return None
            place = self.life_where("kitchen", places)
            return hunger / 100 * 1.3 - .3, f"Acıkmış (açlık %{hunger:.0f}), mama kabına gitti", place
        if action == "rest":
            energy = n["energy"]
            score = max(0.0, 70 - energy) / 100 + .1 + (.15 if working else 0)
            why = "Sen çalışırken sessizce dinleniyor" if working else f"Biraz yorgun (enerji %{energy:.0f}), dinleniyor"
            return score, why, self.life_where("living", places)
        if action == "read":
            if actor == "cat":
                return None
            curious = trait("Meraklı")
            score = .25 + curious * .006 + (.15 if ctx["evening"] else 0) + (.3 if working else 0) - (.25 if ctx["night"] else 0)
            if actor == "bot":
                score -= .1
            if working:
                why = "Sen çalışırken sessizce kitap okuyor"
            elif curious >= 10:
                why = "Meraklı kişiliği kitap istiyor"
            elif ctx["evening"]:
                why = "Akşam kitap keyfi yapıyor"
            else:
                why = "Biraz okumak istedi"
            want = "balcony" if actor == "pet" else "living"
            return score, why, self.life_where(want, places, rainy)
        if action == "watch_fish":
            if "aquarium" not in places:
                return None
            score = .2 + (100 - n["mood"]) / 100 * .4 + (.35 if actor == "cat" else 0) + trait("Sakin") * .004
            score += .1 if working else 0
            why = "Balıkları izlemeye bayılıyor" if actor == "cat" else "Balıkları izlemek onu sakinleştiriyor"
            return score, why, "aquarium"
        energy = n["energy"]
        if action == "play":
            if focus and (actor != "pet" and not home):
                return None
            friends = [a for a, row in rows.items() if a != actor and row and row["action"] == "play"]
            score = (100 - n["social"]) / 100 * .6 + (energy - 40) / 100 * .4 + (trait("Oyuncu") * .006 if actor == "pet" else 0)
            score += (.1 if actor == "cat" else 0) - (.35 if working else 0) - (.4 if ctx["night"] else 0) - (1 if focus else 0)
            if friends:
                score += .25
                return score, f"{self.life_actor_name(friends[0])} oynuyor, o da katıldı", rows[friends[0]]["place"]
            place = self.life_where("garden", places, rainy) if ctx["day"] and not rainy else self.life_where("living", places)
            if n["social"] < 50:
                why = "Canı sıkılmış, oyun arıyor"
            elif actor == "pet" and trait("Oyuncu") >= 10:
                why = "Oyuncu kişiliği oyun istiyor"
            else:
                why = "Enerjisi yerinde, oynamak istedi"
            return score, why, place
        if action == "walk":
            if energy <= 45 or (focus and actor != "pet"):
                return None
            score = (energy - 45) / 100 * .5 + .1 + (trait("Cesur") * .004 if actor == "pet" else 0)
            score -= (.3 if rainy else 0) + (.4 if ctx["night"] else 0) + (.3 if working else 0)
            if ctx["day"] and not rainy and home:
                place = "garden"
            else:
                place = "desktop" if actor == "pet" else self.life_where("living", places)
            return score, "Enerjisi yerinde, biraz geziniyor", place
        if action == "invite":
            social = n["social"]
            awake = [a for a, row in rows.items() if a != actor and row and row["action"] not in ("sleep", "charge")]
            if social >= 45 or not awake or (focus and actor != "pet"):
                return None
            target = awake[0]
            score = (45 - social) / 45 * .7 + (trait("Şefkatli") * .004 if actor == "pet" else 0)
            return score, f"Yalnız kalmış, {self.life_actor_name(target)} ile vakit geçirmek istiyor", rows[target]["place"]
        return None

    def life_choose(self, actor, now, ctx):
        rows = {a: self.options["life_state"].get(a) for a in ctx["names"]}
        n = {k: self.life_need(actor, k) for k in ("energy", "hunger", "social", "mood")}
        if actor == "bot":
            n["charge"] = self.life_need("bot", "charge")
        habits = self.options["life_habits"].get(actor, {})
        recent = self.life_recent.get(actor, [])[-2:]
        best = None
        for action in self.LIFE_ACTIONS:
            if now < self.life_rest.get((actor, action), 0):
                continue
            option = self.life_option(actor, action, n, ctx, rows)
            if option is None:
                continue
            score, why, place = option
            score += habits.get(f"{ctx['slot']}:{action}", 0.0) * .3
            score += self.v3_pref_bonus(actor, action)
            if action in recent and action != "idle":
                score -= .3
            score += random.uniform(0, .08)
            if best is None or score > best[0]:
                best = (score, action, place, why)
        if best is None:
            best = (0, "idle", "desktop" if actor == "pet" else self.life_where("living", ctx["places"]), "Biraz soluklanıyor")
        _, action, place, why = best
        low, high = self.LIFE_SPAN[action]
        self.life_set(actor, action, place, random.uniform(low, high), why, now, food=(actor == "cat" and action == "eat"))
        self.life_habit(actor, ctx["slot"], action)
        if actor == "pet" and action == "play" and place == "garden" and "cat" in ctx["names"] and self.life_mirror("cat") is None:
            cat = self.options["life_state"].get("cat")
            if not cat or cat["action"] != "sleep":
                self.life_set("cat", "play", "garden", 120, "Clawd'la bahçede salıncakta", now)
                self.life_emit("swing")
        if actor == "bot" and action == "charge" and place == "roof":
            self.life_emit("solar_charge")
        return action

    def life_think(self, now):
        self.life_advance(now)
        self.options["life_saved_at"] = float(now)
        self.life_dirty = True
        if not self.options["life_enabled"]:
            self.life_routine = None
            return
        ctx = self.life_context(now)
        names = ctx["names"]
        state = self.options["life_state"]
        for gone in [a for a in state if a not in names]:
            del state[gone]
        self.life_step_routine(now, ctx)
        busy = set(self.life_routine["members"]) if self.life_routine else set()
        for actor in names:
            if actor in busy:
                continue
            mirror = self.life_mirror(actor)
            row = state.get(actor)
            if mirror:
                action, place, why = mirror
                if not row or row["action"] != action or row["place"] != place or now >= row["until"]:
                    self.life_set(actor, action, place, 30, why, now)
                continue
            urgent = ((actor == "bot" and self.life_need("bot", "charge") < 10 and row and row["action"] != "charge")
                      or (actor == "cat" and self.life_need("cat", "hunger") > 90 and row and row["action"] != "eat"))
            stale = (not row or now >= row["until"] or row["place"] not in ctx["places"]
                     or (actor == "pet" and row["action"] == "sleep"))
            if stale or urgent:
                self.life_choose(actor, now, ctx)
        self.life_natural(now, ctx)

    def life_step_routine(self, now, ctx):
        """Short shared flow: cooking → calling the others → everyone at the table."""
        names, places = ctx["names"], ctx["places"]
        today = time.strftime("%Y-%m-%d", time.localtime(now))
        routine = self.life_routine
        if routine is None:
            start, end = self.LIFE_DINNER
            if not start <= ctx["hour"] < end or self.options["life_dinner_day"] == today:
                return
            if self.hidden:
                return
            cook = "bot" if "bot" in names else "pet"
            if cook == "pet" and self.life_mirror("pet"):
                return  # Clawd is busy with you; dinner waits
            self.options["life_dinner_day"] = today
            place = self.life_where("kitchen", places)
            why = "Akşam yemeği hazırlıyor" + ("" if place == "kitchen" else f" (mutfak yok, {self.LIFE_PLACE_TR[place].lower()})")
            self.life_routine = {"kind": "dinner", "phase": "prep", "cook": cook, "members": [cook], "until": now + 90}
            self.life_set(cook, "cook", place, 120, why, now)
            return
        cook = routine["cook"]
        if cook not in names:
            self.life_routine = None
            return
        if now < routine["until"]:
            return
        if routine["phase"] == "prep":
            others = [a for a in names if a != cook and not (a == "pet" and self.life_mirror("pet"))
                      and not (a == "cat" and self.life_mirror("cat"))]
            routine.update(phase="call", until=now + 10, members=[cook] + others)
            kitchen = self.options["life_state"].get(cook, {}).get("place", "desktop")
            table = self.life_where("table", places)
            if others:
                self.life_set(cook, "invite", kitchen, 15, "Yemek hazır, herkesi sofraya çağırıyor", now)
                for other in others:
                    self.life_set(other, "walk", table, 15, f"{self.life_actor_name(cook)} çağırdı, sofraya geliyor", now)
                self.life_emit("dinner_call")
            else:
                routine["until"] = now
        elif routine["phase"] == "call":
            routine.update(phase="table", until=now + 150)
            table = self.life_where("table", places)
            for actor in routine["members"]:
                if actor in names:
                    self.life_set(actor, "eat", table, 160, "Birlikte akşam yemeği yiyorlar", now, food=True)
        else:
            for actor in routine["members"]:
                if actor in names:
                    self.life_add(actor, "social", 15.0)
                    row = self.options["life_state"].get(actor)
                    if row:
                        row["until"] = now
            self.life_routine = None

    def life_natural(self, now, ctx):
        """Natural conditions that start the slower life events."""
        names, places, hour = ctx["names"], ctx["places"], ctx["hour"]
        if (self.life_need("pet", "hunger") >= 70 and "kitchen" in places and not self.life_routine
                and not self.life_mirror("pet") and self.life_emit("fridge")):
            hunger = self.life_need("pet", "hunger")
            self.life_set("pet", "eat", "kitchen", 60, f"Acıkmış (açlık %{hunger:.0f}), buzdolabına bakıyor", now)
        if "bot" in names:
            mark = len(self.options["friend_days"]) // 7
            if mark > self.options["life_art_mark"]:
                self.life_emit("art_gift", mark=mark)
            if (9 <= hour < 18 and (self.options["house_fish"] > 0 or self.options["rare_fish"])
                    and not self.life_routine):
                self.life_emit("aquarium_clean")
        members = sorted(names)
        if len(members) >= 2 and ctx["level"] >= 2 and set(members) - set(self.options["life_photo"]):
            self.life_emit("family_photo", members=members)
        if 19 <= hour < 23 and random.random() < .03:
            self.life_emit("blackout")
        if 9 <= hour < 22 and not self.life_mirror("pet") and random.random() < .15:
            idle = idle_seconds() if self.live else getattr(self, "life_idle_test", 0.0)
            if 180 <= idle <= 900:
                self.life_emit("recycle")

    def life_signature(self):
        return (self.state == "sleep", bool(self.extras_focus), self.hidden,
                self.options["house_enabled"], self.options["buddy_enabled"], bool(self.options["pet_cat"]),
                len(self.options["furnishings"]), self.ag_cat_state, self.options["life_enabled"])

    # ---- olaylar ----
    def life_call(self, name, *args, **kwargs):
        """Safely call a world_* method. A missing method means 'not there'."""
        method = getattr(self, name, None)
        if not callable(method):
            return None
        try:
            return method(*args, **kwargs)
        except Exception:
            return False

    def life_emit(self, event, **meta):
        if event not in self.LIFE_EVENTS:
            return False
        o = self.options
        if not o["life_reactions" if event in self.LIFE_COMPUTER else "life_enabled"]:
            return False
        if ((event in self.LIFE_BOT_ONLY and not o["buddy_enabled"])
                or (event in self.LIFE_HOUSE_ONLY and not o["house_enabled"])
                or (event in self.LIFE_CAT_ONLY and not o["pet_cat"])):
            return False
        now = time.time()
        if now - o["life_last"].get(event, 0.0) < self.LIFE_COOLDOWN[event] or now < self.life_retry.get(event, 0.0):
            return False
        if any(item["e"] == event for item in self.life_queue):
            return False
        if len(self.life_queue) >= 6:
            self.life_queue.pop(0)
        ttl = 120 if event in self.LIFE_COMPUTER else 7200 if event == "book_added" else 900
        self.life_queue.append({"e": event, "ttl": now + ttl, "try": 0, "next": now, "meta": meta})
        return True

    def life_gate(self, event, now):
        """'go', 'wait' or 'drop'. Automatic scenes never interrupt you, Pomodoro, games or sleep."""
        o = self.options
        if ((event in self.LIFE_BOT_ONLY and not o["buddy_enabled"])
                or (event in self.LIFE_CAT_ONLY and not o["pet_cat"])):
            return "drop"
        if self.buddy_closing or self.hidden:
            return "wait"
        if event != "hug" and (now < self.life_events_from or now - self.life_event_last < 45):
            return "wait"
        sleepy = event in self.LIFE_SLEEPY
        if sleepy != (self.state == "sleep"):
            return "drop" if sleepy else "wait"
        if self.ag_scene or self.ag_night_phase or self.house_drag or self.extras_drag_cookie or self.magic_star_drag:
            return "wait"
        if self.extras_focus:
            # During Pomodoro only quiet house-only routines may run, never a desktop scene.
            return "go" if event in self.LIFE_QUIET and o["house_enabled"] else "wait"
        if sleepy:
            return "go"
        if not self.on_ground() or self.state not in ("idle", "walk", "sit", "act") or self.t < self.manual_end:
            return "wait"
        if self.state == "act" and self.act not in FREE_ACTS and self.act != "laptop":
            return "wait"
        if self.ag_storm_hiding or self.magic_star or (self.buddy_scene and not (event == "delivery" and self.buddy_scene == "parcel")):
            return "wait"
        if event != "hug":
            if self.t < max(self.cl_welcome_until, self.cl_broom_until, self.cl_sign_until) or self.caption_end > self.t:
                return "wait"
            if time.monotonic() - self.last_contact < 20:
                return "wait"
        return "go"

    def life_deliver(self, item, now):
        event = item["e"]
        if callable(getattr(self, "world_play", None)):
            if self.life_call("world_busy"):
                return "defer"
            self.life_event_id += 1
            if self.life_call("world_play", event, self.life_event_id) is True:
                self.life_accept(item, now, shown=True)
                return "ok"
            return "rejected"
        self.life_event_id += 1
        self.life_accept(item, now, shown=False)
        return "ok"

    def life_tick_events(self, now):
        if self.life_event and now >= self.life_event_until:
            self.life_event = ""
            self.life_dirty = True
        if not self.life_queue:
            return
        keep, delivered = [], False
        for item in self.life_queue:
            if now >= item["ttl"]:
                continue
            if delivered or now < item["next"]:
                keep.append(item)
                continue
            gate = self.life_gate(item["e"], now)
            if gate == "drop":
                continue
            if gate == "wait":
                keep.append(item)
                continue
            result = self.life_deliver(item, now)
            if result == "ok":
                delivered = True
                continue
            if result == "defer":
                item["next"] = now + 5
                keep.append(item)
                continue
            item["try"] += 1  # rejected: no reward, no active event, and only one later retry
            if item["try"] < 2:
                item["next"] = now + 60
                keep.append(item)
            else:
                self.life_retry[item["e"]] = now + 600
        self.life_queue = keep

    def life_accept(self, item, now, shown):
        event, meta, o = item["e"], item["meta"], self.options
        self.life_event, self.life_event_until, self.life_event_last = event, now + 15, now
        self.life_shown_id = self.life_event_id
        o["life_last"][event] = now
        self.life_dirty = True
        if event == "art_gift":
            o["life_art"] = min(999, o["life_art"] + 1)
            o["life_art_mark"] = max(o["life_art_mark"], int(meta.get("mark", 0)))
        elif event == "family_photo":
            o["life_photo"] = [m for m in meta.get("members", []) if m in ("pet", "bot", "cat")]
        elif event == "hug":
            for actor in self.life_actor_names():
                self.life_add(actor, "social", 20.0)
        elif event in ("soup", "swing", "jealous", "dj", "screenshot_pose"):
            self.life_add("pet", "mood", 3.0)
            if self.options["buddy_enabled"]:
                self.life_add("bot", "social", 8.0)
        places = self.life_places()
        names = self.life_actor_names()
        for actor, (action, place) in self.LIFE_POSE.get(event, {}).items():
            if actor not in names or (actor == "pet" and self.life_mirror("pet") and event not in self.LIFE_SLEEPY):
                continue
            if event in ("dj", "router") and actor == "pet" and "bot" in names:
                continue
            fast = event == "plug_in"
            self.life_set(actor, action, self.life_where(place, places), 600 if fast else 20,
                          f"Olay: {self.LIFE_EVENT_TR[event]}", now, fast=fast)
        if event == "delivery" and shown and self.buddy_scene == "parcel":
            self.buddy_scene = ""  # the world shows the truck; avoid a second courier scene
        if not shown:
            self.life_fallback(event)
            self.v3_on_scene_finished(event, manual=False, completed=True)

    def life_fallback(self, event):
        """Without world_play: a short Turkish line or the matching existing reaction."""
        if self.extras_focus or event == "hug":
            return  # stay silent while working; the existing door greeting already shows the hug
        today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
        if event == "dream" and self.options["friend_memory"].get(today):
            return  # the existing dream bubbles already show while sleeping
        if event == "delivery" and self.buddy_scene == "parcel":
            return  # the existing Mini Codex courier scene is already playing
        text = self.LIFE_SAY[event]
        if not self.options["buddy_enabled"]:
            text = text.replace("Modemi tamir ediyormuş gibi yapıyoruz. (Ağa dokunmadık.)",
                                "Modemi tamir ediyormuş gibi yapıyorum. (Ağa dokunmadım.)")
        self.tell(text.format(cat=self.life_actor_name("cat"), books=self.options["life_books"]), 4.5)
        self.say({"dj": "note", "screenshot_pose": "sparkle", "nightmare": "heart", "dream": "zzz",
                  "book_added": "star", "router": "?"}.get(event, "heart"), 2, True)
        if event == "pdf_read" and self.state in ("idle", "sit") and self.on_ground():
            self.start_act("read")
        elif event == "screenshot_pose":
            self.happy, self.wave = 2.0, 1.5

    def life_on_focus_done(self):
        """Called once from extras_record_focus for every completed 25-minute work round."""
        if not hasattr(self, "life_queue"):
            return
        self.options["life_books"] = min(100000, self.options["life_books"] + 1)
        self.life_dirty = True
        self.life_emit("book_added")

    def life_feed(self, food):
        """Fridge choice from the house: apple, soup or milk. True when the food was eaten."""
        item = self.LIFE_FOOD.get(food) if isinstance(food, str) else None
        now = time.time()
        if item is None or now - self.life_fed_at < 8:
            return False
        self.life_fed_at = now
        label, effect = item
        for key, delta in effect.items():
            self.life_add("pet", key, delta)
        if food == "milk" and self.options["pet_cat"]:
            self.life_add("cat", "hunger", -20.0)
            self.life_add("cat", "mood", 5.0)
        if not self.life_mirror("pet"):
            self.life_set("pet", "eat", self.life_where("kitchen", self.life_places()), 60,
                          f"Buzdolabından {label} seçtin", now)
        self.bond(f"Buzdolabından {label} yedi")
        self.v3_learn_pref("pet", "food", food)
        if not callable(getattr(self, "world_play", None)):
            self.tell(f"Mmm, {label}! Teşekkürler.", 3)
        self.life_dirty = True
        return True

    # ---- adım ve gözlemler ----
    def life_step(self, dt):
        if self.t < self.life_next:
            return
        self.life_next = self.t + 1.0
        now = time.time()
        self.life_watch(now)
        if self.live and self.options["life_reactions"] and now >= self.life_sense_at:
            self.life_sense_at = now + 6
            self.life_sense(now)
        signature = self.life_signature()
        if signature != self.life_sig:
            if self.life_sig is not None:
                self.life_think_at = min(self.life_think_at, now)
            self.life_sig = signature
        if now >= self.life_think_at:
            self.life_think_at = now + random.uniform(10, 20)
            self.life_think(now)
        self.life_tick_events(now)

    def life_watch(self, now):
        """Cheap once-a-second checks on state the app already keeps."""
        if self.cl_welcome_until > self.t and self.cl_welcome_until != self.life_welcome_seen:
            self.life_welcome_seen = self.cl_welcome_until
            self.life_emit("hug")
        sneezing = self.state == "act" and self.act == "sneeze"
        if sneezing and not self.life_sneezed:
            self.life_emit("soup")
        self.life_sneezed = sneezing
        if self.last_contact != self.life_contact:
            self.life_contact = self.last_contact
            self.life_contacts = [t for t in self.life_contacts if now - t < 90] + [now]
            if len(self.life_contacts) >= 5 and self.life_emit("jealous"):
                self.life_contacts.clear()
        if self.state != "sleep":
            self.life_sleep_since = None
            return
        if self.life_sleep_since is None:
            self.life_sleep_since, self.life_dreamt = now, False
        asleep = now - self.life_sleep_since
        if asleep >= 90 and not self.life_dreamt:
            self.life_dreamt = True
            self.life_emit("dream")
        local = time.localtime(now)
        if (local.tm_hour >= 22 or local.tm_hour < 7) and asleep >= 240:
            night = self.ag_night_key(local)
            if self.life_night != night:
                self.life_night = night
                if random.Random(night).random() < .35:
                    self.life_emit("nightmare")

    def life_sense(self, now):
        """Low-cost local Windows signals. Nothing here stores titles, files, keys or screen content."""
        signal = self.life_signal
        power = self.life_read_power()
        if power is not None:
            if signal.get("power") == 0 and power == 1:
                self.life_emit("plug_in")
            signal["power"] = power
        level = self.life_read_net()
        if level is not None:
            if level >= 3:
                signal["net_ok"], signal["net_down"] = True, 0
            elif level in (1, 2) and signal.get("net_ok"):
                signal["net_down"] = signal.get("net_down", 0) + 1
                if signal["net_down"] >= 2:
                    signal["net_ok"] = False
                    self.life_emit("router")
        sequence, image = self.life_read_clip()
        if sequence is not None:
            if "clip" in signal and sequence != signal["clip"] and image:
                self.life_emit("screenshot_pose")
            signal["clip"] = sequence
        if self.life_read_app() in self.LIFE_PDF_APPS:
            signal["pdf"] = signal.get("pdf", 0) + 1
            if signal["pdf"] == 2:
                self.life_emit("pdf_read")
        else:
            signal["pdf"] = 0
        if self.playing:
            track = self.life_read_track(now)
            if track is not None:
                if signal.get("track") is not None and track != signal["track"]:
                    self.life_emit("dj")
                signal["track"] = track
        else:
            signal.pop("track", None)
        sample = self.buddy_sample
        parcel = bool(sample and sample[1])
        if parcel and signal.get("parcel") is False:
            self.life_emit("delivery")
        signal["parcel"] = parcel

    def life_read_power(self):
        data = (ctypes.c_ubyte * 12)()
        if not kernel32.GetSystemPowerStatus(data) or data[0] == 255:
            return None
        return int(data[0] == 1)

    def life_read_net(self):
        class Hint(ctypes.Structure):
            _fields_ = [("level", ctypes.c_int), ("cost", ctypes.c_int), ("near", ctypes.c_ubyte),
                        ("over", ctypes.c_ubyte), ("roaming", ctypes.c_ubyte)]
        try:
            hint_fn = ctypes.windll.iphlpapi.GetNetworkConnectivityHint
        except (AttributeError, OSError):
            return None
        hint = Hint()
        if hint_fn(ctypes.byref(hint)) != 0:
            return None
        return int(hint.level)  # Windows' cached NCSI result: no packet is sent

    def life_read_clip(self):
        try:
            sequence = user32.GetClipboardSequenceNumber()
            image = any(user32.IsClipboardFormatAvailable(kind) for kind in (2, 8, 17))
        except (AttributeError, OSError):
            return None, False
        return int(sequence), bool(image)  # the clipboard is never opened or read

    def life_read_app(self):
        try:
            return self.extras_foreground()
        except (OSError, ValueError):
            return ""

    def life_process_name(self, pid):
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = wt.HANDLE
        kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
        process = kernel.OpenProcess(0x1000, False, pid)
        if not process:
            return ""
        try:
            name = ctypes.create_unicode_buffer(512)
            size = wt.DWORD(len(name))
            if kernel.QueryFullProcessImageNameW(process, 0, name, ctypes.byref(size)):
                return Path(name.value).name.lower()
        finally:
            kernel.CloseHandle(process)
        return ""

    def life_read_track(self, now):
        hwnd, found = self.life_spotify
        if hwnd and not user32.IsWindow(wt.HWND(hwnd)):
            hwnd = None
        if not hwnd:
            if now - found < 60:
                return None
            hwnd = self.life_find_spotify()
            self.life_spotify = (hwnd, now)
            if not hwnd:
                return None
        length = user32.GetWindowTextLengthW(wt.HWND(hwnd))
        if not 0 < length <= 512:
            return None
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(wt.HWND(hwnd), buffer, length + 1)
        title = buffer.value
        if " - " not in title or title.startswith("Spotify"):
            return None
        return hash(title)  # only this number stays in memory; the title is never saved

    def life_find_spotify(self):
        found = []
        callback_type = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

        def each(hwnd, _):
            if not hwnd or not user32.IsWindowVisible(hwnd):
                return True
            name = ctypes.create_unicode_buffer(32)
            user32.GetClassNameW(hwnd, name, 32)
            if name.value != "Chrome_WidgetWin_0":
                return True
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if self.life_process_name(pid.value) == "spotify.exe":
                found.append(hwnd)
                return False
            return True

        user32.EnumWindows(callback_type(each), 0)
        return found[0] if found else None

    # ---- ortak arayüz ----
    def life_solar(self):
        row = self.options["life_state"].get("bot")
        if not (self.options["life_enabled"] and self.options["buddy_enabled"] and row
                and row["action"] == "charge" and row["place"] == "roof"):
            return False
        hour = time.localtime(time.time()).tm_hour
        return 8 <= hour < 18 and not self.life_rainy()

    def life_snapshot(self):
        """Small read-only dict for the world drawing. Rebuilt only after a change."""
        if not self.life_dirty and self.life_snap is not None:
            return self.life_snap
        self.life_dirty = False
        enabled = self.options["life_enabled"]
        places = self.life_places()
        actors = {}
        for actor in self.life_actor_names():
            row = self.options["life_state"].get(actor)
            if enabled and row:
                place = row["place"] if row["place"] in places else self.life_where(row["place"], places)
                actors[actor] = {"action": row["action"], "place": place}
            else:
                sleeping = actor == "pet" and self.state == "sleep"
                actors[actor] = {"action": "sleep" if sleeping else "idle",
                                 "place": "desktop" if actor == "pet" else self.life_where("living", places)}
        event = self.life_event if enabled or self.life_event in self.LIFE_COMPUTER else ""
        self.life_snap = {"enabled": enabled, "actors": actors, "event": event, "event_id": self.life_shown_id,
                          "library_books": self.options["life_books"], "solar": self.life_solar(),
                          "photo": list(self.options["life_photo"]), "art": self.options["life_art"]}
        return self.life_snap

    # ---- menü ----
    def life_menu(self, menu):
        panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10), postcommand=lambda: self.life_refresh(panel))
        menu.add_cascade(label="Yaşam durumu", menu=panel)

    def life_set_enabled(self, value):
        self.options["life_enabled"] = bool(value)
        if not value:
            self.life_routine = None
            self.life_queue = [item for item in self.life_queue if item["e"] in self.LIFE_COMPUTER]
            if self.life_event not in self.LIFE_COMPUTER:
                self.life_event = ""
        else:
            self.life_think_at = time.time()
        self.life_dirty = True
        self.save()

    def life_set_reactions(self, value):
        self.options["life_reactions"] = bool(value)
        self.life_signal = {}
        if not value:
            self.life_queue = [item for item in self.life_queue if item["e"] not in self.LIFE_COMPUTER]
            if self.life_event in self.LIFE_COMPUTER:
                self.life_event = ""
        self.life_dirty = True
        self.save()

    def life_refresh(self, panel):
        now = time.time()
        panel.delete(0, "end")
        for child in panel.winfo_children():
            child.destroy()  # old submenus and their Tcl callbacks must not pile up on every open
        enabled = self.options["life_enabled"]
        snap = self.life_snapshot()
        for actor, row in snap["actors"].items():
            label = f"{self.life_actor_name(actor)} · {self.LIFE_ACTION_TR[row['action']]} · {self.LIFE_PLACE_TR[row['place']]}"
            panel.add_command(label=label, state="disabled")
            why = self.options["life_state"].get(actor, {}).get("why") if enabled else "Bağımsız yaşam kapalı"
            panel.add_command(label=f"     Neden: {why or 'Henüz karar vermedi'}", state="disabled")
        needs = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="İhtiyaçlar", menu=needs)
        rows = {"pet": (("Enerji", "energy"), ("Tokluk", "hunger"), ("Mutluluk", "mood"), ("Sosyallik", "social")),
                "bot": (("Şarj", "charge"), ("Enerji", "energy"), ("Sosyallik", "social"), ("Ruh hâli", "mood")),
                "cat": (("Enerji", "energy"), ("Tokluk", "hunger"), ("Sosyallik", "social"), ("Ruh hâli", "mood"))}
        for actor in self.life_actor_names():
            parts = []
            for title, key in rows[actor]:
                value = self.life_need(actor, key)
                parts.append(f"{title} %{100 - value if key == 'hunger' else value:.0f}")
            needs.add_command(label=f"{self.life_actor_name(actor)}: " + " · ".join(parts), state="disabled")
        panel.add_separator()
        for line in (self.v5_project_status(), self.v8_big_status(), *self.v6_status()):
            panel.add_command(label=line, state="disabled")
        panel.add_command(label=f"Kütüphane: {self.options['life_books']} kitap (her 25 dakikalık Pomodoro +1)",
                          state="disabled")
        today = time.strftime("%Y-%m-%d", time.localtime(now))
        if self.life_routine:
            dinner = {"prep": "hazırlanıyor", "call": "çağrı yapılıyor", "table": "sofrada"}[self.life_routine["phase"]]
        else:
            dinner = "bugün yendi" if self.options["life_dinner_day"] == today else "18.00 ile 21.30 arasında"
        panel.add_command(label=f"Akşam yemeği: {dinner}", state="disabled")
        if self.life_event:
            panel.add_command(label=f"Şu anki olay: {self.LIFE_EVENT_TR[self.life_event]}", state="disabled")
        if self.options["life_last"]:
            event = max(self.options["life_last"], key=self.options["life_last"].get)
            minutes = max(0, int(now - self.options["life_last"][event]) // 60)
            panel.add_command(label=f"Son olay: {self.LIFE_EVENT_TR[event]} · {minutes} dk önce", state="disabled")
        self.v3_life_menu_extra(panel)
        signals = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Bilgisayar sinyalleri", menu=signals)
        for event, kind, how in self.LIFE_SIGNALS:
            signals.add_command(label=f"{self.LIFE_EVENT_TR[event]} · {kind} · {how}", state="disabled")
        signals.add_command(label="Gerçek sinyal yoksa Sahneler > Bilgisayar menüsünden önizleyebilirsin", state="disabled")

    # ---------------- v3 behaviors, interactions, home life & EE (v3_) ----------------
    V3_SCENES = (
        "v3_hide_seek", "v3_pillow_fight", "v3_mimic", "v3_paint_duo",
        "v3_cookie_theft", "v3_umbrella_duo", "v3_bday_prep",
        "v4_rocket", "v4_fishing", "v4_concert",
        "v4_snowman", "v4_magic", "v4_tea", "v4_chess", "v5_project",
        "v6_knock", "v6_prank", "v6_sulk", "v6_makeup", "v6_tree", "v6_newyear", "v6_season",
    )
    # code: menu label, favourite name, seconds, life action, first-time memory, opening line,
    #       story beats (second, phase, line). {cat} = the cat's name; a list holds (with, without) variants.
    V4_STORIES = {
        "v4_rocket": ("Mini roket fırlatma", "roket fırlatma", 10.0, "play", "ilk mini roketimizi fırlattık",
                      "Geri sayım başladı!", (
                          (3.2, "launch", "Ateşleme! Kalktı!"),
                          (6.0, "return", "Kapsül paraşütle dönüyor!"),
                          (8.6, "landed", "Yumuşak iniş, görev başarılı!"))),
        "v4_fishing": ("Balık tutma", "balık tutma", 10.5, "rest", "ilk kez balık tuttuk",
                       "Oltayı attım, şimdi sessizlik…", (
                           (2.8, "bite", "Bir şey takıldı!"),
                           (4.2, "boot", "Hay aksi, eski bir çizme."),
                           (6.8, "fish", "Bu sefer gerçek balık!"),
                           (8.4, "end", ("{cat} balığı kapıp kaçtı!", "Seni suya geri bırakıyorum.")))),
        "v4_concert": ("Mini konser", "mini konser", 10.0, "play", "ilk konserimizi verdik",
                       "Bir, iki, üç… müzik!", (
                           (3.2, "chorus", "Nakarat geliyor!"),
                           (7.8, "bow", "Teşekkürler! Harika bir seyirciydin!"))),
        "v4_snowman": ("Kardan adam", "kardan adam yapma", 9.5, "play", "ilk kardan adamımızı yaptık",
                       "Kocaman bir kartopu yuvarlıyorum!", (
                           (2.4, "body", "Gövde tamam, sıra ortasında."),
                           (4.2, "head", "Şimdi de kafası!"),
                           (6.0, "done", "Havuç burun, işte bu kadar!"))),
        "v4_magic": ("Sihirbazlık gösterisi", "sihirbazlık", 10.0, "play", "ilk sihirbazlık gösterimizi yaptık",
                     "Bayanlar baylar, şapkam bomboş!", (
                         (2.4, "wand", "Abra… kadabra!"),
                         (4.2, "poof", ("Şapkadan {cat} çıktı!", "Şapkadan çiçek çıktı!")),
                         (6.6, "vanish", ["Şimdi Mini Codex'i yok ediyorum…", "Şimdi asam yok olacak…"]),
                         (8.4, "tada", "Ta-daa! Alkışlar lütfen!"))),
        "v4_tea": ("Çay ve simit", "çay molası", 9.5, "eat", "ilk çay simit molamızı verdik",
                   "Çay demlendi, buyurun!", (
                       (3.0, "sip", ["Mini Codex çay yerine şarj alıyor.", "Oh, tam kıvamında."]),
                       (6.2, "more", "Simidin yarısı senin."))),
        "v4_chess": ("Satranç", "satranç", 10.5, "play", "ilk satranç maçımızı oynadık",
                     "Beyazlar bende, başlıyorum!", (
                         (2.8, "move", "Hmm… at f3."),
                         (5.4, "check", "Şah!"),
                         (7.8, "end", ("{cat} bütün taşları devirdi!", "Berabere! Rövanş isterim.")))),
        # a line that starts with @ is chosen by v6_says()
        "v6_knock": ("Kedi projeyi devirdi", "projeyi beraber tamir etme", 12.5, "play", "projem ilk kez devrildi",
                     "Şuraya bir parça daha…", (
                         (2.4, "run", ("Dur {cat}, oraya değil!", "Bir rüzgâr mı çıktı?")),
                         (3.8, "crash", "PROJEM!"),
                         (6.4, "help", ["Mini Codex yardıma geldi.", "Tamam. Derin nefes. Baştan."]),
                         (10.2, "fixed", "@kırıldı"))),
        "v6_prank": ("Kutudan çıkan şaka", "şakalaşma", 10.0, "play", "ilk büyük şakayı yedim",
                     "Bu kutu da nereden çıktı?", (
                         (3.0, "boo", "Ödüm koptu!"),
                         (5.4, "laugh", ["Mini Codex gülmekten kısa devre yapacak.", "Kutudan palyaço çıktı."]),
                         (8.0, "end", "@şaka"))),
        "v6_sulk": ("Küslük", "somurtma", 9.5, "rest", "ilk kez küstüm", "@küs", (
                         (3.4, "look", "…bana mı bakıyor?"),
                         (6.4, "turn", "Hıh."))),
        "v6_makeup": ("Barışma", "barışma", 10.0, "play", "ilk kez barıştık", "@gelen", (
                         (3.2, "gift", "@özür"),
                         (6.4, "hug", "Tamam, barıştık."))),
        "v6_tree": ("Yılbaşı ağacı", "ağaç süsleme", 9.0, "play", "yılbaşı ağacını süslemeye başladık",
                    "Ağacın başına!", (
                        (3.2, "add", "@süs"),
                        (6.6, "lights", "Biraz geriden bakayım… güzel."))),
        "v6_newyear": ("Yılbaşı gecesi", "havai fişek izleme", 12.0, "play", "yeni yıla birlikte girdik",
                       "Üç… iki… bir…", (
                           (3.2, "boom", "Mutlu yıllar!"),
                           (8.6, "wish", "Bu yıl da beraberiz."))),
        "v6_season": ("Mevsim keyfi", "mevsimin tadını çıkarma", 10.0, "play", "mevsimin tadını çıkardık",
                      "@mevsim0", ((3.4, "mid", "@mevsim1"), (7.0, "end", "@mevsim2"))),
    }
    V4_CAT_SCENES = ("v4_fishing", "v4_concert", "v4_magic", "v4_chess", "v6_knock", "v6_sulk", "v6_makeup")
    V3_ENG_COSTUMES = ("Baret", "Önlük", "Multimetre", "Lehim gözlüğü")
    V3_DIPLOMAS = (
        (1.0, "Temel Odak Sertifikası"),
        (5.0, "Devre Tasarımı Diploması"),
        (15.0, "Gömülü Sistemler Diploması"),
        (30.0, "Yüksek Mühendislik Diploması"),
    )

    def v3_defaults(self):
        self.options.update(
            v3_pairs={"pet_bot": 0, "pet_cat": 0, "bot_cat": 0},
            v3_pair_day={"date": "", "pet_bot": 0, "pet_cat": 0, "bot_cat": 0},
            v3_prefs={
                "pet": {"food": {}, "toy": {}, "act": {}},
                "bot": {"food": {}, "toy": {}, "act": {}},
                "cat": {"food": {}, "toy": {}, "act": {}},
            },
            v3_learn_enabled=True,
            v3_osc=False,
            v3_work_hours={},
            v3_work_samples=0,
            v3_plan={"date": "", "items": []},
            v3_spontaneous_mem=True,
            v3_dialog_recent=[],
            v3_milestones={},
            v3_pets={"turtle": False, "hamster": False, "bird": False},
            v3_basement=False,
            v3_train=False,
            v3_house_side="right",
            v3_exam_celebrated=[],
            v3_diplomas=[],
            v3_eng_costume="",
            v5_bot_roam=True,
            v5_project={},
            v5_done=[],
            v8_items=[], v8_big={}, v8_news=True, v8_watch=True,
            v7_mouse=True, v7_notes=True, v7_talk=1, v7_habits={}, v7_day={}, v7_note={},
            v12_trust=50.0, v12_trust_day={}, v12_curio={}, v12_pocket=[],
            v6_guests_on=True, v6_guests={}, v6_rel={}, v6_grudge={}, v6_trouble="",
            v6_hours={}, v6_night="", v6_tree={}, v6_ny=0, v6_snow="", v6_season_day="", v6_nature="",
        )

    def v3_init(self):
        self.v3_scene = ""
        self.v3_scene_t = 0.0
        self.v3_scene_dur = 0.0
        self.v3_scene_manual = False
        self.v3_scene_meta = {}
        self.v3_pair_cd = {}
        self.v3_action_log = []
        self.v4_recent = []
        self.v3_last_pose = ""
        self.v3_second_t = 0.0
        self.v3_spont_next = self.t + random.uniform(700, 1200)
        self.v3_work_prep_day = ""
        self.v3_bday_prep_day = ""
        self.v3_bird_until = 0.0
        self.v3_house_issue = ""
        self.v3_visitors = []
        self.v3_visitor_until = 0.0
        self.v3_draw_sig = None
        self.v3_last_geom = None
        self.v3_res_panel = None
        self.v3_sanitize()
        self.v3_ensure_plan()

    def v3_close(self):
        win = getattr(self, "album_win", None)
        if win is not None:
            try:
                win.destroy()
            except tk.TclError:
                pass
            self.album_win = None

    def v3_sanitize(self):
        o = self.options
        pairs = o.get("v3_pairs")
        if not isinstance(pairs, dict):
            pairs = {}
        o["v3_pairs"] = {
            k: clamp(int(pairs.get(k, 0)) if isinstance(pairs.get(k, 0), (int, float)) else 0, 0, 100)
            for k in ("pet_bot", "pet_cat", "bot_cat")
        }
        pday = o.get("v3_pair_day")
        if not isinstance(pday, dict):
            pday = {}
        o["v3_pair_day"] = {
            "date": str(pday.get("date", ""))[:10],
            "pet_bot": clamp(int(pday.get("pet_bot", 0)) if isinstance(pday.get("pet_bot", 0), int) else 0, 0, 10),
            "pet_cat": clamp(int(pday.get("pet_cat", 0)) if isinstance(pday.get("pet_cat", 0), int) else 0, 0, 10),
            "bot_cat": clamp(int(pday.get("bot_cat", 0)) if isinstance(pday.get("bot_cat", 0), int) else 0, 0, 10),
        }
        prefs = o.get("v3_prefs")
        clean_prefs = {}
        for actor in ("pet", "bot", "cat"):
            arow = prefs.get(actor, {}) if isinstance(prefs, dict) else {}
            clean_prefs[actor] = {}
            for cat in ("food", "toy", "act"):
                crow = arow.get(cat, {}) if isinstance(arow, dict) else {}
                items = [(str(k)[:24], clamp(int(v), 0, 50)) for k, v in crow.items()
                         if isinstance(v, (int, float)) and v > 0 and k != "v4_circuit"]
                items.sort(key=lambda kv: kv[1], reverse=True)
                clean_prefs[actor][cat] = dict(items[:8])
        o["v3_prefs"] = clean_prefs
        wh = o.get("v3_work_hours")
        clean_wh = {}
        if isinstance(wh, dict):
            for k, v in list(wh.items())[:24]:
                if str(k).isdigit() and 0 <= int(k) < 24 and isinstance(v, (int, float)) and v > 0:
                    clean_wh[f"{int(k):02d}"] = round(min(50.0, float(v)), 3)
        o["v3_work_hours"] = clean_wh
        o["v3_work_samples"] = max(0, int(o["v3_work_samples"])) if isinstance(o.get("v3_work_samples"), int) else 0
        pets = o.get("v3_pets")
        o["v3_pets"] = {
            k: bool(pets.get(k, False)) if isinstance(pets, dict) else False
            for k in ("turtle", "hamster", "bird")
        }
        if o.get("v3_house_side") not in ("left", "right"):
            o["v3_house_side"] = "right"
        if o.get("v3_eng_costume") not in ("",) + self.V3_ENG_COSTUMES:
            o["v3_eng_costume"] = ""
        if not isinstance(o.get("v3_exam_celebrated"), list):
            o["v3_exam_celebrated"] = []
        del o["v3_exam_celebrated"][:-30]
        if not isinstance(o.get("v3_diplomas"), list):
            o["v3_diplomas"] = []
        del o["v3_diplomas"][:-8]
        if not isinstance(o.get("v3_milestones"), dict):
            o["v3_milestones"] = {}
        if not isinstance(o.get("v3_dialog_recent"), list):
            o["v3_dialog_recent"] = []
        del o["v3_dialog_recent"][:-8]

    # ---- Stage A: Pairwise relationships, favorites, work-habit learning, daily plan, dialogues ----
    def v3_today(self):
        return time.strftime("%Y-%m-%d", time.localtime(time.time()))

    def v3_pair_tier(self, pair):
        score = self.options["v3_pairs"].get(pair, 0)
        if score >= 35:
            return "Sıkı dostlar"
        if score >= 18:
            return "Yakın arkadaş"
        if score >= 6:
            return "İyi anlaşır"
        return "Yeni tanışık"

    def v3_pair_contribute(self, pair, points=1, *, completed=True, manual_preview=False, cancelled=False):
        if not completed or manual_preview or cancelled or points <= 0:
            return False
        if pair not in ("pet_bot", "pet_cat", "bot_cat"):
            return False
        if "bot" in pair and not self.options["buddy_enabled"]:
            return False
        if "cat" in pair and not self.options["pet_cat"]:
            return False
        now = time.time()
        if now < self.v3_pair_cd.get(pair, 0.0):
            return False
        today = self.v3_today()
        pday = self.options["v3_pair_day"]
        if pday.get("date") != today:
            pday.clear()
            pday.update(date=today, pet_bot=0, pet_cat=0, bot_cat=0)
        room = 3 - pday.get(pair, 0)
        if room <= 0:
            return False
        gain = min(int(points), room)
        pday[pair] = pday.get(pair, 0) + gain
        self.options["v3_pairs"][pair] = min(100, self.options["v3_pairs"].get(pair, 0) + gain)
        self.v3_pair_cd[pair] = now + 120.0
        return True

    def v3_learn_pref(self, actor, category, item):
        if actor not in ("pet", "bot", "cat") or category not in ("food", "toy", "act") or not item:
            return
        if actor == "bot" and not self.options["buddy_enabled"]:
            return
        if actor == "cat" and not self.options["pet_cat"]:
            return
        bucket = self.options["v3_prefs"][actor][category]
        key = str(item)[:24]
        bucket[key] = min(50, int(bucket.get(key, 0)) + 1)
        if len(bucket) > 8:
            lowest = min(bucket, key=bucket.get)
            del bucket[lowest]

    def v3_favorite(self, actor, category):
        bucket = self.options["v3_prefs"].get(actor, {}).get(category, {})
        if not bucket:
            return ""
        best = max(bucket, key=bucket.get)
        return best if bucket[best] >= 2 else ""

    V3_ACT_GROUP = {  # finished scene -> the life action it says something about
        "movie": "rest", "camp": "rest", "blanket": "rest", "car": "walk", "elevator": "walk", "cursor_heist": "play",
        "kitchen": "cook", "soup": "eat", "fridge": "eat", "dinner_call": "eat", "swing": "play", "dj": "play",
        "cat_keyboard": "play", "v3_hide_seek": "play", "v3_pillow_fight": "play", "v3_mimic": "play",
        "v3_cookie_theft": "play", "v3_paint_duo": "play", "pdf_read": "read", "book_added": "read",
        "aquarium_clean": "watch_fish", "hug": "invite", "jealous": "invite", "whisper": "invite",
        "charge": "charge", "plug_in": "charge", "solar_charge": "charge",
    }
    V3_LABELS = {
        "apple": "elma", "soup": "çorba", "milk": "süt", "movie": "film gecesi", "camp": "gece kampı",
        "car": "araba gezisi", "kitchen": "yumurta pişirme", "blanket": "battaniye keyfi", "charge": "şarj molası",
        "cursor_heist": "imleç şakası", "cat_keyboard": "klavyedeki kedi", "whisper": "fısıldaşma",
        "v3_hide_seek": "saklambaç", "v3_pillow_fight": "yastık savaşı", "v3_mimic": "taklit oyunu",
        "v3_paint_duo": "birlikte resim", "v3_cookie_theft": "kurabiye kovalamaca",
        "v3_umbrella_duo": "şemsiye paylaşma", "v3_bday_prep": "doğum günü hazırlığı",
    }

    def v3_label(self, code):
        """User-facing Turkish name for a stored preference code."""
        if code in self.V4_STORIES:
            return self.V4_STORIES[code][1]
        if code == "v5_project":
            return "kendi projesiyle uğraşmak"
        name = self.V3_LABELS.get(code) or self.LIFE_EVENT_TR.get(code) or self.LIFE_ACTION_TR.get(code) or code
        return name if name == code else name.lower()

    def v3_pref_bonus(self, actor, action):
        fav = self.v3_favorite(actor, "act")
        if fav and (self.V4_STORIES[fav][3] if fav in self.V4_STORIES else self.V3_ACT_GROUP.get(fav, fav)) == action and random.random() < 0.65:
            return 0.12
        return 0.0

    def v3_record_milestone(self, key, text):
        ms = self.options["v3_milestones"]
        if key in ms:
            return False
        ms[key] = {"d": self.v3_today(), "t": str(text)[:80]}
        self.cl_remember(text)
        return True

    def v3_on_scene_finished(self, kind, manual, completed):
        if not completed:
            return
        # Learn activity preference for real completed scenes
        self.v3_learn_pref("pet", "act", kind)
        if not manual:
            if kind in ("movie", "camp", "car", "dinner_call", "art_gift", "hug", "soup", "dj", "jealous",
                        "v3_hide_seek", "v3_pillow_fight", "v3_mimic", "v3_paint_duo", "v3_umbrella_duo") or kind in self.V4_STORIES:
                self.v3_pair_contribute("pet_bot", 1, completed=True, manual_preview=False)
            if kind in ("movie", "swing", "nightmare", "dinner_call", "cat_keyboard", "v3_cookie_theft") or kind in self.V4_CAT_SCENES:
                self.v3_pair_contribute("pet_cat", 1, completed=True, manual_preview=False)
                self.v3_pair_contribute("bot_cat", 1, completed=True, manual_preview=False)
        # Real first-time milestones (never invented)
        if kind == "dinner_call":
            self.v3_record_milestone("first_meal", "ilk kez birlikte akşam yemeği yedik")
        elif kind == "swing":
            self.v3_record_milestone("first_swing", "ilk kez bahçede salıncakta sallandık")
        elif kind == "camp":
            self.v3_record_milestone("first_camp", "ilk kez gece kampı kurduk")
        elif kind == "v3_paint_duo":
            self.v3_record_milestone("first_paint", "ilk kez aynı tuvale birlikte resim yaptık")
        elif kind in self.V4_STORIES:
            self.v3_record_milestone("first_" + kind, self.V4_STORIES[kind][4])

    def v3_on_focus_done(self):
        # 1. Work-habit learning (completed focus round + local hour only)
        if self.options["v3_learn_enabled"]:
            hour = f"{time.localtime(time.time()).tm_hour:02d}"
            wh = self.options["v3_work_hours"]
            for k in list(wh):
                wh[k] = round(wh[k] * 0.94, 3)
                if wh[k] < 0.15:
                    del wh[k]
            wh[hour] = round(min(50.0, wh.get(hour, 0.0) + 1.0), 3)
            self.options["v3_work_samples"] += 1
        # 2. Collectible diplomas from total completed focus hours
        total_rounds = sum(v for v in self.options["focus_log"].values() if type(v) is int and v > 0)
        hours = total_rounds * (self.POMODORO_WORK_SECONDS / 3600.0)
        earned = self.options["v3_diplomas"]
        for req_h, title in self.V3_DIPLOMAS:
            if hours >= req_h and title not in earned:
                earned.append(title)
                self.cl_remember(f"{title} kazandık")
                self.v7_tell(f"Yeni diploma kazanıldı: {title}!", 4.5)

    def v3_learned_peak_hour(self):
        if not self.options["v3_learn_enabled"] or self.options["v3_work_samples"] < 4:
            return None
        wh = self.options["v3_work_hours"]
        if not wh:
            return None
        best = max(wh, key=wh.get)
        return int(best) if wh[best] >= 2.0 else None

    def v3_set_learning(self, enabled):
        self.options["v3_learn_enabled"] = bool(enabled)
        self.save()

    def v3_reset_learned(self):
        self.options["v3_work_hours"] = {}
        self.options["v3_work_samples"] = 0
        self.options["v3_prefs"] = {
            "pet": {"food": {}, "toy": {}, "act": {}},
            "bot": {"food": {}, "toy": {}, "act": {}},
            "cat": {"food": {}, "toy": {}, "act": {}},
        }
        self.save()
        self.tell("Öğrenilmiş saat ve favori istatistikleri sıfırlandı.", 3.5)

    def v3_ensure_plan(self, now=None, force=False):
        now = time.time() if now is None else now
        today = time.strftime("%Y-%m-%d", time.localtime(now))
        plan = self.options.get("v3_plan")
        rainy = self.life_rainy() or self.ag_weather_kind() in ("rain", "storm")
        energy = self.life_need("pet", "energy") if hasattr(self, "life_need") else self.options.get("energy", 80.0)
        places = self.life_places() if hasattr(self, "life_places") else set()
        sig = (today, rainy, energy < 40, "kitchen" in places, "balcony" in places,
               self.options["buddy_enabled"], bool(self.options["pet_cat"]))
        if not force and isinstance(plan, dict) and plan.get("date") == today and plan.get("sig") == list(sig):
            return plan["items"]
        items = []
        fav_food = self.v3_favorite("pet", "food")
        food_tr = {"apple": "elma", "soup": "çorba", "milk": "süt"}.get(fav_food, "kahvaltı")
        if "kitchen" in places:
            items.append({"slot": "Sabah", "what": f"Mutfakta {food_tr}", "why": "Mutfak açık ve güne enerji toplamak için"})
        else:
            items.append({"slot": "Sabah", "what": "Kahve ve masa hazırlığı", "why": "Sakin başlangıç için"})
        if rainy:
            items.append({"slot": "Öğle", "what": "İçeride kitap ve resim", "why": "Dışarıda yağmur var"})
        elif energy < 40:
            items.append({"slot": "Öğle", "what": "Kısa şekerleme", "why": "Enerji düşük"})
        elif "balcony" in places:
            items.append({"slot": "Öğle", "what": "Balkonda mola", "why": "Hava açık ve balkon hazır"})
        else:
            items.append({"slot": "Öğle", "what": "Oyun ve kısa yürüyüş", "why": "Enerji yerinde"})
        if self.options["buddy_enabled"] and self.options["pet_cat"]:
            items.append({"slot": "Akşam", "what": "Hep birlikte sofra ve sohbet", "why": "Üçlü ekip evde"})
        elif self.options["buddy_enabled"]:
            items.append({"slot": "Akşam", "what": "Mini Codex ile akşam molası", "why": "İkili sohbet zamanı"})
        else:
            items.append({"slot": "Akşam", "what": "Sakin okuma ve uyku rutini", "why": "Günü huzurla kapatmak için"})
        self.options["v3_plan"] = {"date": today, "sig": list(sig), "items": items[:4]}
        return items[:4]

    def v3_pick_dialogue(self, manual=False):
        buddy = self.options["buddy_enabled"]
        candidates = []
        # 1. Real milestones ONLY (never invent unrecorded memories)
        ms = self.options["v3_milestones"]
        if "first_meal" in ms:
            candidates.append(("ms_meal", "İlk birlikte yemeğimizi hatırlıyor musun?", "Evet, masa sıcacıktı!"))
        if "first_swing" in ms:
            candidates.append(("ms_swing", "Bahçedeki ilk salıncak turumuz çok keyifliydi.", "Bir daha sallanalım!"))
        if "first_repair" in ms:
            candidates.append(("ms_repair", "İlk tamirimizi hâlâ unutmadım.", "Vidayı tam kıvamında sıktık!"))
        if "first_camp" in ms:
            candidates.append(("ms_camp", "İlk kamp ateşinde marshmallow şahaneydi.", "Yıldızlar da çok parlaktı!"))
        # 2. Daily plan & mood & relationship tier
        plan = self.v3_ensure_plan()
        if plan:
            p0 = plan[0]
            candidates.append(("plan_0", f"Bugünün planı: {p0['what'].lower()}.", f"Harika, {p0['why'].lower()}!"))
        tier = self.v3_pair_tier("pet_bot")
        if self.options["v3_pairs"].get("pet_bot", 0) >= 6:
            candidates.append(("tier_pb", f"Seninle artık {tier.lower()} olduk.", "Aynı masada kod yazmak çok güzel!"))
        fav_act = self.v3_favorite("pet", "act")
        if fav_act:
            candidates.append(("fav_act", f"Bu aralar en çok {self.v3_label(fav_act)} hoşuma gidiyor.", "Bence de çok yakışıyor!"))
        if self.options["pet_cat"]:
            cat = self.options["pet_cat"]
            candidates.append(("cat_talk", f"{cat} bugün çok keyifli görünüyor.", "Akvaryumu izlemeye bayılıyor."))
        candidates.append(("calm_1", "Bugün tempo gayet güzel gidiyor.", "Arada kısa mola vermeyi unutmayalım."))
        recent = self.options["v3_dialog_recent"]
        fresh = [c for c in candidates if c[0] not in recent[-4:]] or candidates
        key, line1, line2 = random.choice(fresh)
        recent.append(key)
        del recent[:-8]
        text = f"Clawd: {line1}\nMini Codex: {line2}" if buddy else f"Clawd: {line1}"
        self.tell(text, 5.5)
        return text

    def v3_draw_caption(self):
        if self.caption_end <= self.t or not self.caption:
            return
        wl, wt, wr, wb = self.area
        max_w = min(228, max(120, wr - wl - 24))
        c = self.c
        tmp_x = clamp(CX, wl - self.x + max_w / 2 + 12, wr - self.x - max_w / 2 - 12)
        tmp_x = clamp(tmp_x, max_w / 2 + 8, W - max_w / 2 - 8)
        # Avoid overlapping Pomodoro/sticky top bar (BODY_Y - 78..-58) and doorstep badge (BODY_Y + 8..30)
        has_top_bar = bool(self.extras_focus)
        y = BODY_Y - (106 if has_top_bar else 12 * P)
        text = c.create_text(tmp_x, y, text=self.caption, font=("Segoe UI", -12, "bold"),
                             fill="#3A2921", width=max_w, justify="center")
        left, top, right, bottom = c.bbox(text)
        # Keep box completely inside screen work_area vertical & horizontal bounds
        dx = 0.0
        if self.x + left - 10 < wl + 4:
            dx = (wl + 4) - (self.x + left - 10)
        elif self.x + right + 10 > wr - 4:
            dx = (wr - 4) - (self.x + right + 10)
        dy = 0.0
        if self.y + top - 6 < wt + 4:
            # Place below character/badge instead of clipping off screen top
            below_y = BODY_Y + (52 if self.world_pet_in_house() else FEET + 24)
            dy = below_y - top
        if self.y + bottom + dy + 6 > wb - 4:
            dy -= (self.y + bottom + dy + 6) - (wb - 4)
        if dx or dy:
            c.move(text, dx, dy)
            left, top, right, bottom = c.bbox(text)
        shape = c.create_rectangle(left - 9, top - 5, right + 9, bottom + 5,
                                   fill="#FFF7E9", outline="#D99979", width=2)
        c.tag_lower(shape, text)

    # ---- Stage B: 7 New Character Interaction Scenes ----
    def v3_hides_desktop_buddy(self):
        return self.v3_scene in ("v3_hide_seek", "v3_pillow_fight", "v3_mimic", "v3_paint_duo", "v3_umbrella_duo", "v3_bday_prep") or self.v3_scene in self.V4_STORIES or self.v3_scene == "v5_project"

    def v3_cat_override(self):
        return self.v3_scene == "v3_cookie_theft" or self.v3_scene in self.V4_CAT_SCENES

    def v3_on_user_action(self):
        if self.v3_scene and not self.v3_scene_manual:
            self.v3_end_scene(completed=False)

    def v3_end_scene(self, completed=False):
        was = self.v3_scene
        was_manual = self.v3_scene_manual
        self.v3_scene = ""
        self.v3_scene_t = 0.0
        self.v3_scene_dur = 0.0
        self.v3_scene_manual = False
        self.v3_scene_meta = {}
        if was_manual and self.manual_end > self.t:
            self.manual_end = self.t
        if was:
            self.v3_on_scene_finished(was, was_manual, completed=completed)
            self.v6_after(was, was_manual, completed)
            self.extras_repaint_home()

    def v3_days_until_birthday(self, now=None):
        bday = self.options.get("birthday", "")
        if not bday or len(bday) != 5 or bday[2] != "-":
            return None
        try:
            mm, dd = int(bday[:2]), int(bday[3:])
            now_s = time.localtime(time.time() if now is None else now)
            today = date(now_s.tm_year, now_s.tm_mon, now_s.tm_mday)
            target = date(today.year, mm, dd)
            if target < today:
                target = date(today.year + 1, mm, dd)
            return (target - today).days
        except ValueError:
            return None

    def v3_play(self, scene, manual=False) -> bool:
        if scene not in self.V3_SCENES:
            return False
        if self.buddy_closing or self.state == "held":
            return False
        # Birthday secret prep NEVER asks for a date or runs if birthday is unset
        if scene == "v3_bday_prep" and not self.options.get("birthday"):
            if manual:
                self.tell("Doğum günü ayarlı değil — gizli hazırlık kapalı.", 3.0)
            return False
        if not manual:
            if self.world_busy() or self.extras_focus or self.state not in ("idle", "sit"):
                return False
        else:
            if self.world_scene:
                self.world_end_scene()
            if self.ag_scene:
                self.ag_end_scene()
            if self.v3_scene:
                self.v3_end_scene(completed=False)
        if not self.on_ground():
            return False
        if scene in ("v6_sulk", "v6_makeup") and not (self.options["buddy_enabled"] or self.options["pet_cat"]):
            if manual:
                self.tell("Küsecek kimsem yok ki.", 2.4)
            return False
        if self.perch:
            self.leave_perch()
            self.y = self.ground
        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])
        durs = {
            "v3_hide_seek": 7.5, "v3_pillow_fight": 7.0, "v3_mimic": 7.0,
            "v3_paint_duo": 8.0, "v3_cookie_theft": 7.5, "v3_umbrella_duo": 7.5,
            "v3_bday_prep": 7.0,
        }
        caps = {
            "v3_hide_seek": "Saklambaç! 1… 2… 3… geliyorum!",
            "v3_pillow_fight": "Yastık savaşı başladı!" if buddy else "Yumuşacık yastık keyfi!",
            "v3_mimic": "Mini Codex hareketlerimi taklit ediyor!" if buddy else "Kendi hareketimi deniyorum!",
            "v3_paint_duo": "Aynı tuvale birlikte resim yapıyoruz!" if buddy else "Yeni bir tablo çiziyorum!",
            "v3_cookie_theft": f"{self.options['pet_cat']} kurabiyeyi kaptı kaçıyor!" if has_cat else "Kurabiye yuvarlandı, yakalıyorum!",
            "v3_umbrella_duo": "Yağmurda şemsiyeyi paylaşıyoruz!" if buddy else "Yağmurda şemsiyemi açtım!",
            "v3_bday_prep": "Şşş… doğum günü için gizli hazırlık!",
        }
        if scene == "v5_project":
            caps[scene] = self.v7_opening()
            durs[scene] = 12.0 if self.v7_turn == "fail" else 10.0
        durs.update({code: row[2] for code, row in self.V4_STORIES.items()})
        caps.update({code: row[5] for code, row in self.V4_STORIES.items()})
        if (scene == "v3_cookie_theft" or scene in self.V4_CAT_SCENES) and self.ag_cat_state != "home":
            self.ag_cat_return_home()
        self.v3_scene = scene
        self.v3_scene_t = 0.0
        self.v3_scene_dur = durs[scene]
        self.v3_scene_manual = bool(manual)
        self.v4_recent = (self.v4_recent + [scene])[-4:]
        self.v3_scene_meta = {
            "beat": 0,
            "phase": "start",
            "log": list(self.v3_action_log[-4:]) or ["wave", "hop", "sit"],
        }
        self.state, self.act, self.following, self.timer = "idle", None, None, self.v3_scene_dur
        if manual:
            self.manual_end = max(self.manual_end, self.t + self.v3_scene_dur)
        self.v6_cast = self.v6_who() or ("bot" if buddy else "cat")
        self.tell(self.v4_line(caps[scene]), 3.0)
        self.extras_repaint_home()
        return True

    def v3_step(self, dt):
        # Record short bounded pose log for delayed mimic (NO keystrokes/screen)
        pose = self.act if (self.state == "act" and self.act) else self.state
        if pose != self.v3_last_pose and pose in ("walk", "sit", "fly", "dance", "coffee", "read", "idle"):
            self.v3_last_pose = pose
            self.v3_action_log.append(pose)
            del self.v3_action_log[:-6]

        # Active v3 scene step
        if self.v3_scene:
            if self.state == "held" or (not self.v3_scene_manual and (self.extras_focus)):
                self.v3_end_scene(completed=False)
            else:
                self.v3_scene_t += dt
                sc, age = self.v3_scene, self.v3_scene_t
                if sc == "v3_hide_seek" and age >= 3.6 and self.v3_scene_meta.get("phase") == "start":
                    self.v3_scene_meta["phase"] = "found"
                    self.happy = 2.0
                    self.say("!", 1.4, True)
                    self.tell("Sobe! Seni buldum!", 2.5)
                elif sc == "v3_pillow_fight" and age >= 4.2 and self.v3_scene_meta.get("phase") == "start":
                    self.v3_scene_meta["phase"] = "truce"
                    self.happy = 2.0
                    self.say("heart", 1.8, True)
                    self.tell("Tüyler uçuştu, ateşkes!", 2.4)
                elif sc == "v3_paint_duo" and age >= 5.2 and self.v3_scene_meta.get("phase") == "start":
                    self.v3_scene_meta["phase"] = "done"
                    self.happy = 2.0
                    self.tell("Tablomuz harika oldu!", 2.4)
                elif sc == "v3_cookie_theft":
                    if age < 4.5:
                        self.x = clamp(self.x + 95 * dt, self.xmin, self.xmax)
                    elif self.v3_scene_meta.get("phase") == "start":
                        self.v3_scene_meta["phase"] = "share"
                        self.happy = 1.8
                        self.tell("Tamam, kurabiyeyi paylaşalım!", 2.5)
                elif sc in self.V4_STORIES:
                    self.v4_step(sc, age, dt)
                elif sc == "v5_project":
                    self.v5_project_step(age, dt)
                if self.v3_scene_t >= self.v3_scene_dur:
                    self.v3_end_scene(completed=True)

        # Once-per-second lightweight periodic checks
        if self.t < self.v3_second_t:
            return
        self.v3_second_t = self.t + 1.0
        now = time.time()
        local = time.localtime(now)
        today = time.strftime("%Y-%m-%d", local)
        self.v3_ensure_plan(now)

        # Post-exam one-time celebration (Stage D)
        self.v3_check_exam_celebration(today)

        # Clear expired visitors
        if self.v3_visitors and self.t >= self.v3_visitor_until:
            self.v3_visitors = []
            self.extras_repaint_home()

        if self.world_busy() or self.extras_focus or self.state not in ("idle", "sit"):
            return

        # Learned work-hour optional coffee & desk prep (NEVER starts Pomodoro)
        peak = self.v3_learned_peak_hour()
        if peak is not None and local.tm_hour == peak and self.v3_work_prep_day != today:
            self.v3_work_prep_day = today
            self.extras_study_until = max(self.extras_study_until, self.t + 10.0)
            self.say("coffee", 2.5, True)
            self.tell("Alışık olduğun çalışma saati, masanı ve kahveni hazırladım!", 4.5)
            return

        # Secret birthday prep 1-3 days before set birthday (NEVER asks if unset)
        days_bday = self.v3_days_until_birthday(now)
        if days_bday is not None and 1 <= days_bday <= 3 and self.v3_bday_prep_day != today:
            self.v3_bday_prep_day = today
            if self.v3_play("v3_bday_prep", manual=False):
                return

        # Rare spontaneous memory/plan dialogue (toggleable)
        if self.options["v3_spontaneous_mem"] and self.t >= self.v3_spont_next and self.caption_end <= self.t:
            self.v3_spont_next = self.t + random.uniform(900, 1500)
            self.v3_pick_dialogue(manual=False)

    def v3_check_exam_celebration(self, today_str):
        exams = self.options.get("exams", [])
        if not exams:
            return False
        try:
            today = date.fromisoformat(today_str)
        except ValueError:
            return False
        celebrated = self.options["v3_exam_celebrated"]
        for raw in exams:
            if raw in celebrated:
                continue
            try:
                ex_day = date.fromisoformat(raw)
            except ValueError:
                continue
            gap = (today - ex_day).days
            if 1 <= gap <= 3:
                celebrated.append(raw)
                del celebrated[:-30]
                self.save()
                if self.on_ground() and not self.world_busy() and not self.extras_focus:
                    self.happy = 3.0
                    self.say("star", 2.5, True)
                    self.v7_tell(f"{raw} sınavını atlattın, tebrikler {AD}!", 5.0)
                    for _ in range(18):
                        self.add_particle(0, -P * 2, random.uniform(-120, 120),
                                          random.uniform(-280, -120), "paper" + str(random.randrange(5)),
                                          random.uniform(0.8, 1.4), 520)
                return True
        return False

    # ---- Stage C: Home life, optional house pets, secret basement, toy train, maintenance ----
    def v3_house_bottom_pad(self):
        return 34 if self.options.get("v3_basement") else 0

    def v3_toggle_basement(self):
        self.options["v3_basement"] = not self.options["v3_basement"]
        self.extras_repaint_home()
        self.save()
        self.tell("Gizli bodrum açıldı!" if self.options["v3_basement"] else "Gizli bodrum kapatıldı.", 2.6)

    def v3_toggle_train(self):
        self.options["v3_train"] = not self.options["v3_train"]
        self.extras_repaint_home()
        self.save()

    def v3_toggle_pet(self, kind):
        if kind in self.options["v3_pets"]:
            self.options["v3_pets"][kind] = not self.options["v3_pets"][kind]
            self.extras_repaint_home()
            self.save()

    def v3_set_house_side(self, side):
        if side in ("left", "right"):
            self.options["v3_house_side"] = side
            self.house_geometry = None
            self.house_check = 0.0
            self.extras_repaint_home()
            self.save()

    def v3_trigger_bird(self):
        self.v3_bird_until = self.t + 6.5
        self.tell("Postacı kuş mektup getirdi!", 3.0)
        self.extras_repaint_home()

    def v3_trigger_issue(self, kind="faucet"):
        self.v3_house_issue = kind if kind in ("faucet", "bulb") else "faucet"
        msg = "Mutfak musluğu damlıyor! Tıklayıp sıkabilirsin." if self.v3_house_issue == "faucet" else "Ampul titriyor! Tıklayıp değiştirebilirsin."
        self.tell(msg, 3.2)
        self.extras_repaint_home()

    def v3_summon_visitor(self):
        pool = ("Kirpi", "Kurbağa", "Baykuş")
        pick = random.choice([g for g in pool if g not in self.v3_visitors] or list(pool))
        self.v3_visitors = (self.v3_visitors + [pick])[-2:]  # bounded max 2 concurrent visitors
        self.v3_visitor_until = self.t + 16.0
        self.tell(f"Kapıya minik bir {pick.lower()} misafir geldi!", 3.0)
        self.extras_repaint_home()

    def v3_issue_box(self):
        items = self.options["furnishings"]
        if self.v3_house_issue == "faucet":
            if "Üçüncü kat" in items and "Mutfak" in items:
                return (37, -33, 45, -24)
            return (10, 38, 18, 45)
        if self.v3_house_issue == "bulb":
            return (36, 19, 44, 26)
        return None

    def v3_house_click(self, cx, cy):
        hx, hy = cx / 2.0, cy / 2.0
        box = self.v3_issue_box()
        if box is not None and box[0] <= hx <= box[2] and box[1] <= hy <= box[3]:
            fixed = self.v3_house_issue
            self.v3_house_issue = ""
            self.v3_record_milestone("first_repair", "ilk kez birlikte tamir yaptık")
            self.v3_pair_contribute("pet_bot", 1, completed=True)
            self.tell("Musluğu sıktım, artık damlamıyor!" if fixed == "faucet" else "Yeni ampulü taktım, pırıl pırıl!", 3.0)
            self.extras_repaint_home()
            return True
        return False

    def v3_house_signature(self):
        pets = self.options["v3_pets"]
        animated = (
            self.options["v3_train"]
            or self.t < self.v3_bird_until
            or bool(self.v3_house_issue)
            or bool(self.v3_visitors)
            or any(pets.values())
        )
        return (
            animated,
            self.options["v3_basement"],
            self.options["v3_train"],
            self.options["v3_house_side"],
            self.v3_house_issue,
            tuple(self.v3_visitors),
            tuple(sorted(pets.items())),
            self.t < self.v3_bird_until,
        )

    def v3_house_draw(self, p):
        items = self.options["furnishings"]
        clock = time.localtime()
        mon = clock.tm_mon
        # 1. Seasonal accents harmonized with existing extras_house_draw
        if mon in (12, 1, 2):
            # Cozy winter wreath on ground wall
            p(30, 26, 4, 4, "#3f7d4e")
            p(31, 27, 2, 2, "#f1ceab")
            p(31, 26, 2, 1, "#d94b5b")
        elif mon in (3, 4, 5):
            # Spring pastel bunting under eaves
            for i in range(6):
                p(12 + i * 10, 20, 3, 2, ("#f5a9bc", "#ffe48f", "#9be0c8")[i % 3])
        elif mon in (6, 7, 8):
            # Striped summer awning above ground window
            for i in range(8):
                p(13 + i * 2, 24, 2, 2, "#e06d6d" if i % 2 == 0 else "#fff6e5")
        else:
            # Autumn mini pumpkin & warm porch lantern
            p(70, 52, 4, 3, "#e67e35")
            p(71, 51, 2, 1, "#4f7d44")

        # 2. Balcony clothesline (clear of telescope x=69..82, y=-4..2 and focus flower x=77, y=10)
        if "Balkon" in items:
            p(67, 5, 10, 1, "#d4c8b8")
            sway = int(math.sin(self.t * 3) > 0)
            p(68, 6, 3, 3 + sway, "#88c9e8")
            p(72, 6, 3, 2 + sway, "#f29ab0")

        # 3. Secret basement underground cellar (y=58..74)
        if self.options["v3_basement"]:
            p(8, 58, 68, 16, "#42394a")
            p(10, 60, 64, 12, "#5b5166")
            p(10, 71, 64, 2, "#3a3242")
            # Glowing crystal jar + vintage toolbox + ladder down
            p(14, 60, 2, 11, "#9a6a3f")
            p(18, 60, 2, 11, "#9a6a3f")
            for ry in (62, 65, 68):
                p(14, ry, 6, 1, "#c28f5d")
            p(32, 65, 6, 6, "#80b9d6")
            p(33, 66, 4, 4, "#a8f0ff" if int(self.t * 3) % 2 else "#7fd9f0")
            p(52, 66, 10, 5, "#b85454")
            p(55, 65, 4, 1, "#d8dee9")

        # 4. Toy train chugging along ground floor or basement track
        if self.options["v3_train"]:
            ty = 69 if self.options["v3_basement"] else 54
            p(12, ty + 2, 58, 1, "#6d6875")
            tx = 14 + int((math.sin(self.t * 0.9) + 1) * 22)
            p(tx, ty - 2, 7, 4, "#d9534f")
            p(tx + 5, ty - 4, 2, 2, "#3b3a4a")
            p(tx + 8, ty - 1, 6, 3, "#5b89c4")
            p(tx + 1, ty + 1, 2, 2, "#2c2b36")
            p(tx + 9, ty + 1, 2, 2, "#2c2b36")

        # 5. Optional house pets sharing house_canvas (NO separate windows/timers)
        pets = self.options["v3_pets"]
        if pets.get("turtle"):
            tx = (-16 if "Küçük havuz" in items else 12) + int((math.sin(self.t * 0.4) + 1) * 4)
            p(tx, 54, 5, 2, "#4f8a57")
            p(tx + 5, 55, 2, 1, "#7cc47f")
        if pets.get("hamster"):
            hx, hy = (15, 10) if "İkinci kat" in items else (56, 39)
            p(hx, hy, 5, 5, "#b8a898")
            p(hx + 1, hy + 1, 3, 3, "#f0c894" if int(self.t * 6) % 2 else "#e0a96d")
        if pets.get("bird"):
            bx, by = (25, 27)
            p(bx, by, 3, 2, "#ffe066")
            p(bx + 2, by + 1, 1, 1, "#ef8a42")

        # 6. Messenger bird fluttering to mailbox
        if self.t < self.v3_bird_until:
            bob = int(math.sin(self.t * 10) * 2)
            p(74, 38 + bob, 5, 3, "#64a8db")
            p(78, 39 + bob, 2, 1, "#f4b400")
            p(79, 40 + bob, 3, 2, "#fffdf6")  # tiny letter

        # 7. Dripping faucet / flickering bulb maintenance
        if self.v3_house_issue == "faucet":
            box = self.v3_issue_box()
            drop = int(self.t * 6) % 4
            p(box[0] + 3, box[1] + 2 + drop, 1, 2, "#73c9f0")
        elif self.v3_house_issue == "bulb":
            box = self.v3_issue_box()
            p(box[0] + 3, box[1], 1, 3, "#5a5366")
            col = "#ffe88a" if int(self.t * 12) % 3 == 0 else "#6e687a"
            p(box[0] + 2, box[1] + 3, 3, 3, col)

        # 8. Bounded pixel visitors (max 2) on porch/garden
        for idx, guest in enumerate(self.v3_visitors[:2]):
            gx = (4 + idx * 9) if "Küçük havuz" not in items else (-20 + idx * 9)
            gy = 53
            if guest == "Kirpi":
                p(gx, gy, 5, 3, "#7c5c4b")
                p(gx + 4, gy + 1, 2, 2, "#c9a68a")
            elif guest == "Kurbağa":
                hop = int(abs(math.sin(self.t * 5)) * 2)
                p(gx, gy - hop, 4, 3, "#5eb368")
                p(gx + 1, gy - 1 - hop, 2, 1, "#fff6cc")
            else:
                p(gx, gy - 2, 4, 5, "#8b6d5c")
                p(gx + 1, gy - 1, 2, 1, "#ffe066")

    # ---- Stage D: decorative oscilloscope, engineering costumes ----
    def v3_wear_eng_costume(self, name):
        if name == "" or name in self.V3_ENG_COSTUMES:
            self.options["v3_eng_costume"] = name
            self.v3_draw_sig = None
            self.save()

    # ---- Submenus embedded neatly inside existing menus (NO main menu overflow) ----
    def v3_life_menu_extra(self, panel):
        panel.add_separator()
        plan_m = tk.Menu(panel, tearoff=0)
        for item in self.v3_ensure_plan():
            plan_m.add_command(label=f"{item['slot']}: {item['what']} ({item['why']})", state="disabled")
        panel.add_cascade(label="Günün planı", menu=plan_m)

        rel_m = tk.Menu(panel, tearoff=0)
        for key, title in (("pet_bot", "Clawd ↔ Mini Codex"), ("pet_cat", "Clawd ↔ Kedi"), ("bot_cat", "Mini Codex ↔ Kedi")):
            sc = self.options["v3_pairs"].get(key, 0)
            rel_m.add_command(label=f"{title} · {sc} ({self.v3_pair_tier(key)})", state="disabled")
        panel.add_cascade(label="İkili ilişkiler", menu=rel_m)

        fav_m = tk.Menu(panel, tearoff=0)
        for actor, title in (("pet", "Clawd"), ("bot", "Mini Codex"), ("cat", "Kedi")):
            f_food = self.v3_label(self.v3_favorite(actor, "food")) or "—"
            f_toy = self.v3_label(self.v3_favorite(actor, "toy")) or "—"
            f_act = self.v3_label(self.v3_favorite(actor, "act")) or "—"
            fav_m.add_command(label=f"{title}: yemek={f_food}, oyuncak={f_toy}, etkinlik={f_act}", state="disabled")
        panel.add_cascade(label="Favoriler", menu=fav_m)

        learn_m = tk.Menu(panel, tearoff=0)
        peak = self.v3_learned_peak_hour()
        peak_txt = f"Alışık olunan odak saati: {peak:02d}:00" if peak is not None else f"Öğrenilen odak turu: {self.options['v3_work_samples']}/4"
        learn_m.add_command(label=peak_txt, state="disabled")
        learn_m.add_command(label="Öğrenilmiş istatistikleri sıfırla", command=self.v3_reset_learned)
        panel.add_cascade(label="Öğrendikleri", menu=learn_m)

    def v3_show_diplomas(self):
        earned = self.options["v3_diplomas"]
        if earned:
            self.tell("Diplomalar: " + ", ".join(earned), 5.0)
        else:
            self.tell("İlk diploma için 1 saatlik odak turu tamamla!", 4.0)

    # ---- Stage B & D Drawing Layers ----
    def v3_back(self):
        sc = self.v3_scene
        if sc in self.V4_STORIES:
            self.v4_back(sc, self.v3_scene_meta["phase"], self.v3_scene_t)
        elif sc == "v3_hide_seek" and self.v3_scene_meta.get("phase") == "start":
            self.block(6.5, 0.2, 6.4, 5.2, "#4e8c57")
            self.block(7.2, -0.6, 5.0, 1.4, "#67ab6e")
        elif sc == "v3_umbrella_duo":
            # Big shared striped umbrella overhead
            for i in range(-9, 10):
                h = round(3.4 * math.sqrt(max(0, 1 - (i / 9.5) ** 2)))
                col = "#5c8ed6" if (i // 3) % 2 == 0 else "#f7d469"
                self.block(i + 2.5, -6.2 - h, 1.05, h + 1.0, col)
            self.block(2.6, -6.2, 0.5, 7.6, "#6e5548")
            for i in range(6):
                self.block(-9 + i * 4, -12 + (self.v3_scene_t * 11 + i * 1.6) % 7, 0.3, 0.9, "#7cc2eb")

    def v4_pool(self, month, hour, weather):
        """Stories that fit the season and the hour; the rest are always possible."""
        pool = ["v4_magic", "v4_concert"]
        if weather not in ("rain", "storm", "snow"):
            pool.extend(("v4_rocket", "v4_fishing"))
        if weather == "snow" or month in (12, 1, 2):
            pool.append("v4_snowman")
        if 9 <= hour < 19:
            pool.append("v4_tea")
        if self.options["buddy_enabled"]:
            pool.append("v4_chess")
        return pool + self.v6_pool()

    def v4_line(self, line):
        """A tuple depends on the cat, a list on Mini Codex."""
        if isinstance(line, str) and line.startswith("@"):
            line = self.v6_says(line[1:])
        if isinstance(line, tuple):
            line = line[0 if self.options["pet_cat"] else 1]
        elif isinstance(line, list):
            line = line[0 if self.options["buddy_enabled"] else 1]
        return line.replace("{cat}", self.options["pet_cat"])

    def v4_stage(self, dt):
        """Keep the whole stage on screen, even when Clawd starts next to an edge."""
        wl, _, wr, _ = self.area
        room = 17 * P
        if wr - wl > 2 * room:
            target = clamp(self.x, max(self.xmin, wl + room - CX), min(self.xmax, wr - room - CX))
            self.x += clamp(target - self.x, -170 * dt, 170 * dt)

    def v4_step(self, scene, age, dt):
        self.v4_stage(dt)
        beats, meta = self.V4_STORIES[scene][6], self.v3_scene_meta
        while meta["beat"] < len(beats) and age >= beats[meta["beat"]][0]:
            _, meta["phase"], line = beats[meta["beat"]]
            meta["beat"] += 1
            self.tell(self.v4_line(line), 2.4)
            if meta["phase"] in ("spark", "bite", "crash", "boo"):
                self.say("!", 1.0, True)
                self.squish = 0.25
            if (meta["beat"] == len(beats) and scene != "v6_sulk") or meta["phase"] in ("launch", "poof", "chorus", "boom"):
                self.happy = 1.8

    def v4_back(self, sc, phase, age):
        """Scenery behind Clawd."""
        b = self.block
        if sc == "v4_concert":
            b(-17, 5.4, 34, 1.0, "#6b4a5e")
            for i, color in enumerate(("#f0718d", "#ffe066", "#73d6c8")):
                x = -11 + i * 11
                sway = math.sin(age * 2.5 + i) * 2
                self.c.create_polygon(*self.tf(x * P, -13 * P), *self.tf((x + sway - 3) * P, 5.4 * P),
                                      *self.tf((x + sway + 3) * P, 5.4 * P), fill=color, outline="")
                b(x - 1, -14, 2, 1.4, "#3b4252")
        elif sc == "v4_snowman":
            for i in range(11):
                b(-16 + i * 3.1 + math.sin(age + i), -12 + (age * 3.2 + i * 4.7) % 17, 0.55, 0.55, "#eaf4ff")
            b(-16, 5.2, 32, 0.8, "#e4eefb")
        elif sc == "v4_fishing":
            b(6.2, 4.6, 11.4, 1.7, "#4f98c9")
            for i in range(3):
                b(7 + i * 3.6 + math.sin(age * 2 + i) * 0.5, 5.0 + i % 2 * 0.5, 1.8, 0.3, "#a9d9f2")

    def v4_front(self, sc, phase, age, unit, buddy, cat):
        b, c, bx, by = self.block, self.c, self._bx, self._by

        def bot(x, y=3.4, **kw):
            if buddy:
                self.ag_draw_buddy(bx + x * P, by + y * P, unit, **kw)

        def kitty(x, y=3.7, **kw):
            if cat:
                self.ag_draw_mini_cat(bx + x * P, by + y * P, unit * 1.2, **kw)

        if sc == "v4_rocket":
            bot(-11.6, arm_lift=2.4 if phase in ("launch", "landed") else 0.6)
            b(7.2, 5.0, 7.0, 0.8, "#596473")
            if phase in ("start", "launch"):
                fly = 0 if phase == "start" else (age - 3.2) ** 2 * 7
                y = -fly + (math.sin(age * 40) * 0.12 if age > 2.2 and not fly else 0)
                b(9.3, y - 1.6, 2.8, 6.0, "#f4f8fb")
                b(9.8, y - 2.7, 1.8, 1.1, "#e85d75")
                b(10.3, y - 3.5, 0.8, 0.8, "#e85d75")
                b(10.1, y - 0.2, 1.2, 1.2, "#70a9cc")
                b(8.3, y + 2.6, 1.0, 2.2, "#e85d75")
                b(12.1, y + 2.6, 1.0, 2.2, "#e85d75")
                if fly:
                    b(9.9, y + 4.4, 1.6, 1.6 + math.sin(age * 30) * 0.5, "#ff9f43")
                    b(10.3, y + 4.4, 0.8, 1.0, "#ffe066")
                    for i in range(5):
                        spread = min(4.5, (age - 3.2) * 3) * (i - 2) / 2
                        b(10 + spread, 4.0 - (i % 2) * 0.8, 1.5, 1.3, "#d9dbe2")
                else:
                    c.create_text(*self.tf(-0.2 * P, -7.4 * P), text=str(max(1, 3 - int(age / 1.07))),
                                  fill="#ffe066", font=("Consolas", 18, "bold"))
            else:
                y = 2.4 if phase == "landed" else 2.4 - (8.6 - age) * 3.2
                x = 9.6 + (0 if phase == "landed" else math.sin(age * 2.4) * 1.2)
                if phase == "return":
                    b(x - 1.6, y - 5.6, 5.4, 1.0, "#f0718d")
                    b(x - 2.4, y - 4.7, 7.0, 0.9, "#fff6e6")
                    self.line([((x - 2.1) * P, (y - 3.8) * P), ((x + 1.1) * P, y * P)], fill="#cbd5e1")
                    self.line([((x + 4.3) * P, (y - 3.8) * P), ((x + 1.1) * P, y * P)], fill="#cbd5e1")
                b(x, y, 2.2, 1.0, "#f4f8fb")
                b(x - 0.5, y + 1.0, 3.2, 1.6, "#cbd5e1")
                b(x + 0.6, y + 0.7, 1.0, 0.9, "#70a9cc")

        elif sc == "v4_fishing":
            bot(-11.6, arm_lift=2.0 if phase in ("fish", "bite") else 0.0)
            if buddy:
                b(-7.6, 3.6, 1.6, 1.8, "#7794dc")
            dip = math.sin(age * 14) * 0.5 if phase == "bite" else math.sin(age * 2) * 0.15
            tip = -5.0 + (1.2 if phase == "bite" else 0)
            self.line([(6.6 * P, 1.2 * P), (12.2 * P, tip * P)], fill="#8a5a3c", width=3)
            caught = (phase == "boot" and age < 6.2) or phase == "fish"
            end = -0.6 if caught else 4.6 + dip
            self.line([(12.2 * P, tip * P), (12.2 * P, end * P)], fill="#e6e6e6")
            if phase == "boot" and caught:
                b(11.3, end, 1.8, 2.4, "#6b4f3a")
                b(11.3, end + 1.8, 3.2, 1.0, "#533833")
            elif phase == "fish":
                self.v4_fish(11.0, end + math.sin(age * 16) * 0.3)
            elif not caught:
                b(11.8, end - 0.5, 0.8, 0.9, "#e85d75")
            if phase == "end":
                run = (age - 8.4) * 2.2
                if cat:
                    kitty(9.5 + run)
                    self.v4_fish(11.6 + run, 3.0)
                else:
                    self.v4_fish(10.6, 4.4 + min(1.0, run))

        elif sc == "v4_concert":
            beat = abs(math.sin(age * 7))
            b(-3.6, 1.5, 4.2, 2.6, "#d9713c")
            b(-2.4, 2.2, 1.2, 1.2, "#533833")
            b(0.6, 2.2, 6.4, 0.8, "#835951")
            b(7.0, 1.9, 1.2, 1.4, "#533833")
            b(-1.9 + beat * 0.8, 1.2, 1.3, 1.6, SHADE)
            if buddy:
                bot(12.0, 2.6, arm_lift=beat * 2.6)
                b(9.8, 3.0, 4.6, 2.4, "#c84b5e")
                b(9.8, 2.7, 4.6, 0.5, "#fff6e6")
            if cat:
                kitty(-11.0)
                b(-8.0, 1.6, 0.35, 3.8, "#596473")
                b(-8.3, 0.9, 1.0, 1.0, "#30344c")
            for i in range(5 if phase == "chorus" else 3):
                rise = (age * 3 + i * 2.1) % 7
                c.create_text(*self.tf((-9 + i * 4.6 + math.sin(age * 3 + i)) * P, (-2.5 - rise) * P),
                              text="♪" if i % 2 else "♫", fill=("#ffe066", "#9ef8ff", "#f0718d")[i % 3],
                              font=("Segoe UI Symbol", 12, "bold"))

        elif sc == "v4_snowman":
            bot(-11.6, arm_lift=2.0 if phase == "done" else 0.8)
            snow, edge = "#f7fbff", "#c4d6ea"

            def ball(x, y, r):
                x0, y0 = self.tf((x - r) * P, (y - r) * P)
                x1, y1 = self.tf((x + r) * P, (y + r) * P)
                c.create_oval(x0, y0, x1, y1, fill=snow, outline=edge, width=2)

            grow = min(1.0, 0.35 + age / 3.4)
            ball(11, 5.4 - 3.0 * grow, 3.0 * grow)
            if phase != "start":
                ball(11, -1.6, 2.1)
            if phase in ("head", "done"):
                ball(11, -4.6, 1.5)
            if phase == "done":
                b(10.2, -5.0, 0.45, 0.45, INK)
                b(11.4, -5.0, 0.45, 0.45, INK)
                b(8.9, -4.4, 1.9, 0.5, "#ff9f43")
                b(9.0, -6.3, 4.0, 0.5, "#30344c")
                b(9.8, -8.1, 2.4, 1.9, "#30344c")
                b(9.3, -3.4, 3.4, 0.7, "#d84e65")
                for y in (-2.2, -1.2):
                    b(10.8, y, 0.45, 0.45, INK)

        elif sc == "v4_magic":
            b(-3.0, -7.8, 6.0, 3.4, "#30344c")
            b(-3.0, -5.3, 6.0, 0.7, "#d84e65")
            b(-4.6, -4.6, 9.2, 0.8, "#30344c")
            gone = phase == "vanish" and age > 7.2
            if not gone:
                bot(-11.6, arm_lift=2.4 if phase == "tada" else 0.4)
            elif buddy:
                for i in range(6):
                    b(-12.5 + (i * 1.9) % 5, 0.5 + (i * 1.3) % 4 - (age - 7.2), 0.7, 0.7, "#d9c7ff")
            if buddy or not gone:
                self.line([(6.9 * P, 0.6 * P), (10.2 * P, (-3.0 + math.sin(age * 8) * 0.7) * P)],
                          fill="#f4f8fb", width=3)
            if phase in ("poof", "vanish", "tada"):
                if cat:
                    kitty(11.0, 0.6 - min(1.2, (age - 4.2) * 3))
                else:
                    for i, color in enumerate(("#f0718d", "#ffe066", "#b58ee5")):
                        b(9.7 + i * 1.3, -0.9 - i % 2, 1.2, 1.2, color)
                        b(10.1 + i * 1.3, 0.3 - i % 2, 0.35, 1.8, "#5fa86c")
            b(9.2, 1.2, 4.4, 3.4, "#30344c")
            b(9.2, 1.9, 4.4, 0.6, "#d84e65")
            b(8.2, 0.9, 6.4, 0.6, "#4c5270")
            b(7.6, 4.6, 7.6, 0.8, "#835951")
            if phase == "wand" or (phase == "poof" and age < 5.0):
                for i in range(5):
                    a = age * 4 + i * math.tau / 5
                    b(11.2 + math.cos(a) * 4, -1.5 + math.sin(a) * 2.4, 0.6, 0.6, "#ffe89e")

        elif sc == "v4_tea":
            bot(14.6, eye_color="#9EF8FF")
            b(6.6, 2.8, 5.8, 0.8, "#a56a44")
            b(9.2, 3.6, 0.8, 1.9, "#835951")
            sip = 1.8 if phase == "sip" and int(age * 1.2) % 2 else 0
            gx, gy = (5.6, -0.8) if sip else (7.1, 0.9)
            level = max(0.3, 1.2 - age * 0.12)
            b(gx, gy, 1.5, 0.5, "#e6f1f5")
            b(gx + 0.2, gy + 0.5, 1.1, 0.5, "#e6f1f5")
            b(gx, gy + 1.0, 1.5, 0.9, "#e6f1f5")
            b(gx + 0.2, gy + 1.7 - level, 1.1, level, "#b8451f")
            b(gx + 0.45, gy - 1.2 - (age * 1.5) % 1.4, 0.3, 0.8, "#f2efea")
            half = phase == "more"
            ring = ((0.6, 0), (1.2, 0), (0, 0.5), (1.8, 0.5), (0.6, 1.1), (1.2, 1.1))
            for i, (x, y) in enumerate(ring):  # simit; its right half moves to your side
                shift = 2.0 if half and x > 1 else 0
                b(9.2 + x + shift, 1.1 + y, 0.75, 0.65, "#b8742f" if i % 2 else "#cf8d42")
            if buddy:
                self.line([(12.4 * P, 4.6 * P), (13.3 * P, 3.6 * P)], fill="#ffd34d", width=2)

        elif sc == "v4_chess":
            bot(14.4, arm_lift=1.6 if phase == "check" else 0.2, eye_color="#FFB765" if phase == "check" else "#9EF8FF")
            b(9.2, 3.6, 0.8, 1.9, "#835951")
            for i in range(6):
                b(6.4 + i, 2.9, 1.0, 0.8, "#f0d9b5" if i % 2 else "#9c6b46")
            if phase == "end" and cat:
                for i, (x, y) in enumerate(((5.6, 4.9), (7.4, 5.0), (11.2, 4.9), (12.6, 4.6))):
                    b(x, y, 1.6, 0.6, "#fff6e6" if i < 2 else "#30344c")
                kitty(9.6, 1.6)
            else:
                knight = 6.6 if phase == "start" else 8.4
                for x, h, color in ((knight, 2.0, "#fff6e6"), (7.5 if knight < 7 else 6.6, 1.3, "#fff6e6"),
                                    (11.4, 2.3, "#30344c"), (9.7 if phase in ("check", "end") else 10.5, 1.5, "#30344c")):
                    b(x, 2.9 - h, 0.7, h, color)
                    b(x - 0.15, 2.6, 1.0, 0.3, color)

    def v4_fish(self, x, y):
        b = self.block
        b(x, y, 2.6, 1.5, "#ff9f5a")
        b(x - 0.9, y - 0.2, 0.9, 1.9, "#f0813a")
        b(x + 1.8, y + 0.3, 0.4, 0.4, INK)

    def v3_on_body(self):
        eq = self.options.get("v3_eng_costume", "")
        if eq and self.state != "sleep":
            if eq == "Baret":
                self.block(-4.8, -4.4, 9.6, 1.0, "#f2c12e")
                self.block(-3.6, -6.0, 7.2, 1.8, "#ffd95c")
                self.block(-0.8, -6.2, 1.6, 2.0, "#e0a91b")
            elif eq == "Önlük":
                self.block(-5.5, 0.8, 11.0, 2.8, "#f4f7fa")
                self.block(-0.4, 0.8, 0.8, 2.8, "#cbd5e1")
                self.block(-4.2, 1.6, 1.8, 1.4, "#dce5ef")
            elif eq == "Multimetre":
                self.block(6.2, 0.5, 3.2, 4.2, "#f0b429")
                self.block(6.6, 1.0, 2.4, 1.4, "#97c9a6")
                self.block(7.2, 3.0, 1.2, 1.2, "#393e46")
            elif eq == "Lehim gözlüğü":
                self.block(-4.6, -1.6, 3.6, 2.0, "#3b4252")
                self.block(-4.0, -1.2, 2.4, 1.2, "#88d4f2")
                self.block(1.0, -1.6, 3.6, 2.0, "#3b4252")
                self.block(1.6, -1.2, 2.4, 1.2, "#88d4f2")
                self.block(-1.0, -1.0, 2.0, 0.5, "#3b4252")

    def v3_front(self):
        c = self.c
        bx, by = self._bx, self._by
        unit = max(2, round(P * 0.48))
        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])

        # Decorative oscilloscope while music is playing (Stage D — NO audio recording!)
        if self.playing and self.options["v3_osc"] and not self.v3_scene and self.state != "sleep":
            ox0, oy0, ox1, oy1 = bx - 96, by - 58, bx - 42, by - 24
            c.create_rectangle(ox0, oy0, ox1, oy1, fill="#0e2920", outline="#4a6b5d", width=2, tags="v3_osc")
            pts = []
            for i in range(15):
                px = ox0 + 3 + i * (ox1 - ox0 - 6) / 14
                py = (oy0 + oy1) / 2 - math.sin(self.t * 10 + i * 0.7) * 8 * (0.6 + 0.4 * math.sin(self.t * 3 + i * 0.2))
                pts.extend((px, py))
            c.create_line(*pts, fill="#6dff9e", width=2, tags="v3_osc")
            c.create_text((ox0 + ox1) / 2, oy1 + 6, text="Dekoratif", fill="#7fa898", font=("Segoe UI", 6), tags="v3_osc")

        sc = self.v3_scene
        if not sc:
            return
        age = self.v3_scene_t
        phase = self.v3_scene_meta.get("phase", "start")

        if sc in self.V4_STORIES:
            (self.v6_scene if sc.startswith("v6_") else self.v4_front)(sc, phase, age, unit, buddy, has_cat)

        elif sc == "v5_project":
            self.v5_project_draw(age, unit, buddy)

        elif sc == "v3_hide_seek":
            if buddy:
                if phase == "start":
                    # Peeking eyes behind pixel bush
                    self.block(8.4, 1.6, 1.0, 0.8, "#9ef8ff")
                    self.block(10.4, 1.6, 1.0, 0.8, "#9ef8ff")
                else:
                    self.ag_draw_buddy(bx + 9.2 * P, by + 2.6 * P - abs(math.sin(age * 10)) * 5, unit, arm_lift=2.2)

        elif sc == "v3_pillow_fight":
            if buddy:
                self.ag_draw_buddy(bx + 9.4 * P, by + 3.0 * P, unit, arm_lift=2.0 if phase == "start" else 1.2)
            if phase == "start":
                px = 1.5 + math.sin(age * 9) * 5.2
                self.block(px, -1.2, 3.4, 2.2, "#f5d7e3")
                for i in range(4):
                    self.block(-2 + i * 3, -3.5 - (age * 5 + i) % 3, 0.7, 0.5, "#ffffff")
            else:
                self.block(2.0, 2.0, 3.6, 2.2, "#f5d7e3")

        elif sc == "v3_mimic":
            log = self.v3_scene_meta.get("log", ["wave"])
            cur = log[int(age / 1.8) % len(log)]
            hop = -abs(math.sin(age * 8)) * 8 if cur in ("fly", "dance", "walk") else 0
            if buddy:
                self.ag_draw_buddy(bx + 8.6 * P, by + 3.0 * P + hop, unit,
                                   arm_lift=2.2 if cur in ("wave", "dance") else 0.8)
            c.create_text(bx + 8.6 * P, by - 54, text="Taklit!", fill="#9ef8ff", font=("Segoe UI", 8, "bold"))

        elif sc == "v3_paint_duo":
            self.block(3.8, -3.2, 7.6, 6.0, WOOD_D)
            self.block(4.3, -2.7, 6.6, 5.0, "#fffaf0")
            self.block(4.7, -2.2, 5.8, 2.4, "#8ecbe6")
            if age > 1.5:
                self.block(5.2, -1.7, 1.4, 1.4, "#ffe066")
            if age > 3.0:
                self.block(4.7, 0.2, 5.8, 1.7, "#5fa86c")
            if buddy:
                self.ag_draw_buddy(bx + 13.0 * P, by + 3.0 * P, unit, arm_lift=1.8)

        elif sc == "v3_cookie_theft":
            cx_c = 7.2 + math.sin(age * 8) * 1.6
            self.block(cx_c, 2.0, 2.4, 2.0, "#d29861")
            self.block(cx_c + 0.6, 2.5, 0.5, 0.5, "#623a2d")
            if has_cat:
                self.ag_draw_mini_cat(bx + (cx_c + 1.8) * P, by + 3.4 * P, unit * 1.2, sleeping=(phase == "share"))

        elif sc == "v3_umbrella_duo":
            if buddy:
                self.ag_draw_buddy(bx + 6.8 * P, by + 3.0 * P, unit, arm_lift=1.0)

        elif sc == "v3_bday_prep":
            # Secret gift box + tiny pastel confetti
            self.block(6.0, 1.8, 4.4, 3.2, "#4a9d85")
            self.block(7.8, 1.6, 0.8, 3.4, "#ffe066")
            if buddy:
                self.ag_draw_buddy(bx - 8.2 * P, by + 3.0 * P, unit, arm_lift=1.6)
            for i in range(4):
                self.block(-4 + i * 3.5, -5.0 - (age * 4 + i) % 3, 0.8, 0.8, ("#ffe066", "#f0718d", "#73d6c8")[i % 3])

    def v3_needs_fast_tick(self):
        return bool(getattr(self, "v3_scene", ""))

    def v3_should_redraw(self):
        if (self.state not in ("idle", "sit") or self.particles or self.album_pending is not None
                or self.v5_gesture or self.blink > 0 or self.happy > 0 or self.dizzy > 0 or self.wave > 0
                or self.squish > 0.001 or self.wing > 0.01 or self.jet > 0.02 or abs(self.rot) > 0.001
                or self.emote or self.caption_end > self.t or self.magic_star or self.t < self.magic_crown_until
                or self.ag_scene or self.ag_night_phase or self.ag_storm_hiding or self.ag_cat_state != "home"
                or self.world_scene or self.buddy_scene or self.extras_cookie
                or self.t < max(self.extras_cat_until, self.extras_tools, self.extras_study_until)
                or self.t < max(self.cl_welcome_until, self.cl_broom_until, self.cl_sign_until)
                or self.v8_show or self.v10_redraw() or self.v11_redraw() or self.v12_redraw() or self.v13_redraw() or self.v14_redraw() or getattr(self, "v3_scene", "") or (self.playing and self.options["v3_osc"])
                or (self.options["weather"] and self.temperature is not None and self.temperature >= 31)):
            self.v3_draw_sig = None
            return True
        cx, cy = self.world_center()
        lx = round(clamp((self.ptr[0] - cx) / 250, -1, 1) * 0.5 * P)
        ly = round(clamp((self.ptr[1] - cy) / 250, -1, 1) * 0.4 * P)
        focus_sec = (self.extras_focus[0], math.ceil(self.extras_focus[1] - time.monotonic())) if self.extras_focus else None
        buddy_on = self.options["buddy_enabled"] and not self.world_hides_desktop_buddy() and not self.v3_hides_desktop_buddy() and not self.v5_bot
        ant = (int(self.t * 3) % 2, self.t % 4.8 < 0.15) if buddy_on else None
        sig = (
            self.state, int(self.x), int(self.y), lx, ly,
            self.world_pet_in_house(), buddy_on, self.buddy_coding, self.buddy_worn, ant,
            self.options["costume"], self.options["cl_wear"], bool(self.options["cl_trip"]),
            focus_sec, self.options["weather"], self.temperature,
            self.options.get("v3_eng_costume", ""),
            self.v11_breath_values(),
        )
        if sig == getattr(self, "v3_draw_sig", None):
            return False
        self.v3_draw_sig = sig
        return True

    # ---------------- v5_: Clawd's own life ----------------
    # Every project has six parts: (line said while adding it, blocks). Blocks: x, y, w, h, colour (floor = 5.5).
    V5_PROJECTS = {
        "kale": ("Kumdan kale", (
            ("Önce sağlam bir temel.", ((7, 3.7, 9, 1.8, "#e2bd74"), (7, 5.1, 9, 0.4, "#c99f58"))),
            ("Sol kule yükseliyor.", ((7, 0.2, 2.4, 3.5, "#e8c884"), (7, -0.5, 0.7, 0.7, "#e8c884"), (8.7, -0.5, 0.7, 0.7, "#e8c884"))),
            ("Sağ kule de tamam.", ((13.6, 0.2, 2.4, 3.5, "#e8c884"), (13.6, -0.5, 0.7, 0.7, "#e8c884"), (15.3, -0.5, 0.7, 0.7, "#e8c884"))),
            ("Aralara sur ördüm.", ((9.4, 1.7, 4.2, 2.0, "#dcb468"), (9.8, 1.1, 0.8, 0.6, "#dcb468"), (12.4, 1.1, 0.8, 0.6, "#dcb468"))),
            ("Kapısız kale olmaz.", ((10.6, 3.0, 1.8, 2.5, "#835951"), (12.0, 4.2, 0.3, 0.3, "#ffd866"))),
            ("Ve bayrağım!", ((11.4, -3.6, 0.3, 4.7, "#8a5a3c"), (11.7, -3.6, 2.2, 1.4, "#de886d"))))),
        "robot": ("Hurda robot", (
            ("Ayakları buldum.", ((9.0, 4.5, 2.0, 1.0, "#596473"), (12.0, 4.5, 2.0, 1.0, "#596473"))),
            ("Bacaklar oturdu.", ((9.5, 2.9, 1.0, 1.6, "#9ca9bc"), (12.5, 2.9, 1.0, 1.6, "#9ca9bc"))),
            ("Gövdeyi perçinledim.", ((8.8, -0.4, 5.4, 3.3, "#7794dc"), (9.2, 0.0, 0.4, 0.4, "#dce5ef"), (13.4, 0.0, 0.4, 0.4, "#dce5ef"))),
            ("Kollar takıldı.", ((7.4, 0.0, 1.4, 2.4, "#9ca9bc"), (14.2, 0.0, 1.4, 2.4, "#9ca9bc"))),
            ("Kafası da geldi.", ((9.4, -3.6, 4.2, 3.0, "#cbd5e1"), (10.1, -2.8, 2.8, 1.2, "#30344c"))),
            ("Gözleri yandı! Merhaba!", ((10.4, -2.5, 0.7, 0.6, "#ffe066"), (11.9, -2.5, 0.7, 0.6, "#ffe066"), (11.3, -4.7, 0.4, 1.1, "#596473"), (11.0, -5.2, 1.0, 0.6, "#ff5c5c"))))),
        "bahce": ("Saksı bahçesi", (
            ("Kasayı çaktım.", ((7, 3.6, 9, 1.9, "#a56a44"), (7, 4.4, 9, 0.2, "#7c4c30"))),
            ("Toprağı doldurdum.", ((7.4, 3.1, 8.2, 0.7, "#5b3d2e"),)),
            ("Üç tohum, üç filiz.", ((8.4, 2.1, 0.8, 1.0, "#4f9a55"), (11.1, 2.1, 0.8, 1.0, "#4f9a55"), (13.8, 2.1, 0.8, 1.0, "#4f9a55"))),
            ("Büyüyorlar, gördün mü?", ((8.4, 0.4, 0.8, 1.7, "#4f9a55"), (11.1, -0.6, 0.8, 2.7, "#4f9a55"), (13.8, 0.7, 0.8, 1.4, "#4f9a55"), (9.0, 1.3, 1.1, 0.7, "#8ed67f"), (10.4, 0.9, 1.1, 0.7, "#8ed67f"), (14.4, 1.5, 1.1, 0.7, "#8ed67f"))),
            ("İlk tomurcuklar!", ((8.3, -0.3, 1.0, 0.9, "#f7b6c6"), (11.0, -1.3, 1.0, 0.9, "#fbe08a"), (13.7, 0.0, 1.0, 0.9, "#cdb6f0"))),
            ("Hepsi açtı!", ((7.7, -0.9, 2.2, 1.7, "#f0718d"), (8.4, -0.4, 0.8, 0.7, "#ffe066"), (10.4, -1.9, 2.2, 1.7, "#ffd34d"), (11.1, -1.4, 0.8, 0.7, "#c98a5b"), (13.1, -0.6, 2.2, 1.7, "#b58ee5"), (13.8, -0.1, 0.8, 0.7, "#ffe066"))))),
        "kus": ("Kuş evi", (
            ("Direği diktim.", ((11.1, 0.6, 0.9, 4.9, "#8a5a3c"), (10.0, 5.0, 3.1, 0.5, "#5fa86c"))),
            ("Kutusu hazır.", ((9.0, -3.2, 5.1, 3.9, "#d9a066"),)),
            ("Çatısı akmasın.", ((8.2, -4.0, 6.7, 0.9, "#b84c4c"), (9.2, -4.8, 4.7, 0.9, "#c85c5c"), (10.3, -5.5, 2.5, 0.8, "#d96c6c"))),
            ("Giriş deliğini açtım.", ((10.8, -2.4, 1.6, 1.6, "#4a2f22"), (11.4, -0.5, 0.4, 0.4, "#8a5a3c"))),
            ("Biraz da boya.", ((9.0, -3.2, 0.6, 3.9, "#fff6e6"), (13.5, -3.2, 0.6, 3.9, "#fff6e6"), (9.0, 0.2, 5.1, 0.5, "#fff6e6"))),
            ("Kiracı bulduk!", ((13.0, -1.2, 1.9, 1.3, "#70a9cc"), (14.3, -2.0, 1.2, 1.1, "#70a9cc"), (14.9, -1.7, 0.3, 0.3, "#24202a"), (15.5, -1.6, 0.6, 0.4, "#ffb765"))))),
        "tekne": ("Yelkenli maketi", (
            ("Omurgayı yerleştirdim.", ((7.6, 4.4, 8.0, 0.7, "#835951"),)),
            ("Gövdeyi kapladım.", ((7.0, 3.0, 9.2, 1.5, "#c98a5b"), (7.0, 3.0, 9.2, 0.4, "#f0d9b5"))),
            ("Direk ayakta.", ((11.4, -4.6, 0.5, 7.6, "#8a5a3c"),)),
            ("Ana yelken açıldı.", ((12.0, -4.0, 1.2, 1.4, "#fff6e6"), (12.0, -2.6, 2.4, 1.6, "#fff6e6"), (12.0, -1.0, 3.6, 2.9, "#fff6e6"))),
            ("Ön yelken de var.", ((10.2, -2.2, 1.1, 1.6, "#9cc2ff"), (9.0, -0.6, 2.3, 2.5, "#9cc2ff"))),
            ("Denize hazır!", ((11.7, -5.6, 1.9, 1.0, "#e85d75"), (6.4, 5.0, 10.6, 0.5, "#4f98c9"), (8.0, 3.6, 0.6, 0.5, "#30344c"), (13.8, 3.6, 0.6, 0.5, "#30344c"))))),
        "roketev": ("Karton uzay üssü", (
            ("En büyük kutuyu seçtim.", ((7.2, 1.6, 8.6, 3.9, "#c49a6c"), (7.2, 1.6, 8.6, 0.4, "#a67c52"))),
            ("Üstüne bir kat daha.", ((8.7, -1.6, 5.6, 3.2, "#d3aa7c"),)),
            ("Pencere kestim.", ((9.4, -0.9, 1.5, 1.5, "#70a9cc"), (12.1, -0.9, 1.5, 1.5, "#70a9cc"))),
            ("Kapısı açılıyor.", ((10.3, 2.7, 2.4, 2.8, "#4c5270"),)),
            ("Anten şart.", ((13.0, -4.8, 0.4, 3.2, "#9ca9bc"), (12.1, -5.2, 2.2, 0.5, "#cbd5e1"))),
            ("Işıklar yandı, üs açık!", ((9.4, -0.9, 1.5, 1.5, "#ffe066"), (12.1, -0.9, 1.5, 1.5, "#ffe066"), (7.8, 2.4, 0.6, 0.6, "#ff5c5c"), (14.6, 2.4, 0.6, 0.6, "#73d6c8"))))),
    }
    V5_CHAINS = {  # what an activity naturally leads to
        "think": ("hammer", "paint", "laptop"), "hammer": ("coffee", "think"), "coffee": ("read", "laptop"),
        "read": ("think", "coffee"), "paint": ("think", "dance"), "dance": ("coffee",),
        "juggle": ("dance",), "fish": ("read",), "laptop": ("coffee", "think"),
    }
    V5_GESTURES = {"look": 2.2, "stretch": 1.6, "tap": 1.8, "scratch": 1.5, "hum": 2.6, "sigh": 1.4,
                   "peek": 1.8, "yawn": 1.7, "shiver": 1.2, "bounce": 1.1,
                   "dangle": 9.0, "lean": 4.5, "doze": 6.0, "huff": 2.6, "Meraklı": 3.4, "Çalışkan": 3.2,
                   "Oyuncu": 3.0, "Sakin": 3.6, "Cesur": 2.4, "Şefkatli": 2.8,
                   "sniff": 2.4, "purr": 3.0, "snoop": 3.4, "rub": 2.6, "nod": 1.2, "clap": 1.5, "shrug": 1.5, "shake": 1.3, "wiggle": 1.8}
    V5_CALM_ACTS = ("read", "think", "coffee", "paint", "fish", "yawn", "laptop", "eat")
    V5_BOT_JOBS = {"sweep": "Toz avındayım.", "scan": "Bir tarama yapayım…", "nap": "Kısa bir bekleme modu.",
                   "water": "Çiçeklere su vakti.", "look": "Buranın manzarası güzelmiş."}

    def v5_init(self):
        self.v5_gesture, self.v5_gesture_t = "", 0.0
        self.v5_gesture_next = self.t + random.uniform(3, 7)
        self.v5_recent = []
        self.v5_last_gesture = ""
        self.v5_snack_next = self.t + 120
        self.v5_nap_next = self.t + 300
        self.v5_project_next = self.t + random.uniform(180, 420)
        self.v5_bot = None
        self.v5_bot_next = self.t + random.uniform(45, 100)
        self.v5_bot_window = self.v5_bot_canvas = self.v5_bot_geom = None
        self.v5_bot_visible = False
        o = self.options
        row = o["v5_project"]
        if not (isinstance(row.get("k"), str) and row["k"] in self.V5_PROJECTS and type(row.get("n")) is int and 0 <= row["n"] < 6
                and isinstance(row.get("d"), str) and type(row.get("c")) is int):
            o["v5_project"] = {}
        o["v5_done"] = [k for k in o["v5_done"] if isinstance(k, str) and k in self.V5_PROJECTS][-12:]

    # ---- moods decide what comes next
    def v5_choose_act(self):
        o, hour = self.options, time.localtime().tm_hour
        weight = dict.fromkeys(FREE_ACTS + ["laptop"], 1.0)
        if o["energy"] < 35:
            for act, k in (("coffee", 3), ("read", 2.5), ("juggle", .2), ("dance", .2), ("hammer", .4)):
                weight[act] *= k
        if o["joy"] > 70:
            for act in ("dance", "juggle", "paint"):
                weight[act] *= 1.8
        elif o["joy"] < 35:
            for act, k in (("think", 2), ("read", 1.6), ("dance", .3)):
                weight[act] *= k
        if 6 <= hour < 11:
            weight["coffee"] *= 2.5
        if hour >= 21 or hour < 5:
            for act, k in (("read", 2.5), ("think", 1.6), ("hammer", .3), ("dance", .5)):
                weight[act] *= k
        if self.rain and o["weather"]:
            weight["fish"] = 0
            weight["read"] *= 1.6
        last = self.v5_recent[-1] if self.v5_recent else ""
        for act in self.V5_CHAINS.get(last, ()):
            weight[act] *= 3
        for act in self.v5_recent[-3:]:
            weight[act] = 0
        for act, k in self.V6_NATURE.get(self.v6_nature(), ("", {}))[1].items():
            weight[act] = weight.get(act, 0) * k
        act = random.choices(list(weight), list(weight.values()))[0]
        self.v6_learn(act)
        self.v5_recent = (self.v5_recent + [act])[-6:]
        return act

    def v5_pick(self):
        """Needs Clawd takes care of alone, and the project. True when something started."""
        o = self.options
        if self.perch or not self.on_ground():
            return False
        if o["hunger"] > 65 and self.t >= self.v5_snack_next:
            self.v5_snack_next = self.t + 900
            o["hunger"] = max(0.0, o["hunger"] - 30)
            self.perform("eat")
            self.tell("Acıkmışım, kendime kurabiye aldım.", 2.6)
            return True
        if o["energy"] < 25 and self.t >= self.v5_nap_next:
            self.v5_nap_next = self.t + 900
            self.act, self.state, self.timer = None, "sleep", random.uniform(70, 110)
            self.tell("Biraz kestireyim…", 2.6)
            return True
        if o["life_enabled"] and o["ag_scenes_auto"] and self.t >= self.v5_project_next:
            started = self.v3_play("v5_project")
            self.v5_project_next = self.t + (random.uniform(900, 1700) if started else 20)
            return started
        return False

    # ---- small gestures: half of being alive is what happens between activities
    def v5_step(self, dt):
        self.v5_bot_step(dt)
        calm = self.state in ("idle", "sit") and self.on_ground() and not self.total_on_stage() and not self.buddy_scene
        if self.v5_gesture:
            self.v5_gesture_t += dt
            if not calm or self.v5_gesture_t >= self.V5_GESTURES[self.v5_gesture]:
                self.v5_gesture = ""
            return
        if not calm or self.t < self.v5_gesture_next or self.world_pet_in_house():
            return
        low, high = ((12, 24), (6, 13), (4, 8))[self.options["level"]]
        self.v5_gesture_next = self.t + random.uniform(low, high)
        o = self.options
        pool = ["look", "look", "stretch", "tap", "scratch", "peek"]
        pool += ["yawn", "sigh", "yawn"] if o["energy"] < 40 else ["bounce"]
        pool += ["hum", "hum", "bounce"] if o["joy"] > 60 else ["sigh"]
        if o["weather"] and self.temperature is not None and self.temperature <= 8:
            pool += ["shiver", "shiver"]
        if self.extras_focus:
            pool = ["look", "stretch", "scratch"]  # quiet company while you study
        else:
            pool += self.v6_gestures()
        pool = [name for name in pool if name != self.v5_last_gesture]
        self.v5_do_gesture(random.choice(pool))

    def v5_do_gesture(self, name):
        self.v5_gesture = self.v5_last_gesture = name
        self.v5_gesture_t = 0.0
        self.v5_side = random.choice((-1, 1))
        if name == "hum":
            self.say("note", 2.0)

    def v5_pose(self):
        mine = self.v10_pose()
        if mine is not None:
            return self.v11_merge_pose(mine)
        name = self.v5_gesture
        if self.v3_scene == "v5_project" and self.v7_turn != "ok":
            return self.v7_project_pose()
        if self.v3_scene == "v6_sulk":
            self.happy = 0.0
            return {"look": (.8, 0) if self.v3_scene_meta["phase"] == "look" else (-.9, -.4), "sq": .15, "arms": (.8, .8)}
        if not name:
            return self.v11_pose()
        t, side = self.v5_gesture_t, self.v5_side
        k = clamp(t / self.V5_GESTURES[name], 0, 1)
        arc = math.sin(math.pi * k)
        if name == "look":
            return {"look": ((side if k < .5 else -side) * .9, -.15)}
        if name == "stretch":
            return {"sq": -.55 * arc, "arms": (-3.0 * arc, -3.0 * arc), "shut": .3 < k < .75}
        if name == "tap":
            return {"foot": .9 * max(0.0, math.sin(t * 14)), "look": (.5, .3)}
        if name == "scratch":
            wiggle = -3.2 * arc + .5 * arc * math.sin(t * 26)
            return {"arms": (wiggle, 0.0) if side < 0 else (0.0, wiggle), "look": (side * .6, -.5)}
        if name == "hum":
            return {"rot": .07 * math.sin(t * 5) * arc, "shut": True}
        if name == "sigh":
            return {"sq": .45 * arc, "look": (0, .5), "arms": (.9 * arc, .9 * arc)}
        if name == "peek":
            return {"rot": side * .13 * arc, "look": (side * .9, 0)}
        if name == "yawn":
            return {"sq": -.3 * arc, "shut": True, "arms": (0.0, -2.2 * arc)}
        if name == "shiver":
            return {"rot": .03 * math.sin(t * 55), "arms": (.6, .6)}
        if name in self.V6_POSES:
            pose = self.V6_POSES[name](t, side, arc)
            if name in self.V6_NATURE and self.v6_left():  # the hand that is free
                pose = {k: v[::-1] if k == "arms" else (-v[0], v[1]) if k == "look" else -v if k == "rot" else v for k, v in pose.items()}
            return pose
        return {"bob": -7 * abs(math.sin(t * 5.7)) * arc}  # bounce

    # ---- projects Clawd works on for days
    def v5_project_row(self):
        row = self.options["v5_project"]
        if not row:
            done = self.options["v5_done"]
            fresh = [k for k in self.V5_PROJECTS if k not in done[-(len(self.V5_PROJECTS) - 2):]]
            row = self.options["v5_project"] = {"k": random.choice(fresh), "n": 0, "d": "", "c": 0}
        return row

    def v5_project_status(self):
        row = self.options["v5_project"]
        if row:
            return f"Clawd'ın projesi: {self.V5_PROJECTS[row['k']][0]} · {row['n']}/6" + (", yarım kaldı" if row.get("w") else "")
        done = self.options["v5_done"]
        return f"Clawd'ın projesi: {self.V5_PROJECTS[done[-1]][0]} bitti, yenisini düşünüyor" if done else "Clawd'ın projesi: henüz karar vermedi"

    def v5_opening(self):
        """Also decides what this session is: a new part, or just admiring the work."""
        today, done = self.v3_today(), self.options["v5_done"]
        row = self.options["v5_project"]
        rested = not row or row["d"] != today or row["c"] < 3
        if rested:
            row = self.v5_project_row()
            name = self.V5_PROJECTS[row["k"]][0]
            self.v5_session = (row["k"], row["n"], True)
            return f"Yeni bir fikrim var: {name.lower()}!" if row["n"] == 0 else f"{name}, kaldığım yerden."
        self.v5_session = (row["k"], row["n"], False)
        return "Bugünlük bu kadar, biraz seyredeyim."

    def v5_project_step(self, age, dt):
        self.v4_stage(dt)
        if self.v7_turn != "ok":
            self.v7_project_step(age, dt)
            return
        code, part, build = self.v5_session
        meta = self.v3_scene_meta
        if not build:
            if meta["beat"] == 0 and age >= 4:
                meta["beat"] = 1
                self.happy = 1.8
                self.tell("Fena olmadı, değil mi?", 2.6)
            return
        if meta["beat"] == 0 and age < 5 and random.random() < dt * 5:
            self.spark(8.5 * P, 2 * P, random.uniform(-90, 90), random.uniform(-190, -60), "spark")
        if meta["beat"] == 0 and age >= 5:
            meta["beat"], meta["phase"] = 1, "added"
            row = self.options["v5_project"]
            today = self.v3_today()
            row.update(n=part + 1, w=0, c=(row["c"] if row["d"] == today else 0) + 1, d=today)
            self.squish, self.happy = .3, 1.6
            self.tell(self.V5_PROJECTS[code][1][part][0], 2.8)
            if part + 1 == 6:
                self.options["v5_done"] = (self.options["v5_done"] + [code])[-12:]
                self.options["v5_project"] = {}
                self.cl_remember(f"{self.V5_PROJECTS[code][0]} projesini bitirdi")
            self.save()
        elif meta["beat"] == 1 and age >= 8 and part + 1 == 6:
            meta["beat"] = 2
            self.say("star", 2.0, True)
            self.tell(f"{self.V5_PROJECTS[code][0]} bitti! Günlerdir uğraşıyordum.", 3.2)

    def v5_project_draw(self, age, unit, buddy):
        if self.v7_turn != "ok":
            self.v7_project_draw(age, unit, buddy)
            return
        code, part, build = self.v5_session
        shown = part + (build and self.v3_scene_meta["phase"] == "added")
        for i, (_, blocks) in enumerate(self.V5_PROJECTS[code][1][:shown]):
            drop = max(0.0, 5.35 - age) * 6 if build and i == part else 0.0  # the new part settles into place
            for j, (x, y, w, h, color) in enumerate(blocks):
                there = self.v7_half and j < max(1, len(blocks) // 2)  # yesterday's half is already in place
                self.block(x + 1, y - (0.0 if there else drop), w, h, color)  # clear of Clawd's hand
        if build and self.v7_half and shown == part:
            blocks = self.V5_PROJECTS[code][1][part][1]
            for x, y, w, h, color in blocks[:max(1, len(blocks) // 2)]:
                self.block(x + 1, y, w, h, color)
        if build and shown == part:
            swing = math.sin(age * 9)
            self.line([(6.4 * P, 1.0 * P), (8.6 * P, (-1.4 + 1.8 * swing) * P)], width=3, fill=WOOD)
            self.block(7.7, -2.2 + 1.8 * swing, 2.0, 1.2, METAL_D)
        if buddy and self.v5_bot is None:
            self.ag_draw_buddy(self._bx - 11.6 * P, self._by + 3.4 * P, unit,
                               arm_lift=2.2 if self.v3_scene_meta["phase"] == "added" else .3)

    # ---- Mini Codex leaves Clawd's side, does something and comes back
    def v5_bot_free(self):
        return bool(self.options["buddy_enabled"] and not self.hidden and not self.house_fullscreen
                    and not self.buddy_closing and not self.buddy_scene and not self.extras_focus
                    and not self.ag_scene and not self.ag_night_phase and not self.world_scene
                    and self.v3_scene in ("", "v5_project")
                    and not self.magic_star and self.t >= self.extras_cat_until
                    and not (self.state == "act" and self.act == "friend_kite"))

    def v5_bot_start(self, manual=False):
        if self.v5_bot or not self.v5_bot_free() or self.v3_scene or not self.on_ground() or self.state == "sleep":
            if manual:
                self.tell("Mini Codex şu an müsait değil.", 2.4)
            return False
        left, _, right, bottom = self.ag_active_monitor_area(self.x + CX, self.y + BODY_Y)
        here = self.x + (sum(self.buddy_box[::2]) / 2 if self.buddy_box else CX)
        if self.world_bot_in_house():
            if self.options["life_state"].get("bot", {}).get("action") in ("sleep", "charge"):
                return False
            if self.house_position:
                here = self.house_spot(84)  # out through the front door
        jobs = random.sample(list(self.V5_BOT_JOBS), 2)
        spots = [x for x in (random.uniform(left + 70, right - 70) for _ in range(12)) if abs(x - here) > 160]
        if len(spots) < 2:
            return False
        self.v5_bot = {"x": clamp(here, left + 70, right - 70), "y": bottom, "area": (left, right), "phase": "walk",
                       "plan": list(zip(spots, jobs)), "t": 0.0, "job": "", "dir": 1, "say": "", "frame": 0.0}
        return True

    def v5_bot_home(self):
        if self.v5_bot:
            self.v5_bot = None
            self.v5_bot_next = self.t + random.uniform(50, 110)
            self.v5_bot_hide()

    def v5_bot_hide(self):
        if self.v5_bot_window is not None and self.v5_bot_visible:
            self.v5_bot_window.withdraw()
        self.v5_bot_visible = False

    def v5_bot_close(self):
        self.v5_bot = None
        if self.v5_bot_window is not None:
            self.v5_bot_window.destroy()
            self.v5_bot_window = self.v5_bot_canvas = None
            self.v5_bot_visible = False

    def v5_bot_step(self, dt):
        bot = self.v5_bot
        if not bot:
            if self.t >= self.v5_bot_next:
                self.v5_bot_next = self.t + 8  # busy now; try again soon
                if self.options["v5_bot_roam"] and self.options["life_enabled"] and self.state in ("idle", "sit", "act", "walk"):
                    self.v5_bot_start()
            return
        if not self.v5_bot_free():
            self.v5_bot_home()
            return
        bot["t"] += dt
        if bot.get("far"):
            self.v10_far_step(bot, dt)
            if self.live and self.v5_bot:
                self.v5_bot_show(bot)
            return
        if bot["phase"] == "job":
            if bot["t"] >= 6.5:
                bot.update(phase="walk", t=0.0, job="", say="")
        else:
            goal, job = bot["plan"][0] if bot["plan"] else (self.x + CX - (13 * P), "")
            goal = clamp(goal, bot["area"][0] + 50, bot["area"][1] - 50)
            gap = goal - bot["x"]
            bot["dir"] = 1 if gap >= 0 else -1
            bot["x"] += clamp(gap, -78 * dt, 78 * dt)
            if abs(gap) < 3:
                if job:
                    bot["plan"].pop(0)
                    bot.update(phase="job", t=0.0, job=job, say=self.V5_BOT_JOBS[job])
                else:
                    self.v5_bot_home()
                    if self.state in ("idle", "sit", "walk"):
                        self.wave = 0.0 if self.v6_who() == "bot" else 1.4  # welcome back
                    return
            elif not bot["plan"] and bot["t"] > 40:  # Clawd keeps moving away; stop chasing
                self.v5_bot_home()
                return
        if self.live:
            self.v5_bot_show(bot)

    def v5_bot_show(self, bot):
        if self.v5_bot_window is None:
            win = tk.Toplevel(self.root)
            win.withdraw()
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.attributes("-transparentcolor", TRANS)
            self.v5_bot_canvas = tk.Canvas(win, width=180, height=96, bg=TRANS, highlightthickness=0)
            self.v5_bot_canvas.pack()
            self.v5_bot_canvas.bind("<Button-3>", self.popup)
            win.update_idletasks()
            hwnd = user32.GetParent(win.winfo_id())
            if hwnd:
                user32.SetWindowLongW(hwnd, -20, user32.GetWindowLongW(hwnd, -20) | 0x08000000)
            self.v5_bot_window = win
        place = (int(bot["x"]) - 90, int(bot["y"]) - 96)
        if place != self.v5_bot_geom and (self.t >= bot.get("move", 0) or not self.v5_bot_visible):
            bot["move"] = self.t + .035
            self.v5_bot_geom = place
            self.v5_bot_window.geometry(f"180x96{place[0]:+d}{place[1]:+d}")
        if self.t >= bot["frame"]:
            bot["frame"] = self.t + .08
            self.v5_bot_draw(bot, self.v5_bot_canvas)
        if not self.v5_bot_visible:
            self.v5_bot_window.deiconify()
            self.v5_bot_visible = True

    def v5_bot_draw(self, bot, canvas):
        canvas.delete("all")
        unit, x, y, t, job = max(2, round(P * .48)), 90, 96, bot["t"], bot["job"]
        floor = y - 3.5 * unit

        def px(dx, dy, w, h, color):
            canvas.create_rectangle(round(x + dx * unit), round(floor + dy * unit), round(x + (dx + w) * unit),
                                    round(floor + (dy + h) * unit), fill=color, width=0)

        hop = abs(math.sin(t * 9)) * 1.4 * unit if bot["phase"] == "walk" else 0
        body, self.c = self.c, canvas
        try:
            self.ag_draw_buddy(x, floor - hop, unit, blink=job == "nap" or self.t % 4.8 < .15,
                               arm_lift=1.2 if job in ("sweep", "water") else 1.8 + math.sin(t * 11) if job == "wave" and t < 5 else 0)
        finally:
            self.c = body
        if job == "sweep":
            sway = math.sin(t * 7) * 2
            canvas.create_line(x + 5 * unit, floor - 2 * unit, x + (8 + sway) * unit, floor + 2.6 * unit, fill="#8a5a3c", width=2)
            px(6.8 + sway, 2.3, 2.6, 1.2, "#e2bd74")
            for i in range(3):
                px(10 + i * 1.6 + sway * .4, 2.6 - (t * 2 + i) % 1.6, .6, .6, "#cfc6bb")
        elif job == "scan":
            reach = 9 + math.sin(t * 2.4) * 5
            canvas.create_polygon(x + 4 * unit, floor - 6 * unit, x + reach * unit, floor + 3.4 * unit,
                                  x + (reach + 4) * unit, floor + 3.4 * unit, fill="#9ef8ff", outline="")
        elif job == "nap":
            canvas.create_text(x + 9 * unit, floor - (11 + math.sin(t * 2)) * unit, text="z z", fill="#b9c6ff",
                               font=("Segoe UI", 9, "bold"))
        elif job == "water":
            px(6, -2.4, 3, 2, "#4f98c9")
            px(9, -2.2, 1.6, .6, "#4f98c9")
            for i in range(3):
                px(10.6 + i * .5, -1.4 + (t * 5 + i * 1.3) % 4, .35, .7, "#a9d9f2")
            grow = min(1.0, t / 5)
            px(11.2, 3.4 - 3 * grow, .5, 3 * grow, "#5fa86c")
            if grow > .8:
                px(10.4, -.8, 2, 1.6, "#f0718d")
        elif job == "look":
            px(5, -7.6, 3.4, 1.4, "#30344c")
            px(8.2, -7.9, .6, 2.0, "#70a9cc")
        if bot["say"] and t < 3.2:
            text = canvas.create_text(x, 13, text=bot["say"], font=("Segoe UI", -11, "bold"), fill="#3A2921")
            l, top, r, b = canvas.bbox(text)
            canvas.tag_lower(canvas.create_rectangle(l - 6, top - 3, r + 6, b + 3, fill="#FFF7E9", outline="#D99979"), text)

    # ---------------- v6_: Clawd's world remembers ----------------
    V6_NATURE = {  # strongest trait -> (how it is said, what it changes)
        "Meraklı": ("meraklı", {"think": 1.8, "read": 1.8, "fish": 1.3}),
        "Çalışkan": ("titiz", {"hammer": 2.0, "laptop": 2.0, "coffee": 1.2}),
        "Oyuncu": ("oyunbaz", {"dance": 2.0, "juggle": 2.0}),
        "Sakin": ("ağırkanlı", {"coffee": 1.8, "fish": 1.8, "read": 1.4, "dance": .5}),
        "Cesur": ("gözü pek", {"juggle": 1.6, "hammer": 1.4}),
        "Şefkatli": ("yufka yürekli", {"paint": 2.0, "think": 1.2}),
    }
    V6_TEACHES = {"read": "Meraklı", "think": "Meraklı", "hammer": "Çalışkan", "laptop": "Çalışkan",
                  "dance": "Oyuncu", "juggle": "Oyuncu", "coffee": "Sakin", "fish": "Sakin", "paint": "Şefkatli"}
    V6_POSES = {
        "dangle": lambda t, side, arc: {"bob": P * .75, "legs": t, "look": (math.sin(t * .8) * .7, .35)},
        "lean": lambda t, side, arc: {"rot": side * .3 * arc, "look": (side * .8, .8), "arms": (-.8 * arc, -.8 * arc)},
        "doze": lambda t, side, arc: {"shut": True, "rot": .1 * max(0.0, math.sin(t * 1.6)) * side, "sq": .2 * arc},
        "huff": lambda t, side, arc: {"rot": -side * .06 * arc, "look": (-side * .9, -.5), "sq": .25 * arc, "arms": (.7, .7)},
        "sniff": lambda t, side, arc: {"rot": side * .17 * arc, "look": (side * .9, .1), "bob": -1.5 * abs(math.sin(t * 9)) * arc},
        "purr": lambda t, side, arc: {"shut": True, "rot": .08 * math.sin(t * 4) * arc, "sq": .14 * arc + .03 * math.sin(t * 40)},
        "rub": lambda t, side, arc: {"shut": True, "sq": .12 * arc, "rot": .05 * math.sin(t * 6) * arc, "arms": (-1.8 + .55 * math.sin(t * 14), -1.8 - .55 * math.sin(t * 14))},
        "snoop": lambda t, side, arc: {"rot": side * (.24 * arc if t % 1.7 < 1.2 else .05), "look": (side * .9, -.5), "arms": (-.7, 0.0) if side < 0 else (0.0, -.7)},
        "nod": lambda t, side, arc: {"bob": 4 * abs(math.sin(t * 7)) * arc, "look": (0, .4)},
        "clap": lambda t, side, arc: {"arms": (-1.6 * abs(math.sin(t * 13)),) * 2, "bob": -2 * abs(math.sin(t * 6.5))},
        "shrug": lambda t, side, arc: {"arms": (-1.5 * arc, -1.5 * arc), "rot": side * .07 * arc, "look": (side * .6, -.4)},
        "shake": lambda t, side, arc: {"rot": .13 * math.sin(t * 20) * arc, "shut": True},
        "wiggle": lambda t, side, arc: {"rot": .1 * math.sin(t * 9) * arc, "foot": .7 * max(0.0, math.sin(t * 9))},
        "Meraklı": lambda t, side, arc: {"look": (.9, .5), "rot": .1 * arc, "arms": (0.0, -.6 * arc)},
        "Çalışkan": lambda t, side, arc: {"look": (.6, .6), "arms": (0.0, .3 * math.sin(t * 14))},
        "Oyuncu": lambda t, side, arc: {"look": (.7, -.8 * abs(math.sin(t * 4.2))), "arms": (0.0, -1.2 * abs(math.cos(t * 4.2)))},
        "Sakin": lambda t, side, arc: {"shut": t % 1.8 > .9, "arms": (0.0, -1.0 * arc)},
        "Cesur": lambda t, side, arc: {"arms": (-2.6 * arc, -2.6 * arc), "sq": -.2 * arc},
        "Şefkatli": lambda t, side, arc: {"shut": True, "arms": (-.6 * arc, -.6 * arc), "rot": .05 * math.sin(t * 4)},
    }
    V6_TREE_LINES = ("Ağacımız geldi, mis gibi.", "Kırmızı toplar tamam.", "Biraz da altın rengi.", "Şerit sarıyorum.",
                     "Işıklar yanıyor!", "Hediyeleri dizdim. Bakmak yok!", "Ve yıldız!")
    V6_SEASONS = {
        "ilkbahar": ("Toprak uyandı, ekim vakti!", "Tohumlar yerinde, biraz su.", "Bak, filiz verdi bile!"),
        "yaz": ("Çok sıcak, dondurma şart.", "Külah eriyor, çabuk!", "Burnuma damladı."),
        "sonbahar": ("Yaprakları topluyorum.", "Kocaman bir yığın oldu…", "Atladım!"),
        "kış": ("Sıcak çikolata yaptım.", "Bir marşmelov, bir tane daha.", "İçim ısındı."),
    }
    # code: (name, speed, when, lines for the 1st / 2nd / later visits)
    V6_GUESTS = {
        "posta": ("Postacı kuş", 120, "gündüz", ("Mektup var! İmza lütfen.", "Yine ben! Bu sefer kartpostal.", "Sana özel, elden teslim.")),
        "salyangoz": ("Salyangoz", 24, "", ("Pardon, deniz ne tarafta?", "Hâlâ yoldayım. Acelem yok.", "Denizi buldum! Selam söylemeye döndüm.")),
        "gezgin": ("Gezgin robot", 62, "", ("Bip. Dünya turundayım.", "Bip! Seni haritama işaretlemiştim.", "Bip bip! En sevdiğim durak burası.")),
        "ordek": ("Ördek ailesi", 46, "gündüz", ("Vak! Sırayı bozmayın çocuklar.", "Vak! Ufaklıklar seni özlemiş.", "Vak! Bak, artık yüzebiliyorlar.")),
        "penguen": ("Penguen", 52, "kış", ("Burası az serinmiş, sevdim.", "Geri geldim, balık getirdim.", "Seneye yine gelirim!")),
        "ates": ("Ateş böcekleri", 58, "gece", ("…parıl parıl…", "…yine karanlık, yine biz…", "…senin için dans ediyoruz…")),
    }
    V6_HELLO = (("Aa, bir misafir!", "Hoş geldin! Yolun açık olsun."), ("Seni hatırlıyorum!", "Yine beklerim."),
                ("Eski dostum gelmiş!", "Kendi evin gibi, biliyorsun."))

    def v6_init(self):
        self.v6_fell = self.v6_fell_next = self.v6_moved_next = self.v6_perch_until = self.v6_second = 0.0
        self.v6_window_next = self.t + random.uniform(15, 40)
        self.v6_seat = None
        self.v6_corner = False
        self.v6_cast = "bot"
        self.v6_later = []
        self.v6_waiting = None
        self.v6_wait_next = 0.0
        self.v6_doze_until = 0.0
        self.v6_guest = None
        self.v6_guest_next = self.t + random.uniform(420, 900)
        self.v6_tree_next = self.t + random.uniform(60, 150)
        self.v6_windows = {}  # name -> [window, canvas, geometry, visible]
        o = self.options
        num = lambda v: type(v) in (int, float) and math.isfinite(v)
        if o["v6_nature"] not in self.V6_NATURE:
            o["v6_nature"] = ""
        o["v6_guests"] = {k: min(999, v) for k, v in o["v6_guests"].items() if k in self.V6_GUESTS and type(v) is int and v > 0}
        o["v6_rel"] = {k: float(clamp(o["v6_rel"][k], -100, 100)) if num(o["v6_rel"].get(k)) else 0.0 for k in ("bot", "cat")}
        g = o["v6_grudge"]
        if not (g.get("who") in ("bot", "cat") and num(g.get("t")) and isinstance(g.get("why"), str) and isinstance(g.get("d"), str)):
            o["v6_grudge"] = {}
        row = o["v6_hours"]
        if not (isinstance(row.get("h"), list) and len(row["h"]) == 24 and all(num(x) and 0 <= x <= 11 for x in row["h"])
                and isinstance(row.get("seen"), list) and isinstance(row.get("d"), str) and type(row.get("n")) is int and row["n"] >= 0):
            o["v6_hours"] = {"h": [0.0] * 24, "seen": [], "d": "", "n": 0}
        tree = o["v6_tree"]
        if not (type(tree.get("y")) is int and type(tree.get("n")) is int and 0 <= tree["n"] <= 7 and isinstance(tree.get("d"), str)):
            o["v6_tree"] = {}

    def v6_say_later(self, text, wait=0.0):
        self.v6_later = (self.v6_later + [(self.t + wait, text)])[-3:]

    # ---- windows are places: sit on the edge, look over it, complain when it goes away
    def v6_pick(self):
        o = self.options
        if self.perch:
            if self.v6_seat != self.perch:
                self.v6_seat, self.v6_perch_until = self.perch, self.t + random.uniform(80, 150)
                self.v6_corner = False
            if self.v6_corner:
                self.v6_corner = False
                self.state, self.timer = "idle", 5.0
                self.v5_do_gesture("lean")
                self.v5_side = self.dir
                return True
            if self.t >= self.v6_perch_until:
                self.v6_seat = None
                self.v6_window_next = self.t + random.uniform(100, 190)
                self.v13_descend()
                return True
            if self.v13_pick():
                return True
            if random.random() < .4:  # the view is good for quiet things
                self.start_act(self.v7_high_act())
                return True
            choice = random.random()
            if choice < .55:
                self.state, self.timer = "sit", 9.5
                self.v5_do_gesture("dangle" if choice < .42 or self.t < self.v6_perch_until - 40 else "doze")
            elif self.xmax - self.xmin > 60:
                self.dir = 1 if self.x > (self.xmin + self.xmax) / 2 else -1
                edge = self.xmax if self.dir > 0 else self.xmin
                self.speed = 55
                self.state, self.timer = "walk", max(.1, abs(edge - self.x) / 55)
                self.v6_corner = True
            else:
                self.timer = 3.0
            return True
        waiting = o["life_enabled"] and o["ag_scenes_auto"] and self.t >= self.v5_project_next  # work first, then up again
        if o["ledges"] and self.t >= self.v6_window_next and self.t > self.last_walk and self.on_ground() and not waiting:
            self.v6_window_next = self.t + random.uniform(100, 190)
            if self.visit(False):
                self.cl_grow("Cesur", .1)
                return True
        if self.v6_tree_due() and self.t >= self.v6_tree_next and o["ag_scenes_auto"]:
            started = self.v3_play("v6_tree")
            self.v6_tree_next = self.t + (3600 if started else 20)
            return started
        return False

    def v6_window_step(self):
        if self.perch and self.state != "visit":
            seat = (self.perch, round(self.ground), round(self.xmin))
            old = getattr(self, "v6_seat_at", None)
            self.v6_seat_at = seat
            if old and old[0] == seat[0] and abs(old[1] - seat[1]) + abs(old[2] - seat[2]) > 8:
                self.squish = max(self.squish, .5)
                if self.t >= self.v6_moved_next:
                    self.v6_moved_next = self.t + 60
                    self.say("!", 1.2, True)
                    self.tell(random.choice(("Hop! Yer oynuyor!", "Deprem mi oluyor?", "Sıkı tutundum, devam et.")), 2.2)
        else:
            self.v6_seat_at = None
        if self.v6_fell and self.on_ground() and self.state in ("land", "idle") and not self.perch:
            soon = self.t - self.v6_fell < 6
            self.v6_fell = 0.0
            if soon and self.t >= self.v6_fell_next and self.caption_end <= self.t:
                self.v6_fell_next = self.t + 240
                self.tell(random.choice(("Orada oturuyordum ama…", "Haber verseydin keşke.", "Manzaram gitti.")), 2.4)

    # ---- how the three get along; a quarrel today is still felt tomorrow
    def v6_who(self):
        """The friend Clawd is upset with, or an empty string."""
        who = self.options["v6_grudge"].get("who", "")
        return who if who == "bot" and self.options["buddy_enabled"] or who == "cat" and self.options["pet_cat"] else ""

    def v6_name(self, who):
        return "Mini Codex" if who == "bot" else self.options["pet_cat"] or "Kedi"

    def v6_feel(self, who, amount):
        rel = self.options["v6_rel"]
        rel[who] = clamp(rel[who] + amount, -100.0, 100.0)

    def v6_hurt(self, who, why, amount):
        self.v6_feel(who, -amount)
        self.options["v6_grudge"] = {"who": who, "why": why, "t": time.time(), "d": self.cl_today()}

    def v6_ready_to_forgive(self):
        g = self.options["v6_grudge"]
        wait = 2.0 if self.options["v6_rel"][g["who"]] > 0 else 4.0  # good friends forgive sooner
        return not 0 <= time.time() - g["t"] < wait * 3600

    def v6_pool(self):
        o, today = self.options, self.cl_today()
        if self.v6_who():
            return ["v6_makeup"] * 9 if self.v6_ready_to_forgive() else ["v6_sulk"] * 2
        pool = ["v6_season"] * 2 if o["v6_season_day"] != today else []
        try:
            calm = (date.fromisoformat(today) - date.fromisoformat(o["v6_trouble"])).days
        except ValueError:
            calm = 9
        if not 0 <= calm < 3:  # quarrels are only worth something when they are rare
            if o["pet_cat"] and o["v5_project"].get("n", 0) >= 1:
                pool += ["v6_knock"] * 2
            if o["buddy_enabled"]:
                pool.append("v6_prank")
        return pool

    def v6_after(self, scene, manual, completed):
        self.v6_settle(scene, manual, completed)
        self.v7_after(scene, manual, completed)

    def v6_settle(self, scene, manual, completed):
        o = self.options
        if scene == "v6_tree" and completed and self.v6_tree_due():
            tree, today = self.v6_tree_row(), self.cl_today()
            tree.update(n=tree["n"] + 1, c=(tree.get("c", 0) if tree["d"] == today else 0) + 1, d=today)
        elif scene == "v6_makeup" and completed and self.v6_who():
            who = self.v6_who()
            o["v6_grudge"] = {}
            self.v6_feel(who, 18)
            self.cl_grow("Şefkatli", .2)
            self.cl_remember(f"{self.v6_name(who)} ile barıştık")
        if manual or not completed:
            return
        if scene == "v6_season":
            o["v6_season_day"] = self.cl_today()
        elif scene == "v6_knock" and o["pet_cat"]:
            o["v6_trouble"] = self.cl_today()
            self.v6_hurt("cat", "projemi devirdi", 20)
            if o["buddy_enabled"]:
                self.v6_feel("bot", 10)
            self.cl_remember(f"{o['pet_cat']} projemi devirdi, toparladık")
        elif scene == "v6_prank" and o["buddy_enabled"]:
            o["v6_trouble"] = self.cl_today()
            if self.v6_prank_hurts():
                self.v6_hurt("bot", "beni korkuttu", 14)
            else:
                self.v6_feel("bot", 6)
        elif scene in self.V4_STORIES and not scene.startswith("v6_"):
            for who, there in (("bot", o["buddy_enabled"]), ("cat", o["pet_cat"] and scene in self.V4_CAT_SCENES)):
                if there:
                    self.v6_feel(who, 3)

    def v6_prank_hurts(self):
        return self.options["v6_rel"]["bot"] < 12  # a joke between good friends stays a joke

    def v6_says(self, key):
        who = getattr(self, "v6_cast", "bot")
        name, why = self.v6_name(who), self.options["v6_grudge"].get("why", "")
        if key.startswith("mevsim"):
            return self.V6_SEASONS[self.v6_season()][int(key[-1])]
        if key == "süs":
            return self.V6_TREE_LINES[min(6, self.v6_tree_row()["n"])]
        if key == "kırıldı":
            return "Oldu. Ama sana kırgınım {cat}." if self.options["pet_cat"] else "Oldu. Eskisinden sağlam."
        if key == "şaka":
            return "Hiç komik değildi. Küstüm." if self.options["buddy_enabled"] and self.v6_prank_hurts() else "Tamam… biraz komikti."
        if key == "küs":
            return f"{name} {why}. Konuşmuyorum." if why else f"Bugün {name} ile konuşmuyorum."
        if key == "gelen":
            return f"{name} bana doğru mu geliyor?"
        return "Mini Codex çiçek getirmiş: “Özür dilerim. Bip.”" if who == "bot" else f"{name} en sevdiği balığı bana getirmiş."

    # ---- nature grows out of what he does
    def v6_nature(self):
        traits, name, now = self.options["cl_traits"], self.cl_trait_top(), self.options["v6_nature"]
        if not name or traits[name] < 5:
            return ""
        return now if now in self.V6_NATURE and traits[name] - traits.get(now, 0) < 4 else name  # nobody changes overnight

    def v6_pace(self):
        return {"Sakin": .8, "Oyuncu": 1.2, "Cesur": 1.1}.get(self.v6_nature(), 1.0) * self.v10_pace()

    def v6_learn(self, act):
        self.v7_learn(act)
        if act in self.V6_TEACHES:
            self.cl_grow(self.V6_TEACHES[act], .03)

    def v6_gestures(self):
        nature = self.v6_nature()
        out = ([nature] * 2 if nature else []) + ["nod", "wiggle" if self.options["joy"] > 50 else "shrug"]
        if self.t < self.v7_upset_until:
            out += ["huff"] * 3
        if self.v6_who():
            out += ["huff"] * 2
        if self.t < self.v6_doze_until:
            out += ["doze"] * 6 + ["yawn"] * 2
        return out

    def v6_status(self):
        o, nature = self.options, self.v6_nature()
        out = [self.v7_habit_line(), f"Huyu: {self.V6_NATURE[nature][0]} ({self.cl_trait_word(o['cl_traits'][nature])})" if nature else "Huyu: daha yeni şekilleniyor"]
        out += self.v12_status()
        for who, there in (("bot", o["buddy_enabled"]), ("cat", o["pet_cat"])):
            if there:
                v = o["v6_rel"][who]
                word = f"kırgın, {o['v6_grudge']['why']}" if self.v6_who() == who else "çok iyi" if v >= 40 else "iyi" if v >= 12 else "biraz soğuk" if v <= -20 else "sakin"
                out.append(f"{self.v6_name(who)} ile arası: {word}")
        if o["v6_guests"]:
            out.append("Misafir defteri: " + ", ".join(f"{self.V6_GUESTS[k][0]} ×{n}" for k, n in o["v6_guests"].items()))
        return out

    # ---- knowing the user: only which hours the PC is in use, kept as 24 numbers
    def v6_usual(self, hour):
        row = self.options["v6_hours"]
        return row["n"] >= 4 and row["h"][hour] >= .5 * (1 - .9 ** row["n"]) / .1

    def v6_presence(self, now, idle):
        o, local = self.options, time.localtime(now)
        row, hour, today = o["v6_hours"], local.tm_hour, time.strftime("%Y-%m-%d", local)
        if idle < 60:
            if row["d"] != today:
                usual = [h for h in range(5, 24) if self.v6_usual(h)]
                if usual and 5 <= hour <= usual[0] - 2:
                    self.v6_say_later("Bugün erkencisin.", 8)
                row.update(h=[x * .9 for x in row["h"]], seen=[], d=today, n=min(9999, row["n"] + 1))
                self.v6_new_day(today)
                self.v8_new_day(today)
                if usual and usual[0] + 2 <= hour < 23:
                    self.v6_say_later("Geç kaldın, kapıda bekledim seni.", 8)
            if hour not in row["seen"]:
                row["seen"].append(hour)
                row["h"][hour] = min(10.0, row["h"][hour] + 1)
            if hour < 5 and row["n"] >= 4 and not self.v6_usual(hour) and o["v6_night"] != today:
                o["v6_night"] = today
                self.v6_doze_until = self.t + 2400
                self.v6_say_later("Bu saatte genelde uyurduk… Yanındayım ama.", 3)
        if self.v6_waiting is not None and idle < 5:
            away, self.v6_waiting = now - self.v6_waiting, None
            if away >= 900:
                self.v6_say_later("Seni kapıda beklerken uyuyakalmışım.", 4)
        elif (self.v6_waiting is None and 55 <= idle < 80 and self.t >= self.v6_wait_next and self.v6_usual(hour)
              and self.on_ground() and not self.perch
              and self.state in ("idle", "sit", "walk") and not self.total_on_stage() and not self.extras_focus):
            self.v6_waiting, self.v6_wait_next = now - idle, self.t + 5400
            left, _, right, _ = self.area
            door = (self.house_position[0] - 30) if o["house_enabled"] and self.house_position and not self.v9_away else left + 130 if o["v3_house_side"] == "left" else right - 130
            gap = clamp(door - CX, self.xmin, self.xmax) - self.x
            self.state, self.act, self.chasing = "walk", None, False
            self.dir, self.speed, self.timer = (1 if gap >= 0 else -1), 95, min(20.0, abs(gap) / 95)

    def v6_new_day(self, today):
        rel, g = self.options["v6_rel"], self.options["v6_grudge"]
        self.v6_tree_next = self.t + random.uniform(60, 150)
        for who in rel:
            rel[who] = round(rel[who] * .93, 2)
        if self.v6_who() and g["d"] != today:
            self.v6_say_later(f"{self.v6_name(g['who'])} geçen gün {g['why']}. Hâlâ biraz kırgınım.", 25)
        nature = self.v6_nature()
        if nature and nature != self.options["v6_nature"]:
            self.options["v6_nature"] = nature
            word = self.V6_NATURE[nature][0]
            self.v6_say_later(f"Düşündüm de, ben galiba {word} biriyim.", 60)
            self.cl_remember(f"{word} biri olduğumu fark ettim")

    # ---- seasons and special days
    def v6_season(self, month=None):
        month = month or time.localtime(time.time()).tm_mon
        return ("kış", "ilkbahar", "yaz", "sonbahar")[month % 12 // 3]

    def v6_tree_time(self):
        d = time.localtime(time.time())
        return (d.tm_mon == 12 and d.tm_mday >= 15) or (d.tm_mon == 1 and d.tm_mday <= 6)

    def v6_tree_row(self):
        d = time.localtime(time.time())
        year = d.tm_year - (d.tm_mon == 1)
        if self.options["v6_tree"].get("y") != year:
            self.options["v6_tree"] = {"y": year, "n": 0, "d": "", "c": 0}
        return self.options["v6_tree"]

    def v6_tree_due(self):
        if not self.v6_tree_time():
            return False
        row = self.v6_tree_row()
        d = time.localtime(time.time())
        behind = d.tm_mon == 1 or row["n"] < d.tm_mday - 24
        done = row.get("c", 0) if row["d"] == self.cl_today() else 0
        return row["n"] < 7 and done < (2 if behind else 1)

    def v6_special(self, now, idle):
        d, o = time.localtime(now), self.options
        if idle >= 60 or not o["ag_scenes_auto"]:
            return
        if (d.tm_mon, d.tm_mday) == (1, 1) and o["v6_ny"] != d.tm_year and self.ag_can_start_auto():
            if self.v3_play("v6_newyear"):
                o["v6_ny"] = d.tm_year
        if self.ag_weather_kind() == "snow" and self.ag_can_start_auto():
            try:
                fresh = (date.fromisoformat(self.cl_today()) - date.fromisoformat(o["v6_snow"])).days > 60
            except ValueError:
                fresh = True
            if fresh and self.v3_play("v4_snowman"):
                self.tell("İlk kar! Koş, dışarı!", 3.0)
            if not fresh or self.v3_scene:
                o["v6_snow"] = self.cl_today()

    # ---- one step for all of it
    def v6_step(self, dt):
        self.v6_window_step()
        self.v6_guest_step(dt)
        if self.t < self.v6_second:
            return
        self.v6_second = self.t + 1.0
        now, idle = time.time(), idle_seconds()
        if self.options["v3_learn_enabled"]:
            self.v6_presence(now, idle)
        self.v6_special(now, idle)
        if (self.v6_later and self.t >= self.v6_later[0][0] and self.caption_end <= self.t and idle < 60
                and self.state in ("idle", "sit", "walk") and not self.extras_focus and not self.total_on_stage()):
            self.v7_tell(self.v6_later.pop(0)[1], 4.0)

    # ---- small helper windows
    def v6_open(self, name, width, height):
        row = self.v6_windows.get(name)
        if row is None:
            win = tk.Toplevel(self.root)
            win.withdraw()
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.attributes("-transparentcolor", TRANS)
            canvas = tk.Canvas(win, width=width, height=height, bg=TRANS, highlightthickness=0)
            canvas.pack()
            canvas.bind("<Button-3>", self.popup)
            win.update_idletasks()
            hwnd = user32.GetParent(win.winfo_id())
            if hwnd:
                user32.SetWindowLongW(hwnd, -20, user32.GetWindowLongW(hwnd, -20) | 0x08000000)
            row = self.v6_windows[name] = [win, canvas, None, False]
        return row

    def v6_put(self, row, x, y):
        if row[2] != (x, y):
            row[2] = (x, y)
            row[0].geometry(f"{x:+d}{y:+d}")
        if not row[3]:
            row[0].deiconify()
            row[3] = True

    def v6_window_hide(self, name):
        row = self.v6_windows.get(name)
        if row and row[3]:
            row[0].withdraw()
            row[3] = False

    def v6_hide(self):
        self.v6_window_hide("guest")
        self.v6_window_hide("not")
        self.v6_window_hide("tabela")
        self.v6_window_hide("kamp")
        self.v6_window_hide("ucak")
        self.v6_window_hide("esya")
        self.v6_window_hide("kedi_kov")

    def v6_close(self):
        self.v6_guest = None
        for row in self.v6_windows.values():
            row[0].destroy()
        self.v6_windows = {}

    def v6_draw_tree(self, px, n, t):
        """n of 7 steps done; units, ground = 0."""
        px(-.6, -1.6, 1.2, 1.6, "#835951")
        for y, w in ((-4.2, 8.0), (-6.6, 6.2), (-8.8, 4.2), (-10.4, 2.0)):
            px(-w / 2, y, w, 2.8, "#3f7d4e")
            px(-w / 2, y + 2.3, w, .5, "#2f6440")
        if n > 1:
            for x, y in ((-3, -2.6), (1.6, -3.2), (-1.2, -5.2), (1.4, -7.4)):
                px(x, y, .9, .9, "#e04858")
        if n > 2:
            for x, y in ((-.7, -2.5), (2.8, -2.4), (.9, -5.6), (-1.6, -7.6)):
                px(x, y, .9, .9, "#ffcf4d")
        if n > 3:
            for i in range(6):
                px(-3.4 + i * 1.15, -3.7 + i * .2, 1.0, .4, "#fff6e6")
                px(-2.4 + i * .8, -6.2 + i * .2, .8, .4, "#fff6e6")
        if n > 4:
            for i, (x, y) in enumerate(((-3.6, -1.9), (.4, -3.9), (2.0, -5.0), (-2.2, -4.4), (-.4, -8.4), (.6, -9.6))):
                px(x, y, .6, .6, ("#fff3a6", "#9ef8ff", "#ff9fc0")[(i + int(t * 2)) % 3])
        if n > 5:
            for x, w, h, color, tape in ((-4.6, 2.0, 1.6, "#7794dc", "#fff6e6"), (2.2, 2.4, 2.0, "#e85d75", "#ffe066"), (-2.4, 1.4, 1.1, "#ffcf4d", "#e04858")):
                px(x, -h, w, h, color)
                px(x + w / 2 - .2, -h, .4, h, tape)
        if n > 6:
            px(-.5, -12.4, 1.0, 2.2, "#ffe066")
            px(-1.1, -11.8, 2.2, 1.0, "#ffe066")

    # ---- guests walk in, talk, go; some come back
    def v6_guest_pool(self):
        d = time.localtime(time.time())
        night = d.tm_hour >= 20 or d.tm_hour < 6
        ok = {"": True, "gündüz": not night, "gece": night, "kış": self.v6_season(d.tm_mon) == "kış"}
        return [k for k, row in self.V6_GUESTS.items() if ok[row[2]]]

    def v6_guest_start(self, manual=False, code=None):
        busy = self.v6_guest or self.v5_bot or self.hidden or self.house_fullscreen or self.extras_focus or self.state in ("held", "sleep")
        if busy or not self.on_ground() or self.perch or self.total_on_stage() or self.buddy_scene:
            if manual:
                self.tell("Şimdi misafir ağırlayamam.", 2.4)
            return False
        left, _, right, bottom = self.ag_active_monitor_area(self.x + CX, self.y + BODY_Y)
        me = self.x + CX
        side = 1 if self.options["v3_house_side"] == "left" else -1  # from the side without the house
        code = code or random.choice(self.v6_guest_pool())
        start = right + 60 if side > 0 else left - 60
        stop = clamp(me + side * 130, left + 80, right - 80)
        if self.V6_GUESTS[code][1] < 40:
            start = clamp(me + side * 420, left - 60, right + 60)
        visits = self.options["v6_guests"].get(code, 0)
        if not manual:
            self.v7_happened("misafir")
        self.v6_guest = {"code": code, "x": float(start), "from": float(start), "to": float(stop), "y": bottom, "phase": "in",
                         "t": 0.0, "n": min(2, visits), "say": "", "frame": 0.0, "dir": 1 if stop > start else -1, "manual": manual}
        return True

    def v6_guest_end(self):
        self.v6_guest = None
        self.v6_guest_next = self.t + random.uniform(900, 1800)
        self.v6_window_hide("guest")

    def v6_guest_step(self, dt):
        g = self.v6_guest
        if not g:
            if self.t >= self.v6_guest_next:
                self.v6_guest_next = self.t + 15
                if self.options["v6_guests_on"] and self.options["life_enabled"] and self.ag_can_start_auto():
                    self.v6_guest_start()
            return
        if self.hidden or self.house_fullscreen or self.extras_focus or self.v3_scene or self.ag_scene or self.world_scene:
            self.v6_guest_end()
            return
        g["t"] += dt
        name, speed, _, lines = self.V6_GUESTS[g["code"]]
        if g["phase"] == "talk":
            self.near_t = 0
            if g["t"] >= 3.4 and g["say"]:
                g["say"] = ""
                if self.state in ("idle", "sit", "walk"):
                    self.tell(self.V6_HELLO[g["n"]][1], 2.6)
                    self.happy = 1.4
            if g["t"] >= 7:
                g.update(phase="out", t=0.0, dir=-g["dir"])
        else:
            goal = g["to"] if g["phase"] == "in" else g["from"]
            gap = goal - g["x"]
            g["x"] += clamp(gap, -speed * dt, speed * dt)
            if abs(gap) < 2 or g["t"] > 22:
                if g["phase"] == "out":
                    self.v6_guest_end()
                    return
                g.update(phase="talk", t=0.0, say=lines[g["n"]])
                if not g["manual"]:
                    count = self.options["v6_guests"].get(g["code"], 0) + 1
                    self.options["v6_guests"][g["code"]] = min(999, count)
                    if count in (1, 3):
                        self.cl_remember(f"{name} ilk kez uğradı" if count == 1 else f"{name} artık eski dostumuz")
                if self.state in ("idle", "sit", "walk") and self.on_ground():
                    self.state, self.act, self.timer = "idle", None, 8.0
                    self.wave = 1.6
                    self.tell(self.V6_HELLO[g["n"]][0], 2.4)
        if self.live:
            row = self.v6_open("guest", 200, 96)
            if self.t >= g["frame"]:
                g["frame"] = self.t + .07
                self.v6_put(row, int(g["x"]) - 100, int(g["y"]) - 96)
                self.v6_guest_draw(row[1], g)

    def v6_guest_draw(self, c, g):
        c.delete("all")
        u, d, t, code = 3, g["dir"], g["t"], g["code"]
        moving = g["phase"] != "talk"

        def px(x, y, w, h, color, ox=100):  # units, ground = 0, drawn facing right
            x0 = ox + x * u if d > 0 else ox - (x + w) * u
            c.create_rectangle(round(x0), round(96 + y * u), round(x0 + w * u), round(96 + (y + h) * u), fill=color, width=0)

        step = int(t * 8) % 2 if moving else 0
        if code == "posta":
            hop = abs(math.sin(t * 7)) * 5 if moving else 0
            wing = -2.4 if moving and step else 0
            px(-3, -6 - hop, 6, 4, "#64a8db"); px(1.5, -8.4 - hop, 3.4, 3.4, "#7dbbe8"); px(4.9, -7.2 - hop, 1.4, .9, "#f4b400")
            px(3.2, -7.6 - hop, .7, .7, INK); px(1.2, -9.4 - hop, 4, 1.1, "#3f5f9c"); px(-2.4, -5.6 + wing - hop, 3.4, 2, "#4b8dc0")
            px(-4.6, -5.4 - hop, 1.8, 1.2, "#4b8dc0"); px(-1, -2 - hop, .7, 2, "#f4b400"); px(1, -2 - hop, .7, 2, "#f4b400")
            px(-3.2, -3.6 - hop, 3, 2.2, "#c98a5b")
            if not moving:
                px(6.6, -5.2, 3.4, 2.4, "#fffdf6"); px(8, -4.4, .8, .8, "#e04858")
        elif code == "salyangoz":
            squeeze = .8 * math.sin(t * 3) if moving else 0
            px(-5 - squeeze, -1.4, 11 + squeeze, 1.4, "#d9b98a"); px(4.6, -3.6, 1.8, 2.6, "#d9b98a")
            px(4.8, -5.4, .5, 2, "#d9b98a"); px(6, -5.2, .5, 1.8, "#d9b98a"); px(4.6, -6, .9, .9, INK); px(5.9, -5.8, .9, .9, INK)
            px(-3.4, -6, 6.4, 4.8, "#b5714e"); px(-2.4, -7, 4.4, 1.2, "#b5714e"); px(-1.8, -4.8, 3.2, 2.6, "#d9976c"); px(-.8, -4, 1.2, 1.2, "#8b5038")
            px(-1.2, -8.6, 2.4, 1.6, "#e04858")
        elif code == "gezgin":
            tilt = .3 * math.sin(t * 9) if moving else 0
            px(-2, -4.2, 4.2, 4.2, "#30344c"); px(-1, -3.2, 2.2, 2.2, "#9ca9bc")
            px(-2.6, -9.2 + tilt, 5.6, 5, "#f0a35e"); px(-1.4, -13 + tilt, 5, 3.8, "#ffd08f"); px(-.6, -12 + tilt, 3.6, 1.8, "#30344c")
            px(.2, -11.6 + tilt, .8, .9, "#9effc2"); px(1.8, -11.6 + tilt, .8, .9, "#9effc2"); px(-4.8, -9 + tilt, 2.2, 4.4, "#8a5a3c")
            px(-4.8, -10 + tilt, 2.2, 1, "#5fa86c"); px(.8, -14.6 + tilt, .4, 1.6, "#596473"); px(.4, -15.2 + tilt, 1.2, .8, "#ff5c5c")
            px(3, -8.4 + (-3 * abs(math.sin(t * 6)) if not moving else 0), 1.6, 1.2, "#ffd08f")
        elif code == "ordek":
            for ox, k, color in ((108, 1.0, "#fffdf6"), (108 - d * 26, .55, "#ffe066"), (108 - d * 42, .55, "#ffe066")):
                bob = .5 * (int(t * 6 + ox) % 2) if moving else 0
                px(-3 * k, (-5 * k) - bob, 6 * k, 3.4 * k, color, ox); px(1.6 * k, (-8.4 * k) - bob, 3 * k, 4 * k, color, ox)
                px(4.4 * k, (-6.8 * k) - bob, 1.8 * k, .9 * k, "#ff9f43", ox); px(3 * k, (-7.4 * k) - bob, .7 * k, .7 * k, INK, ox)
                px(-1 * k, -1.7 * k, .8 * k, 1.7 * k, "#ff9f43", ox); px(1 * k, -1.7 * k, .8 * k, 1.7 * k, "#ff9f43", ox)
        elif code == "penguen":
            sway = .5 if step else -.5
            sway = sway if moving else 0
            px(-3 + sway, -11, 6, 10, "#30344c"); px(-1.6 + sway, -8, 4.4, 6.6, "#fffdf6"); px(-.6 + sway, -10, .8, .9, "#ffffff"); px(1.4 + sway, -10, .8, .9, "#ffffff")
            px(-.4 + sway, -9.8, .5, .6, INK); px(1.7 + sway, -9.8, .5, .6, INK); px(2.6 + sway, -9, 1.8, .9, "#ff9f43")
            px(-4 + sway, -8 - (2 * abs(math.sin(t * 6)) if not moving else 0), 1.2, 4.4, "#30344c"); px(-2, -1, 2, 1, "#ff9f43"); px(1, -1, 2, 1, "#ff9f43")
            px(-3 + sway, -7.4, 6.2, 1.2, "#e04858")
        else:
            for i in range(7):
                a = t * (1.1 + i * .13) + i * .9
                glow = (math.sin(t * 5 + i * 1.7) + 1) / 2
                x, y = math.sin(a) * (9 + i), -9 + math.cos(a * 1.3) * 6
                if glow > .25:
                    px(x - .5, y - .5, 1.9, 1.9, "#d8c94a")
                px(x, y, .9, .9, "#fff7a8")
        if g["say"]:
            text = c.create_text(100, 12, text=g["say"], width=188, justify="center", font=("Segoe UI", -11, "bold"), fill="#3A2921")
            l, top, r, b = c.bbox(text)
            if top < 2:
                c.move(text, 0, 2 - top); l, top, r, b = c.bbox(text)
            c.tag_lower(c.create_rectangle(l - 5, top - 2, r + 5, b + 2, fill="#FFF7E9", outline="#D99979"), text)

    # ---- props for the new gestures
    def v6_left(self):
        return bool(self.buddy_box and sum(self.buddy_box[::2]) / 2 > CX)

    def v6_front(self):
        name, t, b = self.v5_gesture, self.v5_gesture_t, self.block
        if name in self.V6_NATURE and self.v6_left():
            def b(x, y, w, h, color):
                self.block(-x - w, y, w, h, color)
        if name == "doze":
            for i in range(2):
                rise = (t * 1.6 + i * 1.5) % 3
                self.c.create_text(*self.tf((6.2 + rise) * P, (-4 - rise * 1.6) * P), text="z", fill="#b9c6ff", font=("Segoe UI", 9 + i * 2, "bold"))
        elif name == "huff":
            for i in range(3):
                b(self.v5_side * (6 + i * 1.1) - .4, -4.4 - i * .5 - t % .6, .8, .8, "#cfc6bb")
        elif name == "Meraklı":
            b(8.2, 2.0, .7, 2.0, "#8a5a3c")
            b(7.0, -1.4, 3.2, 3.2, "#c9a24d")
            b(7.5, -.9, 2.2, 2.2, "#cfeef7")
        elif name == "Çalışkan":
            b(7.0, -1.2, 4.0, 4.6, "#a56a44")
            b(7.4, -.7, 3.2, 3.8, "#fffdf6")
            for i in range(3):
                b(7.7, -.2 + i, .6, .5, "#5fa86c" if t > .7 + i * .7 else "#d9d2c6")
                b(8.6, -.1 + i, 1.7, .3, "#9c938a")
        elif name == "Oyuncu":
            y = -1.0 - 5.5 * abs(math.sin(t * 4.2))
            b(7.4, y, 1.8, 1.8, "#e04858")
            b(7.4, y + .6, 1.8, .6, "#fff6e6")
        elif name == "Sakin":
            b(6.8, -.9, 2.2, 2.0, "#fff6e6")
            b(9.0, -.5, .7, 1.0, "#fff6e6")
            b(7.5, -2.4 - (t * 1.5) % 1.2, .4, .9, "#f2efea")
        elif name == "Cesur":
            b(-7.4, -3.4, 1.4, .5, "#ffe066"); b(6.0, -3.4, 1.4, .5, "#ffe066"); b(-.3, -6.6, .6, 1.4, "#ffe066")
        elif name == "Şefkatli":
            y = -5.2 - t * 1.2
            for x, dy, w in ((-1.6, 0, 1.4), (.2, 0, 1.4), (-1.8, .7, 3.6), (-1.2, 1.5, 2.4), (-.5, 2.2, 1.0)):
                b(x, y + dy, w, .9, "#f0718d")

    # ---- the seven new stories
    def v6_scene(self, sc, phase, age, unit, buddy, cat):
        b, c, bx, by = self.block, self.c, self._bx, self._by
        who = getattr(self, "v6_cast", "bot")

        def bot(x, y=3.4, **kw):
            if buddy:
                self.ag_draw_buddy(bx + x * P, by + y * P, unit, **kw)

        def kitty(x, y=3.7, **kw):
            if cat:
                self.ag_draw_mini_cat(bx + x * P, by + y * P, unit * 1.2, **kw)

        if sc == "v6_knock":
            row = self.options["v5_project"]
            code, n = (row["k"], max(1, row["n"])) if row else ("kale", 4)
            chaos = 0.0 if phase in ("start", "run", "fixed") else min(1.0, (age - 3.8) * 3) if age < 6.6 else max(0.0, 1 - (age - 6.6) / 3.4)
            i = 0
            for _, blocks in self.V5_PROJECTS[code][1][:n]:
                for x, y, w, h, color in blocks:
                    i += 1
                    fx, fy = 8.4 + i * 37 % 71 / 10, 5.5 - h - i % 3 * .3
                    b(x + 1 + (fx - x - 1) * chaos, y + (fy - y) * chaos, w, h, color)
            bot(-11.6, arm_lift=2.0 if phase == "help" else 2.4 if phase == "crash" else 0.2)
            if phase == "run":
                kitty(-9 + (age - 2.4) * 12, 3.7 - abs(math.sin(age * 9)) * 1.6)
            elif phase == "crash":
                kitty(11.0, 3.7)
            elif phase in ("help", "fixed"):
                kitty(-6.4 if not buddy else -16.0, 4.0)
        elif sc == "v6_prank":
            out = phase != "start"
            b(7.6, 1.4, 6.0, 4.1, "#c49a6c"); b(10.2, 1.4, .8, 4.1, "#e2c79a")
            if not out:
                b(7.6, 1.1 - (.5 * abs(math.sin(age * 12)) if age > 1.8 else 0), 6.0, .7, "#a67c52")
                if buddy and age > 1.8:
                    b(9.4, .8, .6, .4, "#9EF8FF"); b(11.2, .8, .6, .4, "#9EF8FF")
            else:
                b(5.8, 1.0, 1.8, .7, "#a67c52"); b(13.6, 1.0, 1.8, .7, "#a67c52")
                y = -1.4 - (1.6 * math.sin((age - 3) * 3) if age < 4 else abs(math.sin(age * 9)) * .5 if phase == "laugh" else 0)
                if buddy:
                    bot(10.6, y, arm_lift=2.6 if phase != "end" else .2)
                else:
                    b(9.4, y, 2.6, 2.6, "#fff6e6"); b(10.4, y + 1.0, .7, .7, "#e04858"); b(9.0, y - 1.0, 3.4, 1.0, "#73d6c8")
                b(7.6, 1.4, 6.0, 1.6, "#c49a6c")
        elif sc in ("v6_sulk", "v6_makeup"):
            sulk = sc == "v6_sulk"
            if sulk:
                x = 11.6
                c.create_text(*self.tf(8.4 * P, -4.6 * P), text="…", fill="#fff6e6", font=("Segoe UI", 16, "bold"))
                b(6.9, -3.0, .3, 8.4, "#cfc6bb") if phase == "turn" else None
            else:
                x = 17 - min(1.0, age / 3.0) * 6 if phase == "start" else 11.0 if phase == "gift" else 9.6
            bounce = 3.4 - (abs(math.sin(age * 9)) * .8 if not sulk and phase == "start" else 0)
            if who == "bot":
                bot(x, bounce, arm_lift=1.8 if phase == "gift" else 0.0, eye_color="#9EB4FF" if sulk else "#9EF8FF")
                if phase == "gift":
                    b(8.2, .6, .4, 2.6, "#5fa86c"); b(7.6, -.8, 1.6, 1.5, "#f0718d"); b(8.1, -.3, .6, .5, "#ffe066")
            else:
                kitty(x, bounce + .3)
                if phase == "gift":
                    self.v4_fish(7.2, 4.4)
            if phase == "hug":
                for i in range(4):
                    rise = (age * 2 + i * 1.6) % 6
                    c.create_text(*self.tf((4 + i * 2.2) * P, (-3 - rise) * P), text="♥", fill="#f0718d", font=("Segoe UI Symbol", 9 + i % 2 * 4))
        elif sc == "v6_tree":
            n = self.v6_tree_row()["n"] + (phase != "start")
            if n:
                self.v6_draw_tree(lambda x, y, w, h, color: b(12 + x, 5.5 + y, w, h, color), min(7, n), age)
            if phase == "start":
                b(6.6, 2.6, 2.4, 2.0, "#e85d75"); b(7.6, 2.6, .4, 2.0, "#ffe066")
            bot(-11.6, arm_lift=2.4 if phase == "add" else .6)
            kitty(6.4, 4.2) if phase == "lights" else None
        elif sc == "v6_newyear":
            bot(-11.6, arm_lift=2.6 if phase != "start" else .3)
            kitty(10.6)
            b(-2.2, -6.0, 4.4, .6, "#7794dc"); b(-1.5, -7.6, 3.0, 1.6, "#e85d75"); b(-.7, -9.0, 1.4, 1.4, "#ffe066")
            if phase == "start":
                c.create_text(*self.tf(0, -12.6 * P), text=str(max(1, 3 - int(age / 1.07))), fill="#ffe066", font=("Consolas", 20, "bold"))
            else:
                for k, (x, y, color) in enumerate(((-12, -14, "#ff7a9c"), (0, -17, "#ffe066"), (12, -14, "#9ef8ff"), (6, -10, "#b58ee5"))):
                    r = ((age - 3.2) * 1.1 + k * .33) % 1.4
                    if r < 1.1:
                        for i in range(8):
                            a = i * math.tau / 8
                            b(x + math.cos(a) * r * 4.4 - .3, y + math.sin(a) * r * 4.4 + r * r - .3, .7, .7, color)
        elif sc == "v6_season":
            season = self.v6_season()
            if season == "ilkbahar":
                b(7.4, 4.4, 9.4, 1.1, "#5b3d2e")
                for i in range(4):
                    grow = 0 if phase == "start" else .5 if phase == "mid" else 2.4
                    b(8.4 + i * 2.2, 4.4 - grow, .6, grow, "#4f9a55")
                    if phase == "end":
                        b(7.9 + i * 2.2, 1.0, 1.6, 1.2, ("#f0718d", "#ffe066", "#b58ee5", "#f7b6c6")[i])
                if phase == "mid":
                    b(7.2, -1.6, 2.6, 2.0, "#4f98c9")
                    for i in range(4):
                        b(10.2 + i * .9, -.6 + (age * 6 + i) % 4.4, .35, .7, "#a9d9f2")
            elif season == "yaz":
                b(13.4, -12.4, 3.4, 3.4, "#ffd34d")
                melt = min(1.6, age * .18)
                b(7.4, .2, 1.4, 2.4, "#d9a066"); b(6.8, -1.8 + melt * .5, 2.6, 2.2 - melt * .5, "#f7b6c6"); b(7.0, -3.2 + melt, 2.2, 1.6, "#fff6e6")
                if phase != "start":
                    b(8.6, 1.0 + age * 3 % 4, .5, .8, "#f7b6c6")
                if phase == "end":
                    b(-.5, .6, 1.0, .8, "#f7b6c6")
            elif season == "sonbahar":
                size = min(1.0, .3 + age / 6)
                for i in range(34):
                    x, y = (i * .618) % 1 * 8 - 4, (i * .755) % 1 * 4
                    fly = (age - 7) * 5 if phase == "end" else 0
                    b(11.4 + x * size * (1 + fly * .12), 5.0 - max(0, y - abs(x) * .7) * size - fly * (i % 5) * .35, 1.2, .8, ("#d9713c", "#e2bd74", "#b84c4c")[i % 3])
                if phase == "start":
                    self.line([(6.6 * P, .4 * P), ((9.4 + math.sin(age * 5)) * P, 4.8 * P)], fill="#8a5a3c", width=3)
            else:
                b(6.9, .2, 2.8, 2.6, "#e04858"); b(9.7, .8, .8, 1.2, "#e04858"); b(7.1, .2, 2.4, .5, "#5b3d2e")
                for i in range(0 if phase == "start" else 1 if phase == "mid" and age < 5.2 else 2):
                    b(7.3 + i * 1.1, -.2, .9, .7, "#fff6e6")
                for i in range(3):
                    b(7.4 + i * .8, -1.6 - (age * 1.6 + i) % 2.4, .35, .9, "#f2efea")
                b(-5.5, 2.2, 11, 1.2, "#7794dc"); b(3.0, 3.2, 1.6, 2.0, "#7794dc")
            bot(-11.6, arm_lift=1.6 if phase == "mid" else .2)

    # ---------------- v7_: close to the user, high above the taskbar ----------------
    V7_TOYS = {"Meraklı": ("yildiz", "yıldız"), "Çalışkan": ("anahtar", "peluş anahtar"), "Oyuncu": ("top", "top"),
               "Sakin": ("yastik", "minik yastık"), "Cesur": ("ejder", "peluş ejderha"), "Şefkatli": ("ayi", "ayıcık")}
    V7_BAD = ("kavga", "dusus")
    V7_TALK = ("Sessiz", "Az konuşsun", "Normal")
    V7_CLOUD = "bulut"
    V7_NOTE_SIZE = (104, 100)

    def v7_init(self):
        t = self.t
        self.v7_auto = False
        self.v7_said, self.v7_spoke, self.v7_banter_ok = {}, -99.0, False
        self.v7_ptr, self.v7_speed, self.v7_slow, self.v7_wiggle = None, 0.0, 0.0, 0.0
        self.v7_far = True
        self.v7_rub, self.v7_rub_dir = [], 0
        self.v7_startle_next = self.v7_sniff_next = self.v7_pet_next = self.v7_bond_next = 0.0
        self.v7_chase_next = t + random.uniform(60, 150)
        self.v7_flight, self.v7_woozy, self.v7_woozy_until, self.v7_flip = None, 0.0, 0.0, 0.0
        self.v7_woozy_line = 0.0
        self.v7_upset_until, self.v7_sorry = 0.0, 0
        self.v7_press_t, self.v7_thanks, self.v7_thanks_line = 0.0, False, 0.0
        self.v7_segs, self.v7_cloud = {}, None
        self.v7_second, self.v7_active = 0.0, 0.0
        self.v7_turn, self.v7_half = "ok", False
        self.v7_settle, self.v7_was_asleep, self.v7_sleep_t = False, False, 0.0
        self.v7_dream, self.v7_dream_next, self.v7_nightmare = None, 0.0, ""
        self.v7_note_next, self.v7_note_due, self.v7_note_sig = t + 600, False, None
        o = self.options
        num = lambda v: type(v) in (int, float) and math.isfinite(v)
        o["v7_talk"] = o["v7_talk"] if o["v7_talk"] in (0, 1, 2) else 1
        h = o["v7_habits"]
        ok = lambda key, n: isinstance(h.get(key), list) and len(h[key]) == n and all(num(v) and 0 <= v < 1e5 for v in h[key])
        if not (ok("spot", 10) and ok("coffee", 24) and type(h.get("hour")) is int and -1 <= h["hour"] < 24
                and isinstance(h.get("last"), str) and type(h.get("naps")) is int
                and h.get("toy") in ("", *(row[0] for row in self.V7_TOYS.values()))):
            o["v7_habits"] = {"spot": [0.0] * 10, "coffee": [0.0] * 24, "hour": -1, "last": "", "naps": 0, "toy": ""}
        d = o["v7_day"]
        if not (isinstance(d.get("d"), str) and isinstance(d.get("e"), list) and all(isinstance(e, str) for e in d["e"])):
            o["v7_day"] = {"d": "", "e": []}
        n = o["v7_note"]
        if not (isinstance(n.get("k"), str) and isinstance(n.get("d"), str) and num(n.get("x"))):
            o["v7_note"] = {}

    def v7_free(self):
        """Nothing else is going on, so small reactions are welcome."""
        return bool(self.state in ("idle", "sit", "walk") and self.on_ground() and not self.total_on_stage()
                    and not self.extras_focus and not self.hidden and not self.buddy_scene and not self.world_menu_open
                    and not self.magic_star and not self.extras_cookie and not self.v7_woozy_until
                    and self.t >= max(self.extras_shelter, self.extras_study_until, self.cl_welcome_until)
                    and not self.world_pet_in_house())

    # ---- fewer words: automatic lines have a budget, the rest is said with the body
    def v7_tell(self, text, duration=3):
        """A line that must be seen, whatever the talking level is."""
        auto, self.v7_auto = self.v7_auto, False
        self.tell(text, duration)
        self.v7_auto = auto

    def v7_hush(self, text):
        """True when an automatic line stays unsaid."""
        manual = (self.v3_scene and self.v3_scene_manual or self.ag_scene and self.ag_scene_manual
                  or self.world_scene and self.world_scene_manual or self.v6_guest and self.v6_guest["manual"])
        if manual or self.t < self.manual_end or time.monotonic() - self.last_contact < 8:
            return False
        if self.v8_sign:
            return True
        level = self.options["v7_talk"]
        if self.cl_banter_step == 1:  # the answer belongs to the question
            return not self.v7_banter_ok
        beat = self.v3_scene_meta.get("beat", 0) if self.v3_scene else 0
        ending = (self.v3_scene in self.V4_STORIES and beat >= len(self.V4_STORIES[self.v3_scene][6])
                  or self.v3_scene == "v5_project" and beat >= 1)
        fresh = self.t - self.v7_said.get(text, -9999.0) >= (1200 if level == 1 else 300)
        ok = level > 0 and fresh and (level == 2 or ending or self.t - self.v7_spoke >= 40)
        if self.cl_banter_step == 0:
            self.v7_banter_ok = ok
        if ok:
            self.v7_said[text] = self.v7_spoke = self.t
            if len(self.v7_said) > 60:
                self.v7_said.pop(next(iter(self.v7_said)))
            return False
        if not self.emote:
            self.say("dots" if text.endswith("…") else "?" if text.endswith("?") else "!" if text.endswith("!") else "note", 1.6)
        if self.v7_free() and self.state != "walk" and not self.v5_gesture:
            self.v5_do_gesture("shrug" if text.endswith("…") else "clap" if text.endswith("!") else "nod")
        return True

    def v7_talk_refresh(self, menu):
        menu.delete(0, "end")
        for i, label in enumerate(self.V7_TALK):
            menu.add_command(label=("✓ " if i == self.options["v7_talk"] else "    ") + label, command=lambda v=i: self.v7_set_talk(v))

    def v7_set_talk(self, level):
        self.options["v7_talk"] = level
        self.save()

    # ---- the mouse is somebody
    def v7_mouse_step(self, dt):
        old, self.v7_ptr = self.v7_ptr, self.ptr
        if old is None or dt <= 0 or not self.options["v7_mouse"] or not self.v7_free():
            self.v7_rub.clear()
            self.v7_slow = self.v7_wiggle = self.v7_speed = 0.0
            return
        dx, dy = self.ptr[0] - old[0], self.ptr[1] - old[1]
        self.v7_speed += (math.hypot(dx, dy) / dt - self.v7_speed) * min(1.0, dt * 8)
        speed, (cx, cy) = self.v7_speed, self.world_center()
        ex, ey = self.ptr[0] - cx, self.ptr[1] - cy
        away = math.hypot(ex, ey)
        self.v7_far = self.v7_far or away > 260
        if away < 150 and speed > 1900 and self.t >= self.v7_startle_next:
            self.v7_startle(-1 if ex > 0 else 1)
            return
        if abs(ex) < HW + 8 and abs(ey) < FEET + 14:  # stroking: back and forth over the body
            way = 1 if dx > 1 else -1 if dx < -1 else 0
            if way and way != self.v7_rub_dir:
                self.v7_rub_dir = way
                self.v7_rub = [s for s in self.v7_rub if self.t - s < 2.4] + [self.t]
            if len(self.v7_rub) >= 4 and self.t >= self.v7_pet_next:
                self.v7_pet()
                return
        else:
            self.v7_rub.clear()
        self.v7_slow = self.v7_slow + dt if 40 < away < 170 and speed < 260 else 0.0
        if self.v7_slow > .9 and self.v7_far and self.t >= self.v7_sniff_next and self.state != "walk":
            self.v7_far = False
            self.v7_sniff_next = self.t + random.uniform(30, 60)
            self.v5_do_gesture("huff" if self.t < self.v7_upset_until else "sniff")
            self.v5_side = 1 if ex > 0 else -1
        teasing = 170 < away < 480 and abs(ey) < 170 and 250 < speed < 1700
        self.v7_wiggle = self.v7_wiggle + dt if teasing else max(0.0, self.v7_wiggle - dt * .5)
        if (self.v7_wiggle > 1.6 and self.t >= self.v7_chase_next and self.options["level"] and self.options["energy"] > 30
                and not self.perch and self.t >= self.v7_upset_until):
            self.v7_wiggle = 0.0
            self.v7_chase_next = self.t + random.uniform(150, 320)
            if random.random() < .6:
                self.chase()

    def v7_startle(self, way):
        self.v7_startle_next = self.t + random.uniform(25, 50)
        self.v5_gesture = ""
        self.squish = .45
        self.say("!", 1.2, True)
        self.v12_trust_add(-0.3)
        if not self.perch:
            self.act, self.state, self.chasing, self.glide_pending = None, "fly", False, False
            self.vx, self.vy = way * 170, -270

    def v7_pet(self):
        self.v7_rub.clear()
        self.v7_pet_next = self.t + 7
        self.contact()
        if self.t < self.v7_upset_until:
            self.v7_forgive()
        if self.state == "walk":
            self.state, self.timer, self.chasing = "idle", 3.5, False
        self.timer = max(self.timer, 3.2)
        self.v5_do_gesture("purr")
        self.v12_trust_add(1.0)
        self.heart_cd = 12.0
        self.say("heart", 2.0, True)
        if self.t >= self.v7_bond_next:
            self.v7_bond_next = self.t + 60
            self.bond("Okşama")

    # ---- being thrown is not nothing
    def v7_bump(self, speed):
        """The side of the screen, hit at this speed."""
        if self.state != "fly" or not self.v7_flight or speed < 420:
            return
        self.v7_flight["bumps"] += 1
        self.squish, self.dizzy = .6, max(self.dizzy, .7)
        self.say("!", .8, True)
        side = -1 if self.x <= self.xmin else 1
        for _ in range(7):
            self.puff(side * HW, random.uniform(-20, 20), -side * random.uniform(30, 140), random.uniform(-80, 60))

    def v7_released(self, speed):
        self.v7_flight = {"speed": speed, "bumps": 0} if speed > 650 else None
        self.v7_thanks = speed < 250 and self.t - self.v7_press_t > .5 and self.ground - self.y < 45
        self.v7_places()  # any visible window can catch him

    def v7_upset(self):
        self.v7_upset_until, self.v7_sorry = self.t + 180, 0
        self.v7_happened("dusus")
        self.v12_trust_add(-1.5)

    def v7_forgive(self):
        self.v7_upset_until = 0.0
        self.happy = 1.6
        self.v7_tell("Tamam, affettim.", 2.4)

    def v7_click(self):
        """True when a sulking Clawd does not want to be cuddled yet."""
        if self.t >= self.v7_upset_until:
            return False
        self.v7_sorry += 1
        if self.v7_sorry >= 3:
            self.v7_forgive()
            return False
        if self.y >= self.ground - 1:
            self.state, self.timer = "idle", 3.0
            self.v5_do_gesture("huff")
        else:
            self.state, self.vx, self.vy = "fly", 0.0, 0.0
        self.say("dots", 1.4, True)
        return True

    def v7_throw_step(self, dt):
        if self.v7_woozy_until:
            if self.state not in ("idle", "walk", "sit") or not self.on_ground() or self.total_on_stage():
                self.v7_woozy_until = 0.0
            elif self.t >= self.v7_woozy_until:
                self.v7_woozy_until = 0.0
                self.state, self.timer = "idle", 2.5
                self.v5_do_gesture("shake")
                if self.t >= self.v7_woozy_line:
                    self.v7_woozy_line = self.t + 90
                    self.v7_tell("Dünya hâlâ dönüyor…", 2.4)
            else:
                self.dizzy = max(self.dizzy, .2)
                if self.t >= self.v7_flip:
                    self.v7_flip = self.t + random.uniform(.35, .9)
                    self.dir = -self.dir
                self.state, self.speed, self.timer, self.chasing = "walk", 42, 1.0, False
                self.rot = .2 * math.sin(self.t * 5)
            return
        if self.state in ("idle", "land") and self.on_ground():
            if self.v7_flight and self.state == "idle":
                f, self.v7_flight = self.v7_flight, None
                if f["bumps"] or f["speed"] > 1700:
                    self.v7_woozy_until = self.t + min(5.0, 2.2 + .9 * f["bumps"])
                    self.v12_trust_add(-1.0)
                    if f["bumps"] >= 2:
                        self.v7_happened("dusus")
            elif self.v7_thanks:
                self.v7_thanks = False
                self.happy = 1.4
                self.say("heart", 1.6, True)
                self.v12_trust_add(0.5)
                if self.t < self.v7_upset_until:
                    self.v7_forgive()
                elif self.t >= self.v7_thanks_line:
                    self.v7_thanks_line = self.t + 600
                    self.v7_tell("Yumuşak iniş, sağ ol.", 2.4)

    # ---- up there: every window with a free top edge, or a small cloud when there is none
    def v7_places(self):
        """hwnd -> the widest visible piece of its top edge, as x positions. Only rectangles are read."""
        wl, wt, wr, wb = self.area
        out, above = {}, []
        for hwnd in top_windows():
            r = bounds(hwnd)
            if r is None:
                continue
            free = [(max(wl, r.left), min(wr, r.right))]
            for a in above:
                if a.top - 6 <= r.top <= a.bottom:
                    free = [(l, h) for x0, x1 in free for l, h in ((x0, min(x1, a.left)), (max(x0, a.right), x1)) if h - l > 0]
            if free and self.ledge(hwnd, False):
                x0, x1 = max(free, key=lambda f: f[1] - f[0])
                if x1 - x0 >= 2 * (HW + P) + 36:
                    out[hwnd] = (x0 + HW + P - CX, x1 - HW - P - CX)
            above.append(r)
            if r.left <= wl and r.right >= wr and r.top <= wt and r.bottom >= wb - 2:
                break  # nothing below this one can be seen
        self.v7_segs = out
        return out

    def v7_make_cloud(self):
        wl, wt, wr, wb = self.area
        side = 1 if self.options["v3_house_side"] == "left" else -1  # the margin away from the house
        if random.random() < .25:
            side = -side
        mid = wl + 74 if side < 0 else wr - 74
        top = wt + random.uniform(.24, .56) * (wb - wt)
        self.v7_cloud = (mid - CX - 16, mid - CX + 16, max(top, wt + 10 * P + 60) - BODY_Y - FEET)

    def v7_place(self):
        """Where to go next. Keeps the window in use as the first choice, but not the only one."""
        places = list(self.v7_places())
        if self.candidate and self.ledge(self.candidate) and self.candidate not in places and not self.v7_segs:
            places.append(self.candidate)
        if places and random.random() < .85:
            return self.candidate if self.candidate in places and random.random() < .4 else random.choice(places)
        self.v7_make_cloud()
        return self.V7_CLOUD

    def v7_high_act(self):
        last = self.v5_recent[-1] if self.v5_recent else ""
        act = random.choice([a for a in ("read", "coffee", "think", "fish", "juggle") if a != last])
        self.v5_recent = (self.v5_recent + [act])[-6:]
        return act

    def v7_seat_ok(self):
        if self.perch == self.V7_CLOUD:
            return True
        seg = self.v7_places().get(self.perch)
        return bool(seg and seg[0] - 30 <= self.x <= seg[1] + 30)

    def v7_seat_step(self):
        """Once a second while sitting up there."""
        if self.perch == self.V7_CLOUD:
            if self.near_t > 5 and time.monotonic() - self.last_contact > 10:  # the user needs that corner
                self.v6_window_next = self.t + random.uniform(60, 120)
                self.leave_perch(True)
        elif self.live and not self.v7_seat_ok():
            self.v6_fell = self.t
            self.leave_perch(True)

    # ---- the day leaves traces: dreams, habits
    def v7_happened(self, code):
        day, today = self.options["v7_day"], self.cl_today()
        if day["d"] != today:
            day.update(d=today, e=[])
        if code in day["e"]:
            day["e"].remove(code)
        day["e"] = (day["e"] + [code])[-6:]

    def v7_spot(self):
        """Index of the favourite tenth of the screen, or -1."""
        spot = self.options["v7_habits"]["spot"]
        total = sum(spot)
        return spot.index(max(spot)) if total >= 600 and max(spot) >= .22 * total else -1

    def v7_learn(self, act):
        h = self.options["v7_habits"]
        if act == "coffee" and h["hour"] < 0:
            h["coffee"][time.localtime(time.time()).tm_hour] += 1
            if sum(h["coffee"]) >= 6:
                h["hour"] = h["coffee"].index(max(h["coffee"]))
                self.cl_remember(f"saat {h['hour']}:00 kahvesi alışkanlığım oldu")

    def v7_adopt_toy(self):
        h = self.options["v7_habits"]
        h["naps"] = min(9999, h["naps"] + 1)
        if not h["toy"] and h["naps"] >= 4:
            h["toy"], name = self.V7_TOYS.get(self.v6_nature(), self.V7_TOYS["Şefkatli"])
            self.cl_remember(f"uyurken sarılacak bir {name} buldum")

    def v7_habit_line(self):
        h, out = self.options["v7_habits"], []
        spot = self.v7_spot()
        if spot >= 0:
            out.append("ekranın " + ("sol ucunu" if spot < 2 else "sol tarafını" if spot < 4 else "ortasını" if spot < 6 else "sağ tarafını" if spot < 8 else "sağ ucunu") + " seviyor")
        if h["hour"] >= 0:
            out.append(f"saat {h['hour']}:00 " + ("çayı" if self.v12_is_tea() else "kahvesi"))
        if h["toy"]:
            out.append("uyku arkadaşı " + dict(self.V7_TOYS.values())[h["toy"]])
        return "Alışkanlıkları: " + (", ".join(out) if out else "henüz oluşuyor")

    def v7_pick(self):
        """Things he does because he always does them."""
        h = self.options["v7_habits"]
        if self.v7_settle:
            self.v7_settle = False
            if self.on_ground() and not self.perch:
                self.state, self.timer = "sit", random.uniform(12, 22)
                return True
        if self.perch or not self.on_ground():
            return False
        if h["hour"] == time.localtime(time.time()).tm_hour and h["last"] != self.cl_today():
            h["last"] = self.cl_today()
            self.start_act("coffee")
            self.tell("Çay saatim geldi." if self.v12_is_tea() else "Kahve saatim geldi.", 2.6)
            return True
        spot = self.v7_spot()
        if spot >= 0 and random.random() < .1:
            gap = self.xmin + (spot + .5) / 10 * (self.xmax - self.xmin) - self.x
            self.state, self.chasing, self.dir, self.speed = "walk", False, 1 if gap >= 0 else -1, 70
            self.timer = max(.1, abs(gap) / 70)
            self.v7_settle = True
            return True
        return False

    def v7_dream_pool(self):
        day, o = self.options["v7_day"], self.options
        try:
            recent = (date.fromisoformat(self.cl_today()) - date.fromisoformat(day["d"])).days in (0, 1)
        except ValueError:
            recent = False
        out = [e for e in day["e"] if e in ("kavga", "dusus", "misafir", "proje", "agac")] * 3 if recent else []
        return out + ["kurabiye"] * (4 if o["hunger"] > 50 else 1) + ["uzay", "balik"]

    def v7_sleep_step(self, dt):
        asleep = self.state == "sleep" and not self.world_pet_in_house()
        if asleep and not self.v7_was_asleep:
            self.v7_sleep_t = 0.0
            self.v7_dream_next = self.t + random.uniform(6, 11)
            self.v7_adopt_toy()
        self.v7_was_asleep = asleep
        if not asleep:
            self.v7_dream = None
            return
        self.v7_sleep_t += dt
        if self.v7_dream:
            self.v7_dream["t"] += dt
            bad = self.v7_dream["k"] in self.V7_BAD
            if bad and self.v7_dream["t"] >= 6 and self.v7_nightmare != self.cl_today() and not self.following and not self.house_bed and not self.ag_night_phase:
                self.v7_nightmare, self.v7_dream = self.cl_today(), None
                self.state, self.timer, self.squish = "idle", 4.0, .6
                self.say("!", 1.4, True)
                self.tell("Oh, rüyaymış…", 2.6)
            elif self.v7_dream["t"] >= 8:
                self.v7_dream = None
                self.v7_dream_next = self.t + random.uniform(14, 28)
        elif self.t >= self.v7_dream_next:
            self.v7_dream = {"k": random.choice(self.v7_dream_pool()), "t": 0.0}

    # ---- small surprises left on the desktop
    def v7_note_kind(self):
        o, hour = self.options, time.localtime(time.time()).tm_hour
        today = o["v7_day"]["e"] if o["v7_day"]["d"] == self.cl_today() else []
        out = ["biz", "biz", "cicek"]
        if self.v7_active >= 3 * 3600:
            out += ["calis"] * 6
        if hour >= 23 or hour < 5:
            out += ["gec"] * 6
        out += ["proje"] * 3 * ("proje" in today) + ["misafir"] * 3 * ("misafir" in today) + ["kedi"] * bool(o["pet_cat"])
        return random.choice(out)

    def v7_leave_note(self, manual=False):
        if not self.on_ground() or self.perch or self.total_on_stage() or self.state == "sleep":
            if manual:
                self.tell("Yere inince çizerim.", 2.4)
            return False
        self.start_act("paint")
        self.timer = 5.0
        if manual:
            self.manual_end = self.t + 5
        self.v7_note_due = True
        return True

    def v7_note_place(self):
        """Next to where he drew it, but clear of the house."""
        wl, _, wr, _ = self.area
        width = self.V7_NOTE_SIZE[0]
        x = self.x + CX + (HW + 14 if self.x < (self.xmin + self.xmax) / 2 else -HW - 14 - width)
        room = 400 if self.options["house_enabled"] and not self.v9_away else 0
        left = self.options["v3_house_side"] == "left"
        low, high = wl + 8 + (room if left else 0), wr - width - 8 - (0 if left else room)
        return clamp(x, low, high) if high > low else clamp(x, wl + 8, wr - width - 8)

    def v7_note_step(self):
        o = self.options
        note, today = o["v7_note"], self.cl_today()
        if self.v7_note_due and self.state != "act" and self.on_ground():
            self.v7_note_due = False
            o["v7_note"] = note = {"k": self.v7_note_kind(), "d": today, "x": round(self.v7_note_place())}
            self.happy = 1.6
            self.v7_tell("Sana bir şey bıraktım.", 2.8)
            self.save()
        elif (self.live and o["v7_notes"] and note.get("d") != today and self.v7_active >= 2400 and self.t >= self.v7_note_next
              and not self.v7_note_due and self.ag_can_start_auto() and self.v7_free()):
            self.v7_note_next = self.t + 900
            if random.random() < .5:
                self.v7_leave_note()
        if not note.get("k") or note["d"] != today or self.hidden or self.house_fullscreen or not self.live:
            self.v6_window_hide("not")
            return
        width, height = self.V7_NOTE_SIZE
        row = self.v6_open("not", width, height)
        sig = (note["k"], note["d"])
        if sig != self.v7_note_sig:
            self.v7_note_sig = sig
            row[1].bind("<Button-1>", lambda e: self.v7_note_taken())
            row[1].configure(cursor="hand2")
            self.v7_note_draw(row[1], note["k"])
        wl, _, wr, floor = next((a for a in screens() if a[0] <= note["x"] < a[2]), work_area())
        self.v6_put(row, int(clamp(note["x"], wl, wr - width)), int(floor - height - 4))

    def v7_note_taken(self):
        self.options["v7_note"]["k"] = ""
        self.v6_window_hide("not")
        self.contact()
        self.happy = 2.0
        self.say("heart", 2.0, True)
        self.save()

    def v7_note_draw(self, c, kind):
        c.delete("all")
        c.create_polygon(6, 10, 98, 6, 100, 94, 9, 97, fill="#fff8e4", outline="#dcc9a0", width=1)
        c.create_polygon(40, 2, 66, 0, 67, 11, 41, 13, fill="#f3c6cf", outline="")

        def px(x, y, w, h, color):
            c.create_rectangle(x, y, x + w, y + h, fill=color, outline="")

        def clawd(x, y, u=3):
            px(x, y, 11 * u, 7 * u, CLAY)
            px(x - 1.6 * u, y + 3 * u, 1.6 * u, 1.6 * u, CLAY); px(x + 11 * u, y + 3 * u, 1.6 * u, 1.6 * u, CLAY)
            for i in (1, 3, 7, 9):
                px(x + i * u, y + 7 * u, u, 2 * u, CLAY)
            px(x + 2 * u, y + 2 * u, u, 2 * u, INK); px(x + 8 * u, y + 2 * u, u, 2 * u, INK)

        def heart(x, y, u=2, color="#e5486d"):
            for i, (a, b) in enumerate(((1, 2), (0, 7), (0, 7), (1, 6), (2, 5), (3, 4))):
                px(x + a * u, y + i * u, (b - a) * u, u, color)
            px(x + 4 * u, y, 2 * u, u, color)

        text = {"calis": "Bugün çok çalıştın.", "gec": "Geç oldu. Su iç, uyu.", "proje": "Bak ne yapıyorum!", "misafir": "Bugün misafirim vardı.",
                "kedi": f"{self.options['pet_cat'] or 'Kedi'} ve ben", "biz": "Sen varken güzel.", "cicek": "Bu senin."}.get(kind, "")
        if kind == "cicek":
            for x, y, color in ((34, 34, "#f0718d"), (52, 26, "#ffd34d"), (68, 36, "#b58ee5")):
                px(x + 3, y + 6, 2, 62 - y, "#5fa86c")
                for a, b in ((0, 3), (6, 3), (3, 0), (3, 6)):
                    px(x + a, y + b, 3, 3, color)
                px(x + 3, y + 3, 3, 3, "#fff6e6")
        elif kind == "gec":
            px(18, 18, 72, 46, "#30344c")
            c.create_oval(62, 22, 80, 40, fill="#ffe08a", outline=""); c.create_oval(57, 20, 75, 37, fill="#30344c", outline="")
            for x, y in ((26, 26), (38, 34), (48, 24), (84, 48)):
                px(x, y, 2, 2, "#fff6e6")
            clawd(30, 42, 2)
        elif kind == "proje":
            done, row = self.options["v5_done"], self.options["v5_project"]
            code, shown = (row["k"], row["n"]) if row.get("n") else (done[-1], 6) if done else ("kale", 6)
            for _, blocks in self.V5_PROJECTS[code][1][:shown]:
                for x, y, w, h, color in blocks:
                    px(24 + (x - 6) * 4.6, 40 + y * 4.4, w * 4.6, h * 4.4, color)
        else:
            clawd(16 if kind in ("biz", "kedi", "misafir") else 34, 36)
            if kind == "biz":
                heart(62, 34, 3)
            elif kind == "calis":
                for i, x in enumerate((24, 46, 68)):
                    c.create_text(x + 6, 24, text="★", fill="#f4b400", font=("Segoe UI Symbol", 11 + (i == 1) * 3))
            elif kind == "kedi":
                px(62, 48, 22, 13, "#69505f"); px(74, 38, 13, 12, "#806476"); px(74, 34, 3, 4, "#806476"); px(84, 34, 3, 4, "#806476")
                px(77, 42, 2, 2, "#f4ce83"); px(83, 42, 2, 2, "#f4ce83"); px(58, 40, 3, 12, "#69505f")
            elif kind == "misafir":
                px(64, 44, 16, 12, "#70a9cc"); px(74, 36, 10, 10, "#70a9cc"); px(80, 39, 2, 2, INK); px(84, 41, 5, 3, "#ffb765"); px(60, 46, 6, 4, "#5b8fb5")
        c.create_text(54, 80, text=text, width=86, justify="center", font=("Segoe Print", -10), fill="#5a4636")

    # ---- a project does not always go to plan
    def v7_fortune(self, row):
        o, hour = self.options, time.localtime(time.time()).tm_hour
        if (o["energy"] < 32 or hour >= 23 or hour < 5) and random.random() < .6:
            return "tired"
        return "fail" if row["n"] and not row.get("w") and random.random() < .22 else "ok"

    def v7_opening(self):
        """Wraps v5_opening(); also decides how this session goes."""
        row = self.options["v5_project"]
        self.v7_half = bool(row.get("w"))
        line = self.v5_opening()
        code, part, build = self.v5_session
        self.v7_turn = self.v7_fortune(self.options["v5_project"]) if build else "ok"
        return "Yarım bırakmıştım, nerede kalmıştım…" if build and self.v7_half else line

    def v7_stop_for_today(self):
        row = self.options["v5_project"]
        row.update(w=1, d=self.v3_today(), c=3)
        self.save()

    def v7_project_step(self, age, dt):
        """A session that ends in a yawn or in a crash."""
        meta, buddy = self.v3_scene_meta, self.options["buddy_enabled"]
        code, part, _ = self.v5_session
        if self.v7_turn == "tired":
            if meta["beat"] == 0 and age >= 4.5:
                meta["beat"], meta["phase"] = 1, "yawn"
                self.v7_stop_for_today()
                self.tell("Gözlerim kapanıyor… Yarın devam.", 3.0)
            return
        if meta["beat"] == 0 and age >= 3.6:
            meta["beat"], meta["phase"] = 1, "crash"
            self.squish = .35
            self.say("!", 1.2, True)
        elif meta["beat"] == 1 and age >= 5.0:
            meta["beat"], meta["phase"] = 2, "angry"
            self.tell("Niye durmuyor bu?", 2.2)
        elif meta["beat"] == 2 and age >= 7.6:
            meta["beat"] = 3
            if buddy:
                meta["phase"] = "helped"
                row, today = self.options["v5_project"], self.v3_today()
                if part + 1 < 6:
                    row.update(n=part + 1, w=0, c=(row["c"] if row["d"] == today else 0) + 1, d=today)
                    self.save()
                self.v6_feel("bot", 4)
                self.happy = 1.8
                self.tell("Mini Codex tuttu, ben çaktım.", 3.0)
            else:
                meta["phase"] = "quit"
                self.v7_stop_for_today()
                self.tell("Bugün olmayacak. Yarın bakarım.", 3.0)

    def v7_project_draw(self, age, unit, buddy):
        code, part, _ = self.v5_session
        parts, phase = self.V5_PROJECTS[code][1], self.v3_scene_meta["phase"]
        for _, blocks in parts[:part]:
            for x, y, w, h, color in blocks:
                self.block(x + 1, y, w, h, color)
        blocks = parts[part][1]
        half = max(1, len(blocks) // 2)
        if self.v7_turn == "tired":
            for x, y, w, h, color in blocks[:half] if age > 2.4 or self.v7_half else ():
                self.block(x + 1, y, w, h, color)
        else:
            fall = 0.0 if phase == "start" else min(1.0, (age - 3.6) * 3) if phase != "helped" else max(0.0, 1 - (age - 7.6) * 1.6)
            for i, (x, y, w, h, color) in enumerate(blocks):
                self.block(x + 1 + fall * (3 + i * 1.3), y + (5.5 - h - y) * fall, w, h, color)
            if phase == "angry":
                for i in range(3):
                    self.block(-1.5 + i * 1.6, -6.2 - (age * 3 + i) % 1.6, .9, .7, "#b9aea3")
        if phase == "start":
            swing = math.sin(age * 9)
            self.line([(6.4 * P, 1.0 * P), (8.6 * P, (-1.4 + 1.8 * swing) * P)], width=3, fill=WOOD)
            self.block(7.7, -2.2 + 1.8 * swing, 2.0, 1.2, METAL_D)
        if buddy and self.v5_bot is None:
            near = phase == "helped"
            self.ag_draw_buddy(self._bx + (-7.4 if near else -11.6) * P, self._by + 3.4 * P, unit, arm_lift=2.4 if near else .3)

    def v7_project_pose(self):
        phase, t = self.v3_scene_meta["phase"], self.v3_scene_t
        if phase == "yawn":
            return {"shut": True, "sq": .25, "arms": (0.0, -2.0 * max(0.0, math.sin((t - 4.5) * 1.4)))}
        if phase in ("crash", "angry"):
            return {"look": (.9, .6), "foot": .9 * max(0.0, math.sin(t * 13)), "arms": (.8, .8)}
        if phase == "quit":
            return {"look": (-.9, .3), "sq": .2, "arms": (.9, .9)}
        return {}

    def v7_after(self, scene, manual, completed):
        if scene == "v5_project" and completed and not manual:
            self.v7_happened("proje")
        elif scene == "v6_tree" and completed:
            self.v7_happened("agac")
        elif scene in ("v6_knock", "v6_prank") and not manual and self.v6_who():
            self.v7_happened("kavga")
        if scene == "v5_project" and self.v7_turn == "tired" and completed and self.on_ground():
            self.act, self.following, self.state, self.timer = None, None, "sleep", random.uniform(55, 90)

    # ---- one step for all of it
    def v7_step(self, dt):
        self.v7_throw_step(dt)
        self.v7_mouse_step(dt)
        self.v7_sleep_step(dt)
        if self.t < self.v7_second:
            return
        self.v7_second = self.t + 1.0
        if self.live and idle_seconds() < 60:
            self.v7_active += 1
        if self.perch and self.state != "visit":
            self.v7_seat_step()
        elif self.state in ("sit", "sleep") and self.on_ground() and self.xmax > self.xmin:
            spot = self.options["v7_habits"]["spot"]
            i = int(clamp((self.x - self.xmin) / (self.xmax - self.xmin) * 10, 0, 9))
            spot[i] += 1
            if sum(spot) > 7200:
                spot[:] = [round(v * .5, 1) for v in spot]
        self.v7_note_step()

    # ---- drawing
    def v7_back(self):
        if self.perch != self.V7_CLOUD or self.state == "visit":
            return
        if self.buddy_box and self.options["buddy_enabled"] and not self.v5_bot:  # room for two
            mid = (sum(self.buddy_box[::2]) / 2 - CX) / P
            for x, y, w, h, color in ((-6, 6.0, 12, 2.4, "#dfe9f3"), (-5, 5.2, 7, 2.4, "#ffffff"), (-5.5, 6.4, 11, 1.2, "#ffffff")):
                self.c.create_rectangle(CX + (mid + x) * P, BODY_Y + y * P, CX + (mid + x + w) * P, BODY_Y + (y + h) * P, fill=color, outline="")
        for x, y, w, h, color in ((-9, 6.2, 18, 2.6, "#dfe9f3"), (-10.5, 7.0, 21, 1.6, "#dfe9f3"), (-8, 5.3, 6, 2.4, "#ffffff"),
                                  (-3, 4.9, 7.5, 2.8, "#ffffff"), (3, 5.5, 5.5, 2.2, "#ffffff"), (-9.5, 6.6, 19, 1.2, "#ffffff")):
            self.c.create_rectangle(CX + x * P, BODY_Y + y * P, CX + (x + w) * P, BODY_Y + (y + h) * P, fill=color, outline="")

    def v7_front(self):
        name, b = self.v5_gesture, self.block
        if name == "purr":
            b(-4.7, .7, 1.5, .8, "#f0a090"); b(3.2, .7, 1.5, .8, "#f0a090")
        elif name == "sniff":
            side = self.v5_side
            for i in range(2):
                b(side * (6.6 + i * 1.2 + (self.v5_gesture_t * 2) % 1) - .3, -.6 + i * .9, .6, .4, "#cfc6bb")
        if self.state != "sleep":
            return
        toy = self.options["v7_habits"]["toy"]
        if toy:
            self.v7_draw_toy(toy)
        if self.v7_dream:
            self.v7_draw_dream(self.v7_dream["k"], self.v7_dream["t"])

    def v7_draw_toy(self, toy):
        def b(x, y, w, h, color):
            self.block(-9.4 + x, .9 + y, w, h, color)
        if toy == "yildiz":
            b(1.4, 0, 1.2, 4.2, "#ffd34d"); b(0, 1.2, 4, 1.4, "#ffd34d"); b(.7, .7, 2.6, 2.6, "#ffd34d"); b(1.1, 1.5, .5, .6, INK); b(2.4, 1.5, .5, .6, INK)
        elif toy == "anahtar":
            b(1.4, 1.2, 1.2, 3.2, "#9ca9bc"); b(.6, 0, 1.0, 1.7, "#9ca9bc"); b(2.4, 0, 1.0, 1.7, "#9ca9bc"); b(1.2, 2.2, 1.6, .6, "#e85d75")
        elif toy == "top":
            b(.6, .6, 3.2, 3.8, "#e04858"); b(0, 1.2, 4.4, 2.6, "#e04858"); b(0, 2.1, 4.4, .9, "#fff6e6")
        elif toy == "yastik":
            b(-.4, 1.4, 5, 3, "#7794dc"); b(0, 1.8, 4.2, .6, "#a9bcf0")
        elif toy == "ejder":
            b(.4, 1.4, 3.2, 3, "#5fa86c"); b(1.6, 0, 2.6, 2, "#5fa86c"); b(-.6, 2.2, 1.2, 1.2, "#5fa86c"); b(3.0, .5, .5, .6, INK); b(.8, .7, .8, .8, "#ffd34d"); b(.9, 2.6, 2, 1.4, "#cfe9b8")
        else:
            b(.6, 1.8, 3, 2.7, "#a56a44"); b(.4, 0, 3.4, 2.4, "#b97a50"); b(0, -.5, 1.1, 1.1, "#a56a44"); b(3.1, -.5, 1.1, 1.1, "#a56a44")
            b(1.1, .8, .5, .5, INK); b(2.6, .8, .5, .5, INK); b(1.5, 1.4, 1.2, .7, "#e8c9a6")

    def v7_draw_dream(self, kind, t):
        c, u = self.c, clamp(min(t / .5, (8 - t) / .5), 0, 1)
        if u <= .05:
            return
        wl, _, wr, _ = self.area
        side = -1 if self.x + CX + 142 > wr else 1
        mx, my = CX + side * 82, BODY_Y - 108
        dark = kind in self.V7_BAD
        fill, edge = ("#4a4760", "#33304a") if dark else ("#ffffff", "#cfd8e6")
        for r, x, y in ((4, 34, -34), (6, 46, -52)):
            c.create_oval(CX + side * x - r, BODY_Y + y - r, CX + side * x + r, BODY_Y + y + r, fill=fill, outline=edge)
        hw, hh = 56 * u, 37 * u
        c.create_oval(mx - hw, my - hh, mx + hw, my + hh, fill=fill, outline=edge, width=2)
        if u < 1:
            return

        def px(x, y, w, h, color):
            c.create_rectangle(mx + x, my + y, mx + x + w, my + y + h, fill=color, outline="")

        def clawd(x, y, k=2, scared=False):
            px(x, y, 11 * k, 7 * k, CLAY)
            for i in (1, 3, 7, 9):
                px(x + i * k, y + 7 * k, k, 2 * k, CLAY)
            tall = 3 if scared else 2
            px(x + 2 * k, y + 1.5 * k, k, tall * k, INK); px(x + 8 * k, y + 1.5 * k, k, tall * k, INK)

        def cat(x, y, k=2):
            px(x, y + 3 * k, 9 * k, 5 * k, "#69505f"); px(x + 6 * k, y, 6 * k, 5 * k, "#806476")
            px(x + 6 * k, y - 2 * k, 1.5 * k, 2 * k, "#806476"); px(x + 10.5 * k, y - 2 * k, 1.5 * k, 2 * k, "#806476")
            px(x + 7.5 * k, y + 1.5 * k, k, k, "#ff6b5c" if dark else "#f4ce83"); px(x + 10 * k, y + 1.5 * k, k, k, "#ff6b5c" if dark else "#f4ce83")

        def bot(x, y, k=2):
            px(x, y, 10 * k, 8 * k, "#f4f8fb"); px(x + k, y + 2 * k, 8 * k, 4 * k, "#30344c")
            eye = "#ff6b5c" if dark else "#9ef8ff"
            px(x + 2 * k, y + 3 * k, 2 * k, 2 * k, eye); px(x + 6 * k, y + 3 * k, 2 * k, 2 * k, eye); px(x + 2 * k, y + 8 * k, 6 * k, 3 * k, "#9ca9bc")

        wave = math.sin(t * 5)
        if kind == "kavga":
            loom = min(1.0, t / 5)
            if self.v6_who() == "bot" or not self.options["pet_cat"]:
                bot(2 - 8 * loom, -16 - 5 * loom, 2 + 1.3 * loom)
            else:
                cat(2 - 10 * loom, -10 - 6 * loom, 2 + 1.1 * loom)
            clawd(-42 + wave, 8, 1.6, True)
        elif kind == "dusus":
            for i in range(5):
                px(-36 + i * 17, 24 - (t * 60 + i * 23) % 50, 2, 10, "#8a86a8")
            clawd(-14 + wave * 4, -10 + math.cos(t * 7) * 4, 2.4, True)
        elif kind == "misafir":
            code = next(iter(reversed(self.options["v6_guests"])), "posta")
            clawd(-40, 0 - abs(wave) * 3)
            if code == "gezgin":
                bot(8, -8 - abs(math.cos(t * 5)) * 3)
            else:
                color = {"penguen": "#30344c", "ordek": "#ffd34d", "salyangoz": "#c98a5b"}.get(code, "#70a9cc")
                px(8, -2, 20, 14, color); px(20, -12, 12, 12, color); px(27, -8, 2, 2, INK); px(32, -6, 5, 3, "#ffb765")
        elif kind == "proje":
            done, row = self.options["v5_done"], self.options["v5_project"]
            code = row.get("k") or (done[-1] if done else "kale")
            for _, blocks in self.V5_PROJECTS[code][1][:1 + int(t * 1.1)]:
                for x, y, w, h, color in blocks:
                    px(-26 + (x - 6) * 4.6, -2 + y * 4, w * 4.6, h * 4, color)
        elif kind == "agac":
            for i in range(4):
                px(-6 - i * 5, -24 + i * 10, 12 + i * 10, 10, "#3f8f5a")
            px(-3, 16, 6, 8, "#7c4c30"); px(-3, -30, 6, 6, "#ffd34d")
            for i, (x, y) in enumerate(((-4, -12), (6, -2), (-12, 6), (12, 10), (0, 10))):
                px(x, y, 4, 4, ("#e04858", "#ffd34d", "#7794dc")[(i + int(t * 3)) % 3])
        elif kind == "kurabiye":
            bite = int(t * .8)
            c.create_oval(mx - 8, my - 24, mx + 40, my + 24, fill="#d9a066", outline="#b47c46", width=2)
            for x, y in ((6, -10), (22, -14), (16, 4), (28, 6), (6, 10)):
                px(x, y, 5, 5, "#5b3d2e")
            for i in range(min(bite, 4)):
                c.create_oval(mx - 14, my - 20 + i * 10, mx + 2 + i % 2 * 4, my - 6 + i * 10, fill=fill, outline="")
            clawd(-44 + abs(wave) * 3, -6)
        elif kind == "balik":
            px(-44, 6, 88, 14, "#a9d9f2")
            for i in range(3):
                x = -34 + (t * 16 + i * 28) % 66
                px(x, 9 - max(0, math.sin(t * 2 + i * 2)) * 24, 11, 6, ("#ff9a5c", "#ffd34d", "#e85d75")[i]); px(x - 4, 8 - max(0, math.sin(t * 2 + i * 2)) * 24, 4, 8, ("#ff9a5c", "#ffd34d", "#e85d75")[i])
            clawd(-10, -20 + wave * 2, 1.8)
        else:
            px(-46, -24, 92, 48, "#30344c")
            for i in range(9):
                px(-42 + (i * 31 + t * 8) % 84, -20 + i * 17 % 40, 2, 2, "#fff6e6")
            c.create_oval(mx + 16, my - 18, mx + 36, my + 2, fill="#e2bd74", outline="")
            px(10, -9, 32, 2, "#c9a24d")
            clawd(-34 + wave * 2, -4 + math.cos(t * 2) * 5)

    # ---------------- v8_: useful things, always done by Clawd himself ----------------
    V8_DAYS = {"pazartesi": 0, "salı": 1, "çarşamba": 2, "perşembe": 3, "cuma": 4, "cumartesi": 5, "pazar": 6}
    V8_WHO = {"claude": "Claude", "codex": "Codex"}
    V8_NEWS = ("basla", "bitti", "onay")
    # name, line when finished, parts (line, in front of him?, blocks), stops of the journey. Blocks as in V5_PROJECTS.
    V8_BIG = {
        "tekne": ("Kuzey Yıldızı", "teknesi", (
            ("Omurgayı koydum. Bu büyük bir iş.", 1, ((-14, 4.7, 28, .8, "#6f4727"),)),
            ("Alt tahtalar tamam.", 1, ((-15, 3.7, 30, 1, "#9a6a3f"),)),
            ("Gövde şekillendi!", 1, ((-16, 2.7, 32, 1, "#b07a4a"),)),
            ("Burnunu kaldırdım.", 1, ((15, 1.2, 2.5, 1.6, "#b07a4a"), (-17, 1.7, 2, 1.2, "#b07a4a"))),
            ("Kenarını kırmızıya boyadım.", 1, ((-16, 2.7, 33, .5, "#d7263d"),)),
            ("Direk dikildi. Epey yüksek!", 0, ((-8.5, -22, 1, 25, "#6f4727"),)),
            ("Ana yelken hazır.", 0, tuple((-7.2, -21 + i * 3, 3 + i * 2, 3, "#fff4e0" if i % 2 else "#ffe9c9") for i in range(6))),
            ("Ön yelkeni de astım.", 0, tuple((-10.8 - i * 1.5, -15 + i * 3, 2 + i * 1.5, 3, "#f7b6c6") for i in range(4))),
            ("Bayrağım dalgalanıyor.", 0, ((-8.5, -25, 1, 3, "#6f4727"), (-7.5, -25, 5, 2.4, "#de886d"))),
            ("Gece için fener.", 1, ((14.5, -2.2, 2, 3.4, "#ffe066"), (14.2, -3, 2.6, .8, "#6b7480"))),
            ("Erzak fıçısı yerinde.", 1, ((-15, .1, 3.5, 2.6, "#9a6a3f"), (-15, 1.1, 3.5, .4, "#6b7480"))),
            ("Yıldızını çizdim. Adı Kuzey Yıldızı!", 1, ((9.8, 3.9, 2.4, .6, "#ffe066"), (10.7, 3.2, .6, 2, "#ffe066")))),
            ("Sinop", "Girit", "Napoli", "Lizbon", "kuzey ışıkları")),
        "karavan": ("Kaplumbağa", "karavanı", (
            ("Şasiyi kurdum. Yeni büyük işim bu.", 1, ((-15, 3.9, 30, .8, "#6b7480"),)),
            ("Tekerlekler dönüyor!", 1, ((-11, 3.5, 4, 2, "#2b2b2b"), (7, 3.5, 4, 2, "#2b2b2b"), (-9.6, 4.1, 1.2, .8, "#cbd5e1"), (8.4, 4.1, 1.2, .8, "#cbd5e1"))),
            ("Taban sağlam.", 1, ((-16, 2.2, 32, 1.4, "#f6efe2"),)),
            ("Arka duvar dikildi.", 0, ((-16, -12, 32, 14.4, "#f6efe2"),)),
            ("Çatıyı kapattım.", 0, ((-16.5, -13.5, 33, 1.5, "#e85d75"),)),
            ("Şerit çektim, hızlı görünüyor.", 1, ((-16, 2.2, 32, .5, "#e85d75"),)),
            ("İlk pencere takıldı.", 0, ((-13.5, -9.5, 6, 5, "#8a5a3c"), (-13, -9, 5, 4, "#bfe3f5"))),
            ("Diğer pencere de tamam.", 0, ((7.5, -9.5, 6, 5, "#8a5a3c"), (8, -9, 5, 4, "#bfe3f5"))),
            ("Perdeleri kendim diktim.", 0, tuple((x, -9, 1, 3, "#ffb84d") for x in (-13, -9, 8, 12))),
            ("Saksı rafı yaptım.", 0, ((7.5, -2.6, 6.5, .5, "#9a6a3f"), (9.5, -4, 1.8, 1.4, "#c4694f"), (9.8, -5.4, 1.2, 1.4, "#4f9a55"))),
            ("Işıkları astım!", 0, tuple((-14 + i * 4, -11.6 + (i % 2) * .5, .9, .9, ("#ffe066", "#f0718d", "#70a9cc")[i % 3]) for i in range(8))),
            ("Bavullar üstte. Yola hazırız!", 0, ((-7, -16.5, 7, 3, "#9a6a3f"), (2, -15.8, 5, 2.3, "#70a9cc")))),
            ("Kapadokya", "Salda", "Olimpos", "Ayder", "Nemrut")),
    }

    def v8_init(self):
        o, t = self.options, self.t
        num = lambda v: type(v) in (int, float) and math.isfinite(v) and 0 <= v < 1e11
        o["v8_items"] = [{"t": i["t"][:80], "w": i["w"], "d": i["d"], "x": i["x"]} for i in o["v8_items"]
                         if isinstance(i, dict) and all(isinstance(i.get(k), str) for k in ("t", "d", "x")) and i["t"].strip() and num(i.get("w"))][-20:]
        if o["sticky_note"]:  # the old one-line note becomes the first job on the list
            o["v8_items"].append({"t": o["sticky_note"], "w": 0, "d": self.cl_today(), "x": self.cl_today() if o["sticky_done"] else ""})
            o["sticky_note"], o["sticky_done"] = "", False
        b = o["v8_big"]
        if not (isinstance(b.get("k"), str) and b["k"] in self.V8_BIG and type(b.get("n")) is int and 0 <= b["n"] <= 12 and type(b.get("s")) is int
                and 0 <= b["s"] < 5 and isinstance(b.get("d"), str)):
            o["v8_big"] = {"k": "tekne", "n": 0, "s": 0, "d": ""}
        self.v8_sign, self.v8_queue, self.v8_come, self.v8_second = None, [], False, 0.0
        self.v8_started = {who: [] for who in self.V8_WHO}
        self.v8_seen, self.v8_ask = {}, {}
        self.v8_power, self.v8_disk_next, self.v8_disk_day = 100, t + 60, ""
        self.v8_down, self.v8_down_next = 0.0, 0.0
        self.v8_bed_next = 0.0
        self.v8_show, self.v8_big_next = None, t + random.uniform(700, 1800)

    # ---- one box to write in: a time makes it a reminder, anything else goes on the list
    def v8_parse(self, raw, now=None):
        """(text, unix time or 0). Understands 20 dk, yarım saat, 18.30, akşam 8, yarın, cuma."""
        now = time.time() if now is None else now
        text, base = " ".join(raw.split()), datetime.fromtimestamp(now)
        low = text.replace("I", "ı").replace("İ", "i").lower()
        def cut(*spans):
            out = "".join(ch for i, ch in enumerate(text) if not any(a <= i < b for a, b in spans))
            out = re.sub(r"\s+", " ", out).strip(" ,:;-–")
            return out[:80]
        gap = re.search(r"(?<![\w.,])(?:(yarım|bir|\d+(?:[.,]\d)?) ?(saat|sa)(?: (\d+) ?(?:dakika|dk))?|(bir|\d+) ?(dakika|dk|saniye|sn))(?: (?:sonra|içinde))?(?!\w)", low)
        clock_word = gap and gap[2] and re.match(r"saat \d", low[gap.start(2):])  # "3 saat 15 dk" is a gap, "iş saat 8" is not
        if gap and not (clock_word and not gap[3]):
            word = {"yarım": .5, "bir": 1.0}
            number = lambda s: word.get(s) or float(s.replace(",", "."))
            wait = number(gap[1]) * 3600 + 60 * int(gap[3] or 0) if gap[1] else number(gap[4]) * (60 if gap[5][0] == "d" else 1)
            if 0 < wait <= 30 * 86400:
                return cut(gap.span()), now + wait
        spans, day = [], None
        m = re.search(r"(?<!\w)(bugün|yarın|" + "|".join(self.V8_DAYS) + r")(?: günü)?(?!\w)", low)
        if m:
            day = 0 if m[1] == "bugün" else 1 if m[1] == "yarın" else (self.V8_DAYS[m[1]] - base.weekday() - 1) % 7 + 1
            spans.append(m.span())
        tail = r"(?:['’]?(?:de|da|te|ta|e|a|ye|ya))?(?!\w)"
        part = r"(?:(sabah|öğlen|akşam|gece) )?"
        m = (re.search(r"(?<![\w.:])" + part + r"(?:saat )?([01]?\d|2[0-3])[.:]([0-5]\d)" + tail + r"(?![.:]\d| ?(?:tl|lira|₺|%|kg|km|volt|v\b))", low)
             or re.search(r"(?<!\w)" + part + r"saat ([01]?\d|2[0-3])()" + tail, low)
             or re.search(r"(?<!\w)(sabah|öğlen|akşam|gece) ([01]?\d|2[0-3])()" + tail, low))
        if not m:
            if day is None:
                return text[:80], 0
            when = (base + timedelta(days=day)).replace(hour=9, minute=0, second=0, microsecond=0)
            return cut(*spans), max(when.timestamp(), now) if day else 0
        spans.append(m.span())
        hour, minute = int(m[2]), int(m[3] or 0)
        if m[1] in ("akşam", "öğlen") and hour < 12 and not (m[1] == "öğlen" and hour > 6):
            hour += 12
        when = (base + timedelta(days=day or 0)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        if when.timestamp() <= now and not day:
            if not m[1] and hour < 12 and not m[2].startswith("0") and when.timestamp() + 43200 > now:
                when += timedelta(hours=12)  # "saat 8" said in the afternoon means this evening
            else:
                when += timedelta(days=1)
        return cut(*spans), when.timestamp()

    def v8_when(self, stamp):
        day = (date.fromtimestamp(stamp) - date.fromtimestamp(time.time())).days
        clock = time.strftime("%H.%M", time.localtime(stamp))
        names = list(self.V8_DAYS)
        return clock if day <= 0 else f"yarın {clock}" if day == 1 else f"{names[date.fromtimestamp(stamp).weekday()]} {clock}"

    def v8_write(self):
        raw = self.extras_prompt("Clawd'a yaz", "Saat yazarsan hatırlatırım, yazmazsan listene eklerim.\n\nÖrnek: 20 dk çayı kapat  ·  18.30 ders  ·  yarın 9.00 kargo  ·  raporu bitir")
        return self.v8_add(raw) if raw and raw.strip() else False

    def v8_add(self, raw):
        text, when = self.v8_parse(raw)
        items = self.options["v8_items"]
        if len([i for i in items if not i["x"]]) >= 12:
            self.v7_tell("Liste doldu. Önce birini bitirelim.", 4)
            return False
        items.append({"t": text or "Vakit geldi", "w": when, "d": self.cl_today(), "x": ""})
        del items[:-20]
        self.save()
        self.say("sparkle", 1.6, True)
        self.v7_tell(f"Tamam, {self.v8_when(when)} için aklımda." if when else "Listene yazdım.", 4)
        return True

    def v8_finish(self, item):
        if item not in self.options["v8_items"]:
            return
        item["x"] = "" if item["x"] else self.cl_today()
        if item["x"]:
            self.happy = 3.0
            for _ in range(26):
                self.add_particle(0, -P * 2, random.uniform(-140, 140), random.uniform(-360, -170),
                                  "paper" + str(random.randrange(5)), random.uniform(.8, 1.6), 520)
            self.bond("Listeden iş bitirdi")
            if not [i for i in self.options["v8_items"] if not i["x"]]:
                self.v7_tell("Liste bitti! Helal sana.", 4)
        self.save()

    def v8_tick(self, item):
        self.v8_finish(item)
        self.v8_board(self.v8_sign["title"] if self.v8_sign else "Listen")

    def v8_clear(self):
        self.options["v8_items"] = [i for i in self.options["v8_items"] if not i["x"]]
        self.save()
        self.v8_board()

    def v8_board(self, title="Listen", seconds=25):
        def write():
            self.v8_done()
            if self.v8_write():
                self.v8_board()
        more = (("Sil", self.v8_clear),) if any(i["x"] for i in self.options["v8_items"]) else ()
        self.v8_post("liste", title, "" if self.options["v8_items"] else "Boş. Yazınca buraya gelir.",
                     (("Kapat", self.v8_done), ("Ekle", write), *more), seconds, first=True)

    # ---- the sign he holds up; one at a time, the important one first
    def v8_post(self, kind, title, text, buttons=(), seconds=0, first=False, come=False):
        sign = {"kind": kind, "title": title, "text": text, "buttons": buttons or (("Tamam", self.v8_done),), "for": seconds, "until": 0, "come": come, "born": None}
        if self.v8_sign and self.v8_sign["kind"] == kind:
            sign["born"] = -9.0  # already on screen: no second entrance
            self.v8_sign = None
        self.v8_queue = [s for s in self.v8_queue if s["kind"] != kind]
        self.v8_queue.insert(0 if first else len(self.v8_queue), sign)
        if first and self.v8_sign:
            self.v8_queue.insert(1, self.v8_sign)
            self.v8_sign = None

    def v8_drop(self, kind):
        self.v8_queue = [s for s in self.v8_queue if s["kind"] != kind]
        if self.v8_sign and self.v8_sign["kind"] == kind:
            self.v8_done(False)

    def v8_done(self, thanks=True):
        self.v8_sign, self.v8_come = None, False
        self.v6_window_hide("tabela")
        if thanks:
            self.contact()
            self.happy = max(self.happy, 1.5)

    def v8_sign_step(self):
        if self.v8_sign is None and self.v8_queue and not self.hidden and self.state not in ("held", "fly", "jet"):
            sign = self.v8_sign = self.v8_queue.pop(0)
            sign["until"] = self.t + sign["for"] if sign["for"] else 0
            self.v8_come = sign["come"]
            if self.state == "sleep":
                self.ag_on_manual_wake()
                self.state, self.timer = "idle", 4.0
            self.wave = 2.0
            self.caption_end = 0
            if self.live:
                self.v8_sign_draw(sign)
        sign = self.v8_sign
        if not sign:
            return
        if sign["until"] and self.t >= sign["until"]:
            self.v8_done(False)
            return
        if self.live:
            if self.hidden or self.house_fullscreen and not self.v9_away:
                self.v6_window_hide("tabela")
                return
            row = self.v6_open("tabela", *self.V8_SIGN)
            if sign["born"] is None:
                sign["born"] = self.t
            shown = clamp((self.t - sign["born"]) / .3, 0.0, 1.0)
            if shown != self.v8_alpha:
                self.v8_alpha = shown
                row[0].attributes("-alpha", .1 + .9 * shown)
            left, top, right, _ = self.area
            width, height = self.v8_box
            x = clamp(self.x + CX - width / 2, left + 4, right - width - 4)
            y = self.y + BODY_Y - TOP - 8 - height + 12 * (1 - shown) ** 2
            above = y >= top + 4
            if not above:  # sitting high up: beside him instead of above
                y = top + 4
                x = self.x + CX + HW + 26 if self.x + CX + HW + 30 + width < right else self.x + CX - HW - 26 - width
            tail = round(clamp(self.x + CX - x, 26, width - 26)) if above else -60
            if tail != self.v8_tail:
                row[1].move("kuyruk", tail - self.v8_tail, 0)
                self.v8_tail = tail
            self.v6_put(row, int(x), int(y))

    V8_SIGN = (264, 80)
    v8_box = V8_SIGN
    v8_alpha, v8_tail = 1.0, 0
    # kind: (accent, soft tint, 7x7 picture)
    V8_LOOK = {
        "hatirlat": ("#e39a3b", "#fdebcf", ".#####. #..#..# #..#..# #..##.# #.....# #.....# .#####."),
        "onay": ("#e2725b", "#fde0d9", "...#... ...#... ...#... ...#... ...#... ....... ...#..."),
        "bitti": ("#5aa469", "#dff1e2", "....... ......# .....## #...##. ##.##.. .###... ..#...."),
        "pil": ("#e2725b", "#fde0d9", "....... ######. #....#. #.#..## #.#..#. ######. ......."),
        "disk": ("#c58b4a", "#f8e8d2", ".#####. #.....# #.....# ####### #.....# #...#.# #######"),
        "indirme": ("#5b94c9", "#dcebf8", "...#... ...#... ...#... .#####. ..###.. ...#... #######"),
        "uyku": ("#7d78c4", "#e6e4f7", "..###.. .##.... ##..... ##..... ##....# .##..## ..####."),
        "liste": ("#b98262", "#f6e6db", "#.##### ....... #.##### ....... #.##### ....... #.#####"),
    }

    def v8_sign_draw(self, sign):
        c, width = self.v6_open("tabela", *self.V8_SIGN)[1], self.V8_SIGN[0]
        accent, tint, picture = self.V8_LOOK[sign["kind"]]
        ink, soft, edge, paper = "#4a3a35", "#86736b", "#ecd9c6", "#fffaf3"
        c.delete("all")
        def panel(x0, y0, x1, y1, color, step=3, tag=""):  # a box with stepped, pixel-round corners
            return [c.create_rectangle(x0 + i * step, y0 + (2 - i) * step, x1 - i * step, y1 - (2 - i) * step, fill=color, outline="", tags=tag) for i in range(3)]
        def write(x, y, text, size=10, color=ink, bold=False, strike=False, tag=""):
            font = ("Segoe UI Semibold" if bold else "Segoe UI", size, "overstrike" if strike else "normal")
            i = c.create_text(x, y, text=text, anchor="nw", width=width - 22 - x, fill=color, font=font, tags=tag)
            return c.bbox(i)[3]
        panel(16, 16, 49, 49, tint)
        for j, line in enumerate(picture.split()):
            for i, dot in enumerate(line):
                if dot == "#":
                    c.create_rectangle(22 + i * 3, 22 + j * 3, 25 + i * 3, 25 + j * 3, fill=accent, outline="")
        y = write(59, 15 if sign["text"] else 23, sign["title"], 11, bold=True)
        if sign["text"]:
            y = write(59, y, sign["text"], 10, soft)
        y = max(y, 49)
        if sign["kind"] == "liste":
            y += 3
            for n, item in enumerate(self.options["v8_items"][-9:]):
                tag, top = f"satir{n}", y + 5
                panel(18, top + 2, 33, top + 17, accent if item["x"] else edge, 1, tag)
                panel(20, top + 4, 31, top + 15, accent if item["x"] else paper, 1, tag)
                if item["x"]:
                    c.create_line(22, top + 10, 25, top + 13, 30, top + 6, fill="#ffffff", width=2, tags=tag)
                y = write(42, top, item["t"], 10, "#b5a59c" if item["x"] else ink, strike=bool(item["x"]), tag=tag)
                if item["w"]:
                    y = write(42, y - 2, self.v8_when(item["w"]), 8, accent, tag=tag)
                c.tag_bind(tag, "<Button-1>", lambda e, it=item: self.v8_tick(it))
        x, y = 16 if sign["kind"] == "liste" else 59, y + 10
        for n, (label, command) in enumerate(sign["buttons"]):
            tag = f"dugme{n}"
            word = c.create_text(x + 12, y + 4, text=label, anchor="nw", font=("Segoe UI Semibold", 9), fill="#ffffff" if n == 0 else ink, tags=tag)
            _, _, right, bottom = c.bbox(word)
            for i in panel(x, y, right + 12, bottom + 5, accent if n == 0 else tint, 2, tag):
                c.tag_lower(i, word)
            c.tag_bind(tag, "<Button-1>", lambda e, f=command: f())
            x = right + 19
        height = bottom + 19
        under = [*panel(4, 7, width - 4, height, "#d8c2ad", 4), *panel(4, 4, width - 4, height - 3, edge, 4), *panel(6, 6, width - 6, height - 5, paper, 4)]
        for i in reversed(under):
            c.tag_lower(i)
        for i, (half, color) in enumerate(((9, edge), (6, edge), (3, edge))):  # points down at him
            c.create_rectangle(-half, height - 3 + i * 3, half, height + i * 3, fill=color, outline="", tags="kuyruk")
            if half > 3:
                c.create_rectangle(2 - half, height - 5 + i * 3, half - 2, height - 2 + i * 3, fill=paper, outline="", tags="kuyruk")
        self.v8_tail = 0
        c.configure(height=height + 7, cursor="hand2")
        self.v8_box = (width, height + 7)

    def v8_walk_to_user(self):
        """Important news: down from the window and over to the mouse."""
        if not self.v8_come or self.total_on_stage() or self.state in ("held", "fly", "jet", "visit"):
            return
        if self.perch:
            self.leave_perch(True)
            return
        if not self.on_ground():
            return
        if self.v9_many:
            there = self.v9_at(*self.ptr)
            if there and there != self.area and self.v9_cross(there):
                return
        self.v8_come = False
        gap = clamp(self.ptr[0] - CX, self.xmin, self.xmax) - self.x
        if abs(gap) > 150:
            self.act, self.chasing, self.following = None, False, None
            self.state, self.dir, self.speed = "walk", 1 if gap > 0 else -1, 210
            self.timer = (abs(gap) - 110) / 210

    # ---- reminders
    def v8_remind(self, now):
        if self.v8_sign and self.v8_sign["kind"] == "hatirlat" or any(s["kind"] == "hatirlat" for s in self.v8_queue):
            return
        for item in self.options["v8_items"]:
            if item["w"] and not item["x"] and item["w"] <= now:
                late = now - item["w"] > 300
                def done(i=item):
                    self.v8_done()
                    i["w"] = 0
                    self.v8_finish(i)
                def later(i=item):
                    self.v8_done()
                    i["w"] = time.time() + 600
                    self.save()
                self.v8_post("hatirlat", "Vakti geldi!" if not late else f"{time.strftime('%H.%M', time.localtime(item['w']))} için demiştin", item["t"],
                             (("Tamam", done), ("10 dk sonra", later)), first=True, come=True)
                return

    def v8_new_day(self, today):
        """Finished jobs leave the list; what is left is shown once."""
        items = self.options["v8_items"]
        self.options["v8_items"] = items = [i for i in items if not i["x"] or i["x"] == today]
        if any(not i["x"] and not i["w"] and i["d"] != today for i in items):
            self.v8_board("Dünden kalanlar", 30)

    # ---- news from Claude and Codex: only the time stamps of six empty files are looked at
    def v8_news_step(self, now):
        for who, name in self.V8_WHO.items():
            for what in self.V8_NEWS:
                key = f"{who}-{what}"
                try:
                    stamp = os.stat(HABER / key).st_mtime
                except OSError:
                    stamp = 0.0
                old, self.v8_seen[key] = self.v8_seen.get(key), stamp
                if old is None or stamp <= old:
                    continue  # what happened before he woke up is old news
                starts = self.v8_started[who]
                if what == "basla":
                    starts[:] = [s for s in starts if now - s < 21600][-7:] + [stamp]
                if what == "onay":
                    self.v8_ask[who] = self.t + 4
                else:
                    self.v8_ask.pop(who, None)
                    self.v8_drop("onay")
                if what == "bitti" and starts:
                    took = stamp - starts.pop(0)
                    if took < 60:
                        continue
                    if self.v8_looking(who):
                        self.happy = 1.5
                    else:
                        self.v8_post("bitti", f"{name} işi bitirdi", f"{max(1, round(took / 60))} dakika sürdü. Bakmak ister misin?", seconds=600, come=True)
            if who in self.v8_ask and self.t >= self.v8_ask[who]:
                del self.v8_ask[who]
                if not self.v8_looking(who):
                    self.v8_post("onay", f"{name} seni bekliyor", "Devam etmek için onayın lazım.", seconds=900, first=True, come=True)
        sign = self.v8_sign
        if sign and sign["kind"] in ("onay", "bitti") and self.v8_looking(sign["title"].split()[0].lower()):
            self.v8_done(False)

    def v8_looking(self, who):
        return idle_seconds() < 60 and self.life_read_app() == who + ".exe"

    # ---- the PC: battery, disk, a finished download
    def v8_battery(self):
        """Percent while on battery, None on mains or without a battery."""
        data = (ctypes.c_ubyte * 12)()
        if not kernel32.GetSystemPowerStatus(data) or data[0] != 0 or data[2] > 100:
            return None
        return int(data[2])

    def v8_partials(self, since=0.0):
        """(unfinished downloads, was something completed after `since`). Names are only compared, never kept."""
        parts, fresh = 0, False
        try:
            with os.scandir(self.buddy_download_folder()) as entries:
                for index, entry in enumerate(entries):
                    if index >= 600:
                        break
                    if entry.name.lower().endswith((".crdownload", ".part", ".opdownload")):
                        if time.time() - entry.stat(follow_symlinks=False).st_mtime < 120:
                            parts += 1
                    elif since and not fresh:
                        info = entry.stat(follow_symlinks=False)
                        fresh = max(info.st_mtime, getattr(info, "st_birthtime", info.st_ctime)) >= since
        except OSError:
            pass
        return parts, fresh

    def v8_watch_step(self, now):
        level = self.v8_battery()
        if level is None:
            if self.v8_power <= 20:
                self.v8_drop("pil")
            self.v8_power = 100
        else:
            for mark in (20, 10):
                if level <= mark < self.v8_power:
                    self.v8_post("pil", f"Pil %{level}", "Şarja takalım mı?" if mark == 20 else "Kapanmak üzere, hemen tak!", seconds=0 if mark == 10 else 120, first=True, come=True)
            self.v8_power = min(self.v8_power, level)
        if self.t >= self.v8_disk_next:
            self.v8_disk_next = self.t + 900
            drive, today = os.environ.get("SystemDrive", "C:"), self.cl_today()
            try:
                room = shutil.disk_usage(drive + "\\").free / 2 ** 30
            except OSError:
                room = 999
            if room < 10 and self.v8_disk_day != today:
                self.v8_disk_day = today
                self.v8_post("disk", f"{drive} diski doluyor", f"{room:.1f} GB yer kaldı.".replace(".", ",", 1), seconds=60)
        if not self.v8_down and self.buddy_sample and self.buddy_sample[1]:
            self.v8_down, self.v8_down_next = now, self.t + 5
        elif self.v8_down and self.t >= self.v8_down_next:
            self.v8_down_next = self.t + 5
            parts, fresh = self.v8_partials(self.v8_down - 60)
            if not parts:
                took, self.v8_down = now - self.v8_down, 0.0
                if fresh and took >= 15:
                    self.v8_post("indirme", "İndirme bitti", "Dosyan İndirilenler'de.", seconds=25)

    # ---- he knows your evenings: past your usual hours he would like you both to go to bed
    def v8_bedtime(self, now):
        hour = time.localtime(now).tm_hour
        if not (hour < 5 and self.options["v6_hours"]["n"] >= 4 and not self.v6_usual(hour)):
            self.v8_bed_next = 0.0
            return
        if not self.v8_bed_next:
            self.v8_bed_next = self.t + 1500  # v6_presence() has just said the first word
        elif self.t >= self.v8_bed_next and self.v7_free() and not self.v8_sign:
            self.v8_bed_next = self.t + 2700
            self.start_act("yawn")
            self.v8_post("uyku", "Geç oldu", "Yastığımı aldım. Sen de yatsan?", (("Birazdan", self.v8_done), ("İyi geceler", self.v8_goodnight)), seconds=60, come=True)

    def v8_goodnight(self):
        self.v8_done()
        self.v8_bed_next = self.t + 21600
        self.v7_tell(f"İyi geceler {AD}.", 4)
        self.house_sleep() if self.options["house_enabled"] else self.toggle_sleep()

    # ---- the big thing: one part a day, then a journey of five stops, then the next one
    def v8_big_status(self):
        b = self.options["v8_big"]
        name, what, parts, stops = self.V8_BIG[b["k"]]
        if b["n"] < len(parts):
            return f"Büyük projesi: {name} {what} · {b['n']}/{len(parts)}"
        return f"Büyük projesi: {name} yolda · sıradaki durak {stops[b['s']]}"

    def v8_big_play(self, manual=False):
        """Today's part, today's trip, or just a proud look at it."""
        if self.v8_show or not self.on_ground() or self.perch or self.total_on_stage() or self.state == "sleep" or self.v8_sign:
            if manual:
                self.tell("Şu işim bitsin, gösteririm.", 2.6)
            return False
        b = self.options["v8_big"]
        fresh = b["d"] != self.cl_today()
        mode = "sail" if b["n"] >= len(self.V8_BIG[b["k"]][2]) and fresh else "build" if fresh else "look"
        if self.v5_bot:
            self.v5_bot_home()
        self.v8_show = {"m": mode, "t": 0.0, "beat": 0, "dir": 1 if self.x < (self.xmin + self.xmax) / 2 else -1, "v": 0.0}
        self.following, self.chasing = None, False
        if mode == "build":
            self.start_act("hammer")
            self.timer = 12.0
        else:
            self.state, self.act, self.timer = "idle", None, 3.0
        if mode == "sail":
            stops = self.V8_BIG[b["k"]][3]
            self.v7_tell(f"Bugünkü durak {stops[b['s']]}. Gidiyorum!", 3)
        return True

    def v8_big_step(self, dt):
        show, b = self.v8_show, self.options["v8_big"]
        if not show:
            return
        show["t"] += dt
        age = show["t"]
        name, what, parts, stops = self.V8_BIG[b["k"]]
        if self.hidden or not self.on_ground() or self.perch or self.state not in (("act",) if show["m"] == "build" else ("idle", "sit")):
            self.v8_show = None  # picked up or interrupted; today's part stays for later
            return
        if show["m"] == "build":
            if show["beat"] == 0 and age >= 6:
                show["beat"], self.squish, self.happy = 1, .3, 2.5
                line = parts[b["n"]][0]
                b.update(n=b["n"] + 1, d=self.cl_today())
                self.v7_tell(line, 3.4)
                if b["n"] == len(parts):
                    self.cl_remember(f"{name} {what[:-2] if what.endswith('si') else what[:-1]} bitti")
                self.save()
            if age >= 11.5:
                self.v8_show, self.state, self.act, self.timer = None, "idle", None, 2.0
            return
        self.timer = 3.0
        if show["m"] == "look":
            if show["beat"] == 0 and age >= .4:
                show["beat"] = 1
                self.tell(f"{name} güzel oldu, değil mi?" if b["n"] >= len(parts) else f"{b['n']} parça tamam, {len(parts) - b['n']} kaldı.", 3.4)
            if age >= 6:
                self.v8_show = None
            return
        show["v"] += (230 * show["dir"] - show["v"]) * min(1.0, dt * 1.6)
        self.x += show["v"] * dt
        if not self.xmin <= self.x <= self.xmax:
            self.x, show["dir"] = clamp(self.x, self.xmin, self.xmax), -show["dir"]
            show["v"], show["beat"] = 0.0, show["beat"] + 1
        if show["beat"] >= 2 and age >= 6 or age >= 30:
            self.v8_show, stop = None, stops[b["s"]]
            b.update(s=b["s"] + 1, d=self.cl_today())
            self.happy = 3.0
            if b["s"] >= len(stops):
                self.cl_remember(f"{name} ile {stop} dahil {len(stops)} durak gezdim")
                keys = list(self.V8_BIG)
                self.options["v8_big"] = {"k": keys[(keys.index(b["k"]) + 1) % len(keys)], "n": 0, "s": 0, "d": self.cl_today()}
                self.v7_tell(f"{stop} çok güzeldi! Yarın yeni bir şeye başlıyorum.", 4.5)
            else:
                self.v7_tell(f"{stop} çok güzeldi! Yarın {stops[b['s']]}.", 4)
            self.save()

    def v8_big_draw(self, front):
        show = self.v8_show
        if not show:
            return
        b = self.options["v8_big"]
        sail, t = show["m"] == "sail", show["t"]
        rock = math.sin(t * 3) * (.35 if b["k"] == "tekne" else .12) if sail else 0.0
        way = -1 if sail and show["dir"] < 0 else 1
        for _, near, blocks in self.V8_BIG[b["k"]][2][:b["n"]]:
            if bool(near and sail) != front:
                continue
            for x, y, w, h, color in blocks:
                x = x if way > 0 else -x - w
                self.c.create_rectangle(CX + x * P, BODY_Y + (y + rock) * P, CX + (x + w) * P, BODY_Y + min(5.5, y + rock + h) * P, fill=color, outline="")
        if front and sail and b["k"] == "tekne":
            for i in range(9):
                y = 4.7 + .35 * math.sin(t * 5 + i * 1.7)
                self.c.create_rectangle(CX + (-20 + i * 4.5) * P, BODY_Y + y * P, CX + (-15.5 + i * 4.5) * P, BODY_Y + 5.5 * P, fill="#70a9cc" if i % 2 else "#8fc1de", outline="")

    def v8_step(self, dt):
        self.v8_big_step(dt)
        self.v8_sign_step()
        if self.t < self.v8_second:
            return
        self.v8_second = self.t + 1.0
        o, now = self.options, time.time()
        self.v8_remind(now)
        self.v8_walk_to_user()
        if self.v8_sign and self.v8_sign["kind"] in ("hatirlat", "onay") and self.state in ("idle", "sit"):
            self.timer = max(self.timer, 3.0)  # stays with the sign
        if not self.live:
            return
        if o["v8_news"]:
            self.v8_news_step(now)
        if o["v8_watch"]:
            self.v8_watch_step(now)
        if o["v3_learn_enabled"] and idle_seconds() < 60:
            self.v8_bedtime(now)
        if (o["v8_big"]["d"] != self.cl_today() and self.t >= self.v8_big_next and o["life_enabled"] and o["energy"] > 30
                and self.ag_can_start_auto() and self.v7_free() and idle_seconds() < 120):
            self.v8_big_next = self.t + (600 if self.v8_big_play() else 30)


    # ---------------- v9_: more than one screen. Without a second one nothing here ever runs. ----------------
    v9_away = None  # work area of the screen he is on; None on the main one, where the house is
    v9_many = False
    v9_next = 45.0
    v9_leap = None

    @property
    def area(self):
        return self.v9_away or work_area()

    def v9_at(self, x, y):
        """The screen under this point; None in the taskbar or between screens."""
        return next((a for a in screens() if a[0] <= x < a[2] and a[1] <= y < a[3]), None)

    def v9_set(self, area):
        self.v9_away = None if area == work_area() else area
        self.buddy_area = area
        self.update_bounds()

    def v9_check(self):
        """Once a second: is his screen still plugged in, and still the same size?"""
        areas = screens()
        self.v9_many = len(areas) > 1
        if self.v9_away and self.v9_away not in areas:
            l, t, r, b = self.v9_away
            near = min(areas, key=lambda a: abs(a[0] + a[2] - l - r) + abs(a[1] + a[3] - t - b))
            self.v9_away = None if near == areas[0] else near
            return True
        return False

    def v9_carried(self, hwnd):
        """The window he sits on was moved to another screen: ride along."""
        if self.v9_many:
            here = self.v9_away
            for a in screens():
                self.v9_away = None if a == work_area() else a
                seg = self.v7_segs.pop(hwnd, None)
                ledge = self.ledge(hwnd)
                if ledge:
                    return ledge
                if seg:
                    self.v7_segs[hwnd] = seg
            self.v9_away = here
        return None

    def v9_on(self, hwnd, area):
        r = bounds(hwnd)
        return r is None or (area[0] <= (r.left + r.right) / 2 < area[2] and area[1] <= (r.top + r.bottom) / 2 < area[3])

    def v9_covered(self, area):
        hwnd = user32.GetForegroundWindow()
        return fullscreen(hwnd) and self.v9_on(hwnd, area)

    def v9_must_hide(self, hwnd):
        """A film covers his screen: over to the other one. He only disappears when there is none."""
        if not self.v9_on(hwnd, self.area):
            return False
        free = [a for a in screens() if a != self.area]
        if not free:
            return True
        self.leave_perch()
        self.v9_set(free[0])
        self.x = clamp(self.x, self.xmin, self.xmax)
        self.v9_next = self.t + random.uniform(70, 130)
        self.drop_from_top()
        return False

    def v9_over(self):
        """Thrown or gliding over the seam between two screens."""
        side = 1 if self.x > self.xmax and self.vx > 60 else -1 if self.x < self.xmin and self.vx < -60 else 0
        if not side or not self.v9_many:
            return False
        l, _, r, _ = self.area
        for a in screens():
            if abs(a[0] - r if side > 0 else a[2] - l) < 90 and a[1] <= self.y + BODY_Y and self.y <= a[3] - BODY_Y - FEET:
                self.v9_set(a)
                self.vx = side * max(abs(self.vx), 200)
                self.xmin, self.xmax = min(self.xmin, self.x), max(self.xmax, self.x)  # still half on the old one
                self.bounds_t = 0.0
                self.v9_next = self.t + random.uniform(70, 130)
                return True
        return False

    def v9_cross(self, to=None, then=None):
        """Run to the edge and leap over; the floors may be at different heights."""
        others = [a for a in screens() if a != self.area]
        if not others or not self.on_ground():
            return False
        goal = to if to in others else random.choice(others)
        if self.v9_covered(goal):
            return False
        self.leave_perch()
        self.poke()
        l, _, r, _ = self.area
        side = 1 if goal[0] >= r - 90 else -1 if goal[2] <= l + 90 else 0
        self.state, self.act, self.y = "cross", None, self.ground
        self.dir, self.speed = side or self.dir, 300
        self.v9_leap = {"to": goal, "side": side, "t": None, "then": then}
        self.v9_next = self.t + random.uniform(70, 130)
        self.say("star")
        return True

    def v9_go_home(self, then=None):
        return bool(self.v9_away) and self.v9_cross(work_area(), then)

    def v9_cross_step(self, dt):
        leap, self.rot = self.v9_leap, 0.0
        self.phase += dt * 18
        side, goal = leap["side"], leap["to"]
        if leap["t"] is None:
            edge = self.xmax if side > 0 else self.xmin if side < 0 else self.x
            self.x += clamp(edge - self.x, -300 * dt, 300 * dt)
            self.y = self.ground
            if abs(edge - self.x) < 1:
                low, high = goal[0] - (CX - HW - P), goal[2] - (CX + HW + P)
                leap.update(t=0.0, a=(self.x, self.y), b=(clamp(self.x + side * random.uniform(180, 280), low, high), goal[3] - BODY_Y - FEET))
                self.squish = .3
                for _ in range(6):
                    self.puff(random.uniform(-HW, HW), FEET, random.uniform(-90, 90), random.uniform(-60, -10))
            return
        leap["t"] += dt
        f = min(1.0, leap["t"] / .9)
        q = f * f * (3 - 2 * f)
        (x0, y0), (x1, y1) = leap["a"], leap["b"]
        self.x, self.y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q - 150 * math.sin(f * math.pi)
        if f >= 1:
            self.v9_set(goal)
            self.x = clamp(self.x, self.xmin, self.xmax)
            self.land(.35, .5)
            self.happy = 1.5
            self.v10_cat_at = self.t + 1.5 if random.random() < .6 else 0.0
            if leap["then"]:
                leap["then"]()

    def v9_pick(self):
        """Follows the mouse to its screen; otherwise changes screens now and then."""
        if not self.v9_many or self.v10_camp or self.perch or not self.on_ground() or self.t < self.v9_next:
            return False
        there = self.v9_at(*self.ptr)
        if there in (None, self.area):
            if self.t < self.v9_next + (420, 210, 120)[self.options["level"]]:
                return False
            there = None
        return self.v10_leave(there)

    # ---------------- v10_: camping on the other screen, paper planes, films, moods you can see, mishaps ----------------
    V10_CAMP = (212, 136)

    def v10_init(self):
        t = self.t
        self.v10_show = None      # what he is busy with: camp, pack, plane, film, trip, spill, ouch
        self.v10_plan = None      # (x, what to do there, give up at)
        self.v10_camp = None
        self.v10_bag = False
        self.v10_second = 0.0
        self.v10_camp_next = t + random.uniform(120, 300)
        self.v10_plane_next = t + random.uniform(150, 320)
        self.v10_film_next, self.v10_film_seen = t, 0
        self.v10_clumsy_next = t + random.uniform(150, 420)
        self.v10_cat_at = 0.0
        self.v10_hang_t, self.v10_sink = 0.0, 0.0
        self.v10_known, self.v10_front = set(), None  # window handles only, never titles
        self.v10_new_next = self.v10_gone_next = t + 20
        self.v10_plane_way = 0

    def v10_calm(self):
        return bool(self.v7_free() and not self.perch and not self.v10_plan and not self.v8_sign and not self.v7_flight
                    and self.t >= self.manual_end and not self.house_bed)

    def v10_start(self, kind, **more):
        self.v5_gesture, self.v10_plan = "", None
        self.act, self.following, self.chasing = None, None, False
        self.state, self.timer = "sit" if kind == "film" else "idle", 3.0
        self.v10_show = {"k": kind, "t": 0.0, "beat": 0, **more}

    def v10_end(self):
        show, self.v10_show = self.v10_show, None
        if not show:
            return
        self.v6_window_hide("ucak")
        self.v6_window_hide("kedi_kov")
        if show["k"] in ("trip", "spill", "ouch"):
            self.rot = 0.0
        if show["k"] == "plane" and self.v5_bot and self.v5_bot.get("far"):
            self.v5_bot["far"].update(step="back", t=0.0)
        if show["k"] == "camp" and self.v10_camp:
            self.v10_camp.update(phase="stay", n=4)
        if show["k"] == "pack" and self.v10_camp:
            self.v10_camp.update(phase="stay", until=self.t + 60)
        if self.state in ("idle", "sit"):
            self.state, self.timer = "idle", random.uniform(1.5, 3)

    def v10_go(self, x, then, speed=95):
        """Walk to a place and do something there; anything that stops the walk also cancels the plan."""
        x = clamp(x, self.xmin, self.xmax)
        self.v5_gesture = ""
        self.v10_plan = (x, then, self.t + abs(x - self.x) / speed + 3)
        self.act, self.following, self.chasing = None, None, False
        self.state, self.speed, self.timer = "walk", speed, 99.0
        self.dir = 1 if x >= self.x else -1

    def v10_step(self, dt):
        if self.v10_plan:
            x, then, late = self.v10_plan
            if self.state != "walk" or self.chasing or self.perch or self.t > late:
                self.v10_plan = None
                if self.state == "walk":
                    self.timer = 0.0
            elif abs(x - self.x) < 10:
                self.v10_plan, self.state, self.timer = None, "idle", 2.0
                then()
            else:
                self.dir, self.timer = (1 if x > self.x else -1), 99.0
        if self.v10_bag and self.state not in ("cross", "land"):
            self.v10_bag = False
        if self.v10_show:
            self.v10_show_step(dt)
        elif self.t >= self.v10_clumsy_next and self.options["ag_scenes_auto"]:
            self.v10_mishap(dt)
        if self.t < self.v10_second:
            return
        self.v10_second = self.t + 1.0
        self.v10_camp_step()
        if self.v10_cat_at and self.t >= self.v10_cat_at:
            self.v10_cat_at = 0.0
            self.v10_cat_follows()
        if not self.live:
            return
        self.v10_windows(user32.GetForegroundWindow())
        if self.v9_many:
            self.v10_film_watch()
            if self.t >= self.v10_plane_next:
                self.v10_plane_next = self.t + (random.uniform(700, 1400) if self.v10_plane_start() else 20)

    def v10_show_step(self, dt):
        show = self.v10_show
        kind = show["k"]
        if (self.hidden or not self.on_ground() or self.perch or self.state not in ("idle", "sit") or self.extras_focus or self.v3_scene
                or self.ag_scene or self.world_scene or self.ag_night_phase or self.house_bed or (self.v8_sign and self.v8_come)):
            self.v10_end()
            return
        show["t"] += dt
        self.timer = 3.0
        getattr(self, "v10_do_" + kind)(show, show["t"], dt)

    # ---- moving out: a suitcase, a tent and a lamp
    def v10_leave(self, to):
        """Changing screens on his own. To the side screen sometimes with the whole camp."""
        others = [a for a in screens() if a != self.area]
        goal = to if to in others else random.choice(others) if others else None
        if goal and goal != work_area() and goal[2] - goal[0] > 760 and not self.v10_camp and self.t >= self.v10_camp_next and self.options["ag_scenes_auto"] and random.random() < .6:
            if self.v9_cross(goal, self.v10_camp_here):
                self.v10_bag, self.v10_camp_next = True, self.t + random.uniform(1500, 2700)
                self.tell("Bavulum hazır, biraz taşınıyorum!", 3)
                return True
        return self.v9_cross(goal)

    def v10_camp_here(self):
        area, width, me = self.area, self.V10_CAMP[0], self.x + CX
        room = {1: area[2] - me, -1: me - area[0]}
        side = 1 if room[1] >= room[-1] else -1
        left = me + HW + 14 if side > 0 else me - HW - 14 - width
        self.v10_camp = {"area": area, "x": round(clamp(left, area[0] + 4, area[2] - width - 4)), "side": side, "phase": "build", "n": 0,
                         "until": self.t + random.uniform(260, 520), "since": self.t, "gone": 0, "sig": None}
        self.v10_start("camp", side=side)

    def v10_do_camp(self, show, t, dt):
        camp = self.v10_camp
        if not camp:
            self.v10_end()
            return
        n = min(4, int((t + .3) / 1.6))
        if n > camp["n"]:
            camp["n"], self.squish = n, .2
            for _ in range(5):
                self.puff(show["side"] * HW * 1.6, FEET, random.uniform(-60, 60), random.uniform(-60, -10))
        if t > 7.4:
            self.v10_end()
            self.happy = 2.0
            self.tell("Kampım hazır!", 2.6)

    def v10_do_pack(self, show, t, dt):
        camp = self.v10_camp
        if not camp:
            self.v10_end()
            return
        camp["n"] = max(0, 4 - int(t / .9))
        if t > 4.2:
            self.v10_camp = None
            self.v6_window_hide("kamp")
            self.v10_end()
            if self.v9_cross(show["to"]):
                self.v10_bag = True

    def v10_camp_step(self):
        """Once a second. A camp nobody comes back to is folded away."""
        camp = self.v10_camp
        if not camp:
            return
        camp["gone"] = camp["gone"] + 1 if self.area != camp["area"] else 0
        if camp["gone"] > 15 or camp["area"] not in screens() or self.t > camp["until"] + 400:
            self.v10_camp = None
            self.v6_window_hide("kamp")

    def v10_camp_show(self):
        camp = self.v10_camp
        if not self.live or not camp:
            return
        if self.hidden:
            self.v6_window_hide("kamp")
            return
        row = self.v6_open("kamp", *self.V10_CAMP)
        hour = time.localtime(time.time()).tm_hour
        night = hour >= 18 or hour < 7
        sig = (camp["n"], night, int(self.t * 3) % 6 if camp["n"] > 2 else 0)
        if sig != camp["sig"]:
            camp["sig"] = sig
            self.v10_camp_draw(row[1], camp["n"], night, camp["side"], sig[2])
        fresh = not row[3]
        self.v6_put(row, camp["x"], camp["area"][3] - self.V10_CAMP[1])
        if fresh:
            self.root.lift(row[0])

    def v10_camp_draw(self, c, n, night, side, beat):
        c.delete("all")
        u, floor, width = 4, self.V10_CAMP[1], self.V10_CAMP[0] / 4

        def b(x, y, w, h, color):  # u-sized pixels from the ground up; mirrored so that the lamp is next to Clawd
            x = x if side > 0 else width - x - w
            c.create_rectangle(round(x * u), round(floor + y * u), round((x + w) * u), round(floor + (y + h) * u), fill=color, outline="")
        if n >= 1:
            b(14, -1, 36, 1, "#8a6f52"); b(16, -1.5, 32, .6, "#a58862")
            if n == 1:
                for i in range(12):
                    b(31.5 - i, -25 + i * 2, 1.2, 2, "#8a5a3c"); b(31.5 + i, -25 + i * 2, 1.2, 2, "#8a5a3c")
        if n >= 2:
            for i in range(13):  # the tent, row by row
                half = 1.6 + i * 1.15
                y = -27.4 + i * 2
                b(32 - half, y, half * 2, 2, "#de886d" if i % 4 < 2 else "#e9a084")
                b(32 + half * .45, y, half * .55, 2, "#c06c53" if i % 4 < 2 else "#cc8167")
            for i in range(8):  # the door
                half = .8 + i * .72
                b(30 - half, -17 + i * 2, half * 2, 2, "#ffd98a" if night else "#5a3d3a")
            b(29.6, -17, .7, 16, "#fff0d2" if night else "#744c46")
            b(31.4, -29.4, 1.2, 2.2, "#8a5a3c")
        if n >= 3:
            glow = night or beat % 6 < 3
            b(7, -20, 1, 20, "#8a5a3c"); b(7, -20, 5, 1, "#8a5a3c"); b(10.6, -19, .6, 2, "#59483d")
            if night:
                b(8, -17.6, 6, 7, "#ffe9ae")
            b(9, -17, 4, 1, "#59483d"); b(9, -11.6, 4, 1, "#59483d"); b(9.4, -16, 3.2, 4.4, "#ffd34d" if night else "#fff2c4")
            if glow:
                b(10.4, -15 + (beat % 2) * .4, 1.2, 2.6, "#ff9f43")
        if n >= 4:
            b(31.4, -32, .8, 3, "#8a5a3c")
            wave = .5 if beat % 2 else 0
            b(32.2, -32 + wave, 3, 2, "#5fa86c"); b(35.2, -32 + .5 - wave, 2, 2, "#4f9a55")
            b(15.6, -3, 3, 3, "#fff6e6"); b(18.6, -2.4, 1, 1.4, "#fff6e6"); b(16, -4.6 - (beat % 3) * .5, .6, 1, "#f2efea")

    def v10_cat_follows(self):
        """The cat does not stay behind for long."""
        o = self.options
        if (o["pet_cat"] and o["ag_cat_roam_enabled"] and self.ag_cat_state == "home" and not self.v3_scene and not self.house_fullscreen
                and self.ag_cat_start_roam(want_nap=True)):
            area = self.area
            self.ag_cat_x = area[0] + 4 if self.x + CX - area[0] < area[2] - self.x - CX else area[2] - 76
            self.ag_cat_dir = 1 if self.ag_cat_x < self.x + CX else -1
            self.ag_cat_until = self.t + random.uniform(16, 24)

    # ---- one on each screen, and a paper plane between them
    def v10_beside(self, area):
        """(screen, side) of a free screen left or right of this one."""
        for a in screens():
            side = 1 if abs(a[0] - area[2]) < 90 else -1 if abs(a[2] - area[0]) < 90 else 0
            if a != area and side and not self.v9_covered(a):
                return a, side
        return None, 0

    def v10_plane_start(self):
        o = self.options
        if not (o["v5_bot_roam"] and o["life_enabled"] and self.ag_can_start_auto() and self.v10_calm() and self.v5_bot_free()) or self.v6_who() == "bot" or self.world_bot_in_house():
            return False
        to, side = self.v10_beside(self.area)
        if not to:
            return False
        here = self.x + (sum(self.buddy_box[::2]) / 2 if self.buddy_box else CX)
        l, _, r, floor = self.area
        self.v5_bot = {"x": clamp(here, l + 70, r - 70), "y": floor, "area": (l, r), "phase": "walk", "plan": [], "t": 0.0, "job": "", "dir": side,
                       "say": "Karşıya geçiyorum!", "frame": 0.0, "far": {"to": to, "home": self.area, "side": side, "step": "go", "t": 0.0}}
        return True

    def v10_far_step(self, bot, dt):
        """Mini Codex over there. Steps: go, leap, wait, play, back."""
        far = bot["far"]
        far["t"] += dt
        step, side = far["step"], far["side"]
        if "arc" in far:
            f = min(1.0, far["t"] / .9)
            q = f * f * (3 - 2 * f)
            (x0, y0), (x1, y1) = far["arc"]
            bot["x"], bot["y"] = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q - 120 * math.sin(f * math.pi)
            if f >= 1:
                del far["arc"]
                far.update(step="wait" if step == "go" else "done", t=0.0)
                area = far["to"] if step == "go" else far["home"]
                bot.update(y=area[3], area=(area[0], area[2]), t=0.0)
            return
        if step in ("go", "back"):
            way = side if step == "go" else -side
            edge = bot["area"][1] - 40 if way > 0 else bot["area"][0] + 40
            gap = edge - bot["x"]
            bot.update(phase="walk", job="", dir=way)
            bot["x"] += clamp(gap, -190 * dt, 190 * dt)
            if step == "back" and self.area == far["to"]:
                far["step"] = "done"
            elif abs(gap) < 2:
                goal = far["to"] if step == "go" else far["home"]
                x = goal[0] + 210 if way > 0 else goal[2] - 210
                far.update(t=0.0, arc=((bot["x"], bot["y"]), (x, goal[3])))
        elif step == "wait":
            if bot["phase"] != "job":
                bot.update(phase="job", job="wave", t=0.0, say="Buradayım, bak!")
            if self.area != far["home"] or far["t"] > 28 or self.v9_covered(far["to"]):
                far.update(step="back", t=0.0)
            elif far["t"] > 1.5 and self.v10_calm() and not self.v10_show:
                l, _, r, _ = self.area
                edge = r - CX - 230 if side > 0 else l - CX + 230
                if abs(self.x - edge) < 170:
                    self.v10_throw_begin()
                else:
                    self.v10_go(edge, self.v10_throw_begin, 130)
        elif step == "done":
            if self.area[0] != bot["area"][0]:
                self.v5_bot_home()
                return
            del bot["far"]
            bot.update(phase="walk", t=0.0, job="", say="")

    def v10_throw_begin(self):
        bot = self.v5_bot
        if bot and bot.get("far") and bot["far"]["step"] == "wait":
            bot["far"]["step"] = "play"
            self.wave = 1.6
            self.v10_start("plane", side=bot["far"]["side"])
            self.tell("Uçak geliyor, hazır ol!", 2.4)

    V10_LEGS = ((2.0, 4.2, 1), (5.6, 7.8, -1), (9.4, 11.6, 1), (12.8, 15.0, -1))  # start, end, 1 = towards Mini Codex

    def v10_do_plane(self, show, t, dt):
        bot = self.v5_bot
        if not bot or not bot.get("far") or bot["far"]["step"] != "play" or t > 17.5:
            done = bool(bot and t > 17.5)
            self.v10_end()
            if done:
                self.happy = 2.5
                self.v6_feel("bot", 3)
                self.cl_grow("Oyuncu", .05)
            return
        self.dir = show["side"]
        leg = next((i for i, (a, b, _) in enumerate(self.V10_LEGS) if a <= t < b), None)
        if leg is None:
            self.v6_window_hide("ucak")
            caught = sum(t >= b for _, b, _ in self.V10_LEGS)
            if caught > show["beat"]:
                show["beat"] = caught
                if caught % 2:
                    bot.update(t=0.0, say=("Yakaladım!", "Bir daha!")[caught // 2])
                else:
                    self.squish, self.happy = .3, 1.6
                    if caught == 4:
                        self.tell("Tuttum! İyi atıştı.", 2.4)
            return
        a, b, way = self.V10_LEGS[leg]
        f = (t - a) / (b - a)
        me = (self.x + CX + show["side"] * (HW + 10), self.y + BODY_Y - 14)
        you = (bot["x"] - show["side"] * 24, bot["y"] - 40)
        (x0, y0), (x1, y1) = (me, you) if way > 0 else (you, me)
        x = x0 + (x1 - x0) * f
        y = y0 + (y1 - y0) * f - 130 * math.sin(f * math.pi) + 7 * math.sin(f * 17)
        if self.live:
            row = self.v6_open("ucak", 52, 36)
            look = (1 if x1 > x0 else -1) * (1 if f < .5 else 2)
            if look != self.v10_plane_way:
                self.v10_plane_way = look
                self.v10_plane_draw(row[1], look)
            self.v6_put(row, int(x) - 26, int(y) - 18)

    def v10_plane_draw(self, c, look):
        c.delete("all")
        s, tilt = (1 if look > 0 else -1), -5 if abs(look) == 1 else 5
        p = lambda x, y: (26 + s * x, 18 + y + tilt * x / 24)
        c.create_polygon(*p(24, 0), *p(-20, -13), *p(-12, 0), fill="#ffffff", outline="#b9c4d6")
        c.create_polygon(*p(24, 0), *p(-12, 0), *p(-17, 9), fill="#dfe7f3", outline="#b9c4d6")
        c.create_polygon(*p(24, 0), *p(-12, 0), *p(-13, 13), fill="#f3f6fb", outline="#b9c4d6")

    # ---- a film on the other screen: only that it is full screen is known, never what it is
    def v10_film_watch(self):
        on = next((a for a in screens() if a != self.area and self.v9_covered(a)), None)
        show = self.v10_show
        if show and show["k"] == "film":
            show["off"] = 0 if on else show["off"] + 1
            return
        self.v10_film_seen = self.v10_film_seen + 1 if on else 0
        if self.v10_film_seen > 8 and self.t >= self.v10_film_next and self.options["ag_scenes_auto"] and not show and self.v10_calm():
            l, _, r, _ = self.area
            side = 1 if on[0] >= r - 90 else -1 if on[2] <= l + 90 else self.dir
            self.v10_film_next = self.t + 60
            self.v10_go(r - CX - 190 if side > 0 else l - CX + 190, lambda: self.v10_film_begin(side))

    def v10_film_begin(self, side):
        self.v10_start("film", side=side, long=random.uniform(200, 400), next=random.uniform(12, 25), off=0, mood="", mt=0.0)
        self.dir = side
        self.tell("Mısırım hazır, başlasın!", 2.8)

    def v10_do_film(self, show, t, dt):
        self.state, self.dir = "sit", show["side"]
        if t > show["long"] or show["off"] > 3:
            over = show["off"] > 3
            self.v10_film_next = self.t + (30 if over else random.uniform(500, 900))
            self.v10_end()
            self.v5_do_gesture("stretch")
            self.tell("Bitti mi? Güzeldi." if over else "Gözlerim yoruldu, mola.", 2.6)
            return
        show["mt"] += dt
        if show["mood"] and show["mt"] > 2.4:
            show["mood"] = ""
        if t >= show["next"]:
            show["next"], show["mt"] = t + random.uniform(22, 50), 0.0
            show["mood"] = random.choice(("laugh", "scare", "wow") if t < 200 else ("laugh", "nod", "nod"))
            if show["mood"] == "scare":
                self.say("!", 1.4, True)
                self.squish = .4

    # ---- windows come and go
    def v10_windows(self, hwnd):
        """Once a second: a new window is worth a look, one that vanishes is a surprise. Handles and rectangles only."""
        old, self.v10_front = self.v10_front, hwnd
        if not self.v10_known:
            self.v10_known = set(top_windows()) | {hwnd}
            return
        r = bounds(hwnd)
        fresh = r is not None and hwnd not in self.v10_known
        if fresh:
            if len(self.v10_known) > 400:
                self.v10_known = set(top_windows())
            self.v10_known.add(hwnd)
        if self.v10_show or not self.v10_calm() or not self.options["ag_scenes_auto"]:
            return
        if old and old != hwnd and not user32.IsWindow(wt.HWND(old)) and old in self.v10_known:
            self.v10_known.discard(old)
            if self.t >= self.v10_gone_next:
                self.v10_window_gone()
                return
        if fresh and self.t >= self.v10_new_next and self.v9_on(hwnd, self.area):
            self.v10_window_new(r)

    def v10_window_gone(self):
        self.v10_gone_next = self.t + random.uniform(90, 200)
        self.state, self.timer = "idle", 3.5
        self.v5_do_gesture("look")
        self.squish = .35
        self.say("!", 1.4, True)

    def v10_window_new(self, r):
        l, _, right, _ = self.area
        spots = [(x - CX, way) for x, way in ((r.left - HW - 8, 1), (r.right + HW + 8, -1)) if l + HW + 4 < x < right - HW - 4]
        if not spots:
            return  # it fills the screen, there is no edge to look around
        x, way = min(spots, key=lambda s: abs(s[0] - self.x))
        self.v10_new_next = self.t + random.uniform(150, 320)

        def look():
            self.timer = 4.0
            self.v5_do_gesture("snoop")
            self.v5_side = way
            if random.random() < .4:
                self.tell(random.choice(("Bu yeni mi?", "Neymiş bu?", "Hmm, ilginç.")), 2.2)
        self.v10_go(x, look, 120)

    def v10_lost_seat(self, hwnd):
        """The window under him closed or was minimised: a moment in the air, then down."""
        iconic = bool(user32.IsIconic(wt.HWND(hwnd))) if self.live and hwnd != self.V7_CLOUD else False
        self.leave_perch(True)
        if self.state == "fly" and not self.hidden:
            self.state, self.v10_hang_t, self.v10_sink = "hang", 0.0, 95.0 if iconic else 0.0
            self.say("!", 1.0, True)

    def v10_hang_step(self, dt):
        self.v10_hang_t += dt
        self.y = min(self.ground, self.y + self.v10_sink * dt)
        if self.v10_hang_t >= .95 or self.y >= self.ground:
            self.state, self.vx, self.vy = "fly", 0.0, 60.0

    # ---- how he feels shows in how he walks
    def v10_upset(self):
        return self.t < self.v7_upset_until or self.v6_who() != ""

    def v10_mood(self):
        o = self.options
        if self.v10_upset():
            return "küs"
        if o["energy"] < 30:
            return "yorgun"
        return "neşeli" if o["joy"] > 72 and o["energy"] > 45 or self.happy > 0 else ""

    def v10_pace(self):
        return {"yorgun": .6, "neşeli": 1.25}.get(self.v10_mood(), 1.0)

    def v10_gait(self):
        if self.speed > 100 or self.chasing or self.v7_woozy_until or self.magic_sprinting:
            return {}
        mood, s = self.v10_mood(), math.sin(self.phase)
        if mood == "yorgun":
            return {"bob": 3 * abs(s) + 1.5, "sq": .2, "step": .3, "look": (self.dir * .4, .8), "arms": (1.3, 1.3), "rot": self.dir * .06}
        if mood == "neşeli":
            return {"bob": -8 * abs(s), "air": -8 * abs(s), "step": 1.4, "arms": (-1.3 * abs(s), -1.3 * abs(s)), "rot": .05 * math.sin(self.phase * 2)}
        if mood == "küs":
            return {"sq": .12, "step": 1.2, "look": (self.dir * .6, .5), "arms": (.9, .9), "rot": self.dir * .05}
        return {}

    def v10_turned(self):
        """Sulking on the floor with his back to you; every few seconds a quick look whether you noticed."""
        return self.state == "sit" and self.v10_upset() and not self.v5_gesture and not self.v10_show and self.t % 7 > 1.2

    # ---- mishaps
    def v10_mishap(self, dt):
        if self.perch or self.v8_show or self.v8_sign or self.total_on_stage() or self.extras_focus or self.house_bed:
            return
        kind = ""
        if self.state == "walk" and self.speed <= 100 and not self.v10_plan and not self.v7_settle and self.v10_calm() and random.random() < dt * .3:
            kind = "trip"
        elif self.state == "act" and self.act_t > 2.5 and self.act in ("coffee", "hammer") and random.random() < dt * .12:
            kind = "spill" if self.act == "coffee" else "ouch"
        if kind:
            self.v10_clumsy_next = self.t + random.uniform(500, 1100)
            self.v10_start(kind, side=self.dir if kind == "trip" else 1)
            self.say("!", .9, True)

    def v10_do_trip(self, show, t, dt):
        side = show["side"]
        if t < .4:
            self.x = clamp(self.x + side * 130 * dt, self.xmin, self.xmax)
            self.rot = side * 1.5 * (t / .4) ** 2
        elif t < 1.9:
            self.rot = side * 1.5
            if not show["beat"]:
                show["beat"], self.squish, self.dizzy = 1, .35, 1.4
                for _ in range(9):
                    self.puff(random.uniform(-HW, HW), HW * .8, random.uniform(-110, 110), random.uniform(-70, -10))
        elif t < 2.3:
            self.rot = side * 1.5 * (1 - (t - 1.9) / .4)
        else:
            self.rot = 0.0
            self.v10_innocent(show, t - 2.3)

    def v10_do_spill(self, show, t, dt):
        if t > 5.6:
            self.v10_innocent(show, t - 5.6)

    def v10_do_ouch(self, show, t, dt):
        if t < 2.2 and int(t * 5) != show["beat"] and int(t * 5) % 2:
            show["beat"], self.squish = int(t * 5), .25
        if t > 3.0:
            self.v10_innocent(show, t - 3.0)

    def v10_innocent(self, show, t):
        """Nothing happened. Did anybody see that?"""
        if show["beat"] != 99 and t > 1.5:
            show["beat"] = 99
            self.say("note", 2.0, True)
            if random.random() < .5:
                self.tell(random.choice(("Kimse görmedi.", "Bilerek yaptım.", "Hiçbir şey olmadı.")), 2.2)
        if t > 3.8:
            self.v10_end()

    # ---- choosing, posing, drawing
    def v10_pick(self):
        if self.perch or not self.on_ground():
            return False
        if self.v10_upset() and random.random() < .5:
            self.state, self.timer = "sit", random.uniform(9, 16)
            return True
        camp = self.v10_camp
        if not camp or camp["area"] != self.area or camp["phase"] != "stay":
            return False
        there = self.v9_at(*self.ptr)
        elsewhere = there if there and there != self.area and self.t > camp["since"] + 120 else None
        seat = camp["x"] + (-HW - 14 if camp["side"] > 0 else self.V10_CAMP[0] + HW + 14) - CX
        if elsewhere or self.t >= camp["until"]:
            others = [a for a in screens() if a != self.area and not self.v9_covered(a)]
            if not others:
                return False
            to = elsewhere if elsewhere in others else others[0]

            def pack():
                camp["phase"] = "pack"
                self.v10_start("pack", side=camp["side"], to=to)
                self.tell("Kampı topluyorum, dönüyorum.", 2.8)
            self.v10_go(seat, pack)
            return True
        if random.random() < .3:
            def rest():
                self.state, self.timer = "sit", random.uniform(18, 40)
            self.v10_go(seat, rest, 70)
            return True
        return False

    def v10_redraw(self):
        """A film is hours of sitting: six pictures a second are enough for that."""
        show = self.v10_show
        if not show:
            return self.v10_turned() and self.t % 7 < 1.4
        if show["k"] != "film" or show["mood"]:
            return True
        beat = int(self.t * 6)
        if beat != show.get("seen"):
            show["seen"] = beat
            return True
        return False

    def v10_fast(self):
        return bool(self.v10_show and self.v10_show["k"] != "film" or self.v5_bot and self.v5_bot.get("far"))

    def v10_pose(self):
        """None when nothing of this is going on."""
        if self.state == "hang":
            t = self.v10_hang_t
            return {"arms": (-2.4 + math.sin(t * 34), -2.4 - math.sin(t * 34)), "legs": t * 6, "look": (0, .9)}
        show = self.v10_show
        if not show:
            return self.v10_gait() or None if self.state == "walk" else None
        k, t = show["k"], show["t"]
        side = show.get("side", 1)
        if k == "camp":
            arm = -1.6 * max(0.0, math.sin(t * 9))
            return {"look": (side * .9, .3), "arms": (0.0, arm) if side > 0 else (arm, 0.0)}
        if k == "pack":
            arm = 1.2 * math.sin(t * 8)
            return {"look": (side * .8, .6), "arms": (arm, -arm), "sq": .1}
        if k == "plane":
            throw = any(way > 0 and a - .5 < t < a + .3 for a, _, way in self.V10_LEGS)
            catch = any(way < 0 and b - .7 < t < b for _, b, way in self.V10_LEGS)
            up = -2.6 if throw else -2.0 if catch else 0.0
            return {"look": (side * .9, -.4), "arms": (up, up) if catch else (0.0, up) if side > 0 else (up, 0.0), "bob": -5 * abs(math.sin(t * 6)) if catch else 0.0}
        if k == "film":
            m, mood = show["mt"], show["mood"]
            if mood == "laugh":
                return {"shut": True, "rot": .06 * math.sin(m * 16), "bob": -3 * abs(math.sin(m * 9)), "arms": (.6, .6)}
            if mood == "scare":
                return {"look": (side * .9, 0), "arms": (-2.4, -2.4), "rot": .02 * math.sin(m * 50)}
            if mood == "nod":
                return {"shut": True, "rot": side * .12 * min(1, m)}
            hand = -1.4 * max(0.0, math.sin(t * 1.7)) ** 3
            return {"look": (side * .9, -.2), "arms": (1.4, 1.4 + hand) if side < 0 else (1.4 + hand, 1.4), "rot": side * .03, "sq": -.15 if mood == "wow" else 0.0}
        if k == "catchase":
            return self.v14_chase_pose(show, t)
        calm = t - {"trip": 2.3, "spill": 5.6, "ouch": 3.0}[k]
        if calm > 0:
            return {"look": ((-.9 if calm < .9 else .9 if calm < 1.8 else 0), -.4)}
        if k == "trip":
            return {"arms": (-1.8, -1.8), "legs": t * 4} if t < .4 else {"shut": True} if t < 1.9 else {"look": (0, .4)}
        if k == "spill":
            if t < 1.3:
                return {"look": (.8, .8), "arms": (-1.8, -1.8)}
            return {"look": (.7, .8), "arms": (.6, 1.3 + .5 * math.sin(t * 11)), "rot": .07 + .04 * math.sin(t * 11)}
        return {"bob": -6 * abs(math.sin(t * 8)), "air": -6 * abs(math.sin(t * 8)), "arms": (0.0, -2.0 + .5 * math.sin(t * 30)), "shut": t < 1.4, "look": (.8, -.4)}

    def v10_draw(self):
        c, b = self.c, self.block

        def ground(x, y, w, h, color):  # does not tilt or hop with him
            c.create_rectangle(CX + x * P, BODY_Y + y * P, CX + (x + w) * P, BODY_Y + (y + h) * P, fill=color, outline="")
        if self.v10_turned() and self.act != "sulk":
            for x, y in ((-1.6, -5.6), (-.4, -6.4), (.9, -5.8), (-.2, -5.2)):  # a small storm over the back of his head
                b(x, y + .2 * math.sin(self.t * 4 + x), .8, .6, "#6b5a63")
        if self.v10_bag and self.state in ("cross", "land"):
            way = self.dir
            for x, y, w, h, color in ((-1.0, 1.6, 2.0, .5, "#5a3d3a"), (-2.6, 2.0, 5.2, 3.5, "#a56a44"), (-2.6, 3.4, 5.2, .5, "#835034"), (-1.7, 2.0, .6, 3.5, "#d9a441"), (1.1, 2.0, .6, 3.5, "#d9a441")):
                b(-way * 8.4 + x, y, w, h, color)
        show = self.v10_show
        if not show:
            return
        k, t = show["k"], show["t"]
        side = show.get("side", 1)
        if k == "camp":
            y = -1.0 - 1.6 * max(0.0, math.sin(t * 9))
            b(side * 8.4 - .3, y, .6, 3.0, WOOD)
            b(side * 8.4 - 1.1, y - 1.0, 2.2, 1.2, METAL_D)
        elif k == "plane":
            holds = t < 2.0 or any(way < 0 and b1 <= t < next((a for a, _, w in self.V10_LEGS if w > 0 and a > b1), 99) for _, b1, way in self.V10_LEGS)
            if holds:
                x, y = side * 8.0, -.6 + self.v5_pose()["arms"][side > 0]
                pts = [self.tf((x + side * dx) * P, (y + dy) * P) for dx, dy in ((2.6, 0), (-1.8, -1.2), (-1.0, 0), (-1.5, 1.1))]
                c.create_polygon(*[v for p in pts for v in p], fill="#ffffff", outline="#b9c4d6")
        elif k == "film":
            for i in range(5):
                b(-2.5 + i, 1.7, 1, 3.2, "#e04858" if i % 2 == 0 else "#fff6e6")
            for x, y in ((-2.6, 1.0), (-1.5, .7), (-.4, 1.0), (.7, .6), (1.7, 1.0)):
                b(x, y, 1.0, 1.0, "#fff2c4")
            f = (t * 1.7 / math.tau) % 1
            if not show["mood"] and .05 < f < .45:
                b(-.4, 1.0 - 2.4 * math.sin((f - .05) / .4 * math.pi / 2), .8, .8, "#fff2c4")
            elif show["mood"] == "scare":
                for i in range(4):
                    h = 6 * show["mt"] - 5 * show["mt"] ** 2
                    b(-2.4 + i * 1.5 + (i - 1.5) * show["mt"] * 2, max(-6.0, .6 - 2.2 * h) if h > 0 else 5.0, .8, .8, "#fff2c4")
        elif k == "spill":
            wet = min(1.0, t / .8) * (1 - clamp((t - 2.0) / 3.2, 0, 1))
            if wet > .02:
                ground(10.4 - 3.4 * wet, 5.0, 6.8 * wet, .5, "#6f4630")
                ground(10.4 - 2.2 * wet, 4.8, 4.0 * wet, .3, "#8a5a3c")
            if t < 5.6:
                ground(12.2, 3.8, 2.2, 1.6, "#fff6e6"); ground(12.8, 3.2, 1.0, .6, "#fff6e6"); ground(12.0, 4.0, .4, 1.2, "#e2d5c3")
            if 1.5 < t < 5.4:
                x = 9.6 + 1.8 * math.sin(t * 11)
                ground(x - 1.3, 4.4, 2.8, 1.0, "#a9d9f2"); ground(x - 1.3, 4.4, 2.8, .3, "#d5eefa")
        elif k == "ouch" and t < 3.0:
            y = -.5 + self.v5_pose()["arms"][1]
            b(5.7, y, 1.8, 1.6, "#e04858")
            for i in range(3):
                a = t * 5 + i * 2.1
                b(6.6 + 2.6 * math.cos(a) - .3, y + .6 + 2.2 * math.sin(a), .6, .6, "#ffd34d")
            ground(8.6, 4.4, 3.4, .5, WOOD); ground(11.4, 3.9, 1.2, 1.6, METAL_D)

    # ---------------- v11_: subtle body language, micro-transitions, idle breath, unfinished small tasks ----------------
    V11_PROP = (44, 34)

    def v11_init(self):
        t = self.t
        self.v11_facing = self.dir
        self.v11_turn = None
        self.v11_was_sit = False
        self.v11_sit_t = 0.0
        self.v11_sit_to = False
        self.v11_prev_state = self.state
        self.v11_prev_speed = self.speed
        self.v11_prev_dir = self.dir
        self.v11_skid = None
        self.v11_walk_t = 0.0
        self.v11_bail_next = t + random.uniform(70, 160)
        self.v11_leave_next = t + random.uniform(110, 220)
        self.v11_left = None
        self.v11_second = 0.0

    def v11_clear(self, keep_left=False):
        self.v11_turn = None
        self.v11_sit_t = 0.0
        if self.v11_skid:
            self.v11_skid = None
            if self.on_ground():
                self.rot = 0.0
        if not keep_left and self.v11_left:
            self.v11_left = None
            self.v6_window_hide("esya")

    def v11_sitting(self):
        return self.state in ("sit", "sleep") or (self.state == "act" and self.act in ("read", "coffee"))

    def v11_sit_k(self, sitting):
        """Smooth 0..1 seat height factor during sit/stand transition; snaps when not transitioning."""
        if self.v11_sit_t <= 0.0:
            return 1.0 if sitting else 0.0
        p = clamp(1.0 - self.v11_sit_t / 0.28, 0.0, 1.0)
        q = p * p * (3.0 - 2.0 * p)
        return q if self.v11_sit_to else 1.0 - q

    def v11_walk_scale(self):
        """Eyes shift first on a turn; body commits after ~0.13s."""
        if self.v11_turn and self.v11_turn["t"] < 0.13:
            return 0.18
        return 1.0

    def v11_step(self, dt):
        busy = bool(self.hidden or self.state == "held" or self.v8_sign or self.extras_focus
                    or self.world_pet_in_house() or self.house_fullscreen)
        if busy:
            self.v11_clear(keep_left=False)
            self.v11_was_sit = self.v11_sitting()
            self.v11_prev_state, self.v11_prev_speed, self.v11_prev_dir = self.state, self.speed, self.dir
            self.v11_walk_t = 0.0
            return

        # 1. Sit / stand short transition
        sitting = self.v11_sitting()
        grounded = self.state in ("idle", "sit", "sleep", "act", "walk") and self.on_ground()
        if not grounded:
            self.v11_sit_t = 0.0
            self.v11_was_sit = self.v11_sit_to = sitting
        else:
            if sitting != self.v11_was_sit:
                self.v11_was_sit = self.v11_sit_to = sitting
                self.v11_sit_t = 0.28
            if self.v11_sit_t > 0.0:
                self.v11_sit_t = max(0.0, self.v11_sit_t - dt)

        # 2. Eyes-first turn when changing walk direction
        if (self.state == "walk" and self.on_ground() and not self.perch and not self.chasing
                and not self.v7_woozy_until and not self.total_on_stage()):
            if self.dir != self.v11_facing and (not self.v11_turn or self.v11_turn["to"] != self.dir):
                self.v11_turn = {"to": self.dir, "t": 0.0, "dur": 0.24}
            if self.v11_turn:
                self.v11_turn["t"] += dt
                if self.v11_turn["t"] >= self.v11_turn["dur"]:
                    self.v11_facing = self.v11_turn["to"]
                    self.v11_turn = None
        else:
            self.v11_turn = None
            if self.state in ("walk", "cross", "approach", "climb"):
                self.v11_facing = self.dir

        # 3. Skid-stop when a run ends into idle
        if (self.v11_prev_state == "walk" and self.v11_prev_speed > 100 and self.state == "idle"
                and self.on_ground() and not self.perch and not self.total_on_stage() and not self.v5_gesture):
            self.v11_skid = {"dir": self.v11_prev_dir, "vx": self.v11_prev_dir * min(self.v11_prev_speed, 175.0),
                             "t": 0.0, "dur": 0.36, "puff": 0}
            self.timer = max(self.timer, 0.6)
        if self.v11_skid:
            if self.state != "idle" or not self.on_ground() or self.perch or self.total_on_stage() or self.v5_gesture:
                self.v11_skid = None
                if self.on_ground():
                    self.rot = 0.0
            else:
                sk = self.v11_skid
                sk["t"] += dt
                f = clamp(sk["t"] / sk["dur"], 0.0, 1.0)
                nx = self.x + sk["vx"] * (1.0 - f) * dt
                if nx <= self.xmin or nx >= self.xmax:
                    self.x = clamp(nx, self.xmin, self.xmax)
                    self.v11_skid = None
                    self.rot = 0.0
                else:
                    self.x = nx
                    if f < 0.65 and int(sk["t"] * 12) > sk["puff"]:
                        sk["puff"] = int(sk["t"] * 12)
                        d = sk["dir"]
                        self.puff(d * HW * 0.55, FEET, d * random.uniform(25, 65), random.uniform(-45, -15))
                    if f >= 1.0:
                        self.v11_skid = None
                        self.rot = 0.0

        # 4. Unfinished tasks: sometimes abandon a walk, or pause book/coffee to resume later
        if self.state == "walk":
            self.v11_walk_t += dt
            if (self.v11_walk_t >= 0.8 and self.timer > 0.8 and self.speed <= 100 and not self.chasing
                    and not self.v10_plan and not self.v7_settle and not self.v7_woozy_until
                    and self.v10_calm() and self.t >= self.v11_bail_next and random.random() < dt * 0.14):
                self.v11_bail_next = self.t + random.uniform(90, 220)
                self.v11_walk_t = 0.0
                self.state, self.timer = "idle", 2.6
                self.v5_do_gesture(random.choice(("shrug", "look")))
                self.say(random.choice(("?", "dots")), 1.4)
        else:
            self.v11_walk_t = 0.0

        if (self.state == "act" and self.act in ("read", "coffee") and self.act_t >= 2.2 and self.timer >= 1.8
                and not self.v11_left and self.on_ground() and not self.perch and not self.total_on_stage()
                and self.t >= self.manual_end and not self.house_bed and self.t >= self.v11_leave_next
                and random.random() < dt * 0.12):
            self.v11_put_down()

        self.v11_prev_state, self.v11_prev_speed, self.v11_prev_dir = self.state, self.speed, self.dir

        if self.t < self.v11_second:
            return
        self.v11_second = self.t + 1.0
        left = self.v11_left
        if left:
            left["gone"] = left["gone"] + 1 if self.area != left["area"] else 0
            if left["gone"] > 15 or left["area"] not in screens() or self.t > left["until"]:
                self.v11_left = None
                self.v6_window_hide("esya")

    def v11_put_down(self):
        kind = self.act
        if kind not in ("read", "coffee"):
            return False
        area = self.area
        w = self.V11_PROP[0]
        side = 1 if self.x + CX + HW + w + 12 < area[2] else -1
        px = round(clamp(self.x + CX + (HW + 8 if side > 0 else -HW - 8 - w), area[0] + 6, area[2] - w - 6))
        self.v11_left = {
            "kind": kind, "x": px, "area": area,
            "left": max(3.5, self.timer), "act_t": self.act_t,
            "ready": self.t + random.uniform(14, 28), "until": self.t + random.uniform(60, 110),
            "gone": 0, "sig": None,
        }
        self.v11_leave_next = self.t + random.uniform(140, 280)
        self.act = None
        self.state, self.timer = "idle", random.uniform(1.6, 3.0)
        return True

    def v11_pick(self):
        left = self.v11_left
        if not left or self.t < left["ready"] or self.area != left["area"] or not self.v10_calm() or self.v10_show or self.v8_show:
            return False
        mid = left["x"] + self.V11_PROP[0] / 2
        side = -1 if self.x + CX < mid else 1
        target = clamp(mid + side * (HW + 10) - CX, self.xmin, self.xmax)
        self.v10_go(target, self.v11_resume, 80)
        return True

    def v11_resume(self):
        left, self.v11_left = self.v11_left, None
        self.v6_window_hide("esya")
        if (left and self.on_ground() and not self.perch and not self.total_on_stage()
                and not self.extras_focus and not self.v8_sign and not self.hidden):
            self.start_act(left["kind"])
            self.act_t = left["act_t"]
            self.timer = max(3.0, left["left"])
            self.happy = 0.8

    def v11_prop_show(self):
        left = self.v11_left
        if not self.live or not left:
            return
        if self.hidden or self.house_fullscreen or self.extras_focus or self.v8_sign or self.world_pet_in_house():
            self.v6_window_hide("esya")
            return
        row = self.v6_open("esya", *self.V11_PROP)
        warm = left["kind"] == "coffee" and self.t < left["until"] - 25
        beat = int(self.t * 2) % 3 if warm else -1
        sig = (left["kind"], beat)
        if sig != left["sig"]:
            left["sig"] = sig
            self.v11_prop_draw(row[1], left["kind"], beat)
        fresh = not row[3]
        self.v6_put(row, left["x"], left["area"][3] - self.V11_PROP[1])
        if fresh:
            self.root.lift(row[0])

    def v11_prop_draw(self, c, kind, beat):
        c.delete("all")
        def px(x, y, w, h, color):
            c.create_rectangle(x, y, x + w, y + h, fill=color, outline="")
        if kind == "read":
            # Resting open book with red bookmark ribbon
            px(6, 30, 32, 3, "#5a4e46")
            px(5, 22, 34, 9, "#5B7DB1")
            px(7, 20, 14, 9, PAPER)
            px(23, 20, 14, 9, PAPER)
            px(21, 21, 2, 9, "#3d5985")
            for i in range(3):
                px(9, 22 + i * 2, 10, 1, "#c9c2b8")
                px(25, 22 + i * 2, 10, 1, "#c9c2b8")
            px(21, 20, 2, 12, "#e04858")
            px(20, 31, 2, 2, "#e04858")
        else:
            # Coffee mug with handle and optional gentle steam
            px(12, 30, 18, 3, "#5a4e46")
            px(13, 17, 15, 14, PAPER)
            px(14, 18, 13, 3, "#804529")
            px(28, 20, 5, 2, PAPER)
            px(31, 22, 2, 4, PAPER)
            px(28, 26, 5, 2, PAPER)
            px(14, 30, 13, 2, "#cdc3ae")
            if beat >= 0:
                dy = beat * 2
                px(17, 11 - dy, 2, 4, "#f2efea")
                px(22, 9 - (2 - beat) * 2, 2, 4, "#f2efea")

    def v11_breath_values(self):
        """Quantized idle breathing & weight shift at <= 6 Hz so redraws stay cheap."""
        if (self.state not in ("idle", "sit") or not self.on_ground() or self.world_pet_in_house()
                or self.total_on_stage() or self.v5_gesture or self.v10_show or self.v10_turned()
                or self.v11_skid or self.v11_sit_t > 0.0):
            return None
        qt = int(self.t * 6) / 6.0  # hard cap: at most 6 visual steps per second
        b = round(math.sin(qt * 1.75) * 3) / 3.0
        s = round(clamp(math.sin(qt * 0.75) * 1.35, -1.0, 1.0) * 2) / 2.0
        if self.state == "sit":
            s *= 0.5
        return (b, s)

    def v11_turn_pose(self):
        turn = self.v11_turn
        if not turn:
            return None
        f = clamp(turn["t"] / turn["dur"], 0.0, 1.0)
        to = turn["to"]
        if f < 0.54:
            # Eyes look toward the new direction before the body turns
            return {"look": (to * 0.9, 0.0), "rot": -to * 0.03 * math.sin(f / 0.54 * math.pi), "step": 0.25}
        u = (f - 0.54) / 0.46
        return {"look": (to * 0.9, 0.0), "rot": to * 0.11 * math.sin(u * math.pi), "sq": 0.08 * math.sin(u * math.pi)}

    def v11_pose(self):
        p13 = self.v13_pose()
        if p13 is not None:
            return p13
        p14 = self.v14_pose()
        if p14 is not None:
            return p14
        p12 = self.v12_pose()
        if p12 is not None:
            return p12
        if self.v11_skid:
            sk = self.v11_skid
            rem = 1.0 - clamp(sk["t"] / sk["dur"], 0.0, 1.0)
            d = sk["dir"]
            return {"rot": -d * 0.18 * rem, "sq": 0.16 * rem, "arms": (-0.9 * rem, -0.9 * rem), "look": (d * 0.75, 0.2)}
        if self.v11_turn and self.state == "walk":
            return self.v14_merge_pose(self.v11_turn_pose())
        if self.v11_sit_t > 0.0 and self.state in ("idle", "sit", "act", "walk"):
            p = clamp(1.0 - self.v11_sit_t / 0.28, 0.0, 1.0)
            arc = math.sin(p * math.pi)
            if self.v11_sit_to:
                return {"sq": 0.16 * arc, "rot": self.v11_facing * 0.05 * arc, "arms": (0.45 * arc, 0.45 * arc)}
            return {"sq": (0.16 if p < 0.45 else -0.11) * arc, "arms": (0.5 * arc, 0.5 * arc)}
        br = self.v11_breath_values()
        if br is not None:
            b, s = br
            return {"sq": b * 0.055, "bob": -b * 0.55, "rot": s * 0.032, "arms": (s * 0.14, -s * 0.14)}
        return self.v14_merge_pose({})

    def v11_merge_pose(self, base):
        """Overlay eyes-first turn onto walk gait without replacing v10_gait."""
        if self.v13_skate and self.state == "walk":
            return self.v13_pose()
        if self.v11_turn and self.state == "walk":
            tp = self.v11_turn_pose()
            out = dict(base)
            out["look"] = tp["look"]
            out["rot"] = out.get("rot", 0.0) + tp.get("rot", 0.0)
            if "sq" in tp:
                out["sq"] = out.get("sq", 0.0) + tp["sq"]
            if "step" in tp:
                out["step"] = out.get("step", 1.0) * tp["step"]
            return out
        return self.v14_merge_pose(base)

    def v11_redraw(self):
        return bool(self.v11_skid or self.v11_turn or self.v11_sit_t > 0.0)

    def v11_fast(self):
        return bool(self.v11_skid or self.v11_sit_t > 0.0)

    # ---------------- v12_: trust, mouse companionship, daily curiosity, habit drift, pocket trinkets ----------------
    V12_FINDS = {
        "dugme": "düğme", "kabuk": "deniz kabuğu", "vida": "vida", "tas": "parlak taş",
        "pul": "pul", "yaprak": "kuru yaprak", "boncuk": "cam boncuk", "atac": "ataç",
    }

    V12_TRUST_DAY = 20.0  # points a day, counted apart for up and down

    def v12_init(self):
        t = self.t
        self.v12_ptr_anchor = None
        self.v12_ptr_still = 0.0
        self.v12_mouse_mode = ""       # "", "wait", "nap"
        self.v12_mouse_side = 1        # direction from Clawd toward cursor
        self.v12_mouse_t = 0.0
        self.v12_mouse_next = t + random.uniform(30, 70)
        self.v12_shy_next = 0.0
        self.v12_calm_sec = 0
        self.v12_curio_next = t + random.uniform(60, 140)
        self.v12_find_next = t + random.uniform(160, 320)
        self.v12_inspect = None        # {"k": code, "t": 0.0, "dur": 3.8, "fresh": bool}
        self.v12_inspect_next = t + random.uniform(120, 260)
        self.v12_second = 0.0
        self.v12_sanitize()
        self.v12_habit_drift()

    def v12_sanitize(self):
        o = self.options
        num = lambda v: type(v) in (int, float) and math.isfinite(v)
        tr = o.get("v12_trust", 50.0)
        o["v12_trust"] = float(clamp(tr, 0.0, 100.0)) if num(tr) else 50.0
        td = o.get("v12_trust_day")
        if not (isinstance(td, dict) and isinstance(td.get("d"), str)
                and all(num(td.get(k)) and 0.0 <= td[k] <= self.V12_TRUST_DAY for k in ("up", "down"))):
            o["v12_trust_day"] = {"d": "", "up": 0.0, "down": 0.0}  # also starts older one-counter records afresh
        cu = o.get("v12_curio")
        if not (isinstance(cu, dict) and isinstance(cu.get("d"), str) and type(cu.get("spot")) is int
                and -1 <= cu["spot"] < 10 and type(cu.get("found")) is bool and type(cu.get("looks")) is int and cu["looks"] >= 0):
            o["v12_curio"] = {"d": "", "spot": -1, "found": False, "looks": 0}
        pk = o.get("v12_pocket")
        if isinstance(pk, list):
            clean = [row for row in pk if isinstance(row, dict) and isinstance(row.get("k"), str) and row["k"] in self.V12_FINDS and isinstance(row.get("d"), str)]
            o["v12_pocket"] = clean[-12:]
        else:
            o["v12_pocket"] = []
        # Extend existing v7_habits in place with safe defaults
        h = o["v7_habits"]
        if h.get("drink") not in ("coffee", "tea"):
            h["drink"] = "coffee"
        if not (num(h.get("tea_pref")) and 0.0 <= h["tea_pref"] <= 1.0):
            h["tea_pref"] = 0.15
        if not isinstance(h.get("drift_d"), str):
            h["drift_d"] = ""
        if not (type(h.get("drift_w")) is int and 0 <= h["drift_w"] < 10000):
            h["drift_w"] = 0

    def v12_clear(self):
        self.v12_mouse_mode = ""
        self.v12_mouse_t = 0.0
        self.v12_inspect = None

    # ---- trust: 0..100, start 50; at most 20 points up and 20 points down a day
    def v12_trust_add(self, delta):
        if not delta:
            return 0.0
        o, today, way = self.options, self.cl_today(), "up" if delta > 0 else "down"
        td = o["v12_trust_day"]
        if td["d"] != today:
            td.update(d=today, up=0.0, down=0.0)
        step = min(abs(float(delta)), max(0.0, self.V12_TRUST_DAY - td[way]))
        old = o["v12_trust"]
        new = round(clamp(old + (step if way == "up" else -step), 0.0, 100.0), 3)
        o["v12_trust"] = new
        td[way] = round(min(self.V12_TRUST_DAY, td[way] + abs(new - old)), 3)
        return new - old

    def v12_status(self):
        """Two lines for the existing life status menu."""
        v = self.options["v12_trust"]
        word = "çekiniyor" if v < 35 else "alışıyor" if v < 70 else "sana çok alışkın"
        n = {}
        for row in self.options["v12_pocket"]:
            name = self.V12_FINDS[row["k"]]
            n[name] = n.get(name, 0) + 1
        items = ", ".join(f"{k} {name}" if k > 1 else name for name, k in n.items())
        return [f"Seninle arası: {word} ({v:.0f}/100)", f"Cebinde: {items or 'şimdilik bir şey yok'}"]

    # ---- weekly habit drift extending v7_habits
    def v12_habit_drift(self):
        h, today = self.options["v7_habits"], self.cl_today()
        if "drink" not in h:
            self.v12_sanitize()
            h = self.options["v7_habits"]
        if not h["drift_d"]:
            h["drift_d"] = today
            return False
        try:
            days = (date.fromisoformat(today) - date.fromisoformat(h["drift_d"])).days
        except ValueError:
            h["drift_d"] = today
            return False
        weeks = min(12, days // 7)
        if weeks <= 0:
            return False
        decay = 0.84 ** weeks
        h["spot"] = [round(v * decay, 2) for v in h["spot"]]
        total_spot = sum(h["spot"])
        if total_spot > 200:
            cur = h["spot"].index(max(h["spot"]))
            nxt = random.choice([i for i in (cur - 2, cur - 1, cur + 1, cur + 2) if 0 <= i < 10])
            h["spot"][nxt] = round(h["spot"][nxt] + 35.0 * weeks, 2)
        h["coffee"] = [round(v * (0.82 ** weeks), 2) for v in h["coffee"]]
        h["drift_w"] += weeks
        if h["hour"] >= 0 and h["drift_w"] >= 2:
            if sum(h["coffee"]) >= 4:
                h["hour"] = h["coffee"].index(max(h["coffee"]))
            else:
                h["hour"] = int(clamp(h["hour"] + random.choice((-1, 0, 1)), 7, 22))
        pref = h["tea_pref"]
        for _ in range(weeks):
            pref = clamp(pref + random.uniform(-0.18, 0.22), 0.0, 1.0)
        h["tea_pref"] = round(pref, 3)
        if pref >= 0.6:
            h["drink"] = "tea"
        elif pref <= 0.4:
            h["drink"] = "coffee"
        h["drift_d"] = today
        return True

    def v12_is_tea(self):
        return self.options["v7_habits"].get("drink") == "tea"

    # ---- mouse companionship (never covers the cursor)
    def v12_safe_mouse_x(self, px):
        """Choose a ground x beside cursor px so Clawd never covers the cursor."""
        trust = self.options["v12_trust"]
        gap = HW + (26 if trust >= 70 else 52)
        candidates = []
        for side in (-1, 1):  # side = direction from Clawd to cursor (+1 means Clawd stands left of cursor)
            x = clamp(px - side * gap - CX, self.xmin, self.xmax)
            if abs((x + CX) - px) >= HW + 20:
                candidates.append((abs(x - self.x), x, side))
        if not candidates:
            return None, 0
        _, x, side = min(candidates, key=lambda row: row[0])
        return x, side

    def v12_mouse_arrive(self, side):
        if not self.v10_calm() or self.v10_show or self.options["v12_trust"] < 35:
            return
        self.v12_mouse_mode = "wait"
        self.v12_mouse_side = side
        self.v12_mouse_t = 0.0
        self.state = "sit"
        self.timer = random.uniform(14, 24)
        self.dir = side

    def v12_mouse_step(self, dt):
        if (not self.options["v7_mouse"] or self.hidden or self.state == "held" or self.v8_sign
                or self.extras_focus or self.world_pet_in_house() or self.house_fullscreen or self.total_on_stage()):
            self.v12_ptr_still = 0.0
            self.v12_mouse_mode = ""
            return
        px, py = self.ptr
        if self.v12_ptr_anchor is None or math.hypot(px - self.v12_ptr_anchor[0], py - self.v12_ptr_anchor[1]) > 6:
            self.v12_ptr_anchor = (px, py)
            self.v12_ptr_still = 0.0
        else:
            self.v12_ptr_still += dt

        cx, cy = self.world_center()
        ex, ey = px - cx, py - cy
        away = math.hypot(ex, ey)
        trust = self.options["v12_trust"]

        # Manage active mouse wait / nap
        if self.v12_mouse_mode:
            covered = abs(ex) < HW + 12 and abs(ey) < FEET + 14
            moved_far = self.v12_ptr_still < 0.2 and away > 180
            if (self.state not in ("sit", "sleep") or self.perch or covered or moved_far or trust < 35):
                self.v12_mouse_mode = ""
                self.v12_mouse_t = 0.0
                if covered and self.state in ("sit", "sleep"):
                    self.state, self.timer = "idle", 1.2
                return
            self.v12_mouse_t += dt
            self.v12_mouse_side = 1 if ex >= 0 else -1
            if self.v12_mouse_mode == "wait" and self.state == "sit" and self.v12_mouse_t >= 7.0:
                nap_chance = 0.6 if trust >= 70 else 0.3
                if random.random() < nap_chance:
                    self.v12_mouse_mode = "nap"
                    self.state, self.timer = "sleep", random.uniform(22, 38)
                else:
                    self.v12_mouse_t = 0.0
            return

        # Low trust: gently keep distance when cursor approaches closely (without panicking)
        if (trust < 35 and self.v7_free() and self.v10_calm() and not self.perch and not self.v10_show
                and self.state in ("idle", "sit") and away < 125 and abs(ey) < 150
                and self.t >= self.v12_shy_next and len(self.v7_rub) == 0):
            self.v12_shy_next = self.t + random.uniform(10, 18)
            away_dir = -1 if ex >= 0 else 1
            goal = clamp(self.x + away_dir * 120, self.xmin, self.xmax)
            if abs(goal - self.x) > 35:
                self.state, self.dir, self.speed, self.chasing = "walk", away_dir, 72, False
                self.timer = abs(goal - self.x) / 72
            return

        # Still cursor: come sit beside it (never covering it)
        l, t0, r, b0 = self.area
        on_area = l <= px <= r and t0 <= py <= b0
        if (on_area and trust >= 35 and self.v12_ptr_still >= 18.0 and self.t >= self.v12_mouse_next
                and self.v7_free() and self.v10_calm() and not self.v10_show and not self.v10_upset()
                and self.state in ("idle", "sit")):
            target, side = self.v12_safe_mouse_x(px)
            if target is not None:
                self.v12_mouse_next = self.t + random.uniform(90, 180)
                if abs(target - self.x) < 28:
                    self.v12_mouse_arrive(side)
                else:
                    self.v10_go(target, lambda s=side: self.v12_mouse_arrive(s), 78)

    # ---- daily curiosity & pocket trinkets
    def v12_curio_today(self):
        cu, today = self.options["v12_curio"], self.cl_today()
        if cu["d"] != today or cu["spot"] < 0:
            spot = random.choice((0, 0, 1, 8, 9, 9, 2, 7))
            cu.update(d=today, spot=spot, found=False, looks=0)
        return cu

    def v12_pocket_add(self, code):
        if code not in self.V12_FINDS:
            return False
        pk = self.options["v12_pocket"]
        pk.append({"k": code, "d": self.cl_today()})
        if len(pk) > 12:
            del pk[:-12]
        return True

    def v12_inspect_start(self, code, fresh=False):
        if code not in self.V12_FINDS or not self.on_ground() or self.perch or self.total_on_stage():
            return False
        self.v5_gesture = ""
        self.act = None
        self.state = "idle" if self.state != "sit" else "sit"
        self.timer = max(self.timer, 4.2)
        self.v12_inspect = {"k": code, "t": 0.0, "dur": 3.8, "fresh": fresh}
        if fresh:
            self.say("sparkle", 1.8, True)
            self.happy = 1.6
        return True

    def v12_curio_find(self):
        cu = self.v12_curio_today()
        if cu["found"] or not self.on_ground() or self.perch or self.total_on_stage():
            return
        cu["found"] = True
        code = random.choice(list(self.V12_FINDS))
        self.v12_pocket_add(code)
        self.v12_inspect_start(code, fresh=True)
        self.tell(f"Burada bir {self.V12_FINDS[code]} varmış!", 2.6)
        self.save()

    def v12_pick(self):
        if self.perch or not self.on_ground() or not self.v10_calm() or self.v10_show or self.v8_show:
            return False
        cu = self.v12_curio_today()
        hour = time.localtime(time.time()).tm_hour
        if not cu["found"] and hour >= 18 and self.area == work_area():
            target = clamp(self.xmin + (cu["spot"] + 0.5) / 10.0 * (self.xmax - self.xmin), self.xmin, self.xmax)
            self.v10_go(target, self.v12_curio_find, 85)
            return True
        return False

    def v12_step(self, dt):
        busy = bool(self.hidden or self.state == "held" or self.v8_sign or self.extras_focus
                    or self.world_pet_in_house() or self.house_fullscreen or self.total_on_stage())
        if busy:
            self.v12_clear()
            self.v12_ptr_still = 0.0
            return

        self.v12_mouse_step(dt)

        # Active pocket inspection
        if self.v12_inspect:
            if self.state not in ("idle", "sit") or self.perch or self.v5_gesture:
                self.v12_inspect = None
            else:
                self.v12_inspect["t"] += dt
                if self.v12_inspect["t"] >= self.v12_inspect["dur"]:
                    self.v12_inspect = None

        # Find a small trinket while walking
        if (self.state == "walk" and self.v11_walk_t >= 1.2 and self.speed <= 100 and not self.chasing
                and not self.v10_plan and self.v10_calm() and not self.v10_show and not self.v12_inspect
                and self.t >= self.v12_find_next and random.random() < dt * 0.035):
            self.v12_find_next = self.t + random.uniform(260, 520)
            code = random.choice(list(self.V12_FINDS))
            self.v12_pocket_add(code)
            self.v12_inspect_start(code, fresh=True)
            self.save()

        # Quiet glance toward today's curiosity spot, or pull out a pocket find
        if self.state in ("idle", "sit") and self.v10_calm() and not self.v10_show and not self.v5_gesture and not self.v12_inspect and not self.v12_mouse_mode:
            cu = self.v12_curio_today()
            if not cu["found"] and self.t >= self.v12_curio_next and self.area == work_area():
                self.v12_curio_next = self.t + random.uniform(110, 240)
                spot_x = self.xmin + (cu["spot"] + 0.5) / 10.0 * (self.xmax - self.xmin) + CX
                self.v5_do_gesture("peek")
                self.v5_side = 1 if spot_x >= self.x + CX else -1
                cu["looks"] += 1
                if random.random() < 0.35:
                    self.say("?", 1.5)
            elif self.options["v12_pocket"] and self.t >= self.v12_inspect_next:
                self.v12_inspect_next = self.t + random.uniform(180, 360)
                item = random.choice(self.options["v12_pocket"])
                self.v12_inspect_start(item["k"], fresh=False)

        if self.t < self.v12_second:
            return
        self.v12_second = self.t + 1.0
        self.v12_habit_drift()
        # Ordinary mousing startles him now and then; every calm 20 minutes makes up for it (up to 60, more needs petting)
        if self.t < self.v7_upset_until:
            self.v12_calm_sec = 0
        elif self.options["v12_trust"] < 60.0:
            self.v12_calm_sec += 1
            if self.v12_calm_sec >= 1200:
                self.v12_calm_sec = 0
                self.v12_trust_add(0.4)

    def v12_pose(self):
        if self.v12_inspect:
            t = self.v12_inspect["t"]
            return {"look": (0.45, 0.55), "arms": (0.0, -0.7), "rot": 0.05 * math.sin(t * 2.5)}
        if self.v12_mouse_mode == "nap" and self.state == "sleep" and self.options["v12_trust"] >= 70:
            return {"rot": self.v12_mouse_side * 0.09}
        if self.v12_mouse_mode == "wait" and self.state == "sit":
            return {"look": (self.v12_mouse_side * 0.65, 0.05)}
        return None

    def v12_redraw(self):
        return bool(self.v12_inspect)

    def v12_draw(self):
        if not self.v12_inspect or self.state not in ("idle", "sit"):
            return
        code, t = self.v12_inspect["k"], self.v12_inspect["t"]
        b = self.block
        ox, oy = 7.6, -0.4 + 0.15 * math.sin(t * 4)
        if code == "dugme":
            b(ox - 1.2, oy - 1.2, 2.4, 2.4, "#d97b66")
            b(ox - 0.9, oy - 0.9, 1.8, 1.8, "#f0a58f")
            for dx, dy in ((-0.4, -0.4), (0.2, -0.4), (-0.4, 0.2), (0.2, 0.2)):
                b(ox + dx, oy + dy, 0.3, 0.3, "#5a3d3a")
        elif code == "kabuk":
            b(ox - 1.3, oy - 0.9, 2.6, 1.8, "#f5d6c6")
            b(ox - 0.9, oy - 1.3, 1.8, 0.5, "#f5d6c6")
            b(ox - 0.5, oy + 0.8, 1.0, 0.5, "#e0b3a0")
            for dx in (-0.6, 0.0, 0.6):
                b(ox + dx - 0.1, oy - 0.9, 0.2, 1.6, "#d99d8c")
        elif code == "vida":
            b(ox - 1.0, oy - 1.2, 2.0, 0.7, "#9ca9bc")
            b(ox - 0.35, oy - 0.5, 0.7, 1.8, "#cbd5e1")
            for dy in (-0.1, 0.4, 0.9):
                b(ox - 0.55, oy + dy, 1.1, 0.22, "#6c788a")
        elif code == "tas":
            b(ox - 1.2, oy - 0.8, 2.4, 1.7, "#7b8fa6")
            b(ox - 0.8, oy - 1.1, 1.6, 0.4, "#9cb2c9")
            b(ox - 0.6, oy - 0.7, 0.6, 0.4, "#eef5fc")
        elif code == "pul":
            b(ox - 1.2, oy - 1.4, 2.4, 2.8, "#fff6e6")
            b(ox - 0.85, oy - 1.05, 1.7, 2.1, "#5b8fb5")
            b(ox - 0.4, oy - 0.4, 0.8, 0.8, "#ffd34d")
        elif code == "yaprak":
            b(ox - 1.1, oy - 0.9, 2.2, 1.7, "#d97742")
            b(ox - 0.6, oy - 1.3, 1.2, 0.5, "#e8985e")
            b(ox - 0.1, oy + 0.7, 0.25, 0.8, "#7c4c30")
            b(ox - 0.1, oy - 0.9, 0.2, 1.6, "#a65229")
        elif code == "boncuk":
            b(ox - 1.0, oy - 1.0, 2.0, 2.0, "#4fb8c9")
            b(ox - 0.6, oy - 0.6, 0.6, 0.6, "#d4f7fc")
        else:  # atac
            b(ox - 0.8, oy - 1.3, 1.6, 0.3, "#9ca9bc")
            b(ox - 0.8, oy - 1.3, 0.3, 2.5, "#9ca9bc")
            b(ox + 0.5, oy - 1.3, 0.3, 2.1, "#9ca9bc")
            b(ox - 0.8, oy + 0.9, 1.3, 0.3, "#9ca9bc")
            b(ox - 0.3, oy - 0.7, 0.3, 1.6, "#cbd5e1")
        if self.v12_inspect.get("fresh") and int(t * 4) % 2 == 0:
            b(ox - 1.7, oy - 1.7, 0.5, 0.5, "#ffd34d")
            b(ox + 1.3, oy - 1.4, 0.4, 0.4, "#fff6e6")

    # ---------------- v13_: sleep poses, voluntary perch descent, skateboard, window-edge wiping ----------------
    def v13_init(self):
        t = self.t
        self.v13_sleep_pose = ""   # "", "front", "back", "curl", "perch"
        self.v13_desc = None       # {"k": "rope"|"umbrella"|"slide", "y0": float, "x0": float, "t": float, "side": int, "edge_x": float}
        self.v13_skate = None      # {"t": float, "wobble": float, "wobbled": bool}
        self.v13_skate_next = t + random.uniform(90, 210)
        self.v13_wipe = None       # {"t": float, "dur": float, "proud": bool}
        self.v13_wipe_next = t + random.uniform(80, 180)

    def v13_clear(self):
        if self.v13_desc:
            self.v13_desc = None
            self.rot = 0.0
            if self.state == "descend":
                self.state, self.vx, self.vy = ("idle", 0.0, 0.0) if self.on_ground() else ("fly", 0.0, 0.0)
        if self.v13_skate:
            self.v13_skate = None
            if self.on_ground():
                self.rot = 0.0
        self.v13_wipe = None

    def v13_pick_sleep_pose(self):
        if self.house_bed or self.world_pet_in_house():
            self.v13_sleep_pose = ""
            return ""
        if self.perch:
            self.v13_sleep_pose = "perch"
        elif self.v12_mouse_mode == "nap":
            self.v13_sleep_pose = random.choice(("curl", "front"))
        else:
            self.v13_sleep_pose = random.choice(("front", "back", "curl"))
        return self.v13_sleep_pose

    # ---- voluntary descent from a window or cloud (never replaces v10_lost_seat)
    def v13_descend(self, force_kind=None):
        """Voluntary descent with rope, umbrella, or sliding down the window edge."""
        if not self.perch:
            return False
        if self.hidden or self.total_on_stage() or self.extras_focus or self.v8_sign:
            self.leave_perch(True)
            return True
        from_cloud = self.perch == self.V7_CLOUD
        win_bounds = None if from_cloud else bounds(self.perch)
        start_x, start_y = self.x, self.y
        self.perch = None
        self.update_bounds()
        if start_y >= self.ground - 65:
            self.y = self.ground
            self.state, self.timer = "idle", 1.5
            return True
        self.poke()
        self.act, self.following, self.chasing, self.v5_gesture = None, None, False, ""
        self.v13_wipe = None
        self.candidate = None
        self.last_walk = self.t + 3.0

        side, edge_x = 1, start_x
        can_slide = False
        if win_bounds is not None:
            l_edge = win_bounds.left - HW - 4 - CX
            r_edge = win_bounds.right + HW + 4 - CX
            opts = []
            if self.xmin <= l_edge <= self.xmax:
                opts.append((abs(start_x - l_edge), -1, l_edge))
            if self.xmin <= r_edge <= self.xmax:
                opts.append((abs(start_x - r_edge), 1, r_edge))
            if opts:
                _, side, edge_x = min(opts, key=lambda row: row[0])
                can_slide = True

        choices = ["rope", "umbrella"] + (["slide"] if can_slide else [])
        kind = force_kind if force_kind in choices else random.choice(choices)
        if kind == "slide" and not can_slide:
            kind = "rope"
        self.state = "descend"
        self.vx = self.vy = self.rot = 0.0
        self.v13_desc = {"k": kind, "y0": start_y, "x0": start_x, "t": 0.0, "side": side, "edge_x": edge_x, "at_edge": False}
        return True

    def v13_descend_step(self, dt):
        d = self.v13_desc
        if not d or self.hidden or self.v8_sign or self.extras_focus or self.total_on_stage():
            self.v13_clear()
            return
        d["t"] += dt
        k, t = d["k"], d["t"]
        if k == "rope":
            self.y += 145.0 * dt
            self.x = clamp(d["x0"] + math.sin(t * 4.0) * 5.0, self.xmin, self.xmax)
            self.rot = math.sin(t * 4.0) * 0.06
        elif k == "umbrella":
            self.y += 105.0 * dt
            self.x = clamp(self.x + math.sin(t * 2.5) * 45.0 * dt, self.xmin, self.xmax)
            self.rot = math.sin(t * 2.5) * 0.14
        else:  # slide down the side of the window
            if not d["at_edge"]:
                gap = d["edge_x"] - self.x
                step = clamp(gap, -180.0 * dt, 180.0 * dt)
                self.x = clamp(self.x + step, self.xmin, self.xmax)
                self.rot = d["side"] * 0.12
                if abs(d["edge_x"] - self.x) < 4.0 or t > 1.2:
                    d["at_edge"] = True
            else:
                self.y += 220.0 * dt
                self.rot = -d["side"] * 0.18
                if random.random() < dt * 10:
                    self.puff(-d["side"] * HW * 0.9, 0, -d["side"] * 25, -35)
        if self.y >= self.ground:
            self.v13_desc = None
            self.rot = 0.0
            self.land(0.18 if k == "umbrella" else 0.28, 0.38)
            if k == "umbrella":
                self.happy = 1.0

    # ---- window-edge wiping
    def v13_wipe_start(self):
        if (not self.perch or self.perch == self.V7_CLOUD or not self.on_ground()
                or self.total_on_stage() or self.extras_focus or self.v8_sign or self.hidden):
            return False
        self.v5_gesture = ""
        self.act = None
        self.state, self.timer = "sit", 6.2
        self.v13_wipe = {"t": 0.0, "dur": 4.2, "proud": False}
        self.v13_wipe_next = self.t + random.uniform(160, 320)
        return True

    def v13_pick(self):
        if (self.perch and self.perch != self.V7_CLOUD and self.on_ground() and not self.v13_wipe
                and not self.total_on_stage() and not self.v8_sign and not self.extras_focus
                and self.t >= self.v13_wipe_next and self.t < self.v6_perch_until - 8 and random.random() < 0.24):
            return self.v13_wipe_start()
        return False

    # ---- step
    def v13_step(self, dt):
        busy = bool(self.hidden or self.state == "held" or self.v8_sign or self.extras_focus
                    or self.world_pet_in_house() or self.house_fullscreen or self.total_on_stage())
        if busy:
            self.v13_clear()
            if self.state != "sleep" or self.house_bed:
                self.v13_sleep_pose = ""
            return

        # 1. Sleep pose selection (house bed stays untouched)
        if self.state == "sleep" and not self.house_bed:
            if not self.v13_sleep_pose or (self.perch and self.v13_sleep_pose != "perch") or (not self.perch and self.v13_sleep_pose == "perch"):
                self.v13_pick_sleep_pose()
        else:
            self.v13_sleep_pose = ""

        # 2. Skateboard on long desktop walks (with rare balance wobble)
        if (self.state == "walk" and self.on_ground() and not self.perch and not self.chasing
                and not self.v10_plan and not self.v7_woozy_until and not self.v11_turn):
            if self.v13_skate:
                sk = self.v13_skate
                sk["t"] += dt
                if sk["wobble"] > 0.0:
                    sk["wobble"] = max(0.0, sk["wobble"] - dt)
                    if sk["wobble"] == 0.0:
                        self.squish = max(self.squish, 0.18)
                elif not sk["wobbled"] and sk["t"] > 1.0 and self.timer > 1.0 and random.random() < dt * 0.16:
                    sk["wobble"] = 0.95
                    sk["wobbled"] = True
                    self.say("!", 0.9)
            elif (self.timer >= 2.2 and self.v11_walk_t < 0.6 and self.xmax - self.xmin > 320
                  and self.v10_calm() and self.t >= self.v13_skate_next and random.random() < dt * 0.22):
                self.v13_skate_next = self.t + random.uniform(180, 360)
                self.v13_skate = {"t": 0.0, "wobble": 0.0, "wobbled": False}
                self.speed = clamp(125.0 * self.v6_pace(), 95.0, 165.0)
        elif self.v13_skate:
            self.v13_skate = None
            if self.on_ground():
                self.rot = 0.0

        # 3. Window-edge wiping
        if self.v13_wipe:
            if not self.perch or self.state != "sit" or not self.on_ground():
                self.v13_wipe = None
            else:
                w = self.v13_wipe
                w["t"] += dt
                self.timer = max(self.timer, 1.5)
                if w["t"] >= w["dur"] and not w["proud"]:
                    w["proud"] = True
                    self.happy = 1.8
                    self.say("sparkle", 1.8, True)
                if w["t"] >= w["dur"] + 1.8:
                    self.v13_wipe = None
                    self.state, self.timer = "idle", 2.0

    # ---- pose & drawing
    def v13_pose(self):
        if self.state == "descend" and self.v13_desc:
            d = self.v13_desc
            k, t = d["k"], d["t"]
            if k == "rope":
                a = math.sin(t * 12) * 0.7
                return {"arms": (-2.2 + a, -2.2 - a), "look": (0.0, -0.5)}
            if k == "umbrella":
                return {"arms": (0.2, -2.5), "look": (0.25, 0.35)}
            return {"arms": (-0.6, -0.6), "look": (d["side"] * 0.5, 0.6)}
        if self.v13_wipe:
            w = self.v13_wipe
            t = w["t"]
            if not w["proud"]:
                sw = math.sin(t * 9)
                return {"rot": 0.07 * sw, "arms": (0.5, 1.3 + 0.5 * sw), "look": (0.45 * sw, 0.75)}
            return {"sq": -0.18, "arms": (-0.95, -0.95), "look": (0.0, -0.25)}
        if self.v13_skate and self.state == "walk":
            sk = self.v13_skate
            if sk["wobble"] > 0.0:
                t = sk["t"]
                return {"rot": math.sin(t * 18) * 0.28, "arms": (-2.2 + math.sin(t * 22), -2.2 - math.sin(t * 22)),
                        "step": 0.1, "bob": -11.0, "air": -11.0, "look": (self.dir * 0.4, 0.5)}
            push = 0.55 if (sk["t"] % 1.8) < 0.32 else 0.08
            return {"rot": self.dir * 0.08, "arms": (-0.45, -0.45), "step": push, "bob": -11.0, "air": -11.0}
        if self.state == "sleep" and not self.house_bed and self.v13_sleep_pose:
            sp = self.v13_sleep_pose
            lean = self.v12_mouse_side * 0.09 if self.v12_mouse_mode == "nap" and self.options["v12_trust"] >= 70 else 0.0
            if sp == "front":
                return {"sq": 0.34, "bob": P * 0.55, "look": (0.0, 0.45), **({"rot": lean} if lean else {})}
            if sp == "back":
                return {"sq": 0.18, "bob": P * 0.65, "look": (0.0, -0.1), **({"rot": lean} if lean else {})}
            if sp == "curl":
                return {"sq": -0.22, "bob": P * 0.35, "rot": lean or 0.10}
            if sp == "perch":
                return {"bob": 0.0}
        return None

    def v13_sleep_legs(self, pose):
        """Custom pixel leg layout for non-bed sleep poses; returns False to use normal legs."""
        if self.state != "sleep" or self.house_bed or not self.v13_sleep_pose:
            return False
        sp = self.v13_sleep_pose
        if sp == "back":
            # Lying on back: 4 stubby legs sticking up into the air with tiny sleep twitch
            for x in (-4, -2, 2, 4):
                tw = math.sin(self.t * 2.2 + x) * 0.18
                self.block(x - 0.5 + tw, -4.9, 1.0, 1.5)
            return True
        if sp == "front":
            # Face-down sploot: tiny flat stubs resting low
            for x in (-4.5, -2.2, 2.2, 4.5):
                self.block(x - 0.5, 3.1, 1.0, 0.65)
            return True
        if sp == "curl":
            # Curled up tightly: legs tucked inward
            for x in (-2.6, -1.1, 1.1, 2.6):
                self.block(x - 0.45, 3.0, 0.9, 0.9)
            return True
        if sp == "perch":
            # On top of a window: three legs seated, one outer leg dangling down over the edge
            for x in (-4, -2, 2):
                self.block(x - 0.5, 3.0, 1.0, 1.25)
            sway = math.sin(self.t * 1.6) * 0.28
            self.block(3.5 + sway * 0.4, 3.0, 1.0, 4.3)
            return True
        return False

    def v13_sleep_arm_y(self):
        if self.state != "sleep" or self.house_bed or not self.v13_sleep_pose:
            return None
        sp = self.v13_sleep_pose
        if sp == "curl":
            return "hide"  # drawn tucked in front of body by v13_draw
        return {"front": 2.35, "back": 0.85, "perch": 1.6}.get(sp)

    def v13_back(self):
        c = self.c
        if self.state == "descend" and self.v13_desc and self.v13_desc["k"] == "rope":
            top_y = max(0.0, BODY_Y - max(0.0, self.y - self.v13_desc["y0"]) - 36)
            x = CX
            c.create_line(x, top_y, x, BODY_Y + 42, width=3, fill="#a58862")
            c.create_line(x + 1, top_y, x + 1, BODY_Y + 42, width=1, fill="#cbb18c")
        if self.v13_skate and self.state == "walk":
            b = self.block
            spin = int(self.t * 14) % 2
            # Skateboard deck flush beneath feet (y=5.5) with wheels resting on floor
            b(-6.8, 5.1, 1.4, 0.65, "#c98a5b")
            b(5.4, 5.1, 1.4, 0.65, "#c98a5b")
            b(-5.7, 5.5, 11.4, 0.65, "#c98a5b")
            b(-5.5, 5.35, 11.0, 0.22, "#3b3946")
            for wx in (-3.6, 3.6):
                b(wx - 0.35, 6.1, 0.7, 0.35, "#9ca9bc")
                b(wx - 0.7, 6.25, 1.4, 1.0, "#e04858" if spin else "#c93848")
                b(wx - 0.3, 6.5, 0.6, 0.5, "#ffd34d")

    def v13_draw(self):
        b = self.block
        if self.state == "sleep" and not self.house_bed and self.v13_sleep_pose == "curl":
            # Tucked-in cozy arms over chest
            b(-4.4, 0.8, 2.0, 1.5, SHADE)
            b(-4.2, 0.6, 1.9, 1.4)
            b(2.4, 0.8, 2.0, 1.5, SHADE)
            b(2.3, 0.6, 1.9, 1.4)
        if self.state == "descend" and self.v13_desc and self.v13_desc["k"] == "umbrella":
            # Pixel striped umbrella held by raised right hand
            hx, hy = 6.2, -1.6
            b(hx - 0.25, hy - 8.2, 0.5, 9.4, "#8a5a3c")
            b(hx - 0.25, hy + 0.9, 1.3, 0.5, "#8a5a3c")
            b(hx - 0.3, hy - 9.2, 0.6, 1.1, "#ffd34d")
            # Curved striped dome
            b(hx - 4.2, hy - 8.2, 8.4, 1.1, "#e04858")
            b(hx - 6.2, hy - 7.1, 12.4, 1.3, "#e04858")
            b(hx - 7.4, hy - 5.8, 14.8, 1.2, "#e04858")
            for sx in (-4.4, 0.0, 4.4):
                b(hx + sx - 1.0, hy - 7.8, 2.0, 3.2, "#fff6e6")
            b(hx - 7.4, hy - 4.7, 14.8, 0.35, "#b83645")
        if self.v13_wipe and self.perch:
            w = self.v13_wipe
            t = w["t"]
            if not w["proud"]:
                cx = 5.4 + 2.4 * math.sin(t * 9)
                b(cx - 1.3, 4.1, 2.6, 1.2, "#a9d9f2")
                b(cx - 1.3, 4.1, 2.6, 0.35, "#dff2fc")
                if int(t * 5) % 2 == 0:
                    b(cx - 2.6, 3.4, 0.5, 0.5, "#fff6e6")
            else:
                # Sparkling clean window edge!
                for i, sx in enumerate((-5.2, 0.0, 5.2)):
                    b(sx - 0.25, 4.0, 0.5, 0.5, "#ffd34d")
                    if (int(t * 6) + i) % 2 == 0:
                        b(sx - 0.55, 4.15, 1.1, 0.2, "#fff6e6")
                        b(sx - 0.1, 3.7, 0.2, 1.1, "#fff6e6")

    def v13_redraw(self):
        return bool(self.state == "descend" or self.v13_wipe or self.v13_skate)

    def v13_fast(self):
        return bool(self.state == "descend" or self.v13_wipe)

    # ---------------- v14_: time-of-day light/lantern, quiet moments with friends, cat chase ----------------
    V14_CAT_WIN = (76, 60)

    def v14_init(self):
        t = self.t
        self.v14_rub_next = t + random.uniform(40, 120)
        self.v14_quiet = None          # {"k": "petcat"|"buddy", "side": int, "t": float, "dur": float}
        self.v14_petcat_next = 0.0
        self.v14_buddy_next = t + random.uniform(90, 200)
        self.v14_chase_next = t + random.uniform(200, 420)
        self.v14_cat_sig = None

    def v14_clear(self):
        self.v14_quiet = None
        self.v6_window_hide("kedi_kov")

    def v14_hour(self):
        return time.localtime(time.time()).tm_hour

    def v14_night_lantern(self):
        h = self.v14_hour()
        return bool((h >= 21 or h < 6) and self.state == "walk" and self.on_ground() and not self.perch
                    and not self.world_pet_in_house() and not self.total_on_stage() and not self.v13_skate
                    and not self.hidden and not self.extras_focus and not self.v8_sign)

    def v14_evening_shadow_k(self):
        h = self.v14_hour()
        if not (17 <= h < 21) or not self.on_ground() or self.perch or self.world_pet_in_house() or self.house_bed:
            return 0.0
        if self.state not in ("idle", "sit", "walk", "act", "sleep"):
            return 0.0
        return {17: 0.45, 18: 0.72, 19: 1.0, 20: 0.85}[h]

    # ---- quiet moments (no speech bubbles)
    def v14_start_petcat(self, side):
        if not self.options["pet_cat"] or not self.v10_calm() or self.v10_show or self.total_on_stage():
            return False
        self.v5_gesture = ""
        self.act = None
        self.state, self.timer = "idle", 2.8
        self.dir = side
        self.v14_quiet = {"k": "petcat", "side": side, "t": 0.0, "dur": 2.4}
        self.v14_petcat_next = self.t + random.uniform(45, 95)
        self.ag_cat_pause_until = max(self.ag_cat_pause_until, self.t + 2.4)
        self.happy = 0.8
        self.say("heart", 1.5)
        return True

    def v14_start_buddy_sit(self):
        if (not self.options["buddy_enabled"] or self.v5_bot or self.v6_who() == "bot"
                or self.world_hides_desktop_buddy() or self.v3_hides_desktop_buddy()
                or not self.v10_calm() or self.v10_show or self.total_on_stage() or not self.ag_can_start_auto()):
            return False
        self.v5_gesture = ""
        self.act = None
        dur = random.uniform(12.0, 20.0)
        side = 1
        if self.buddy_box:
            bx = (self.buddy_box[0] + self.buddy_box[2]) / 2
            side = 1 if bx >= CX else -1
        self.state, self.timer = "sit", dur + 1.0
        self.v14_quiet = {"k": "buddy", "side": side, "t": 0.0, "dur": dur}
        self.v14_buddy_next = self.t + random.uniform(200, 380)
        return True

    # ---- cat chase (runs on existing v10_show so total_on_stage & cancellation are unified)
    def v14_chase_start(self):
        if not self.options["pet_cat"]:
            return False
        if (not self.ag_can_start_auto() or not self.v10_calm() or self.v10_show
                or self.total_cat_on_stage() or self.v6_who() == "cat" or self.xmax - self.xmin < 280):
            return False
        if self.ag_cat_state != "home":
            self.ag_cat_return_home()
        area = self.area
        me = self.x + CX
        side = 1 if area[2] - me >= me - area[0] else -1
        pk = self.options.get("v12_pocket") or []
        item = pk[-1]["k"] if pk else "dugme"
        cat_x = clamp(me + side * 46, area[0] + 40, area[2] - 40)
        self.v14_quiet = None
        self.v10_start("catchase", side=side, item=item, cat_x=cat_x, cat_dir=side, phase="snatch", peace=False)
        self.dir = side
        self.say("!", 1.2, True)
        self.squish = 0.35
        self.v14_chase_next = self.t + random.uniform(420, 840)
        return True

    def v10_do_catchase(self, show, t, dt):
        if not self.options["pet_cat"]:
            self.v10_end()
            return
        area = self.area
        min_cx, max_cx = area[0] + 48, area[2] - 48
        if t < 1.2:
            show["phase"] = "snatch"
            show["cat_x"] = clamp(show["cat_x"] + show["cat_dir"] * 85.0 * dt, min_cx, max_cx)
            self.dir = 1 if show["cat_x"] >= self.x + CX else -1
        elif t < 6.0:
            show["phase"] = "run"
            nx = show["cat_x"] + show["cat_dir"] * 195.0 * dt
            if nx <= min_cx:
                nx, show["cat_dir"] = min_cx, 1
            elif nx >= max_cx:
                nx, show["cat_dir"] = max_cx, -1
            show["cat_x"] = nx
            gap = show["cat_x"] - (self.x + CX)
            self.dir = 1 if gap >= 0 else -1
            if abs(gap) > 74:
                self.x = clamp(self.x + self.dir * 172.0 * dt, self.xmin, self.xmax)
            self.phase += dt * 20.0
            if random.random() < dt * 10:
                self.puff(-self.dir * HW * 0.6, FEET, -self.dir * random.uniform(30, 75), random.uniform(-45, -15))
        elif t < 9.5:
            show["phase"] = "peace"
            gap = show["cat_x"] - (self.x + CX)
            self.dir = 1 if gap >= 0 else -1
            if abs(gap) > 70:
                self.x = clamp(self.x + clamp(gap - self.dir * 66, -150 * dt, 150 * dt), self.xmin, self.xmax)
                self.phase += dt * 14.0
            elif not show["peace"]:
                show["peace"] = True
                show["cat_dir"] = -self.dir
                self.happy = 2.4
                self.say("heart", 2.0, True)
                self.v6_feel("cat", 2)
        else:
            self.v10_end()
            return

        if self.live:
            row = self.v6_open("kedi_kov", *self.V14_CAT_WIN)
            step_i = int(t * 10) % 4 if show["phase"] != "peace" else 0
            sig = (show["cat_dir"], show["phase"], show["item"], step_i)
            if sig != self.v14_cat_sig:
                self.v14_cat_sig = sig
                self.v14_cat_draw(row[1], show["cat_dir"], show["phase"], show["item"], step_i)
            self.v6_put(row, int(show["cat_x"] - self.V14_CAT_WIN[0] / 2), int(area[3] - self.V14_CAT_WIN[1]))

    def v14_cat_draw(self, c, d, phase, item, step_i):
        c.delete("all")
        w = self.V14_CAT_WIN[0]
        run = phase != "peace"
        stride = (-3, 0, 3, 0)[step_i] if run else 0
        tail = (-3, 0, 3, 0)[step_i] if run else 1

        def px(x, y, ww, hh, fill):
            x0 = x if d >= 0 else w - (x + ww)
            c.create_rectangle(x0, y, x0 + ww, y + hh, fill=fill, width=0)

        # Tail
        px(8, 28 + tail, 11, 4, "#69505f")
        px(4, 23 + tail, 6, 5, "#69505f")
        # Body & legs
        px(17, 30, 27, 13, "#69505f")
        px(19 + stride, 42, 5, 9, "#56404e")
        px(37 - stride, 42, 5, 9, "#56404e")
        # Head & ears
        px(38, 20, 17, 14, "#806476")
        px(39, 15, 4, 6, "#806476"); px(50, 15, 4, 6, "#806476")
        px(40, 17, 2, 3, "#d99ea7"); px(51, 17, 2, 3, "#d99ea7")
        # Eyes (closed happy in peace)
        if phase == "peace":
            px(43, 26, 4, 2, "#f4ce83"); px(50, 26, 4, 2, "#f4ce83")
        else:
            px(43, 25, 3, 3, "#f4ce83"); px(50, 25, 3, 3, "#f4ce83")
        px(48, 29, 2, 2, "#e89ca8")
        # Stolen trinket held in mouth during snatch/run, dropped gently in front during peace
        col = {"dugme": "#f0a58f", "kabuk": "#f5d6c6", "vida": "#cbd5e1", "tas": "#9cb2c9",
               "pul": "#5b8fb5", "yaprak": "#e8985e", "boncuk": "#4fb8c9", "atac": "#cbd5e1"}.get(item, "#ffd34d")
        if run:
            px(54, 28, 8, 6, col)
            px(56, 30, 3, 2, "#fff6e6")
        else:
            px(55, 46, 9, 6, col)
            px(57, 48, 3, 2, "#fff6e6")

    def v14_chase_pose(self, show, t):
        ph = show["phase"]
        if ph == "snatch":
            return {"arms": (-2.2, -2.2), "look": (self.dir * 0.9, 0.2), "sq": 0.15}
        if ph == "run":
            return {"rot": self.dir * 0.12, "arms": (-0.9, -0.9), "legs": t * 6.5, "bob": -4 * abs(math.sin(self.phase)),
                    "look": (self.dir * 0.9, 0.1)}
        # peace: gentle pet toward cat
        arm = 0.8 + 0.35 * math.sin(t * 8)
        return {"rot": self.dir * 0.08, "arms": (0.0, arm) if self.dir > 0 else (arm, 0.0), "look": (self.dir * 0.7, 0.4)}

    # ---- step & pick
    def v14_pick(self):
        if self.perch or not self.on_ground() or not self.v10_calm() or self.v10_show or self.v8_show:
            return False
        if self.t >= self.v14_buddy_next and random.random() < 0.22:
            if self.v14_start_buddy_sit():
                return True
        if self.options["pet_cat"] and self.t >= self.v14_chase_next and random.random() < 0.18:
            if self.v14_chase_start():
                return True
        return False

    def v14_step(self, dt):
        busy = bool(self.hidden or self.state == "held" or self.v8_sign or self.extras_focus
                    or self.world_pet_in_house() or self.house_fullscreen or self.total_on_stage())
        if busy:
            self.v14_quiet = None
            return

        # Active quiet moment (petting passing cat, or sitting quietly with Mini Codex)
        if self.v14_quiet:
            q = self.v14_quiet
            q["t"] += dt
            ok = (q["t"] < q["dur"] and self.on_ground() and not self.perch and not self.v5_gesture
                  and ((q["k"] == "petcat" and self.state == "idle" and self.ag_cat_state == "roam")
                       or (q["k"] == "buddy" and self.state == "sit" and self.options["buddy_enabled"] and not self.v5_bot)))
            if not ok:
                self.v14_quiet = None
            return

        # 1. Morning eye-rub (6:00 - 9:59) using existing V5_GESTURES ("rub")
        hour = self.v14_hour()
        if (6 <= hour < 10 and self.state in ("idle", "sit") and self.v10_calm() and not self.v10_show
                and not self.v5_gesture and not self.v12_inspect and self.t >= self.v14_rub_next):
            self.v14_rub_next = self.t + random.uniform(600, 1200)
            self.v5_do_gesture("rub")
            return

        # 2. Quiet moment: pet the roaming cat when it passes right beside Clawd
        if (self.options["pet_cat"] and self.ag_cat_state == "roam" and self.v6_who() != "cat"
                and self.t >= self.v14_petcat_next and self.state in ("idle", "sit", "walk")
                and self.v10_calm() and not self.v10_show and not self.v10_plan):
            cat_cx = self.ag_cat_x + 36
            pet_cx = self.x + CX
            l, _, r, _ = self.area
            if l <= cat_cx <= r and abs(cat_cx - pet_cx) < 88:
                self.v14_start_petcat(1 if cat_cx >= pet_cx else -1)

    # ---- pose, redraw, draw
    def v14_pose(self):
        if self.v14_quiet:
            q = self.v14_quiet
            s, t = q["side"], q["t"]
            if q["k"] == "petcat":
                pat = 0.85 + 0.35 * math.sin(t * 9)
                return {"rot": s * 0.10, "arms": (0.0, pat) if s > 0 else (pat, 0.0), "look": (s * 0.75, 0.45)}
            # buddy quiet sit: gentle calm lean toward Mini Codex, zero speech bubble
            return {"rot": s * 0.05, "look": (s * 0.35, 0.05)}
        return None

    def v14_merge_pose(self, base):
        if self.v14_night_lantern():
            out = dict(base)
            a0, a1 = out.get("arms", (0.0, 0.0))
            out["arms"] = (-0.6, a1) if self.dir < 0 else (a0, -0.6)
            return out
        return base

    def v14_redraw(self):
        return bool(self.v14_quiet and self.v14_quiet["k"] == "petcat")

    def v14_back(self):
        k = self.v14_evening_shadow_k()
        if k > 0.0:
            c = self.c
            # Warm dusk elongated shadow stretching across the ground behind Clawd
            y0 = BODY_Y + 5.1 * P
            y1 = BODY_Y + 5.95 * P
            span = (7.5 + 7.5 * k) * P
            c.create_oval(CX - 5.5 * P, y0, CX + span, y1, fill="#4e5369", outline="")
            c.create_oval(CX - 4.2 * P, y0 + 1, CX + span * 0.65, y1 - 1, fill="#3f4357", outline="")

    def v14_draw(self):
        if self.v14_night_lantern():
            b = self.block
            s = self.dir
            lx = s * 7.8
            ly = 0.2 + 0.18 * math.sin(self.phase)
            flick = 0.15 if int(self.t * 6) % 2 else 0.0
            # Soft warm glow around lantern
            for gx, gy in ((-2.3, 0.6), (1.7, 0.6), (-1.9, -0.9), (1.3, -0.9), (-1.9, 2.0), (1.3, 2.0)):
                b(lx + gx, ly + gy, 0.6, 0.45, "#ffeda8")
            # Handle & dark iron lantern housing
            b(lx - 0.8, ly - 1.2, 1.6, 0.35, "#3b3946")
            b(lx - 1.2, ly - 0.85, 2.4, 0.4, "#3b3946")
            b(lx - 1.2, ly + 2.1, 2.4, 0.45, "#3b3946")
            b(lx - 1.1, ly - 0.45, 0.3, 2.55, "#3b3946")
            b(lx + 0.8, ly - 0.45, 0.3, 2.55, "#3b3946")
            # Warm glass & flickering flame core
            b(lx - 0.8, ly - 0.45, 1.6, 2.55, "#ffd34d")
            b(lx - 0.4, ly + 0.1 - flick, 0.8, 1.5, "#fff6e6")

    # ---------------- total_: shared settings, priorities and save safety ----------------
    TOTAL_SWITCHES = (
        ("Yaşam ve sahneler", (
            ("life_enabled", "Bağımsız yaşam"), ("life_reactions", "Bilgisayar tepkileri"),
            ("ag_scenes_auto", "Otomatik kısa sahneler"), ("v3_spontaneous_mem", "Kendiliğinden anı diyaloğu"),
            ("v3_learn_enabled", "Çalışma saatimi öğren"), ("v6_guests_on", "Ziyaretçiler gelsin"),
            ("v7_mouse", "Fareye tepki versin"), ("v7_notes", "Bana küçük notlar bıraksın"),
            ("v8_news", "Claude ve Codex işlerini haber versin"), ("v8_watch", "Pil, disk ve indirmeyi haber versin"))),
        ("Karakterler ve hayvanlar", (
            ("buddy_enabled", "Mini Codex eşlik etsin"), ("ag_cat_roam_enabled", "Kedi masaüstünde gezebilsin"),
            ("v5_bot_roam", "Mini Codex kendi başına gezsin"), ("pet:turtle", "Kaplumbağa"), ("pet:hamster", "Hamster"), ("pet:bird", "Muhabbet kuşu"))),
        ("Ev görünümü", (
            ("side", "Ev sol kenarda dursun"),
            ("v3_basement", "Gizli bodrum"), ("v3_train", "Oyuncak tren"))),
        ("Ders ve odak", (
            ("cl_exam_mode", "Sınav modu"), ("focus_chime", "Mola başlayınca ses çal"))),
    )

    def total_value(self, key):
        if key == "side":
            return self.options["v3_house_side"] == "left"
        if key.startswith("pet:"):
            return self.options["v3_pets"].get(key[4:]) is True  # the menu is built before v3_sanitize()
        return self.options[key]

    def total_check(self, menu, key, label):
        """One shared variable per option, so the same switch agrees in every menu."""
        table = self.__dict__.setdefault("total_vars", {})
        if key not in table:
            table[key] = tk.BooleanVar(self.root, self.total_value(key))
        menu.add_checkbutton(label=label, variable=table[key],
                             command=lambda: self.total_set(key, bool(table[key].get())))

    def total_sync(self):
        for key, var in self.total_vars.items():
            var.set(self.total_value(key))

    def total_set(self, key, value):
        if value == self.total_value(key):
            return
        if key == "side":
            self.v3_set_house_side("left" if value else "right")
        elif key.startswith("pet:"):
            self.v3_toggle_pet(key[4:])
        elif key == "house_enabled":
            self.house_toggle()
        elif key == "v3_basement":
            self.v3_toggle_basement()
        elif key == "v3_train":
            self.v3_toggle_train()
        elif key == "life_enabled":
            self.life_set_enabled(value)
        elif key == "life_reactions":
            self.life_set_reactions(value)
        else:
            self.options[key] = value
            if key == "buddy_enabled" and not value:
                self.buddy_scene = ""
            if key == "ag_cat_roam_enabled" and not value:
                self.ag_cat_return_home()
            if key == "v6_guests_on" and not value:
                self.v6_guest_end()
            if key == "v5_bot_roam" and not value:
                self.v5_bot_home()
            self.save()
        self.total_sync()

    def total_settings(self, settings, sub):
        settings.add_separator()
        for title, rows in self.TOTAL_SWITCHES:
            panel = sub()
            panel.configure(postcommand=self.total_sync)
            for key, label in rows:
                self.total_check(panel, key, label)
            settings.add_cascade(label=title, menu=panel)

    def total_on_stage(self):
        """A game or a scene is on screen; automatic reactions wait for it."""
        return bool(self.ag_scene or self.ag_night_phase or self.world_scene or self.v3_scene or self.v8_show or self.v10_show)

    def total_cat_on_stage(self):
        """A scene is already drawing the cat, so no second cat may appear."""
        return bool(self.ag_scene in ("movie", "cat_keyboard")
                    or self.buddy_scene == "break_cat" or self.v3_cat_override()
                    or self.world_scene in ("nightmare", "swing", "family_photo", "dinner_call")
                    or (self.state == "act" and self.act == "kitten")
                    or bool(self.v10_show and self.v10_show["k"] == "catchase"))

    def total_load(self):
        for attempt in range(4):
            try:
                raw = PREFS.read_bytes()
                break
            except FileNotFoundError:
                return
            except OSError:
                time.sleep(.1)
        else:
            self.save_blocked = True  # never write defaults over a file we could not read
            return
        try:
            stored = json.loads(raw.decode("utf8"))
            if not isinstance(stored, dict):
                raise ValueError("not a settings object")
        except (ValueError, RecursionError):
            try:
                PREFS.with_name("clawd.bozuk.json").write_bytes(raw)
            except OSError:
                self.save_blocked = True
            return
        for key, default in self.options.items():
            value = stored.get(key)
            if type(default) is float and type(value) is int:
                value = float(value)
            if isinstance(value, type(default)) and not (type(default) is int and type(value) is bool):
                self.options[key] = value

    def total_sanitize(self):
        """Old, hand-edited or damaged records fall back field by field; good entries stay."""
        o = self.options

        def day(value):
            try:
                return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
            except ValueError:
                return False

        def texts(key):
            o[key] = list(dict.fromkeys(v for v in o[key] if isinstance(v, str)))

        for key, default in (("hunger", 20.), ("energy", 90.), ("joy", 80.)):
            o[key] = clamp(o[key], 0., 100.) if math.isfinite(o[key]) else default
        for key in ("magic_seen", "cl_last_seen", "life_saved_at"):
            if not math.isfinite(o[key]):
                o[key] = 0.0
        for key in ("friend_xp", "spent_xp", "milestone_gifts", "focus_flowers", "life_books"):
            o[key] = max(0, o[key])
        o["focus_growth"] = clamp(o["focus_growth"], 0, 2)
        o["friend_days"] = [d for d in dict.fromkeys(v for v in o["friend_days"] if isinstance(v, str)) if day(d)]
        o["friend_memory"] = {d: [a for a in acts if isinstance(a, str)]
                              for d, acts in o["friend_memory"].items() if day(d) and isinstance(acts, list)}
        o["exams"] = [d for d in dict.fromkeys(v for v in o["exams"] if isinstance(v, str)) if day(d)]
        for key in ("furnishings", "rare_fish", "v3_diplomas", "v3_exam_celebrated"):
            texts(key)
        o["mailbox"] = [v for v in o["mailbox"] if isinstance(v, str)][-12:]
        o["garden"] = {crop: (clamp(row[0], 0, 4), row[1]) for crop, row in o["garden"].items()
                       if isinstance(row, (list, tuple)) and len(row) == 2
                       and type(row[0]) is int and isinstance(row[1], str)}
        o["focus_log"] = {d: n for d, n in o["focus_log"].items() if day(d) and type(n) is int and n > 0}

        def shape(row):
            return (isinstance(row, (list, tuple)) and len(row) == 5
                    and row[0] in ("rectangle", "polygon", "oval", "line")
                    and isinstance(row[1], (list, tuple)) and len(row[1]) >= 4 and len(row[1]) % 2 == 0
                    and all(isinstance(v, (int, float)) for v in row[1])
                    and isinstance(row[2], str) and isinstance(row[3], str) and isinstance(row[4], (int, float)))

        o["album"] = [e for e in o["album"] if isinstance(e, dict) and isinstance(e.get("label"), str)
                      and isinstance(e.get("date"), str) and isinstance(e.get("pose"), list)
                      and all(shape(row) for row in e["pose"])]
        plan = o["v3_plan"]
        if not (isinstance(plan.get("items"), list) and all(
                isinstance(row, dict) and all(isinstance(row.get(k), str) for k in ("slot", "what", "why"))
                for row in plan["items"])):
            o["v3_plan"] = {"date": "", "items": []}

    def run(self):
        self.root.mainloop()
