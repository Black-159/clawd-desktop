"""Gece rutini, hava, gezen kedi, ev çizimi.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Sahneler:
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
