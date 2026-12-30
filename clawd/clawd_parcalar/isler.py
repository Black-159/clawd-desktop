"""Hatırlatma, liste, Claude/Codex haberleri, tabela, büyük proje.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Isler:
    # ---------------- v8_: useful things, always done by Clawd himself ----------------
    V8_DAYS = {"pazartesi": 0, "salı": 1, "çarşamba": 2, "perşembe": 3, "cuma": 4, "cumartesi": 5, "pazar": 6}
    V8_WHO = {"claude": "Claude", "codex": "Codex"}
    V8_NEWS = ("basla", "bitti", "onay")
    # name, line when finished, parts (line, in front of him?, blocks), stops of the journey. Blocks as in V5_PROJECTS.
    V8_BIG = {
        "tekne": ("Kuzey Yıldızı", "teknesi", (
            ("Omurgayı koydum. Bu büyük bir iş.", 1, ((-14, 4.7, 28, .8, "#6f4727"),)),
            ("Alt tahtalar tamam.", 1, ((-15, 3.7, 30, 1, "#9a6a3f"),)),
            ("Gövde şekillendi!", 1, ((-16, 2.7, 32, 1, "#b07a4a"),)),
            ("Burnunu kaldırdım.", 1, ((15, 1.2, 2.5, 1.6, "#b07a4a"), (-17, 1.7, 2, 1.2, "#b07a4a"))),
            ("Kenarını kırmızıya boyadım.", 1, ((-16, 2.7, 33, .5, "#d7263d"),)),
            ("Direk dikildi. Epey yüksek!", 0, ((-8.5, -22, 1, 25, "#6f4727"),)),
            ("Ana yelken hazır.", 0, tuple((-7.2, -21 + i * 3, 3 + i * 2, 3, "#fff4e0" if i % 2 else "#ffe9c9") for i in range(6))),
            ("Ön yelkeni de astım.", 0, tuple((-10.8 - i * 1.5, -15 + i * 3, 2 + i * 1.5, 3, "#f7b6c6") for i in range(4))),
            ("Bayrağım dalgalanıyor.", 0, ((-8.5, -25, 1, 3, "#6f4727"), (-7.5, -25, 5, 2.4, "#de886d"))),
            ("Gece için fener.", 1, ((14.5, -2.2, 2, 3.4, "#ffe066"), (14.2, -3, 2.6, .8, "#6b7480"))),
            ("Erzak fıçısı yerinde.", 1, ((-15, .1, 3.5, 2.6, "#9a6a3f"), (-15, 1.1, 3.5, .4, "#6b7480"))),
            ("Yıldızını çizdim. Adı Kuzey Yıldızı!", 1, ((9.8, 3.9, 2.4, .6, "#ffe066"), (10.7, 3.2, .6, 2, "#ffe066")))),
            ("Sinop", "Girit", "Napoli", "Lizbon", "kuzey ışıkları")),
        "karavan": ("Kaplumbağa", "karavanı", (
            ("Şasiyi kurdum. Yeni büyük işim bu.", 1, ((-15, 3.9, 30, .8, "#6b7480"),)),
            ("Tekerlekler dönüyor!", 1, ((-11, 3.5, 4, 2, "#2b2b2b"), (7, 3.5, 4, 2, "#2b2b2b"), (-9.6, 4.1, 1.2, .8, "#cbd5e1"), (8.4, 4.1, 1.2, .8, "#cbd5e1"))),
            ("Taban sağlam.", 1, ((-16, 2.2, 32, 1.4, "#f6efe2"),)),
            ("Arka duvar dikildi.", 0, ((-16, -12, 32, 14.4, "#f6efe2"),)),
            ("Çatıyı kapattım.", 0, ((-16.5, -13.5, 33, 1.5, "#e85d75"),)),
            ("Şerit çektim, hızlı görünüyor.", 1, ((-16, 2.2, 32, .5, "#e85d75"),)),
            ("İlk pencere takıldı.", 0, ((-13.5, -9.5, 6, 5, "#8a5a3c"), (-13, -9, 5, 4, "#bfe3f5"))),
            ("Diğer pencere de tamam.", 0, ((7.5, -9.5, 6, 5, "#8a5a3c"), (8, -9, 5, 4, "#bfe3f5"))),
            ("Perdeleri kendim diktim.", 0, tuple((x, -9, 1, 3, "#ffb84d") for x in (-13, -9, 8, 12))),
            ("Saksı rafı yaptım.", 0, ((7.5, -2.6, 6.5, .5, "#9a6a3f"), (9.5, -4, 1.8, 1.4, "#c4694f"), (9.8, -5.4, 1.2, 1.4, "#4f9a55"))),
            ("Işıkları astım!", 0, tuple((-14 + i * 4, -11.6 + (i % 2) * .5, .9, .9, ("#ffe066", "#f0718d", "#70a9cc")[i % 3]) for i in range(8))),
            ("Bavullar üstte. Yola hazırız!", 0, ((-7, -16.5, 7, 3, "#9a6a3f"), (2, -15.8, 5, 2.3, "#70a9cc")))),
            ("Kapadokya", "Salda", "Olimpos", "Ayder", "Nemrut")),
    }

    def v8_init(self):
        o, t = self.options, self.t
        num = lambda v: type(v) in (int, float) and math.isfinite(v) and 0 <= v < 1e11
        o["v8_items"] = [{"t": i["t"][:80], "w": i["w"], "d": i["d"], "x": i["x"]} for i in o["v8_items"]
                         if isinstance(i, dict) and all(isinstance(i.get(k), str) for k in ("t", "d", "x")) and i["t"].strip() and num(i.get("w"))][-20:]
        if o["sticky_note"]:  # the old one-line note becomes the first job on the list
            o["v8_items"].append({"t": o["sticky_note"], "w": 0, "d": self.cl_today(), "x": self.cl_today() if o["sticky_done"] else ""})
            o["sticky_note"], o["sticky_done"] = "", False
        b = o["v8_big"]
        if not (isinstance(b.get("k"), str) and b["k"] in self.V8_BIG and type(b.get("n")) is int and 0 <= b["n"] <= 12 and type(b.get("s")) is int
                and 0 <= b["s"] < 5 and isinstance(b.get("d"), str)):
            o["v8_big"] = {"k": "tekne", "n": 0, "s": 0, "d": ""}
        self.v8_sign, self.v8_queue, self.v8_come, self.v8_second = None, [], False, 0.0
        self.v8_started = {who: [] for who in self.V8_WHO}
        self.v8_seen, self.v8_ask = {}, {}
        self.v8_power, self.v8_disk_next, self.v8_disk_day = 100, t + 60, ""
        self.v8_down, self.v8_down_next = 0.0, 0.0
        self.v8_bed_next = 0.0
        self.v8_show, self.v8_big_next = None, t + random.uniform(700, 1800)

    # ---- one box to write in: a time makes it a reminder, anything else goes on the list
    def v8_parse(self, raw, now=None):
        """(text, unix time or 0). Understands 20 dk, yarım saat, 18.30, akşam 8, yarın, cuma."""
        now = time.time() if now is None else now
        text, base = " ".join(raw.split()), datetime.fromtimestamp(now)
        low = text.replace("I", "ı").replace("İ", "i").lower()
        def cut(*spans):
            out = "".join(ch for i, ch in enumerate(text) if not any(a <= i < b for a, b in spans))
            out = re.sub(r"\s+", " ", out).strip(" ,:;-–")
            return out[:80]
        gap = re.search(r"(?<![\w.,])(?:(yarım|bir|\d+(?:[.,]\d)?) ?(saat|sa)(?: (\d+) ?(?:dakika|dk))?|(bir|\d+) ?(dakika|dk|saniye|sn))(?: (?:sonra|içinde))?(?!\w)", low)
        clock_word = gap and gap[2] and re.match(r"saat \d", low[gap.start(2):])  # "3 saat 15 dk" is a gap, "iş saat 8" is not
        if gap and not (clock_word and not gap[3]):
            word = {"yarım": .5, "bir": 1.0}
            number = lambda s: word.get(s) or float(s.replace(",", "."))
            wait = number(gap[1]) * 3600 + 60 * int(gap[3] or 0) if gap[1] else number(gap[4]) * (60 if gap[5][0] == "d" else 1)
            if 0 < wait <= 30 * 86400:
                return cut(gap.span()), now + wait
        spans, day = [], None
        m = re.search(r"(?<!\w)(bugün|yarın|" + "|".join(self.V8_DAYS) + r")(?: günü)?(?!\w)", low)
        if m:
            day = 0 if m[1] == "bugün" else 1 if m[1] == "yarın" else (self.V8_DAYS[m[1]] - base.weekday() - 1) % 7 + 1
            spans.append(m.span())
        tail = r"(?:['’]?(?:de|da|te|ta|e|a|ye|ya))?(?!\w)"
        part = r"(?:(sabah|öğlen|akşam|gece) )?"
        m = (re.search(r"(?<![\w.:])" + part + r"(?:saat )?([01]?\d|2[0-3])[.:]([0-5]\d)" + tail + r"(?![.:]\d| ?(?:tl|lira|₺|%|kg|km|volt|v\b))", low)
             or re.search(r"(?<!\w)" + part + r"saat ([01]?\d|2[0-3])()" + tail, low)
             or re.search(r"(?<!\w)(sabah|öğlen|akşam|gece) ([01]?\d|2[0-3])()" + tail, low))
        if not m:
            if day is None:
                return text[:80], 0
            when = (base + timedelta(days=day)).replace(hour=9, minute=0, second=0, microsecond=0)
            return cut(*spans), max(when.timestamp(), now) if day else 0
        spans.append(m.span())
        hour, minute = int(m[2]), int(m[3] or 0)
        if m[1] in ("akşam", "öğlen") and hour < 12 and not (m[1] == "öğlen" and hour > 6):
            hour += 12
        when = (base + timedelta(days=day or 0)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        if when.timestamp() <= now and not day:
            if not m[1] and hour < 12 and not m[2].startswith("0") and when.timestamp() + 43200 > now:
                when += timedelta(hours=12)  # "saat 8" said in the afternoon means this evening
            else:
                when += timedelta(days=1)
        return cut(*spans), when.timestamp()

    def v8_when(self, stamp):
        day = (date.fromtimestamp(stamp) - date.fromtimestamp(time.time())).days
        clock = time.strftime("%H.%M", time.localtime(stamp))
        names = list(self.V8_DAYS)
        return clock if day <= 0 else f"yarın {clock}" if day == 1 else f"{names[date.fromtimestamp(stamp).weekday()]} {clock}"

    def v8_write(self):
        raw = self.extras_prompt("Clawd'a yaz", "Saat yazarsan hatırlatırım, yazmazsan listene eklerim.\n\nÖrnek: 20 dk çayı kapat  ·  18.30 ders  ·  yarın 9.00 kargo  ·  raporu bitir")
        return self.v8_add(raw) if raw and raw.strip() else False

    def v8_add(self, raw):
        text, when = self.v8_parse(raw)
        items = self.options["v8_items"]
        if len([i for i in items if not i["x"]]) >= 12:
            self.v7_tell("Liste doldu. Önce birini bitirelim.", 4)
            return False
        items.append({"t": text or "Vakit geldi", "w": when, "d": self.cl_today(), "x": ""})
        del items[:-20]
        self.save()
        self.say("sparkle", 1.6, True)
        self.v7_tell(f"Tamam, {self.v8_when(when)} için aklımda." if when else "Listene yazdım.", 4)
        return True

    def v8_finish(self, item):
        if item not in self.options["v8_items"]:
            return
        item["x"] = "" if item["x"] else self.cl_today()
        if item["x"]:
            self.happy = 3.0
            for _ in range(26):
                self.add_particle(0, -P * 2, random.uniform(-140, 140), random.uniform(-360, -170),
                                  "paper" + str(random.randrange(5)), random.uniform(.8, 1.6), 520)
            self.bond("Listeden iş bitirdi")
            if not [i for i in self.options["v8_items"] if not i["x"]]:
                self.v7_tell("Liste bitti! Helal sana.", 4)
        self.save()

    def v8_tick(self, item):
        self.v8_finish(item)
        self.v8_board(self.v8_sign["title"] if self.v8_sign else "Listen")

    def v8_clear(self):
        self.options["v8_items"] = [i for i in self.options["v8_items"] if not i["x"]]
        self.save()
        self.v8_board()

    def v8_board(self, title="Listen", seconds=25):
        def write():
            self.v8_done()
            if self.v8_write():
                self.v8_board()
        more = (("Sil", self.v8_clear),) if any(i["x"] for i in self.options["v8_items"]) else ()
        self.v8_post("liste", title, "" if self.options["v8_items"] else "Boş. Yazınca buraya gelir.",
                     (("Kapat", self.v8_done), ("Ekle", write), *more), seconds, first=True)

    # ---- the sign he holds up; one at a time, the important one first
    def v8_post(self, kind, title, text, buttons=(), seconds=0, first=False, come=False):
        sign = {"kind": kind, "title": title, "text": text, "buttons": buttons or (("Tamam", self.v8_done),), "for": seconds, "until": 0, "come": come, "born": None}
        if self.v8_sign and self.v8_sign["kind"] == kind:
            sign["born"] = -9.0  # already on screen: no second entrance
            self.v8_sign = None
        self.v8_queue = [s for s in self.v8_queue if s["kind"] != kind]
        self.v8_queue.insert(0 if first else len(self.v8_queue), sign)
        if first and self.v8_sign:
            self.v8_queue.insert(1, self.v8_sign)
            self.v8_sign = None

    def v8_drop(self, kind):
        self.v8_queue = [s for s in self.v8_queue if s["kind"] != kind]
        if self.v8_sign and self.v8_sign["kind"] == kind:
            self.v8_done(False)

    def v8_done(self, thanks=True):
        self.v8_sign, self.v8_come = None, False
        self.v6_window_hide("tabela")
        if thanks:
            self.contact()
            self.happy = max(self.happy, 1.5)

    def v8_sign_step(self):
        if self.v8_sign is None and self.v8_queue and not self.hidden and self.state not in ("held", "fly", "jet"):
            sign = self.v8_sign = self.v8_queue.pop(0)
            sign["until"] = self.t + sign["for"] if sign["for"] else 0
            self.v8_come = sign["come"]
            if self.state == "sleep":
                self.ag_on_manual_wake()
                self.state, self.timer = "idle", 4.0
            self.wave = 2.0
            self.caption_end = 0
            if self.live:
                self.v8_sign_draw(sign)
        sign = self.v8_sign
        if not sign:
            return
        if sign["until"] and self.t >= sign["until"]:
            self.v8_done(False)
            return
        if self.live:
            if self.hidden or self.house_fullscreen and not self.v9_away:
                self.v6_window_hide("tabela")
                return
            row = self.v6_open("tabela", *self.V8_SIGN)
            if sign["born"] is None:
                sign["born"] = self.t
            shown = clamp((self.t - sign["born"]) / .3, 0.0, 1.0)
            if shown != self.v8_alpha:
                self.v8_alpha = shown
                row[0].attributes("-alpha", .1 + .9 * shown)
            left, top, right, _ = self.area
            width, height = self.v8_box
            x = clamp(self.x + CX - width / 2, left + 4, right - width - 4)
            y = self.y + BODY_Y - TOP - 8 - height + 12 * (1 - shown) ** 2
            above = y >= top + 4
            if not above:  # sitting high up: beside him instead of above
                y = top + 4
                x = self.x + CX + HW + 26 if self.x + CX + HW + 30 + width < right else self.x + CX - HW - 26 - width
            tail = round(clamp(self.x + CX - x, 26, width - 26)) if above else -60
            if tail != self.v8_tail:
                row[1].move("kuyruk", tail - self.v8_tail, 0)
                self.v8_tail = tail
            self.v6_put(row, int(x), int(y))

    V8_SIGN = (264, 80)
    v8_box = V8_SIGN
    v8_alpha, v8_tail = 1.0, 0
    # kind: (accent, soft tint, 7x7 picture)
    V8_LOOK = {
        "hatirlat": ("#e39a3b", "#fdebcf", ".#####. #..#..# #..#..# #..##.# #.....# #.....# .#####."),
        "onay": ("#e2725b", "#fde0d9", "...#... ...#... ...#... ...#... ...#... ....... ...#..."),
        "bitti": ("#5aa469", "#dff1e2", "....... ......# .....## #...##. ##.##.. .###... ..#...."),
        "pil": ("#e2725b", "#fde0d9", "....... ######. #....#. #.#..## #.#..#. ######. ......."),
        "disk": ("#c58b4a", "#f8e8d2", ".#####. #.....# #.....# ####### #.....# #...#.# #######"),
        "indirme": ("#5b94c9", "#dcebf8", "...#... ...#... ...#... .#####. ..###.. ...#... #######"),
        "uyku": ("#7d78c4", "#e6e4f7", "..###.. .##.... ##..... ##..... ##....# .##..## ..####."),
        "liste": ("#b98262", "#f6e6db", "#.##### ....... #.##### ....... #.##### ....... #.#####"),
    }

    def v8_sign_draw(self, sign):
        c, width = self.v6_open("tabela", *self.V8_SIGN)[1], self.V8_SIGN[0]
        accent, tint, picture = self.V8_LOOK[sign["kind"]]
        ink, soft, edge, paper = "#4a3a35", "#86736b", "#ecd9c6", "#fffaf3"
        c.delete("all")
        def panel(x0, y0, x1, y1, color, step=3, tag=""):  # a box with stepped, pixel-round corners
            return [c.create_rectangle(x0 + i * step, y0 + (2 - i) * step, x1 - i * step, y1 - (2 - i) * step, fill=color, outline="", tags=tag) for i in range(3)]
        def write(x, y, text, size=10, color=ink, bold=False, strike=False, tag=""):
            font = ("Segoe UI Semibold" if bold else "Segoe UI", size, "overstrike" if strike else "normal")
            i = c.create_text(x, y, text=text, anchor="nw", width=width - 22 - x, fill=color, font=font, tags=tag)
            return c.bbox(i)[3]
        panel(16, 16, 49, 49, tint)
        for j, line in enumerate(picture.split()):
            for i, dot in enumerate(line):
                if dot == "#":
                    c.create_rectangle(22 + i * 3, 22 + j * 3, 25 + i * 3, 25 + j * 3, fill=accent, outline="")
        y = write(59, 15 if sign["text"] else 23, sign["title"], 11, bold=True)
        if sign["text"]:
            y = write(59, y, sign["text"], 10, soft)
        y = max(y, 49)
        if sign["kind"] == "liste":
            y += 3
            for n, item in enumerate(self.options["v8_items"][-9:]):
                tag, top = f"satir{n}", y + 5
                panel(18, top + 2, 33, top + 17, accent if item["x"] else edge, 1, tag)
                panel(20, top + 4, 31, top + 15, accent if item["x"] else paper, 1, tag)
                if item["x"]:
                    c.create_line(22, top + 10, 25, top + 13, 30, top + 6, fill="#ffffff", width=2, tags=tag)
                y = write(42, top, item["t"], 10, "#b5a59c" if item["x"] else ink, strike=bool(item["x"]), tag=tag)
                if item["w"]:
                    y = write(42, y - 2, self.v8_when(item["w"]), 8, accent, tag=tag)
                c.tag_bind(tag, "<Button-1>", lambda e, it=item: self.v8_tick(it))
        x, y = 16 if sign["kind"] == "liste" else 59, y + 10
        for n, (label, command) in enumerate(sign["buttons"]):
            tag = f"dugme{n}"
            word = c.create_text(x + 12, y + 4, text=label, anchor="nw", font=("Segoe UI Semibold", 9), fill="#ffffff" if n == 0 else ink, tags=tag)
            _, _, right, bottom = c.bbox(word)
            for i in panel(x, y, right + 12, bottom + 5, accent if n == 0 else tint, 2, tag):
                c.tag_lower(i, word)
            c.tag_bind(tag, "<Button-1>", lambda e, f=command: f())
            x = right + 19
        height = bottom + 19
        under = [*panel(4, 7, width - 4, height, "#d8c2ad", 4), *panel(4, 4, width - 4, height - 3, edge, 4), *panel(6, 6, width - 6, height - 5, paper, 4)]
        for i in reversed(under):
            c.tag_lower(i)
        for i, (half, color) in enumerate(((9, edge), (6, edge), (3, edge))):  # points down at him
            c.create_rectangle(-half, height - 3 + i * 3, half, height + i * 3, fill=color, outline="", tags="kuyruk")
            if half > 3:
                c.create_rectangle(2 - half, height - 5 + i * 3, half - 2, height - 2 + i * 3, fill=paper, outline="", tags="kuyruk")
        self.v8_tail = 0
        c.configure(height=height + 7, cursor="hand2")
        self.v8_box = (width, height + 7)

    def v8_walk_to_user(self):
        """Important news: down from the window and over to the mouse."""
        if not self.v8_come or self.total_on_stage() or self.state in ("held", "fly", "jet", "visit"):
            return
        if self.perch:
            self.leave_perch(True)
            return
        if not self.on_ground():
            return
        if self.v9_many:
            there = self.v9_at(*self.ptr)
            if there and there != self.area and self.v9_cross(there):
                return
        self.v8_come = False
        gap = clamp(self.ptr[0] - CX, self.xmin, self.xmax) - self.x
        if abs(gap) > 150:
            self.act, self.chasing, self.following = None, False, None
            self.state, self.dir, self.speed = "walk", 1 if gap > 0 else -1, 210
            self.timer = (abs(gap) - 110) / 210

    # ---- reminders
    def v8_remind(self, now):
        if self.v8_sign and self.v8_sign["kind"] == "hatirlat" or any(s["kind"] == "hatirlat" for s in self.v8_queue):
            return
        for item in self.options["v8_items"]:
            if item["w"] and not item["x"] and item["w"] <= now:
                late = now - item["w"] > 300
                def done(i=item):
                    self.v8_done()
                    i["w"] = 0
                    self.v8_finish(i)
                def later(i=item):
                    self.v8_done()
                    i["w"] = time.time() + 600
                    self.save()
                self.v8_post("hatirlat", "Vakti geldi!" if not late else f"{time.strftime('%H.%M', time.localtime(item['w']))} için demiştin", item["t"],
                             (("Tamam", done), ("10 dk sonra", later)), first=True, come=True)
                return

    def v8_new_day(self, today):
        """Finished jobs leave the list; what is left is shown once."""
        items = self.options["v8_items"]
        self.options["v8_items"] = items = [i for i in items if not i["x"] or i["x"] == today]
        if any(not i["x"] and not i["w"] and i["d"] != today for i in items):
            self.v8_board("Dünden kalanlar", 30)

    # ---- news from Claude and Codex: only the time stamps of six empty files are looked at
    def v8_news_step(self, now):
        for who, name in self.V8_WHO.items():
            for what in self.V8_NEWS:
                key = f"{who}-{what}"
                try:
                    stamp = os.stat(HABER / key).st_mtime
                except OSError:
                    stamp = 0.0
                old, self.v8_seen[key] = self.v8_seen.get(key), stamp
                if old is None or stamp <= old:
                    continue  # what happened before he woke up is old news
                starts = self.v8_started[who]
                if what == "basla":
                    starts[:] = [s for s in starts if now - s < 21600][-7:] + [stamp]
                if what == "onay":
                    self.v8_ask[who] = self.t + 4
                else:
                    self.v8_ask.pop(who, None)
                    self.v8_drop("onay")
                if what == "bitti" and starts:
                    took = stamp - starts.pop(0)
                    if took < 60:
                        continue
                    if self.v8_looking(who):
                        self.happy = 1.5
                    else:
                        self.v8_post("bitti", f"{name} işi bitirdi", f"{max(1, round(took / 60))} dakika sürdü. Bakmak ister misin?", seconds=600, come=True)
            if who in self.v8_ask and self.t >= self.v8_ask[who]:
                del self.v8_ask[who]
                if not self.v8_looking(who):
                    self.v8_post("onay", f"{name} seni bekliyor", "Devam etmek için onayın lazım.", seconds=900, first=True, come=True)
        sign = self.v8_sign
        if sign and sign["kind"] in ("onay", "bitti") and self.v8_looking(sign["title"].split()[0].lower()):
            self.v8_done(False)

    def v8_looking(self, who):
        return idle_seconds() < 60 and self.life_read_app() == who + ".exe"

    # ---- the PC: battery, disk, a finished download
    def v8_battery(self):
        """Percent while on battery, None on mains or without a battery."""
        data = (ctypes.c_ubyte * 12)()
        if not kernel32.GetSystemPowerStatus(data) or data[0] != 0 or data[2] > 100:
            return None
        return int(data[2])

    def v8_partials(self, since=0.0):
        """(unfinished downloads, was something completed after `since`). Names are only compared, never kept."""
        parts, fresh = 0, False
        try:
            with os.scandir(self.buddy_download_folder()) as entries:
                for index, entry in enumerate(entries):
                    if index >= 600:
                        break
                    if entry.name.lower().endswith((".crdownload", ".part", ".opdownload")):
                        if time.time() - entry.stat(follow_symlinks=False).st_mtime < 120:
                            parts += 1
                    elif since and not fresh:
                        info = entry.stat(follow_symlinks=False)
                        fresh = max(info.st_mtime, getattr(info, "st_birthtime", info.st_ctime)) >= since
        except OSError:
            pass
        return parts, fresh

    def v8_watch_step(self, now):
        level = self.v8_battery()
        if level is None:
            if self.v8_power <= 20:
                self.v8_drop("pil")
            self.v8_power = 100
        else:
            for mark in (20, 10):
                if level <= mark < self.v8_power:
                    self.v8_post("pil", f"Pil %{level}", "Şarja takalım mı?" if mark == 20 else "Kapanmak üzere, hemen tak!", seconds=0 if mark == 10 else 120, first=True, come=True)
            self.v8_power = min(self.v8_power, level)
        if self.t >= self.v8_disk_next:
            self.v8_disk_next = self.t + 900
            drive, today = os.environ.get("SystemDrive", "C:"), self.cl_today()
            try:
                room = shutil.disk_usage(drive + "\\").free / 2 ** 30
            except OSError:
                room = 999
            if room < 10 and self.v8_disk_day != today:
                self.v8_disk_day = today
                self.v8_post("disk", f"{drive} diski doluyor", f"{room:.1f} GB yer kaldı.".replace(".", ",", 1), seconds=60)
        if not self.v8_down and self.buddy_sample and self.buddy_sample[1]:
            self.v8_down, self.v8_down_next = now, self.t + 5
        elif self.v8_down and self.t >= self.v8_down_next:
            self.v8_down_next = self.t + 5
            parts, fresh = self.v8_partials(self.v8_down - 60)
            if not parts:
                took, self.v8_down = now - self.v8_down, 0.0
                if fresh and took >= 15:
                    self.v8_post("indirme", "İndirme bitti", "Dosyan İndirilenler'de.", seconds=25)

    # ---- he knows your evenings: past your usual hours he would like you both to go to bed
    def v8_bedtime(self, now):
        hour = time.localtime(now).tm_hour
        if not (hour < 5 and self.options["v6_hours"]["n"] >= 4 and not self.v6_usual(hour)):
            self.v8_bed_next = 0.0
            return
        if not self.v8_bed_next:
            self.v8_bed_next = self.t + 1500  # v6_presence() has just said the first word
        elif self.t >= self.v8_bed_next and self.v7_free() and not self.v8_sign:
            self.v8_bed_next = self.t + 2700
            self.start_act("yawn")
            self.v8_post("uyku", "Geç oldu", "Yastığımı aldım. Sen de yatsan?", (("Birazdan", self.v8_done), ("İyi geceler", self.v8_goodnight)), seconds=60, come=True)

    def v8_goodnight(self):
        self.v8_done()
        self.v8_bed_next = self.t + 21600
        self.v7_tell(f"İyi geceler {AD}.", 4)
        self.house_sleep() if self.options["house_enabled"] else self.toggle_sleep()

    # ---- the big thing: one part a day, then a journey of five stops, then the next one
    def v8_big_status(self):
        b = self.options["v8_big"]
        name, what, parts, stops = self.V8_BIG[b["k"]]
        if b["n"] < len(parts):
            return f"Büyük projesi: {name} {what} · {b['n']}/{len(parts)}"
        return f"Büyük projesi: {name} yolda · sıradaki durak {stops[b['s']]}"

    def v8_big_play(self, manual=False):
        """Today's part, today's trip, or just a proud look at it."""
        if self.v8_show or not self.on_ground() or self.perch or self.total_on_stage() or self.state == "sleep" or self.v8_sign:
            if manual:
                self.tell("Şu işim bitsin, gösteririm.", 2.6)
            return False
        b = self.options["v8_big"]
        fresh = b["d"] != self.cl_today()
        mode = "sail" if b["n"] >= len(self.V8_BIG[b["k"]][2]) and fresh else "build" if fresh else "look"
        if self.v5_bot:
            self.v5_bot_home()
        self.v8_show = {"m": mode, "t": 0.0, "beat": 0, "dir": 1 if self.x < (self.xmin + self.xmax) / 2 else -1, "v": 0.0}
        self.following, self.chasing = None, False
        if mode == "build":
            self.start_act("hammer")
            self.timer = 12.0
        else:
            self.state, self.act, self.timer = "idle", None, 3.0
        if mode == "sail":
            stops = self.V8_BIG[b["k"]][3]
            self.v7_tell(f"Bugünkü durak {stops[b['s']]}. Gidiyorum!", 3)
        return True

    def v8_big_step(self, dt):
        show, b = self.v8_show, self.options["v8_big"]
        if not show:
            return
        show["t"] += dt
        age = show["t"]
        name, what, parts, stops = self.V8_BIG[b["k"]]
        if self.hidden or not self.on_ground() or self.perch or self.state not in (("act",) if show["m"] == "build" else ("idle", "sit")):
            self.v8_show = None  # picked up or interrupted; today's part stays for later
            return
        if show["m"] == "build":
            if show["beat"] == 0 and age >= 6:
                show["beat"], self.squish, self.happy = 1, .3, 2.5
                line = parts[b["n"]][0]
                b.update(n=b["n"] + 1, d=self.cl_today())
                self.v7_tell(line, 3.4)
                if b["n"] == len(parts):
                    self.cl_remember(f"{name} {what[:-2] if what.endswith('si') else what[:-1]} bitti")
                self.save()
            if age >= 11.5:
                self.v8_show, self.state, self.act, self.timer = None, "idle", None, 2.0
            return
        self.timer = 3.0
        if show["m"] == "look":
            if show["beat"] == 0 and age >= .4:
                show["beat"] = 1
                self.tell(f"{name} güzel oldu, değil mi?" if b["n"] >= len(parts) else f"{b['n']} parça tamam, {len(parts) - b['n']} kaldı.", 3.4)
            if age >= 6:
                self.v8_show = None
            return
        show["v"] += (230 * show["dir"] - show["v"]) * min(1.0, dt * 1.6)
        self.x += show["v"] * dt
        if not self.xmin <= self.x <= self.xmax:
            self.x, show["dir"] = clamp(self.x, self.xmin, self.xmax), -show["dir"]
            show["v"], show["beat"] = 0.0, show["beat"] + 1
        if show["beat"] >= 2 and age >= 6 or age >= 30:
            self.v8_show, stop = None, stops[b["s"]]
            b.update(s=b["s"] + 1, d=self.cl_today())
            self.happy = 3.0
            if b["s"] >= len(stops):
                self.cl_remember(f"{name} ile {stop} dahil {len(stops)} durak gezdim")
                keys = list(self.V8_BIG)
                self.options["v8_big"] = {"k": keys[(keys.index(b["k"]) + 1) % len(keys)], "n": 0, "s": 0, "d": self.cl_today()}
                self.v7_tell(f"{stop} çok güzeldi! Yarın yeni bir şeye başlıyorum.", 4.5)
            else:
                self.v7_tell(f"{stop} çok güzeldi! Yarın {stops[b['s']]}.", 4)
            self.save()

    def v8_big_draw(self, front):
        show = self.v8_show
        if not show:
            return
        b = self.options["v8_big"]
        sail, t = show["m"] == "sail", show["t"]
        rock = math.sin(t * 3) * (.35 if b["k"] == "tekne" else .12) if sail else 0.0
        way = -1 if sail and show["dir"] < 0 else 1
        for _, near, blocks in self.V8_BIG[b["k"]][2][:b["n"]]:
            if bool(near and sail) != front:
                continue
            for x, y, w, h, color in blocks:
                x = x if way > 0 else -x - w
                self.c.create_rectangle(CX + x * P, BODY_Y + (y + rock) * P, CX + (x + w) * P, BODY_Y + min(5.5, y + rock + h) * P, fill=color, outline="")
        if front and sail and b["k"] == "tekne":
            for i in range(9):
                y = 4.7 + .35 * math.sin(t * 5 + i * 1.7)
                self.c.create_rectangle(CX + (-20 + i * 4.5) * P, BODY_Y + y * P, CX + (-15.5 + i * 4.5) * P, BODY_Y + 5.5 * P, fill="#70a9cc" if i % 2 else "#8fc1de", outline="")

    def v8_step(self, dt):
        self.v8_big_step(dt)
        self.v8_sign_step()
        if self.t < self.v8_second:
            return
        self.v8_second = self.t + 1.0
        o, now = self.options, time.time()
        self.v8_remind(now)
        self.v8_walk_to_user()
        if self.v8_sign and self.v8_sign["kind"] in ("hatirlat", "onay") and self.state in ("idle", "sit"):
            self.timer = max(self.timer, 3.0)  # stays with the sign
        if not self.live:
            return
        if o["v8_news"]:
            self.v8_news_step(now)
        if o["v8_watch"]:
            self.v8_watch_step(now)
        if o["v3_learn_enabled"] and idle_seconds() < 60:
            self.v8_bedtime(now)
        if (o["v8_big"]["d"] != self.cl_today() and self.t >= self.v8_big_next and o["life_enabled"] and o["energy"] > 30
                and self.ag_can_start_auto() and self.v7_free() and idle_seconds() < 120):
            self.v8_big_next = self.t + (600 if self.v8_big_play() else 30)
