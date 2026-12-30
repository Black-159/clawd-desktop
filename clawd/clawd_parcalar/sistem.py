"""Windows tarafı: ekranlar, pencereler, yazma etkinliği, hava, pil, dosya yerleri.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""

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
