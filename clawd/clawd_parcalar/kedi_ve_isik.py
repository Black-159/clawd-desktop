"""Fener, gölge, kediyle kovalamaca.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class KediVeIsik:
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
