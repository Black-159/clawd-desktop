"""Otomatik sahnelerin başlaması, adımları, çizimi.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class SahneAkisi:
    # ---------------- scene controller & guards ----------------
    def ag_can_start_auto(self, allow_sleep=False):
        if not self.options["ag_scenes_auto"] or self.hidden or self.buddy_closing:
            return False
        if self.extras_focus or self.v15_work or self.v15_seq:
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
