"""Kamp, kâğıt uçak, film, yürüyüş tavrı, sakarlık.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Kamp:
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
