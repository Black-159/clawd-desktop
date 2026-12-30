"""Kısa hikâyelerin çizimi, yeniden çizim kararı.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class HikayeCizimi:
    def v3_house_draw(self, p):
        items = self.options["furnishings"]
        clock = time.localtime()
        mon = clock.tm_mon
        # 1. Seasonal accents harmonized with existing extras_house_draw
        if mon in (12, 1, 2):
            # Cozy winter wreath on ground wall
            p(30, 26, 4, 4, "#3f7d4e")
            p(31, 27, 2, 2, "#f1ceab")
            p(31, 26, 2, 1, "#d94b5b")
        elif mon in (3, 4, 5):
            # Spring pastel bunting under eaves
            for i in range(6):
                p(12 + i * 10, 20, 3, 2, ("#f5a9bc", "#ffe48f", "#9be0c8")[i % 3])
        elif mon in (6, 7, 8):
            # Striped summer awning above ground window
            for i in range(8):
                p(13 + i * 2, 24, 2, 2, "#e06d6d" if i % 2 == 0 else "#fff6e5")
        else:
            # Autumn mini pumpkin & warm porch lantern
            p(70, 52, 4, 3, "#e67e35")
            p(71, 51, 2, 1, "#4f7d44")

        # 2. Balcony clothesline (clear of telescope x=69..82, y=-4..2 and focus flower x=77, y=10)
        if "Balkon" in items:
            p(67, 5, 10, 1, "#d4c8b8")
            sway = int(math.sin(self.t * 3) > 0)
            p(68, 6, 3, 3 + sway, "#88c9e8")
            p(72, 6, 3, 2 + sway, "#f29ab0")

        # 3. Secret basement underground cellar (y=58..74)
        if self.options["v3_basement"]:
            p(8, 58, 68, 16, "#42394a")
            p(10, 60, 64, 12, "#5b5166")
            p(10, 71, 64, 2, "#3a3242")
            # Glowing crystal jar + vintage toolbox + ladder down
            p(14, 60, 2, 11, "#9a6a3f")
            p(18, 60, 2, 11, "#9a6a3f")
            for ry in (62, 65, 68):
                p(14, ry, 6, 1, "#c28f5d")
            p(32, 65, 6, 6, "#80b9d6")
            p(33, 66, 4, 4, "#a8f0ff" if int(self.t * 3) % 2 else "#7fd9f0")
            p(52, 66, 10, 5, "#b85454")
            p(55, 65, 4, 1, "#d8dee9")

        # 4. Toy train chugging along ground floor or basement track
        if self.options["v3_train"]:
            ty = 69 if self.options["v3_basement"] else 54
            p(12, ty + 2, 58, 1, "#6d6875")
            tx = 14 + int((math.sin(self.t * 0.9) + 1) * 22)
            p(tx, ty - 2, 7, 4, "#d9534f")
            p(tx + 5, ty - 4, 2, 2, "#3b3a4a")
            p(tx + 8, ty - 1, 6, 3, "#5b89c4")
            p(tx + 1, ty + 1, 2, 2, "#2c2b36")
            p(tx + 9, ty + 1, 2, 2, "#2c2b36")

        # 5. Optional house pets sharing house_canvas (NO separate windows/timers)
        pets = self.options["v3_pets"]
        if pets.get("turtle"):
            tx = (-16 if "Küçük havuz" in items else 12) + int((math.sin(self.t * 0.4) + 1) * 4)
            p(tx, 54, 5, 2, "#4f8a57")
            p(tx + 5, 55, 2, 1, "#7cc47f")
        if pets.get("hamster"):
            hx, hy = (15, 10) if "İkinci kat" in items else (56, 39)
            p(hx, hy, 5, 5, "#b8a898")
            p(hx + 1, hy + 1, 3, 3, "#f0c894" if int(self.t * 6) % 2 else "#e0a96d")
        if pets.get("bird"):
            bx, by = (25, 27)
            p(bx, by, 3, 2, "#ffe066")
            p(bx + 2, by + 1, 1, 1, "#ef8a42")

        # 6. Messenger bird fluttering to mailbox
        if self.t < self.v3_bird_until:
            bob = int(math.sin(self.t * 10) * 2)
            p(74, 38 + bob, 5, 3, "#64a8db")
            p(78, 39 + bob, 2, 1, "#f4b400")
            p(79, 40 + bob, 3, 2, "#fffdf6")  # tiny letter

        # 7. Dripping faucet / flickering bulb maintenance
        if self.v3_house_issue == "faucet":
            box = self.v3_issue_box()
            drop = int(self.t * 6) % 4
            p(box[0] + 3, box[1] + 2 + drop, 1, 2, "#73c9f0")
        elif self.v3_house_issue == "bulb":
            box = self.v3_issue_box()
            p(box[0] + 3, box[1], 1, 3, "#5a5366")
            col = "#ffe88a" if int(self.t * 12) % 3 == 0 else "#6e687a"
            p(box[0] + 2, box[1] + 3, 3, 3, col)

        # 8. Bounded pixel visitors (max 2) on porch/garden
        for idx, guest in enumerate(self.v3_visitors[:2]):
            gx = (4 + idx * 9) if "Küçük havuz" not in items else (-20 + idx * 9)
            gy = 53
            if guest == "Kirpi":
                p(gx, gy, 5, 3, "#7c5c4b")
                p(gx + 4, gy + 1, 2, 2, "#c9a68a")
            elif guest == "Kurbağa":
                hop = int(abs(math.sin(self.t * 5)) * 2)
                p(gx, gy - hop, 4, 3, "#5eb368")
                p(gx + 1, gy - 1 - hop, 2, 1, "#fff6cc")
            else:
                p(gx, gy - 2, 4, 5, "#8b6d5c")
                p(gx + 1, gy - 1, 2, 1, "#ffe066")

    # ---- Stage D: decorative oscilloscope, engineering costumes ----
    def v3_wear_eng_costume(self, name):
        if name == "" or name in self.V3_ENG_COSTUMES:
            self.options["v3_eng_costume"] = name
            self.v3_draw_sig = None
            self.save()

    # ---- Submenus embedded neatly inside existing menus (NO main menu overflow) ----
    def v3_life_menu_extra(self, panel):
        panel.add_separator()
        plan_m = tk.Menu(panel, tearoff=0)
        for item in self.v3_ensure_plan():
            plan_m.add_command(label=f"{item['slot']}: {item['what']} ({item['why']})", state="disabled")
        panel.add_cascade(label="Günün planı", menu=plan_m)

        rel_m = tk.Menu(panel, tearoff=0)
        for key, title in (("pet_bot", "Clawd ↔ Mini Codex"), ("pet_cat", "Clawd ↔ Kedi"), ("bot_cat", "Mini Codex ↔ Kedi")):
            sc = self.options["v3_pairs"].get(key, 0)
            rel_m.add_command(label=f"{title} · {sc} ({self.v3_pair_tier(key)})", state="disabled")
        panel.add_cascade(label="İkili ilişkiler", menu=rel_m)

        fav_m = tk.Menu(panel, tearoff=0)
        for actor, title in (("pet", "Clawd"), ("bot", "Mini Codex"), ("cat", "Kedi")):
            f_food = self.v3_label(self.v3_favorite(actor, "food")) or "—"
            f_toy = self.v3_label(self.v3_favorite(actor, "toy")) or "—"
            f_act = self.v3_label(self.v3_favorite(actor, "act")) or "—"
            fav_m.add_command(label=f"{title}: yemek={f_food}, oyuncak={f_toy}, etkinlik={f_act}", state="disabled")
        panel.add_cascade(label="Favoriler", menu=fav_m)

        learn_m = tk.Menu(panel, tearoff=0)
        peak = self.v3_learned_peak_hour()
        peak_txt = f"Alışık olunan odak saati: {peak:02d}:00" if peak is not None else f"Öğrenilen odak turu: {self.options['v3_work_samples']}/4"
        learn_m.add_command(label=peak_txt, state="disabled")
        learn_m.add_command(label="Öğrenilmiş istatistikleri sıfırla", command=self.v3_reset_learned)
        panel.add_cascade(label="Öğrendikleri", menu=learn_m)

    def v3_show_diplomas(self):
        earned = self.options["v3_diplomas"]
        if earned:
            self.tell("Diplomalar: " + ", ".join(earned), 5.0)
        else:
            self.tell("İlk diploma için 1 saatlik odak turu tamamla!", 4.0)

    # ---- Stage B & D Drawing Layers ----
    def v3_back(self):
        sc = self.v3_scene
        if sc in self.V4_STORIES:
            self.v4_back(sc, self.v3_scene_meta["phase"], self.v3_scene_t)
        elif sc == "v3_hide_seek" and self.v3_scene_meta.get("phase") == "start":
            self.block(6.5, 0.2, 6.4, 5.2, "#4e8c57")
            self.block(7.2, -0.6, 5.0, 1.4, "#67ab6e")
        elif sc == "v3_umbrella_duo":
            # Big shared striped umbrella overhead
            for i in range(-9, 10):
                h = round(3.4 * math.sqrt(max(0, 1 - (i / 9.5) ** 2)))
                col = "#5c8ed6" if (i // 3) % 2 == 0 else "#f7d469"
                self.block(i + 2.5, -6.2 - h, 1.05, h + 1.0, col)
            self.block(2.6, -6.2, 0.5, 7.6, "#6e5548")
            for i in range(6):
                self.block(-9 + i * 4, -12 + (self.v3_scene_t * 11 + i * 1.6) % 7, 0.3, 0.9, "#7cc2eb")

    def v4_pool(self, month, hour, weather):
        """Stories that fit the season and the hour; the rest are always possible."""
        pool = ["v4_magic", "v4_concert"]
        if weather not in ("rain", "storm", "snow"):
            pool.extend(("v4_rocket", "v4_fishing"))
        if weather == "snow" or month in (12, 1, 2):
            pool.append("v4_snowman")
        if 9 <= hour < 19:
            pool.append("v4_tea")
        if self.options["buddy_enabled"]:
            pool.append("v4_chess")
        return pool + self.v6_pool()

    def v4_line(self, line):
        """A tuple depends on the cat, a list on Mini Codex."""
        if isinstance(line, str) and line.startswith("@"):
            line = self.v6_says(line[1:])
        if isinstance(line, tuple):
            line = line[0 if self.options["pet_cat"] else 1]
        elif isinstance(line, list):
            line = line[0 if self.options["buddy_enabled"] else 1]
        return line.replace("{cat}", self.options["pet_cat"])

    def v4_stage(self, dt):
        """Keep the whole stage on screen, even when Clawd starts next to an edge."""
        wl, _, wr, _ = self.area
        room = 17 * P
        if wr - wl > 2 * room:
            target = clamp(self.x, max(self.xmin, wl + room - CX), min(self.xmax, wr - room - CX))
            self.x += clamp(target - self.x, -170 * dt, 170 * dt)

    def v4_step(self, scene, age, dt):
        self.v4_stage(dt)
        beats, meta = self.V4_STORIES[scene][6], self.v3_scene_meta
        while meta["beat"] < len(beats) and age >= beats[meta["beat"]][0]:
            _, meta["phase"], line = beats[meta["beat"]]
            meta["beat"] += 1
            self.tell(self.v4_line(line), 2.4)
            if meta["phase"] in ("spark", "bite", "crash", "boo"):
                self.say("!", 1.0, True)
                self.squish = 0.25
            if (meta["beat"] == len(beats) and scene != "v6_sulk") or meta["phase"] in ("launch", "poof", "chorus", "boom"):
                self.happy = 1.8

    def v4_back(self, sc, phase, age):
        """Scenery behind Clawd."""
        b = self.block
        if sc == "v4_concert":
            b(-17, 5.4, 34, 1.0, "#6b4a5e")
            for i, color in enumerate(("#f0718d", "#ffe066", "#73d6c8")):
                x = -11 + i * 11
                sway = math.sin(age * 2.5 + i) * 2
                self.c.create_polygon(*self.tf(x * P, -13 * P), *self.tf((x + sway - 3) * P, 5.4 * P),
                                      *self.tf((x + sway + 3) * P, 5.4 * P), fill=color, outline="")
                b(x - 1, -14, 2, 1.4, "#3b4252")
        elif sc == "v4_snowman":
            for i in range(11):
                b(-16 + i * 3.1 + math.sin(age + i), -12 + (age * 3.2 + i * 4.7) % 17, 0.55, 0.55, "#eaf4ff")
            b(-16, 5.2, 32, 0.8, "#e4eefb")
        elif sc == "v4_fishing":
            b(6.2, 4.6, 11.4, 1.7, "#4f98c9")
            for i in range(3):
                b(7 + i * 3.6 + math.sin(age * 2 + i) * 0.5, 5.0 + i % 2 * 0.5, 1.8, 0.3, "#a9d9f2")

    def v4_front(self, sc, phase, age, unit, buddy, cat):
        b, c, bx, by = self.block, self.c, self._bx, self._by

        def bot(x, y=3.4, **kw):
            if buddy:
                self.ag_draw_buddy(bx + x * P, by + y * P, unit, **kw)

        def kitty(x, y=3.7, **kw):
            if cat:
                self.ag_draw_mini_cat(bx + x * P, by + y * P, unit * 1.2, **kw)

        if sc == "v4_rocket":
            bot(-11.6, arm_lift=2.4 if phase in ("launch", "landed") else 0.6)
            b(7.2, 5.0, 7.0, 0.8, "#596473")
            if phase in ("start", "launch"):
                fly = 0 if phase == "start" else (age - 3.2) ** 2 * 7
                y = -fly + (math.sin(age * 40) * 0.12 if age > 2.2 and not fly else 0)
                b(9.3, y - 1.6, 2.8, 6.0, "#f4f8fb")
                b(9.8, y - 2.7, 1.8, 1.1, "#e85d75")
                b(10.3, y - 3.5, 0.8, 0.8, "#e85d75")
                b(10.1, y - 0.2, 1.2, 1.2, "#70a9cc")
                b(8.3, y + 2.6, 1.0, 2.2, "#e85d75")
                b(12.1, y + 2.6, 1.0, 2.2, "#e85d75")
                if fly:
                    b(9.9, y + 4.4, 1.6, 1.6 + math.sin(age * 30) * 0.5, "#ff9f43")
                    b(10.3, y + 4.4, 0.8, 1.0, "#ffe066")
                    for i in range(5):
                        spread = min(4.5, (age - 3.2) * 3) * (i - 2) / 2
                        b(10 + spread, 4.0 - (i % 2) * 0.8, 1.5, 1.3, "#d9dbe2")
                else:
                    c.create_text(*self.tf(-0.2 * P, -7.4 * P), text=str(max(1, 3 - int(age / 1.07))),
                                  fill="#ffe066", font=("Consolas", 18, "bold"))
            else:
                y = 2.4 if phase == "landed" else 2.4 - (8.6 - age) * 3.2
                x = 9.6 + (0 if phase == "landed" else math.sin(age * 2.4) * 1.2)
                if phase == "return":
                    b(x - 1.6, y - 5.6, 5.4, 1.0, "#f0718d")
                    b(x - 2.4, y - 4.7, 7.0, 0.9, "#fff6e6")
                    self.line([((x - 2.1) * P, (y - 3.8) * P), ((x + 1.1) * P, y * P)], fill="#cbd5e1")
                    self.line([((x + 4.3) * P, (y - 3.8) * P), ((x + 1.1) * P, y * P)], fill="#cbd5e1")
                b(x, y, 2.2, 1.0, "#f4f8fb")
                b(x - 0.5, y + 1.0, 3.2, 1.6, "#cbd5e1")
                b(x + 0.6, y + 0.7, 1.0, 0.9, "#70a9cc")

        elif sc == "v4_fishing":
            bot(-11.6, arm_lift=2.0 if phase in ("fish", "bite") else 0.0)
            if buddy:
                b(-7.6, 3.6, 1.6, 1.8, "#7794dc")
            dip = math.sin(age * 14) * 0.5 if phase == "bite" else math.sin(age * 2) * 0.15
            tip = -5.0 + (1.2 if phase == "bite" else 0)
            self.line([(6.6 * P, 1.2 * P), (12.2 * P, tip * P)], fill="#8a5a3c", width=3)
            caught = (phase == "boot" and age < 6.2) or phase == "fish"
            end = -0.6 if caught else 4.6 + dip
            self.line([(12.2 * P, tip * P), (12.2 * P, end * P)], fill="#e6e6e6")
            if phase == "boot" and caught:
                b(11.3, end, 1.8, 2.4, "#6b4f3a")
                b(11.3, end + 1.8, 3.2, 1.0, "#533833")
            elif phase == "fish":
                self.v4_fish(11.0, end + math.sin(age * 16) * 0.3)
            elif not caught:
                b(11.8, end - 0.5, 0.8, 0.9, "#e85d75")
            if phase == "end":
                run = (age - 8.4) * 2.2
                if cat:
                    kitty(9.5 + run)
                    self.v4_fish(11.6 + run, 3.0)
                else:
                    self.v4_fish(10.6, 4.4 + min(1.0, run))

        elif sc == "v4_concert":
            beat = abs(math.sin(age * 7))
            b(-3.6, 1.5, 4.2, 2.6, "#d9713c")
            b(-2.4, 2.2, 1.2, 1.2, "#533833")
            b(0.6, 2.2, 6.4, 0.8, "#835951")
            b(7.0, 1.9, 1.2, 1.4, "#533833")
            b(-1.9 + beat * 0.8, 1.2, 1.3, 1.6, SHADE)
            if buddy:
                bot(12.0, 2.6, arm_lift=beat * 2.6)
                b(9.8, 3.0, 4.6, 2.4, "#c84b5e")
                b(9.8, 2.7, 4.6, 0.5, "#fff6e6")
            if cat:
                kitty(-11.0)
                b(-8.0, 1.6, 0.35, 3.8, "#596473")
                b(-8.3, 0.9, 1.0, 1.0, "#30344c")
            for i in range(5 if phase == "chorus" else 3):
                rise = (age * 3 + i * 2.1) % 7
                c.create_text(*self.tf((-9 + i * 4.6 + math.sin(age * 3 + i)) * P, (-2.5 - rise) * P),
                              text="♪" if i % 2 else "♫", fill=("#ffe066", "#9ef8ff", "#f0718d")[i % 3],
                              font=("Segoe UI Symbol", 12, "bold"))

        elif sc == "v4_snowman":
            bot(-11.6, arm_lift=2.0 if phase == "done" else 0.8)
            snow, edge = "#f7fbff", "#c4d6ea"

            def ball(x, y, r):
                x0, y0 = self.tf((x - r) * P, (y - r) * P)
                x1, y1 = self.tf((x + r) * P, (y + r) * P)
                c.create_oval(x0, y0, x1, y1, fill=snow, outline=edge, width=2)

            grow = min(1.0, 0.35 + age / 3.4)
            ball(11, 5.4 - 3.0 * grow, 3.0 * grow)
            if phase != "start":
                ball(11, -1.6, 2.1)
            if phase in ("head", "done"):
                ball(11, -4.6, 1.5)
            if phase == "done":
                b(10.2, -5.0, 0.45, 0.45, INK)
                b(11.4, -5.0, 0.45, 0.45, INK)
                b(8.9, -4.4, 1.9, 0.5, "#ff9f43")
                b(9.0, -6.3, 4.0, 0.5, "#30344c")
                b(9.8, -8.1, 2.4, 1.9, "#30344c")
                b(9.3, -3.4, 3.4, 0.7, "#d84e65")
                for y in (-2.2, -1.2):
                    b(10.8, y, 0.45, 0.45, INK)

        elif sc == "v4_magic":
            b(-3.0, -7.8, 6.0, 3.4, "#30344c")
            b(-3.0, -5.3, 6.0, 0.7, "#d84e65")
            b(-4.6, -4.6, 9.2, 0.8, "#30344c")
            gone = phase == "vanish" and age > 7.2
            if not gone:
                bot(-11.6, arm_lift=2.4 if phase == "tada" else 0.4)
            elif buddy:
                for i in range(6):
                    b(-12.5 + (i * 1.9) % 5, 0.5 + (i * 1.3) % 4 - (age - 7.2), 0.7, 0.7, "#d9c7ff")
            if buddy or not gone:
                self.line([(6.9 * P, 0.6 * P), (10.2 * P, (-3.0 + math.sin(age * 8) * 0.7) * P)],
                          fill="#f4f8fb", width=3)
            if phase in ("poof", "vanish", "tada"):
                if cat:
                    kitty(11.0, 0.6 - min(1.2, (age - 4.2) * 3))
                else:
                    for i, color in enumerate(("#f0718d", "#ffe066", "#b58ee5")):
                        b(9.7 + i * 1.3, -0.9 - i % 2, 1.2, 1.2, color)
                        b(10.1 + i * 1.3, 0.3 - i % 2, 0.35, 1.8, "#5fa86c")
            b(9.2, 1.2, 4.4, 3.4, "#30344c")
            b(9.2, 1.9, 4.4, 0.6, "#d84e65")
            b(8.2, 0.9, 6.4, 0.6, "#4c5270")
            b(7.6, 4.6, 7.6, 0.8, "#835951")
            if phase == "wand" or (phase == "poof" and age < 5.0):
                for i in range(5):
                    a = age * 4 + i * math.tau / 5
                    b(11.2 + math.cos(a) * 4, -1.5 + math.sin(a) * 2.4, 0.6, 0.6, "#ffe89e")

        elif sc == "v4_tea":
            bot(14.6, eye_color="#9EF8FF")
            b(6.6, 2.8, 5.8, 0.8, "#a56a44")
            b(9.2, 3.6, 0.8, 1.9, "#835951")
            sip = 1.8 if phase == "sip" and int(age * 1.2) % 2 else 0
            gx, gy = (5.6, -0.8) if sip else (7.1, 0.9)
            level = max(0.3, 1.2 - age * 0.12)
            b(gx, gy, 1.5, 0.5, "#e6f1f5")
            b(gx + 0.2, gy + 0.5, 1.1, 0.5, "#e6f1f5")
            b(gx, gy + 1.0, 1.5, 0.9, "#e6f1f5")
            b(gx + 0.2, gy + 1.7 - level, 1.1, level, "#b8451f")
            b(gx + 0.45, gy - 1.2 - (age * 1.5) % 1.4, 0.3, 0.8, "#f2efea")
            half = phase == "more"
            ring = ((0.6, 0), (1.2, 0), (0, 0.5), (1.8, 0.5), (0.6, 1.1), (1.2, 1.1))
            for i, (x, y) in enumerate(ring):  # simit; its right half moves to your side
                shift = 2.0 if half and x > 1 else 0
                b(9.2 + x + shift, 1.1 + y, 0.75, 0.65, "#b8742f" if i % 2 else "#cf8d42")
            if buddy:
                self.line([(12.4 * P, 4.6 * P), (13.3 * P, 3.6 * P)], fill="#ffd34d", width=2)

        elif sc == "v4_chess":
            bot(14.4, arm_lift=1.6 if phase == "check" else 0.2, eye_color="#FFB765" if phase == "check" else "#9EF8FF")
            b(9.2, 3.6, 0.8, 1.9, "#835951")
            for i in range(6):
                b(6.4 + i, 2.9, 1.0, 0.8, "#f0d9b5" if i % 2 else "#9c6b46")
            if phase == "end" and cat:
                for i, (x, y) in enumerate(((5.6, 4.9), (7.4, 5.0), (11.2, 4.9), (12.6, 4.6))):
                    b(x, y, 1.6, 0.6, "#fff6e6" if i < 2 else "#30344c")
                kitty(9.6, 1.6)
            else:
                knight = 6.6 if phase == "start" else 8.4
                for x, h, color in ((knight, 2.0, "#fff6e6"), (7.5 if knight < 7 else 6.6, 1.3, "#fff6e6"),
                                    (11.4, 2.3, "#30344c"), (9.7 if phase in ("check", "end") else 10.5, 1.5, "#30344c")):
                    b(x, 2.9 - h, 0.7, h, color)
                    b(x - 0.15, 2.6, 1.0, 0.3, color)

    def v4_fish(self, x, y):
        b = self.block
        b(x, y, 2.6, 1.5, "#ff9f5a")
        b(x - 0.9, y - 0.2, 0.9, 1.9, "#f0813a")
        b(x + 1.8, y + 0.3, 0.4, 0.4, INK)

    def v3_on_body(self):
        eq = self.options.get("v3_eng_costume", "")
        if eq and self.state != "sleep":
            if eq == "Baret":
                self.block(-4.8, -4.4, 9.6, 1.0, "#f2c12e")
                self.block(-3.6, -6.0, 7.2, 1.8, "#ffd95c")
                self.block(-0.8, -6.2, 1.6, 2.0, "#e0a91b")
            elif eq == "Önlük":
                self.block(-5.5, 0.8, 11.0, 2.8, "#f4f7fa")
                self.block(-0.4, 0.8, 0.8, 2.8, "#cbd5e1")
                self.block(-4.2, 1.6, 1.8, 1.4, "#dce5ef")
            elif eq == "Multimetre":
                self.block(6.2, 0.5, 3.2, 4.2, "#f0b429")
                self.block(6.6, 1.0, 2.4, 1.4, "#97c9a6")
                self.block(7.2, 3.0, 1.2, 1.2, "#393e46")
            elif eq == "Lehim gözlüğü":
                self.block(-4.6, -1.6, 3.6, 2.0, "#3b4252")
                self.block(-4.0, -1.2, 2.4, 1.2, "#88d4f2")
                self.block(1.0, -1.6, 3.6, 2.0, "#3b4252")
                self.block(1.6, -1.2, 2.4, 1.2, "#88d4f2")
                self.block(-1.0, -1.0, 2.0, 0.5, "#3b4252")

    def v3_front(self):
        c = self.c
        bx, by = self._bx, self._by
        unit = max(2, round(P * 0.48))
        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])

        # Decorative oscilloscope while music is playing (Stage D — NO audio recording!)
        if self.playing and self.options["v3_osc"] and not self.v3_scene and self.state != "sleep":
            ox0, oy0, ox1, oy1 = bx - 96, by - 58, bx - 42, by - 24
            c.create_rectangle(ox0, oy0, ox1, oy1, fill="#0e2920", outline="#4a6b5d", width=2, tags="v3_osc")
            pts = []
            for i in range(15):
                px = ox0 + 3 + i * (ox1 - ox0 - 6) / 14
                py = (oy0 + oy1) / 2 - math.sin(self.t * 10 + i * 0.7) * 8 * (0.6 + 0.4 * math.sin(self.t * 3 + i * 0.2))
                pts.extend((px, py))
            c.create_line(*pts, fill="#6dff9e", width=2, tags="v3_osc")
            c.create_text((ox0 + ox1) / 2, oy1 + 6, text="Dekoratif", fill="#7fa898", font=("Segoe UI", 6), tags="v3_osc")

        sc = self.v3_scene
        if not sc:
            return
        age = self.v3_scene_t
        phase = self.v3_scene_meta.get("phase", "start")

        if sc in self.V4_STORIES:
            (self.v6_scene if sc.startswith("v6_") else self.v4_front)(sc, phase, age, unit, buddy, has_cat)

        elif sc == "v5_project":
            self.v5_project_draw(age, unit, buddy)

        elif sc == "v3_hide_seek":
            if buddy:
                if phase == "start":
                    # Peeking eyes behind pixel bush
                    self.block(8.4, 1.6, 1.0, 0.8, "#9ef8ff")
                    self.block(10.4, 1.6, 1.0, 0.8, "#9ef8ff")
                else:
                    self.ag_draw_buddy(bx + 9.2 * P, by + 2.6 * P - abs(math.sin(age * 10)) * 5, unit, arm_lift=2.2)

        elif sc == "v3_pillow_fight":
            if buddy:
                self.ag_draw_buddy(bx + 9.4 * P, by + 3.0 * P, unit, arm_lift=2.0 if phase == "start" else 1.2)
            if phase == "start":
                px = 1.5 + math.sin(age * 9) * 5.2
                self.block(px, -1.2, 3.4, 2.2, "#f5d7e3")
                for i in range(4):
                    self.block(-2 + i * 3, -3.5 - (age * 5 + i) % 3, 0.7, 0.5, "#ffffff")
            else:
                self.block(2.0, 2.0, 3.6, 2.2, "#f5d7e3")

        elif sc == "v3_mimic":
            log = self.v3_scene_meta.get("log", ["wave"])
            cur = log[int(age / 1.8) % len(log)]
            hop = -abs(math.sin(age * 8)) * 8 if cur in ("fly", "dance", "walk") else 0
            if buddy:
                self.ag_draw_buddy(bx + 8.6 * P, by + 3.0 * P + hop, unit,
                                   arm_lift=2.2 if cur in ("wave", "dance") else 0.8)
            c.create_text(bx + 8.6 * P, by - 54, text="Taklit!", fill="#9ef8ff", font=("Segoe UI", 8, "bold"))

        elif sc == "v3_paint_duo":
            self.block(3.8, -3.2, 7.6, 6.0, WOOD_D)
            self.block(4.3, -2.7, 6.6, 5.0, "#fffaf0")
            self.block(4.7, -2.2, 5.8, 2.4, "#8ecbe6")
            if age > 1.5:
                self.block(5.2, -1.7, 1.4, 1.4, "#ffe066")
            if age > 3.0:
                self.block(4.7, 0.2, 5.8, 1.7, "#5fa86c")
            if buddy:
                self.ag_draw_buddy(bx + 13.0 * P, by + 3.0 * P, unit, arm_lift=1.8)

        elif sc == "v3_cookie_theft":
            cx_c = 7.2 + math.sin(age * 8) * 1.6
            self.block(cx_c, 2.0, 2.4, 2.0, "#d29861")
            self.block(cx_c + 0.6, 2.5, 0.5, 0.5, "#623a2d")
            if has_cat:
                self.ag_draw_mini_cat(bx + (cx_c + 1.8) * P, by + 3.4 * P, unit * 1.2, sleeping=(phase == "share"))

        elif sc == "v3_umbrella_duo":
            if buddy:
                self.ag_draw_buddy(bx + 6.8 * P, by + 3.0 * P, unit, arm_lift=1.0)

        elif sc == "v3_bday_prep":
            # Secret gift box + tiny pastel confetti
            self.block(6.0, 1.8, 4.4, 3.2, "#4a9d85")
            self.block(7.8, 1.6, 0.8, 3.4, "#ffe066")
            if buddy:
                self.ag_draw_buddy(bx - 8.2 * P, by + 3.0 * P, unit, arm_lift=1.6)
            for i in range(4):
                self.block(-4 + i * 3.5, -5.0 - (age * 4 + i) % 3, 0.8, 0.8, ("#ffe066", "#f0718d", "#73d6c8")[i % 3])

    def v3_needs_fast_tick(self):
        return bool(getattr(self, "v3_scene", ""))

    def v3_should_redraw(self):
        if (self.state not in ("idle", "sit") or self.particles or self.album_pending is not None
                or self.v5_gesture or self.blink > 0 or self.happy > 0 or self.dizzy > 0 or self.wave > 0
                or self.squish > 0.001 or self.wing > 0.01 or self.jet > 0.02 or abs(self.rot) > 0.001
                or self.emote or self.caption_end > self.t or self.magic_star or self.t < self.magic_crown_until
                or self.ag_scene or self.ag_night_phase or self.ag_storm_hiding or self.ag_cat_state != "home"
                or self.world_scene or self.buddy_scene or self.extras_cookie
                or self.t < max(self.extras_cat_until, self.extras_tools, self.extras_study_until)
                or self.t < max(self.cl_welcome_until, self.cl_broom_until, self.cl_sign_until)
                or self.v8_show or self.v10_redraw() or self.v11_redraw() or self.v12_redraw() or self.v13_redraw() or self.v14_redraw() or getattr(self, "v3_scene", "") or (self.playing and self.options["v3_osc"])
                or (self.options["weather"] and self.temperature is not None and self.temperature >= 31)):
            self.v3_draw_sig = None
            return True
        cx, cy = self.world_center()
        lx = round(clamp((self.ptr[0] - cx) / 250, -1, 1) * 0.5 * P)
        ly = round(clamp((self.ptr[1] - cy) / 250, -1, 1) * 0.4 * P)
        focus_sec = (self.extras_focus[0], math.ceil(self.extras_focus[1] - time.monotonic())) if self.extras_focus else None
        buddy_on = self.options["buddy_enabled"] and not self.world_hides_desktop_buddy() and not self.v3_hides_desktop_buddy() and not self.v5_bot
        ant = (int(self.t * 3) % 2, self.t % 4.8 < 0.15) if buddy_on else None
        sig = (
            self.state, int(self.x), int(self.y), lx, ly,
            self.world_pet_in_house(), buddy_on, self.buddy_coding, self.buddy_worn, ant,
            self.options["costume"], self.options["cl_wear"], bool(self.options["cl_trip"]),
            focus_sec, self.options["weather"], self.temperature,
            self.options.get("v3_eng_costume", ""),
            self.v11_breath_values(),
        )
        if sig == getattr(self, "v3_draw_sig", None):
            return False
        self.v3_draw_sig = sig
        return True
