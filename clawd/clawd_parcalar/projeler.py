"""Kendi projesi, etkinlik seçimi, mimikler, Codex'in gezisi.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Projeler:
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
                   "sniff": 2.4, "purr": 3.0, "snoop": 3.4, "rub": 2.6, "gidik": 2.2, "ayak": 1.6, "karin": 6.0, "nod": 1.2, "clap": 1.5, "shrug": 1.5, "shake": 1.3, "wiggle": 1.8}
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
        for act in weight:
            weight[act] *= self.v15_factor(act)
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
