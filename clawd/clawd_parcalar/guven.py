"""Güven puanı, fareyle ilişki, merak, değişen alışkanlık, cebindekiler.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Guven:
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
        if (on_area and trust >= 35 and self.v12_ptr_still >= self.v15_still() and self.t >= self.v12_mouse_next
                and self.v7_free() and self.v10_calm() and not self.v10_show and not self.v10_upset()
                and self.state in ("idle", "sit")):
            target, side = self.v12_safe_mouse_x(px)
            if target is not None:
                self.v12_mouse_next = self.t + self.v15_mouse_gap()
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
        # Every calm 20 minutes heals a little (up to 60, more needs petting), but not while he feels forgotten
        if self.t < self.v7_upset_until or self.options["v15_alone"] >= self.V15_LONELY:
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
        self.v12_item(b, code, ox, oy)
        if self.v12_inspect.get("fresh") and int(t * 4) % 2 == 0:
            b(ox - 1.7, oy - 1.7, 0.5, 0.5, "#ffd34d")
            b(ox + 1.3, oy - 1.4, 0.4, 0.4, "#fff6e6")

    def v12_item(self, b, code, ox, oy):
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
