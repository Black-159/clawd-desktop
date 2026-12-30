"""Dostluk puanı ve hareketleri.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Dostluk:
    def friend_defaults(self):
        self.options.update(friend_xp=0, friend_days=[], friend_memory={})

    def friend_level(self):
        xp = self.options["friend_xp"]
        return 1 + sum(xp >= goal for goal in self.FRIEND_GOALS)

    def friend_visit(self, today):
        days = self.options["friend_days"]
        changed = today not in days
        if changed:
            days.append(today)
        memory = self.options["friend_memory"]
        yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
        for day in list(memory):
            if day not in (today, yesterday):
                del memory[day]
                changed = True
        if changed:
            self.save()

    def bond(self, label, points=1):
        today = time.strftime("%Y-%m-%d", time.localtime())
        self.friend_visit(today)
        memory = self.options["friend_memory"]
        actions = memory.setdefault(today, [])
        if label not in actions:
            self.options["friend_xp"] += points
        else:
            actions.remove(label)
        actions.append(label)
        self.cl_on_bond(label)
        self.save()

    def friend_yesterday(self, today):
        yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
        return self.options["friend_memory"].get(yesterday, [])[-3:]

    def friend_menu(self, menu):
        m = self.friend_panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10),
                                        postcommand=self.friend_refresh)
        menu.add_cascade(label="Arkadaşlığımız", menu=m)

    def friend_refresh(self):
        m = self.friend_panel
        m.delete(0, "end")
        today = time.strftime("%Y-%m-%d", time.localtime())
        self.friend_visit(today)
        level = self.friend_level()
        days = len(self.options["friend_days"])
        xp = self.options["friend_xp"]
        m.add_command(label=f"Seviye {level} · {days} gün · {xp} puan", state="disabled")
        for label, kind, required, goal in (
            ("Kalp taklası", "friend_flip", 2, 8),
            ("Yıldız yağmuru", "friend_stars", 3, 24),
            ("Yıldızlı uçurtma", "friend_kite", 4, 40),
        ):
            unlocked = level >= required
            m.add_command(label=label if unlocked else f"{label} · {goal} puanda açılır",
                          state="normal" if unlocked else "disabled",
                          command=lambda k=kind, l=required: self.friend_move(k, l))
        m.add_separator()
        if level <= len(self.FRIEND_GOALS):
            remaining = self.FRIEND_GOALS[level - 1] - xp
            m.add_command(label=f"Sonraki seviyeye {remaining} puan kaldı", state="disabled")
        else:
            m.add_command(label="En yüksek arkadaşlık seviyesi", state="disabled")
        actions = self.options["friend_memory"].get(today, [])
        m.add_separator()
        title = "Bugünkü son 12 etkinlik" if len(actions) > 12 else "Bugünkü etkinlikler"
        m.add_command(label=title, state="disabled")
        for action in reversed(actions[-12:]):
            m.add_command(label=action, state="disabled")
        if not actions:
            m.add_command(label="Bugün henüz etkinlik yok", state="disabled")
        yesterday = self.friend_yesterday(today)
        if yesterday:
            m.add_separator()
            m.add_command(label="Dün yaptıklarımız", state="disabled")
            for action in reversed(yesterday):
                m.add_command(label=action, state="disabled")

    def friend_move(self, kind, required):
        if self.friend_level() >= required:
            self.play_together(ACTIONS[kind][0], self.perform, kind, 3.0)

    def play_together(self, label, fn, *args):
        result = fn(*args)
        if result is not False:
            self.bond(label)
        return result

    def friend_pose(self, kind, t):
        if kind == "friend_kite":
            _, _, right, _ = self.area
            side = -1 if self.x + CX + 17 * P + 3 > right else 1
            self.arm(-side)
            self.arm(side, -1.5)
            hand = self.tf(side * 7 * P, -1.5 * P)
            x = CX + side * P * (12 + 1.4 * math.sin(t * 2.7))
            y = BODY_Y - 142 + 8 * math.sin(t * 3.6)
            self.c.create_line(*hand, CX + side * 32, BODY_Y - 36,
                               CX + side * 32, BODY_Y - 100, x, y,
                               fill="#CBB4AC", width=2)
            self.c.create_polygon(x, y - 3.2 * P, x + 3 * P, y - P,
                                  x, y + 2.8 * P, x - 3 * P, y - P,
                                  fill="#997CD9", outline="#EBD8FF", width=2)
            self.c.create_rectangle(x - 1.2 * P, y - 1.2 * P, x + 1.2 * P, y - .45 * P,
                                    fill="#FFE477", outline="")
            self.c.create_rectangle(x - .4 * P, y - 2 * P, x + .4 * P, y + .45 * P,
                                    fill="#FFE477", outline="")
            self.c.create_line(x, y + 2.7 * P, x + side * P, y + 4 * P,
                               x + side * 2.4 * P, y + 4.3 * P, fill="#F79BB6", width=2)
            return True
        if kind == "friend_flip":
            for side in (-1, 1):
                self.arm(side, -1.5)
            self.c.create_text(*self.tf(0, -6.5 * P), text="♥",
                               fill="#F37098", font=("Segoe UI Symbol", -int(P * 3)))
            return True
        if kind == "friend_stars":
            for side in (-1, 1):
                self.arm(side, -1.1 + 0.4 * math.sin(t * 6))
            for index in range(9):
                phase = (t * 0.8 + index / 9) % 1
                x = CX + (index - 4) * P * 3.2
                y = BODY_Y - P * (13 - phase * 17)
                self.c.create_text(x, y, text="✦", fill=("#FFD568", "#FFF0B2")[index % 2],
                                   font=("Segoe UI Symbol", -int(P * (1.2 + phase))))
            return True
        return False
