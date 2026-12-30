"""Mini Codex: davranışı, sahneleri, çizimi.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Codex:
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
