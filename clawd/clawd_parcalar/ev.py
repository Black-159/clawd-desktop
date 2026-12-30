"""Ev penceresi: yeri, boyu, tıklaması, çizimi.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Ev:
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
