"""Öğretme, dokunma yeri, hediye, günlük hikâyeler, özleme, sakinlik, ilgisizlik.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Ogretme:
    # ---------------- v15_: what you do leaves a mark: taught habits, touch zones, trust gifts, small stories, missing you, quiet while you type ----------------
    V15_NAMES = {
        "hammer": "bir şeyler inşa etme", "juggle": "hokkabazlık", "read": "kitap okuma", "coffee": "sıcak bir şeyler içme",
        "think": "düşünme", "dance": "dans", "paint": "resim", "fish": "balık tutma", "laptop": "laptopta yazma",
        "silme": "pencere silme", "kaykay": "kaykay", "cep": "cebindekilere bakma", "fare": "farenin yanında oturma", "pencere": "pencerede oturma",
    }
    V15_TIMERS = {"silme": "v13_wipe_next", "kaykay": "v13_skate_next", "cep": "v12_inspect_next", "fare": "v12_mouse_next", "pencere": "v6_window_next"}
    V15_MINE = {"dugme": "Düğmem", "kabuk": "Deniz kabuğum", "vida": "Vidam", "tas": "Parlak taşım",
                "pul": "Pulum", "yaprak": "Kuru yaprağım", "boncuk": "Cam boncuğum", "atac": "Atacım"}
    V15_STORIES = ("kayip", "hokka", "mektup")
    V15_GIFT = (34, 30)
    V15_LONELY = 4 * 3600  # seconds the PC is in use without a single touch
    v15_miss_until, v15_work = 0.0, False  # the first may be set while the program is still opening

    def v15_init(self):
        t, o = self.t, self.options
        self.v15_last = ("", -99.0)     # what he was doing, and when
        self.v15_ey, self.v15_rub, self.v15_rub_dir, self.v15_old_x = None, [], 0, None
        self.v15_click_next = 0.0
        self.v15_belly_next = t + random.uniform(40, 90)
        self.v15_gift, self.v15_gift_next = None, t + random.uniform(300, 700)
        self.v15_gift_bound = False
        self.v15_seq, self.v15_seq_t = [], 0.0
        self.v15_story_at = t + random.uniform(240, 900)
        self.v15_type, self.v15_type_ptr, self.v15_work_t, self.v15_corner = 0.0, None, 0.0, False
        self.v15_idle = 0.0
        self.v15_second = 0.0
        num = lambda v: type(v) in (int, float) and math.isfinite(v)
        row = o.get("v15_taught")
        o["v15_taught"] = {k: float(clamp(v, -5, 5)) for k, v in row.items() if k in self.V15_NAMES and num(v)} if isinstance(row, dict) else {}
        if not num(o.get("v15_alone")) or not 0 <= o["v15_alone"] < 1e7:
            o["v15_alone"] = 0.0
        row = o.get("v15_gifts")
        o["v15_gifts"] = {k: min(999, v) for k, v in row.items() if k in self.V12_FINDS and type(v) is int and v > 0} if isinstance(row, dict) else {}
        s = o.get("v15_story")
        if not (isinstance(s, dict) and s.get("k") in ("", *self.V15_STORIES) and type(s.get("n")) is int and 0 <= s["n"] < 3
                and all(isinstance(s.get(k), str) for k in ("d", "next", "i", "last")) and (s["i"] in self.V12_FINDS or not s["i"])):
            o["v15_story"] = {"k": "", "n": 0, "d": "", "next": "", "i": "", "last": ""}
        try:
            date.fromisoformat(o["v15_story"]["next"] or "2026-01-01")
        except ValueError:
            o["v15_story"]["next"] = ""
        if not isinstance(o.get("v15_day"), str):
            o["v15_day"] = ""

    def v15_clear(self):
        if self.v15_seq:
            self.v15_seq = []
            self.v15_story_at = self.t + random.uniform(240, 500)
        self.v15_rub.clear()

    # ---- 1. teaching: love him while he does something and he does it more
    def v15_doing(self):
        if self.state == "act":
            return self.act if self.act in self.V15_NAMES else ""
        if self.v13_wipe:
            return "silme"
        if self.v13_skate:
            return "kaykay"
        if self.v12_inspect:
            return "cep"
        if self.v12_mouse_mode:
            return "fare"
        return "pencere" if self.perch and self.state in ("idle", "sit", "walk") else ""

    def v15_teach(self, amount):
        key, when = self.v15_last
        if not key or self.t - when > 12:
            return False
        row = self.options["v15_taught"]
        old = row.get(key, 0.0)
        new = row[key] = round(clamp(old + amount, -5.0, 5.0), 3)
        name = self.V15_NAMES[key]
        if old < 1 <= new or old < 3 <= new:
            self.v7_tell(f"{name[0].upper() if name[0] != 'i' else 'İ'}{name[1:]} hoşuna gitti galiba, daha sık yaparım!", 3.2)
        elif old > -1 >= new:
            self.v7_tell("Tamam, bunu daha az yaparım.", 2.8)
        return True

    def v15_factor(self, key):
        return 1.3 ** self.options["v15_taught"].get(key, 0.0)  # 0.27x .. 3.7x

    # ---- 2. where he is touched
    def v15_zone(self, ey=None):
        ey = self.v15_ey if ey is None else ey
        if ey is None or ey < -.6 * P:
            return "bas"
        return "karin" if ey < 2.9 * P else "ayak"

    def v15_touch(self, ey=None):
        """The reaction to a stroke or a click, by place; a trusting Clawd rolls over."""
        zone = self.v15_zone(ey)
        if self.v5_gesture == "karin" and self.v5_gesture_t < self.V5_GESTURES["karin"]:
            self.v5_gesture_t = min(self.v5_gesture_t, 1.2)  # still on his back: more of that
            self.happy = 3.0
        elif zone != "ayak" and self.options["v12_trust"] >= 80 and self.state in ("idle", "sit") and not self.perch and self.t >= self.v15_belly_next:
            self.v15_roll()
        else:
            self.v5_do_gesture({"bas": "purr", "karin": "gidik", "ayak": "ayak"}[zone])
            self.happy = max(self.happy, 1.6)
        return zone

    def v15_roll(self):
        self.v15_belly_next = self.t + random.uniform(70, 160)
        self.state, self.timer = "sit", max(self.timer, 7.0)
        self.v5_do_gesture("karin")
        self.happy = 5.5

    def v15_clicked(self, ey):
        """A plain click counts a little; on the belly or a foot he answers there instead of hopping."""
        if self.t >= self.v15_click_next:
            self.v15_click_next = self.t + 3
            self.v12_trust_add(.3)
            self.v15_teach(.25)
        if self.v15_zone(ey) == "bas" or self.y < self.ground - 1:
            return False
        self.y, self.state, self.timer = self.ground, "idle", 3.5
        self.v15_touch(ey)
        return True

    def v15_stroke(self):
        """Stroking while he is busy with something; he does not stop, he just loves it."""
        if self.v15_old_x is None:
            self.v15_old_x = self.ptr[0]
        dx, self.v15_old_x = self.ptr[0] - self.v15_old_x, self.ptr[0]
        cx, cy = self.world_center()
        ex, ey = self.ptr[0] - cx, self.ptr[1] - cy
        if not self.options["v7_mouse"] or abs(ex) >= HW + 8 or abs(ey) >= FEET + 14:
            self.v15_rub.clear()
            self.v15_ey = None
            return
        self.v15_ey = ey if self.v15_ey is None else self.v15_ey + (ey - self.v15_ey) * .15
        if self.state != "act" or not self.on_ground() or self.total_on_stage() or self.world_menu_open:
            self.v15_rub.clear()
            return
        way = 1 if dx > 1 else -1 if dx < -1 else 0
        if way and way != self.v15_rub_dir:
            self.v15_rub_dir = way
            self.v15_rub = [s for s in self.v15_rub if self.t - s < 2.4] + [self.t]
        if len(self.v15_rub) >= 4 and self.t >= self.v7_pet_next:
            self.v15_rub.clear()
            self.v7_pet_next = self.t + 7
            self.contact()
            self.happy = 2.5
            self.timer += 2.0
            self.say("heart", 2.0, True)
            self.v12_trust_add(1.0)
            self.v15_teach(.5)

    # ---- 3. at 90 he gives his things away
    def v15_give(self):
        if (self.options["v12_trust"] < 90 or self.v15_gift or self.t < self.v15_gift_next or self.v12_ptr_still < 8
                or not self.options["v12_pocket"] or not self.v10_calm() or self.v10_show or self.v9_at(*self.ptr) != self.area):
            return False
        target, side = self.v12_safe_mouse_x(self.ptr[0])
        if target is None:
            return False
        self.v15_gift_next = self.t + random.uniform(300, 600)  # tried again if something stops him
        names = [row["k"] for row in self.options["v12_pocket"]]
        code = max(names, key=names.count)

        def put():
            left, _, right, _ = self.area
            w = self.V15_GIFT[0]
            self.v15_gift = {"k": code, "x": round(clamp(self.x + CX + side * (HW + 26) - w / 2, left + 4, right - w - 4)),
                             "area": self.area, "until": self.t + 120, "drawn": False}
            self.v15_gift_next = self.t + random.uniform(1500, 3000)
            self.dir = side
            self.state, self.timer = "sit", 8.0
            self.say("heart", 2.0, True)
            self.v7_tell("Bu senin olsun. Tıkla, al!", 3.5)
        self.v10_go(target, put, 80)
        return True

    def v15_take(self, _=None):
        gift, self.v15_gift = self.v15_gift, None
        self.v6_window_hide("hediye")
        if not gift:
            return
        pocket = self.options["v12_pocket"]
        for i, row in enumerate(pocket):
            if row["k"] == gift["k"]:
                del pocket[i]
                break
        row = self.options["v15_gifts"]
        row[gift["k"]] = min(999, row.get(gift["k"], 0) + 1)
        self.contact()
        self.happy = 3.0
        self.v12_trust_add(1.0)
        if self.state in ("idle", "sit") and self.on_ground():
            self.v5_do_gesture("clap")
        self.v7_tell("Güzel sakla, olur mu?", 3)
        self.save()

    def v15_gift_show(self):
        gift = self.v15_gift
        if not gift:
            return
        if self.t > gift["until"] or gift["area"] not in screens():  # nobody took it: back into the pocket
            self.v15_gift = None
            self.v6_window_hide("hediye")
            return
        if not self.live:
            return
        if self.hidden or self.house_fullscreen or self.extras_focus or self.v8_sign:
            self.v6_window_hide("hediye")
            return
        w, h = self.V15_GIFT
        row = self.v6_open("hediye", w, h)
        if not self.v15_gift_bound:
            self.v15_gift_bound = True
            row[1].bind("<Button-1>", self.v15_take)
            row[1].configure(cursor="hand2")
        if not gift["drawn"]:
            gift["drawn"] = True
            self.v15_gift_draw(row[1], gift["k"])
        self.v6_put(row, gift["x"], gift["area"][3] - h)

    def v15_gift_draw(self, c, code):
        c.delete("all")
        w, h = self.V15_GIFT
        u = 6

        def b(x, y, bw, bh, color):
            c.create_rectangle(round(w / 2 + x * u), round(h - 13 + y * u), round(w / 2 + (x + bw) * u), round(h - 13 + (y + bh) * u), fill=color, outline="")
        c.create_oval(6, h - 6, w - 6, h - 1, fill="#5a4e46", outline="")
        self.v12_item(b, code, 0, 0)
        b(-2.4, -1.9, .5, .5, "#ffd34d")
        b(1.9, -1.6, .5, .5, "#ffd34d")

    # ---- 4. little stories, one step a day
    def v15_story_steps(self):
        """What happens in today's step; nothing is saved until the last part is reached."""
        s = self.options["v15_story"]
        kind, n = s["k"], s["n"]
        at = lambda f: self.xmin + f * (self.xmax - self.xmin)
        do = lambda fn: ("do", fn)
        ges = lambda name: do(lambda: self.v5_do_gesture(name))
        tell = lambda text, d=3.4: do(lambda: self.v7_tell(text, d))
        if kind == "kayip":
            mine = self.V15_MINE[s["i"]]
            if n == 0:
                return [ges("scratch"), ("wait", 1.6), do(lambda: self.say("?", 2, True)), tell(f"{mine} cebimde yok…"), ges("snoop"), ("wait", 3.4)]
            if n == 1:
                out = []
                for f in random.sample((.08, .3, .5, .7, .92), 3):
                    out += [("go", at(f)), ges("snoop"), ("wait", 3.3)]
                return out + [tell(f"{mine} hâlâ yok. Yarın yine bakarım."), ges("sigh"), ("wait", 2)]
            who = f"{self.options['pet_cat']} saklamış!" if self.options["pet_cat"] else "Mini Codex bulmuş, sağ olsun!" if self.options["buddy_enabled"] else "Köşeye yuvarlanmış!"
            return [("go", at(random.choice((.06, .94)))), ges("snoop"), ("wait", 3.3), do(lambda: self.v12_pocket_add(s["i"])),
                    do(lambda: self.v12_inspect_start(s["i"], fresh=True)), tell(f"Buldum! {who}"), ("wait", 4)]
        if kind == "hokka":
            line = ("Hepsini düşürdüm. Yarın yine denerim.", "Bu sefer ikisini tuttum!", "Üçü de havada kaldı! İzledin mi?")[n]
            end = [do(lambda: setattr(self, "happy", 3.0)), ges("clap"), do(lambda: self.say("star", 2, True))] if n else [ges("sigh")]
            return [("act", "juggle", 5.5 + n), *end, tell(line), ("wait", 2.5)]
        if n == 0:
            return [("act", "paint", 7), tell("Uzaktaki arkadaşıma mektup yazdım."), ges("nod"), ("wait", 2.5)]
        edge = at(random.choice((.04, .96)))
        if n == 1:
            return [("go", edge), ges("peek"), ("wait", 2), tell("Postacı hâlâ gelmedi…"), ges("sigh"), ("wait", 2.5)]
        return [("go", edge), ges("bounce"), ("wait", 1.2), do(lambda: self.v12_pocket_add("pul")), do(lambda: self.v12_inspect_start("pul", fresh=True)),
                tell("Mektubuma cevap gelmiş! Pulunu saklıyorum."), ("wait", 4)]

    def v15_story_start(self):
        s, today = self.options["v15_story"], self.cl_today()
        if s["d"] == today or self.v15_seq or not self.v10_calm() or self.v10_show or self.area != work_area() or self.v15_work:
            return False
        if s["next"] and s["next"] > today and (date.fromisoformat(s["next"]) - date.fromisoformat(today)).days <= 7:
            return False
        if not s["k"]:
            pocket = [row["k"] for row in self.options["v12_pocket"]]
            kind = random.choice([k for k in self.V15_STORIES if k != s["last"] and (k != "kayip" or pocket)] or ["hokka"])
            s.update(k=kind, n=0, i=random.choice(pocket) if kind == "kayip" else "")
        if s["k"] == "kayip" and not s["i"]:
            s["i"] = "dugme"
        self.v15_seq, self.v15_seq_t = self.v15_story_steps(), None
        return True

    def v15_story_done(self):
        s, today = self.options["v15_story"], self.cl_today()
        if s["k"] == "kayip" and s["n"] == 0:  # really gone from the pocket until it is found
            pocket = self.options["v12_pocket"]
            for i, row in enumerate(pocket):
                if row["k"] == s["i"]:
                    del pocket[i]
                    break
        s["d"], s["n"] = today, s["n"] + 1
        if s["n"] >= 3:
            s.update(last=s["k"], k="", n=0, i="", next=(date.fromisoformat(today) + timedelta(days=random.randint(2, 4))).isoformat())
        self.save()

    def v15_story_step(self, dt):
        if not self.v15_seq:
            return
        kind, *arg = self.v15_seq[0]
        fine = (self.on_ground() and not self.perch and self.state in ("idle", "sit", "walk", "act") and not self.total_on_stage()
                and not self.v8_sign and not self.v7_woozy_until and not self.buddy_scene and self.t >= self.manual_end)
        if not fine:
            self.v15_clear()
            return
        if kind == "do":
            self.v15_seq.pop(0)
            arg[0]()
        elif kind == "go":
            if self.v15_seq_t is None:
                self.v15_seq_t = 0.0
                self.v10_go(arg[0], lambda: setattr(self, "v15_seq_t", -1.0), 85)
            elif self.v15_seq_t == -1.0:
                self.v15_seq.pop(0)
                self.v15_seq_t = None
                self.state, self.timer = "idle", 2.0
            elif not self.v10_plan:  # something stopped the walk
                self.v15_clear()
        else:  # wait, act
            total = arg[-1]
            if self.v15_seq_t is None:
                self.v15_seq_t = 0.0
                if kind == "act":
                    self.start_act(arg[0])
            self.timer = max(self.timer, 1.0)
            self.v15_seq_t += dt
            if self.v15_seq_t >= total or kind == "act" and self.act != arg[0]:
                if kind == "act":
                    self.act, self.state, self.timer = None, "idle", 3.0
                self.v15_seq.pop(0)
                self.v15_seq_t = None
        if not self.v15_seq:
            self.v15_story_done()

    # ---- 5. missing you
    def v15_back(self, away):
        """Seconds without you: after hours he stays close for a while."""
        if away >= 4 * 3600:
            self.v15_miss_until = self.t + min(1800, 600 + away / 60)

    def v15_forgotten(self, idle):
        """One more second of PC use without a touch; after four hours trust drops a point an hour, down to 40."""
        if idle >= 600 or self.extras_focus:
            return
        o = self.options
        old, o["v15_alone"] = o["v15_alone"], o["v15_alone"] + 1
        if o["v15_alone"] < self.V15_LONELY or old // 3600 == o["v15_alone"] // 3600:
            return
        if o["v12_trust"] > 40:
            self.v12_trust_add(-min(1.0, o["v12_trust"] - 40))
        if old < self.V15_LONELY and self.state in ("idle", "sit") and self.on_ground() and not self.total_on_stage():
            self.v5_do_gesture("sigh")
            self.tell("Beni unuttun galiba…", 3.5)

    def v15_missing(self):
        return self.t < self.v15_miss_until and self.options["v12_trust"] >= 35

    def v15_still(self):
        return 3.0 if self.v15_missing() else 18.0

    def v15_mouse_gap(self):
        return random.uniform(12, 25) if self.v15_missing() else random.uniform(90, 180)

    # ---- 6. quiet while you type: Windows' last-input time moves on while the pointer does not. No key is read.
    def v15_watch(self, idle):
        same, self.v15_type_ptr = self.ptr == self.v15_type_ptr, self.ptr
        self.v15_type = clamp(self.v15_type + (1.0 if same and idle < 2 else -.35), 0.0, 90.0)
        if not self.v15_work and self.v15_type >= 45:
            self.v15_work, self.v15_work_t, self.v15_corner = True, self.t, False
        elif self.v15_work and (self.v15_type < 15 or idle > 90):
            self.v15_work, self.v15_type = False, 0.0
            if self.t - self.v15_work_t > 480 and idle < 60 and self.v7_free():  # done: he may stretch at last
                self.v5_do_gesture("stretch")
                self.happy = 2.0
                self.v13_skate_next = min(self.v13_skate_next, self.t + 25)
        if idle >= 600:
            self.v15_idle = idle
        elif idle < 5 and self.v15_idle:
            if self.v15_idle < 3 * 3600 and self.state in ("idle", "sit") and self.on_ground() and not self.total_on_stage():
                self.v5_do_gesture("nod")  # a short break: he only looks up
                self.happy = 1.2
            self.v15_back(self.v15_idle)
            self.v15_idle = 0.0

    def v15_quiet(self):
        """While you type: a corner, a seat, a book."""
        if not self.v15_work or not self.on_ground() or self.v8_sign or self.v10_show or self.perch and random.random() < .15:
            return False
        if not self.perch and not self.v15_corner:
            self.v15_corner = True
            edge = self.xmin + 12 if self.x - self.xmin < self.xmax - self.x else self.xmax - 12

            def rest():
                self.state, self.timer = "sit", random.uniform(20, 40)
            self.v10_go(edge, rest, 60)
        elif not self.perch and random.random() < .3:
            self.start_act(random.choice(("read", "coffee", "think")))
        else:
            self.state, self.timer = "sit", random.uniform(20, 45)
        return True

    def v15_pick(self):
        if self.v15_seq:
            self.timer = 1.0
            return True
        if self.v15_quiet():
            return True
        if self.t >= self.v15_story_at:
            self.v15_story_at = self.t + random.uniform(120, 300)
            if self.v15_story_start():
                self.timer = 2.0
                return True
        return self.v15_give()

    # ---- shared
    def v15_step(self, dt):
        busy = bool(self.hidden or self.state == "held" or self.v8_sign or self.extras_focus or self.world_pet_in_house() or self.house_fullscreen)
        if busy:
            self.v15_clear()
        else:
            key = self.v15_doing()
            if key:
                self.v15_last = (key, self.t)
            self.v15_stroke()
            self.v15_story_step(dt)
        if self.t < self.v15_second:
            return
        self.v15_second = self.t + 1.0
        for key, timer in self.V15_TIMERS.items():
            f = self.v15_factor(key)
            if f != 1.0:
                setattr(self, timer, getattr(self, timer) - (f - 1.0))
        if self.live:
            idle = idle_seconds()
            self.v15_watch(idle)
            self.v15_forgotten(idle)
        if not busy and self.v12_mouse_mode == "wait" and self.options["v12_trust"] >= 80 and self.t >= self.v15_belly_next and not self.v5_gesture and self.state == "sit" and random.random() < .12:
            self.v15_roll()
        today = self.cl_today()
        if self.options["v15_day"] != today:  # lessons fade slowly when they are not repeated
            if self.options["v15_day"]:
                self.options["v15_taught"] = {k: round(v * .96, 3) for k, v in self.options["v15_taught"].items() if abs(v) >= .2}
                self.v15_story_at = self.t + random.uniform(240, 900)
            self.options["v15_day"] = today

    def v15_status(self):
        row = self.options["v15_taught"]
        liked = [self.V15_NAMES[k] for k, v in sorted(row.items(), key=lambda kv: -kv[1]) if v >= 1][:3]
        less = [self.V15_NAMES[k] for k, v in sorted(row.items(), key=lambda kv: kv[1]) if v <= -1][:2]
        out = []
        if liked or less:
            out.append("Senden öğrendiği: " + " · ".join(([f"daha çok {', '.join(liked)}"] if liked else []) + ([f"daha az {', '.join(less)}"] if less else [])))
        if self.options["v15_gifts"]:
            out.append("Sana verdikleri: " + ", ".join(f"{n} {self.V12_FINDS[k]}" if n > 1 else self.V12_FINDS[k] for k, n in self.options["v15_gifts"].items()))
        return out
