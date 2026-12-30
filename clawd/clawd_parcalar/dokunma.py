"""Okşama, fırlatma, pencere üstleri, rüya, not, az konuşma.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Dokunma:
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
        self.v15_touch()
        self.v15_teach(.5)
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
        self.v15_teach(-1.0)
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
        pool = [a for a in ("read", "coffee", "think", "fish", "juggle") if a != last]
        act = random.choices(pool, [self.v15_factor(a) for a in pool])[0]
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
