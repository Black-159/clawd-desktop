"""Günlük görev, kostüm, albüm, ev geliştirmeleri.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Gorevler:
    POMODORO_WORK_SECONDS = 25 * 60
    POMODORO_BREAK_SECONDS = 5 * 60
    FRIEND_GOALS = (8, 24, 40, 60, 85, 115, 150, 190, 235)
    COSTUMES = (("Yıldız tacı", 5), ("Gökyüzü atkısı", 7), ("Altın şapka", 10))
    HOME_UPGRADES = (("İkinci kat", 14), ("Balkon", 9), ("Oyuncak sandığı", 6),
                     ("Mama kabı", 4), ("Tırmalama tahtası", 5))
    AG_HOME_UPGRADES = (("Mutfak", 12), ("Üçüncü kat", 18), ("Çatı katı", 20),
                        ("Küçük havuz", 14))
    HOUSE_FURNITURE = (("Koltuk", 29, 35, 18, 8), ("TV", 50, 35, 13, 8),
                       ("Lamba", 68, 34, 7, 14), ("Saksı", 65, 32, 10, 23))

    def progress_defaults(self):
        self.options.update(costume="", album=[], task_claimed="")
        self.album_pending = None
        self.home_last_stars = ""
        self.home_toy = ""
        self.home_toy_until = self.telescope_until = 0

    def progress_menu(self, menu):
        panel = tk.Menu(menu, tearoff=0, postcommand=lambda: self.progress_refresh(panel))
        menu.add_cascade(label="Görevler, rozetler ve albüm", menu=panel)

    def daily_task(self):
        today = date.today()
        actions = self.options["friend_memory"].get(today.isoformat(), [])
        target = 3 + today.toordinal() % 2
        return today.isoformat(), len(set(actions)), target

    def claim_task(self):
        today, count, target = self.daily_task()
        if count >= target and self.options["task_claimed"] != today:
            self.options["task_claimed"] = today
            self.options["friend_xp"] += 3
            self.save()
            self.tell("Günlük görev tamamlandı · +3 puan")

    def progress_refresh(self, panel):
        panel.delete(0, "end")
        for child in panel.winfo_children():
            child.destroy()
        today, count, target = self.daily_task()
        claimed = today == self.options["task_claimed"]
        panel.add_command(label=f"Günlük görev · {min(count, target)}/{target} farklı etkinlik", state="disabled")
        panel.add_command(label="Ödül alındı" if claimed else "3 puanlık ödülü al",
                          state="normal" if count >= target and not claimed else "disabled",
                          command=self.claim_task)
        badges = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Başarım rozetleri", menu=badges)
        for title, earned in (
            ("İlk dostluk · Seviye 2", self.friend_level() >= 2),
            ("Yedi günlük dostluk", len(self.options["friend_days"]) >= 7),
            ("Ev mimarı · İkinci kat", "İkinci kat" in self.options["furnishings"]),
            ("İlk hatıra fotoğrafı", bool(self.options["album"])),
            ("En yakın dost · Seviye 10", self.friend_level() == 10),
        ):
            badges.add_command(label=("Kazanıldı · " if earned else "Kilitli · ") + title, state="disabled")
        clothes = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Kostümler", menu=clothes)
        clothes.add_command(label="Kostümü çıkar", command=lambda: self.wear_costume(""))
        for title, level in self.COSTUMES:
            unlocked = self.friend_level() >= level
            label = title if unlocked else f"{title} · Seviye {level}"
            if self.options["costume"] == title:
                label += " · Giyili"
            clothes.add_command(label=label, state="normal" if unlocked else "disabled",
                                command=lambda name=title: self.wear_costume(name))
        panel.add_command(label="Hatıra fotoğrafı çek", command=lambda: self.album_add("Clawd ile hatıra"))
        panel.add_command(label="Hatıra albümünü aç", command=self.album_open)

    def wear_costume(self, name):
        if not name or any(name == title and self.friend_level() >= level for title, level in self.COSTUMES):
            self.options["costume"] = name
            self.save()

    def costume_draw(self):
        name = self.options["costume"]
        if name == "Yıldız tacı":
            self.rect(-3 * P, -4.3 * P, 3 * P, -3.5 * P, "#e9ad42")
            for x in (-2, 0, 2):
                self.rect((x - .4) * P, -5.2 * P, (x + .4) * P, -4.2 * P, "#ffe07a")
        elif name == "Gökyüzü atkısı":
            self.rect(-5.5 * P, 2.4 * P, 5.5 * P, 3.4 * P, "#65c7e0")
            self.rect(2.6 * P, 3.4 * P, 3.7 * P, 4.8 * P, "#4e9ed0")
        elif name == "Altın şapka":
            self.rect(-4.5 * P, -4.2 * P, 4.5 * P, -3.5 * P, "#d99f45")
            self.rect(-3 * P, -6 * P, 3 * P, -4.2 * P, "#f8c559")

    def album_add(self, label):
        self.album_pending = str(label)[:70]

    def album_save_pose(self, shapes):
        self.options["album"].append({"date": time.strftime("%d.%m.%Y %H:%M"),
                                      "label": self.album_pending, "pose": shapes})
        album = self.options["album"]
        while len(album) > 30:
            del album[next((i for i, e in enumerate(album[:-1])
                            if e["label"].startswith("Clawd fotoğraf pozu")), 0)]
        self.album_pending = None
        self.save()
        self.tell("Hatıra albüme eklendi")

    def album_open(self):
        prev = getattr(self, "album_win", None)
        if prev is not None:
            try:
                if prev.winfo_exists():
                    prev.destroy()
            except tk.TclError:
                pass
        photos = self.options["album"][:]
        window = tk.Toplevel(self.root)
        self.album_win = window
        window.title("Clawd · Hatıra albümü")
        window.resizable(False, False)
        title = tk.Label(window, font=("Segoe UI", 11), padx=12, pady=8)
        title.pack()
        canvas = tk.Canvas(window, width=320, height=190, bg="#362b49", highlightthickness=0)
        canvas.pack()
        nav = tk.Frame(window)
        nav.pack(pady=6)
        index = len(photos) - 1

        def show(step=0):
            nonlocal index
            canvas.delete("all")
            if not photos:
                title.config(text="Albüm henüz boş")
                return
            index = max(0, min(len(photos) - 1, index + step))
            photo = photos[index]
            title.config(text=f"{photo['label']} · {photo['date']}  ({index + 1}/{len(photos)})")
            for kind, coords, fill, outline, width in photo["pose"]:
                points = [value * .72 + (160 if i % 2 == 0 else 106)
                          for i, value in enumerate(coords)]
                if kind == "line":
                    canvas.create_line(*points, fill=fill, width=width)
                else:
                    getattr(canvas, f"create_{kind}")(*points, fill=fill, outline=outline, width=width)

        tk.Button(nav, text="Önceki", command=lambda: show(-1)).pack(side="left", padx=4)
        tk.Button(nav, text="Sonraki", command=lambda: show(1)).pack(side="left", padx=4)
        show()
        return window

    def album_capture(self, first):
        shapes = []
        for item in self.c.find_all()[first:]:
            kind = self.c.type(item)
            if kind not in ("rectangle", "polygon", "oval", "line"):
                continue
            coords = [round(value - (CX if i % 2 == 0 else BODY_Y), 2)
                      for i, value in enumerate(self.c.coords(item))]
            fill = self.c.itemcget(item, "fill")
            outline = "" if kind == "line" else self.c.itemcget(item, "outline")
            shapes.append((kind, coords, fill, outline, float(self.c.itemcget(item, "width") or 1)))
        return shapes

    def home_rise(self):
        return self.ag_home_rise()

    def home_toys_refresh(self, panel):
        panel.delete(0, "end")
        owned = "Oyuncak sandığı" in self.options["furnishings"]
        if not owned:
            panel.add_command(label="Önce Mobilya ve genişletme'den al", state="disabled")
        for toy in ("Top", "Yıldız", "Oyuncak fare"):
            panel.add_command(label=toy, command=lambda name=toy: self.home_play_toy(name),
                              state="normal" if owned else "disabled")

    def home_play_toy(self, name):
        self.home_toy = name
        self.home_toy_until = self.t + 7
        self.v3_learn_pref("pet", "toy", name)
        if self.options["pet_cat"]:
            self.v3_learn_pref("cat", "toy", name)
        self.bond(f"Oyuncak sandığından {name.lower()} çıkardı")
        self.tell(f"Sandıktan çıktı · {name}")
        self.extras_repaint_home()

    def home_stargaze(self):
        if "Balkon" not in self.options["furnishings"]:
            self.tell("Teleskop için balkonu aç.")
        elif 7 <= time.localtime().tm_hour < 19:
            self.tell("Teleskop 19.00–07.00 arasında hazır.")
        else:
            self.home_last_stars = date.today().isoformat()
            self.telescope_until = self.t + 10
            self.extras_repaint_home()
            self.bond("Teleskopla yıldız izledi")
            self.tell("Balkondaki teleskop yıldızları izliyor")

    def home_feed_cat(self):
        if not self.options["pet_cat"] or "Mama kabı" not in self.options["furnishings"]:
            self.tell("Mama için bir kedi ve mama kabı gerekli.")
            return
        self.extras_cat_mood = "mama"
        self.extras_cat_until = self.t + 7
        self.bond("Kedinin mama kabını doldurdu")
        self.tell(f"{self.options['pet_cat']} yemek yiyor")
        self.extras_repaint_home()

    def upgraded_home_draw(self, p):
        items = self.options["furnishings"]
        if "İkinci kat" in items:
            p(11, -14, 63, 32, "#674457")
            p(13, -12, 59, 27, "#e6b89b")
            p(13, 13, 59, 3, "#a47363")
            p(8, 16, 68, 3, "#80546a")
            if "Üçüncü kat" not in items:
                p(60, -27, 8, 11, "#704651")
                p(59, -28, 10, 2, "#a95c65")
                cold = time.localtime().tm_mon in (12, 1, 2)
                for row in range(15):
                    x = 36 - row * 2
                    p(x, -29 + row, 84 - 2*x, 1, "#713947")
                    if row > 1:
                        color = "#e0edf1" if cold and row < 7 else "#cb6f70" if row % 4 else "#a9555a"
                        p(x + 2, -29 + row, 80 - 2*x, 1, color)
            p(21, -9, 18, 14, "#795269")
            p(22, -8, 16, 12, "#90bdd3")
            p(29, -8, 1, 12, "#f3d4b7")
            p(22, -2, 16, 1, "#f3d4b7")
            p(49, 9, 12, 5, "#a66a65")
            p(50, 4, 10, 5, "#ffd189")
        if "Balkon" in items:
            p(73, 15, 3, 10, "#80546a")
            p(79, 14, 2, 8, "#80546a")
            p(66, 13, 17, 3, "#80546a")
            p(67, 3, 16, 1, "#9c675c")
            for x in (67, 72, 77, 82):
                p(x, 3, 1, 10, "#9c675c")
            p(72, 1, 2, 11, "#c87d65")
            p(69, -2, 10, 3, "#59455e")
            p(77, -4, 5, 4, "#746d9a")
            if self.t < self.telescope_until:
                p(62, -4, 8, 6, "#db8459")
                p(66, -2, 2, 2, "#382743")
                p(63, 2, 2, 2, "#b76c51")
                p(67, 2, 2, 2, "#b76c51")
                for i, (x, y) in enumerate(((68, -10), (76, -19), (79, -10), (81, -24))):
                    radius = 1 + (int(self.t * 5) + i) % 3
                    p(x-radius, y, 2*radius+1, 1, "#ffe18b")
                    p(x, y-radius, 1, 2*radius+1, "#ffe18b")
        if self.options["weather"] and self.rain:
            for i in range(4):
                p(15 + i * 3, 26 + (int(self.t * 11) + i * 3) % 9, 1, 2, "#d4f4ff")
        if "Oyuncak sandığı" in items:
            p(2, 47, 7, 8, "#a36252")
            p(2, 46, 7, 2, "#cd9570")
            p(5, 49, 2, 2, "#f9d985")
            if self.t < self.home_toy_until:
                y = 42 - int(abs(math.sin(self.t * 6)) * 5)
                if self.home_toy == "Top":
                    p(3, y, 5, 4, "#e97981")
                elif self.home_toy == "Yıldız":
                    p(1, y + 2, 7, 1, "#ffdc7f")
                    p(4, y, 1, 5, "#ffdc7f")
                else:
                    p(2, y + 1, 6, 4, "#8f7b99")
                    p(6, y, 2, 2, "#ba9db0")
                    p(0, y + 3, 2, 1, "#8f7b99")
        if "Mama kabı" in items:
            p(61, 54, 8, 3, "#75a9be")
            p(62, 53, 6, 1, "#a66441" if self.extras_cat_mood == "mama" and
              self.t < self.extras_cat_until else "#c4def0")
        if "Tırmalama tahtası" in items:
            p(27, 42, 4, 3, "#846464")
            p(28, 33, 2, 9, "#cea879")
            for y in range(34, 42, 2):
                p(28, y, 2, 1, "#9f7759")
