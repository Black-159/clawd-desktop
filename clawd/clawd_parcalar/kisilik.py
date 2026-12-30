"""Kişilik, hafıza, istatistik, günlük, karşılama.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Kisilik:
    # ================= Kişilik ve hafıza (cl_) =================
    # Kişilik, kalıcı hafıza, çalışma istatistikleri, sınav modu,
    # ekonomi, keşif, günlük ve kısa otomatik sahneler. Kayıt anahtarları cl_ ile başlar.
    CL_TRAITS = ("Meraklı", "Çalışkan", "Oyuncu", "Sakin", "Cesur", "Şefkatli")
    CL_TRAIT_WORDS = {
        "Meraklı": ("kitap", "oku", "düşün", "teleskop", "yıldız izle", "laboratuvar", "not al",
                    "sınav", "balık", "akvaryum"),
        "Çalışkan": ("pomodoro", "kod", "laptop", "inşa", "commit", "test", "çalış"),
        "Oyuncu": ("oyna", "oyun", "penaltı", "taş, kâğıt", "uçurtma", "takla", "hokkabaz", "dans",
                   "blok", "basket", "hazine", "hafıza", "ip atlama", "yıldız yağmuru", "oyuncak"),
        "Sakin": ("uyku", "kahve", "çay", "bahçe", "çiçek", "resim", "esne", "sera"),
        "Cesur": ("roket", "paraşüt", "zıpla", "tırman", "pencere", "kovala", "keşfe", "yere in"),
        "Şefkatli": ("kedi", "mama", "kurabiye", "barış", "hatıra", "mini codex", "karşıla"),
    }
    CL_TRAIT_STEP = 0.6
    CL_TRAIT_DAILY = 3.0
    CL_COSMETICS = (("Papyon", 6, "Nadir"), ("Yaprak şapka", 7, "Nadir"),
                    ("Gökkuşağı atkısı", 9, "Nadir"), ("Yıldız gözlüğü", 12, "Çok nadir"),
                    ("Kar pelerini", 14, "Çok nadir"), ("Uzay kaskı", 18, "Çok nadir"),
                    ("Altın kulaklık", 20, "Efsanevi"), ("Kristal taç", 24, "Efsanevi"))
    CL_GIFTS = ("bir deniz kabuğu", "parlak bir taş", "bir çam kozalağı", "kayıp bir vida",
                "dört yapraklı bir yonca", "eski bir direnç", "minik bir LED", "bir avuç yıldız tozu",
                "renkli bir tüy", "kalp şeklinde bir çakıl")
    CL_TRIPS = (15, 30, 60)
    CL_MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
                 "Eylül", "Ekim", "Kasım", "Aralık")
    CL_MONTHS_AT = ("Ocak'ta", "Şubat'ta", "Mart'ta", "Nisan'da", "Mayıs'ta", "Haziran'da",
                    "Temmuz'da", "Ağustos'ta", "Eylül'de", "Ekim'de", "Kasım'da", "Aralık'ta")
    CL_WEEKDAYS = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")
    CL_RECALL = ("Hatırlıyor musun? {when} {t}.", "Aklıma geldi: {when} {t}.",
                 "{when} {t}… güzel gündü.", "Defterime yazmıştım: {when} {t}.",
                 "Bunu unutmadım: {when} {t}.", "{when} {t}. Yine yapalım mı?")
    CL_BANTER = (
        ("Clawd: Noktalı virgülü sen sildin!", "Mini Codex: Ben mi? 42. satır senin eserin!"),
        ("Clawd: Hata bende değil, derleyicide!", "Mini Codex: Derleyici hiç yalan söylemez…"),
        ("Clawd: Yine mi undefined?", "Mini Codex: Tanımlamayı unutan kimdi acaba?"),
        ("Clawd: Bu testi kim yazdı?", "Mini Codex: Sen. Dün gece. Saat 03.00'te."),
        ("Clawd: Girinti kaymış, sekme senin!", "Mini Codex: Dört boşluk da benim, haberin olsun!"),
    )
    CL_EXAM_LINES = ("Sınava {n} gün kaldı. Birlikte bir konu daha bitirelim mi?",
                     "Kitaplar hazır! Sınava {n} gün var, kısa bir tekrar yapalım.",
                     "{n} gün sonra sınav. Ben not tutayım, sen anlat!")
    CL_STATS_DAYS = 14
    CL_DIARY_DAYS = 14
    CL_MEMORY_LIMIT = 40

    def cl_defaults(self):
        self.options.update(
            cl_traits={name: 0.0 for name in self.CL_TRAITS}, cl_trait_day={},
            cl_memories=[], cl_seen=[], cl_stats={}, cl_records={}, cl_exam_mode=True,
            cl_daily={}, cl_owned=[], cl_wear="", cl_trip={}, cl_trip_done="", cl_gifts=[],
            cl_diary={}, cl_last_seen=0.0, cl_bedtime="", cl_banter_i=0, cl_said=[])

    def cl_init(self):
        self.cl_sanitize()
        self.cl_next = self.cl_diary_next = 0.0
        self.cl_code_mark = None
        self.cl_frac = self.cl_run = self.cl_quiet = 0.0
        self.cl_run_record = False
        self.cl_signal = self.last_signal
        self.cl_banter_at = self.cl_banter_cd = 0.0
        self.cl_banter_step = self.cl_banter_pair = None
        self.cl_welcome_pending = self.cl_long_idle = False
        self.cl_welcome_until = 0.0
        self.cl_welcome_door = None
        self.cl_broom_until = self.cl_ram_next = self.cl_ram_cd = 0.0
        self.cl_ram = None
        self.cl_sign_until = 0.0
        self.cl_exam_next = self.t + 120
        self.cl_exam_count = ("", 0)
        self.cl_recall_next = self.t + 360
        self.cl_seen_next = 0.0
        self.cl_level = self.friend_level()
        if self.live:
            self.cl_on_open()

    def cl_sanitize(self):
        o = self.options
        number = (int, float)
        traits = o["cl_traits"]
        o["cl_traits"] = {name: float(clamp(traits.get(name, 0.0), 0, 100))
                          if isinstance(traits.get(name), number) and not isinstance(traits.get(name), bool)
                          else 0.0 for name in self.CL_TRAITS}
        o["cl_memories"] = [m for m in o["cl_memories"] if isinstance(m, dict)
                            and isinstance(m.get("t"), str) and isinstance(m.get("d"), str)][-self.CL_MEMORY_LIMIT:]
        o["cl_seen"] = [s for s in o["cl_seen"] if isinstance(s, str)][-200:]
        stats = {}
        for day, row in o["cl_stats"].items():
            if isinstance(day, str) and isinstance(row, dict):
                stats[day] = {k: int(row.get(k, 0)) if isinstance(row.get(k, 0), int) else 0
                              for k in ("code", "best", "err", "ok", "commit")}
        o["cl_stats"] = stats
        self.cl_trim(o["cl_stats"], self.CL_STATS_DAYS)
        o["cl_records"] = {k: v for k, v in o["cl_records"].items()
                           if k in ("focus", "day") and type(v) is int and v >= 0}
        names = [c[0] for c in self.CL_COSMETICS]
        owned = []
        for name in o["cl_owned"]:
            if name in names and name not in owned:
                owned.append(name)
        o["cl_owned"] = owned
        if o["cl_wear"] not in owned:
            o["cl_wear"] = ""
        trip = o["cl_trip"]
        if not (isinstance(trip.get("id"), str) and isinstance(trip.get("end"), number)
                and trip.get("min") in self.CL_TRIPS):
            o["cl_trip"] = {}
        o["cl_gifts"] = [g for g in o["cl_gifts"] if isinstance(g, dict) and isinstance(g.get("g"), str)][-30:]
        o["cl_diary"] = {d: text for d, text in o["cl_diary"].items()
                         if isinstance(d, str) and isinstance(text, str)}
        self.cl_trim(o["cl_diary"], self.CL_DIARY_DAYS)
        o["cl_said"] = [s for s in o["cl_said"] if isinstance(s, str)][-12:]
        daily = o["cl_daily"]
        if not (isinstance(daily.get("date"), str) and type(daily.get("streak")) is int):
            o["cl_daily"] = {}
        if not isinstance(o["cl_trait_day"].get("gain", {}), dict):
            o["cl_trait_day"] = {}

    @staticmethod
    def cl_trim(table, keep):
        for day in sorted(table)[:-keep]:
            del table[day]

    def cl_today(self):
        return time.strftime("%Y-%m-%d", time.localtime(time.time()))

    @staticmethod
    def cl_shift(day, offset):
        return (date.fromisoformat(day) + timedelta(days=offset)).isoformat()

    def cl_busy(self):
        """Automatic scenes wait for Pomodoro, breaks, games and manual interactions."""
        return bool(self.ag_blocks_pick() or self.house_drag
                    or self.extras_focus or self.buddy_closing
                    or self.hidden or self.t < self.manual_end or self.magic_star
                    or self.state not in ("idle", "walk", "sit", "act")
                    or (self.state == "act" and self.act not in FREE_ACTS and self.act != "laptop")
                    or time.monotonic() - self.last_contact < 20)

    # ---- 1. kişilik ----
    def cl_on_bond(self, label):
        if not hasattr(self, "cl_level"):
            return
        text = str(label)[:60]
        low = text.casefold()
        for name, words in self.CL_TRAIT_WORDS.items():
            if any(word in low for word in words):
                self.cl_grow(name)
        seen = self.options["cl_seen"]
        if text not in seen:
            seen.append(text)
            del seen[:-200]
            self.cl_remember(f"“{text}” ilk kez günlüğümüze girdi")
        level = self.friend_level()
        if level > self.cl_level:
            self.cl_remember(f"arkadaşlık seviyemiz {level} oldu")
        self.cl_level = level

    def cl_grow(self, name, amount=None):
        today = self.cl_today()
        day = self.options["cl_trait_day"]
        if day.get("date") != today:
            day.clear()
            day.update(date=today, gain={})
        gain = day.setdefault("gain", {})
        room = self.CL_TRAIT_DAILY - float(gain.get(name, 0))
        if room <= 0:
            return False
        step = min(self.CL_TRAIT_STEP if amount is None else amount, room)
        gain[name] = round(float(gain.get(name, 0)) + step, 3)
        traits = self.options["cl_traits"]
        traits[name] = round(min(100.0, traits.get(name, 0.0) + step), 3)
        return True

    def cl_trait_top(self):
        traits = self.options["cl_traits"]
        name = max(self.CL_TRAITS, key=lambda n: traits.get(n, 0))
        return name if traits.get(name, 0) >= 1 else None

    @staticmethod
    def cl_trait_word(value):
        for limit, word in ((5, "tohum"), (20, "filizleniyor"), (45, "belirgin"), (75, "güçlü")):
            if value < limit:
                return word
        return "tam bir uzman"

    @staticmethod
    def cl_bar(value, width=10):
        full = int(round(clamp(value, 0, 100) / 100 * width))
        return "■" * full + "□" * (width - full)

    # ---- 2. kalıcı hafıza ----
    CL_SHARED_SCENES = {
        "camp": ("Birlikte kamp yaptık", "Marshmallow'u kim yaktı?", "Ben ona karamelize diyorum."),
        "movie": ("Birlikte film izledik", "Filmin sonu nasıldı?", "Sen de mi uyuyakaldın?"),
        "car": ("Birlikte arabayla gezdik", "Yolu hatırladın mı?", "Evet, ekranın sonundan sağa!"),
    }

    def cl_save_shared_scene(self, kind):
        memories = self.options["cl_memories"]
        if any(m.get("scene") == kind for m in memories):
            return
        if self.cl_remember(self.CL_SHARED_SCENES[kind][0]):
            memories[-1]["scene"] = kind
            self.save()

    def cl_share_memory(self, memory):
        scene = memory.get("scene")
        dialogue = self.CL_SHARED_SCENES.get(scene) if isinstance(scene, str) else None
        if dialogue and self.options["buddy_enabled"]:
            self.tell(f"Clawd — {dialogue[1]}\nMini Codex — {dialogue[2]}", 7)
        else:
            when = self.cl_when(memory["d"], date.fromisoformat(self.cl_today()))
            self.tell(f"{when.capitalize()} · {memory['t']}", 6)

    def cl_remember(self, text):
        memories = self.options["cl_memories"]
        if any(m["t"] == text for m in memories[-12:]):
            return False
        memories.append({"d": self.cl_today(), "t": text[:90], "lv": self.friend_level(),
                         "days": len(self.options["friend_days"]), "m": ""})
        del memories[:-self.CL_MEMORY_LIMIT]
        return True

    def cl_when(self, day, today):
        try:
            then = date.fromisoformat(day)
        except ValueError:
            return "bir gün"
        gap = (today - then).days
        if gap <= 0:
            return "bugün"
        if gap == 1:
            return "dün"
        if gap < 14:
            return f"{gap} gün önce"
        return f"{then.day} {self.CL_MONTHS_AT[then.month - 1]}"

    def cl_recall(self):
        today_text = self.cl_today()
        today = date.fromisoformat(today_text)

        def rested(memory):
            try:
                return not memory.get("m") or (today - date.fromisoformat(memory["m"])).days >= 3
            except (TypeError, ValueError):
                return True

        candidates = [m for m in self.options["cl_memories"] if m["d"] != today_text and rested(m)]
        if not candidates:
            return None
        memory = min(candidates, key=lambda m: (m.get("m") or "", m["d"]))
        said = self.options["cl_said"]
        choices = [i for i in range(len(self.CL_RECALL)) if f"r{i}" not in said[-3:]]
        index = random.choice(choices)
        line = self.CL_RECALL[index].format(when=self.cl_when(memory["d"], today), t=memory["t"])
        line = line[:1].upper() + line[1:]
        then, now = memory.get("lv"), self.friend_level()
        if type(then) is int and then < now and "seviye" not in memory["t"]:
            line += f" O zaman seviye {then} idik, şimdi {now}!"
        memory["m"] = today_text
        said.append(f"r{index}")
        del said[:-12]
        self.tell(line, 6)
        return line

    # ---- 3. çalışma istatistikleri ----
    def cl_stats_day(self, day):
        stats = self.options["cl_stats"]
        if day not in stats:
            stats[day] = {"code": 0, "best": 0, "err": 0, "ok": 0, "commit": 0}
            self.cl_trim(stats, self.CL_STATS_DAYS)
        return stats[day]

    def cl_activity(self, target, now=None):
        """Count estimated coding time: an editor is in front and Windows saw input in the last minute."""
        now = time.monotonic() if now is None else now
        last = self.cl_code_mark
        if last is not None and now - last < 1.0:
            return
        self.cl_code_mark = now
        if last is None:
            return
        delta = min(now - last, 2.0)  # a sleeping PC or a stalled loop never adds a gap
        active = bool(self.activity.listening) and target != "sleep" and idle_seconds() < 60
        row = self.cl_stats_day(self.cl_today())
        records = self.options["cl_records"]
        if active:
            before = row["code"]
            self.cl_frac += delta
            whole = int(self.cl_frac)
            self.cl_frac -= whole
            row["code"] += whole
            self.cl_run += delta
            self.cl_quiet = 0.0
            run = int(self.cl_run)
            row["best"] = max(row["best"], run)
            if run > records.get("focus", 0):
                if records.get("focus", 0) > 0 or run >= 1200:
                    self.cl_run_record = True
                records["focus"] = run
            records["day"] = max(records.get("day", 0), row["code"])
            if row["code"] // 1800 > before // 1800:
                self.cl_grow("Çalışkan", .5)
        else:
            self.cl_quiet += delta
            if self.cl_quiet > 90 and self.cl_run:
                if self.cl_run_record and self.cl_run >= 1200:
                    self.cl_remember(f"{int(self.cl_run // 60)} dakikalık yeni odak rekoru kırdın")
                self.cl_run = 0.0
                self.cl_run_record = False

    def cl_week(self):
        today = date.fromisoformat(self.cl_today())
        rows = []
        for offset in range(6, -1, -1):
            day = today - timedelta(days=offset)
            key = day.isoformat()
            code = self.options["cl_stats"].get(key, {}).get("code", 0)
            rounds = self.options["focus_log"].get(key, 0)
            rounds = rounds if type(rounds) is int and rounds > 0 else 0
            rows.append((day, code // 60, rounds))
        return rows

    def cl_stats_lines(self):
        today = self.cl_today()
        row = self.options["cl_stats"].get(today, {})
        rounds = self.options["focus_log"].get(today, 0)
        rounds = rounds if type(rounds) is int and rounds > 0 else 0
        minutes = self.POMODORO_WORK_SECONDS // 60
        week = self.cl_week()
        records = self.options["cl_records"]
        return [
            f"Bugün aktif kodlama: {row.get('code', 0) // 60} dk (tahmini)",
            f"Bugün Pomodoro: {rounds} tur · {rounds * minutes} dk (tamamlanan turlar)",
            f"Bugünkü en uzun odak: {row.get('best', 0) // 60} dk (tahmini)",
            f"Odak rekoru: {records.get('focus', 0) // 60} dk · En yoğun gün: {records.get('day', 0) // 60} dk",
            f"Son 7 gün: {sum(r[1] for r in week)} dk kodlama · {sum(r[2] for r in week)} Pomodoro turu",
            f"VS Code bugün: {row.get('err', 0)} hata · {row.get('ok', 0)} geçen test · {row.get('commit', 0)} commit",
            "Tahmin: editör öndeyken ve son 60 saniyede giriş varken sayılır; boşta geçen süre çıkarılır.",
            "Pomodoro süresi kodlamaya eklenmez, her tur bir kez sayılır.",
        ]

    def cl_stats_open(self):
        win = tk.Toplevel(self.root)
        win.title("Clawd · Çalışma istatistikleri")
        win.resizable(False, False)
        win.configure(bg="#2b2438")
        c = tk.Canvas(win, width=380, height=200, bg="#2b2438", highlightthickness=0)
        c.pack(padx=10, pady=(10, 4))
        week = self.cl_week()
        top = max([30] + [code + rounds * 25 for _, code, rounds in week] + [code for _, code, _ in week])
        c.create_line(24, 165, 366, 165, fill="#77698f")
        for i, (day, code, rounds) in enumerate(week):
            x = 34 + i * 48
            pomodoro = rounds * (self.POMODORO_WORK_SECONDS // 60)
            for dx, value, color in ((0, code, "#de886d"), (17, pomodoro, "#7aa7e0")):
                height = 130 * value / top
                c.create_rectangle(x + dx, 165 - height, x + dx + 15, 165, fill=color, outline="")
                if value:
                    c.create_text(x + dx + 7, 158 - height, text=str(value), fill="#f6ead8", font=("Segoe UI", 7))
            c.create_text(x + 16, 180, text=self.CL_WEEKDAYS[day.weekday()], fill="#f6ead8", font=("Segoe UI", 8))
        c.create_rectangle(26, 10, 36, 20, fill="#de886d", outline="")
        c.create_text(40, 15, text="Kodlama dk (tahmini)", anchor="w", fill="#f6ead8", font=("Segoe UI", 8))
        c.create_rectangle(196, 10, 206, 20, fill="#7aa7e0", outline="")
        c.create_text(210, 15, text="Pomodoro dk", anchor="w", fill="#f6ead8", font=("Segoe UI", 8))
        tk.Label(win, text="\n".join(self.cl_stats_lines()), justify="left", bg="#2b2438", fg="#f6ead8",
                 font=("Segoe UI", 9), wraplength=380).pack(padx=10, pady=4, anchor="w")
        tk.Button(win, text="Kapat", command=win.destroy).pack(pady=(0, 10))
        return win

    # ---- 4. sınav modu ----
    def cl_exam_left(self):
        if not self.options["cl_exam_mode"]:
            return None
        today = date.fromisoformat(self.cl_today())
        best = None
        for raw in self.options["exams"]:
            try:
                left = (date.fromisoformat(raw) - today).days
            except (TypeError, ValueError):
                continue
            if 0 <= left <= 7 and (best is None or left < best):
                best = left
        return best

    def cl_set_exam_mode(self, enabled):
        self.options["cl_exam_mode"] = bool(enabled)
        self.save()

    def cl_step_exam(self):
        left = self.cl_exam_left()
        if left is None or self.t < self.cl_exam_next or self.cl_busy() or self.caption_end > self.t:
            return False
        today = self.cl_today()
        count = self.cl_exam_count[1] if self.cl_exam_count[0] == today else 0
        if count >= 4 or not self.on_ground() or self.state not in ("idle", "sit"):
            return False
        self.cl_exam_count = (today, count + 1)
        self.cl_exam_next = self.t + random.uniform(2400, 3600)
        if left == 0:
            line = "Sınav günü! Kitapları son bir kez karıştıralım."
        elif left == 1:
            line = "Yarın sınav var. Kısa bir tekrar, sonra erken yatalım!"
        else:
            line = random.choice(self.CL_EXAM_LINES).format(n=left)
        self.start_act("read")
        self.timer = 8.0
        self.tell(line, 5)
        return True

    # ---- 6. ekonomi ----
    def cl_budget(self):
        return max(0, self.options["friend_xp"] - self.options["spent_xp"])

    def cl_daily_amount(self):
        today = self.cl_today()
        info = self.options["cl_daily"]
        if info.get("date") == today:
            return 0, info.get("streak", 1)
        streak = info.get("streak", 0) + 1 if info.get("date") == self.cl_shift(today, -1) else 1
        return min(3, 1 + (streak - 1) // 3), streak

    def cl_claim_daily(self):
        amount, streak = self.cl_daily_amount()
        if not amount:
            self.tell("Bugünkü kazancını zaten aldın.")
            return 0
        self.options["cl_daily"] = {"date": self.cl_today(), "streak": streak}
        self.options["friend_xp"] += amount
        if streak in (7, 30, 100):
            self.cl_remember(f"{streak} günlük kazanç serisine ulaştık")
        self.save()
        self.tell(f"Günlük kazanç · +{amount} puan · {streak} günlük seri", 4)
        return amount

    def cl_store_today(self):
        seed = date.fromisoformat(self.cl_today()).toordinal() * 7919 + 17
        return random.Random(seed).sample(self.CL_COSMETICS, 3)

    def cl_buy(self, name):
        item = next((c for c in self.cl_store_today() if c[0] == name), None)
        owned = self.options["cl_owned"]
        if item is None or name in owned:
            return False
        _, price, rarity = item
        if self.options["friend_xp"] - self.options["spent_xp"] < price:
            self.tell("Bu kozmetik için puan yetmiyor.")
            return False
        self.options["spent_xp"] += price
        owned.append(name)
        self.options["cl_wear"] = name
        self.cl_remember(f"günün mağazasından {rarity.lower()} {name.lower()} aldık")
        self.save()
        self.tell(f"{name} alındı ve giyildi!", 4)
        return True

    def cl_put_on(self, name):
        if name == "" or name in self.options["cl_owned"]:
            self.options["cl_wear"] = name
            self.save()

    # ---- 7. keşif ----
    def cl_trip_start(self, minutes):
        if self.options["cl_trip"]:
            self.cl_trip_status()
            return False
        if minutes not in self.CL_TRIPS:
            return False
        now = time.time()
        self.options["cl_trip"] = {"id": uuid.uuid4().hex[:12], "start": now,
                                   "end": now + minutes * 60, "min": minutes}
        self.save()
        self.bond("Keşfe çıktı")
        self.tell(f"Çantamı aldım! {minutes} dakikalık keşfe çıkıyorum.", 4)
        if (self.on_ground() and self.state in ("idle", "walk", "sit", "act")
                and not self.extras_focus and not self.ag_blocks_pick()):
            self.state, self.act, self.following = "walk", None, None
            self.dir, self.speed, self.timer = random.choice((-1, 1)), 140, 2.5
        return True

    def cl_trip_left(self):
        trip = self.options["cl_trip"]
        return max(0, math.ceil(trip["end"] - time.time())) if trip else 0

    def cl_trip_status(self):
        if not self.options["cl_trip"]:
            self.tell("Şu an keşifte değilim.")
            return
        minutes, seconds = divmod(self.cl_trip_left(), 60)
        self.tell(f"Keşifteyim · dönüşe {minutes:02}:{seconds:02}", 4)

    def cl_trip_check(self):
        trip = self.options["cl_trip"]
        if not trip or time.time() < trip["end"]:
            return None
        self.options["cl_trip"] = {}
        if trip["id"] == self.options["cl_trip_done"]:
            self.save()
            return None
        rng = random.Random(trip["id"])
        gift = rng.choice(self.CL_GIFTS)
        owned = self.options["cl_owned"]
        unowned = [name for name, _, _ in self.CL_COSMETICS if name not in owned]
        rare = rng.choice(unowned) if unowned and rng.random() < .1 + trip["min"] / 600 else ""
        if rare:
            owned.append(rare)
        self.options["cl_trip_done"] = trip["id"]
        self.options["cl_gifts"].append({"d": self.cl_today(), "g": gift, "r": rare})
        del self.options["cl_gifts"][:-30]
        self.cl_remember(f"keşiften sana {gift} getirdim")
        self.save()
        self.v7_tell(f"Keşiften döndüm! Sana {gift} getirdim." + (f" Bir de nadir {rare.lower()} buldum!" if rare else ""), 6)
        self.happy = 2.5
        self.say("star", 2, True)
        return gift

    # ---- 8. günlük ----
    def cl_has_data(self, day):
        row = self.options["cl_stats"].get(day, {})
        return bool(self.options["friend_memory"].get(day) or row.get("code", 0) >= 60
                    or self.options["focus_log"].get(day) or any(g.get("d") == day for g in self.options["cl_gifts"]))

    def cl_diary_entry(self, day):
        rng = random.Random(day)
        parts = [rng.choice(("Sevgili günlük,", "Günlüğüme not:", "Bugün yine birlikteydik."))]
        actions = [a for a in self.options["friend_memory"].get(day, []) if isinstance(a, str)]
        if len(actions) > 1:
            shown = ", ".join(f"“{a}”" for a in actions[-4:])
            parts.append(f"Birlikte {len(actions)} farklı şey yaptık; aklımda en çok {shown} kaldı.")
        elif actions:
            parts.append(f"Bugünün anısı “{actions[0]}” oldu.")
        else:
            parts.append("Bugün çoğunlukla sessizce yan yana takıldık.")
        row = self.options["cl_stats"].get(day, {})
        if row.get("code", 0) >= 60:
            parts.append(f"{AD} yaklaşık {row['code'] // 60} dakika kod yazdı (tahmini), ben de klavye tıkırtılarını dinledim.")
        if row.get("best", 0) >= 600:
            parts.append(f"En uzun odak serimiz {row['best'] // 60} dakika sürdü.")
        rounds = self.options["focus_log"].get(day, 0)
        if type(rounds) is int and rounds > 0:
            parts.append(f"{rounds} Pomodoro turu tamamladık; toplam {rounds * (self.POMODORO_WORK_SECONDS // 60)} dakika odak.")
        if row.get("err"):
            parts.append(f"VS Code {row['err']} kez kırmızıya boyandı ama pes etmedik."
                         + (" Sonunda testler geçti!" if row.get("ok") else ""))
        elif row.get("ok"):
            parts.append("Testler yeşil yandı, konfeti attım!")
        if row.get("commit"):
            parts.append(f"{row['commit']} commit gönderildi, kutlamayı ben yaptım.")
        gifts = [g for g in self.options["cl_gifts"] if g.get("d") == day]
        if gifts:
            parts.append(f"Keşfe çıktım ve {gifts[-1]['g']} buldum.")
        top = self.cl_trait_top()
        if top:
            parts.append(f"Sanırım gün geçtikçe daha {top.lower()} oluyorum.")
        parts.append(rng.choice(("Yarın görüşürüz.", "Şimdi biraz uyuyayım.", "Güzel bir gündü.",
                                 "Yarın yine birlikteyiz.")))
        return " ".join(parts)[:900]

    def cl_diary_due(self):
        diary = self.options["cl_diary"]
        today = self.cl_today()
        written = []
        days = [self.cl_shift(today, -1)]
        local = time.localtime(time.time())
        if (local.tm_hour, local.tm_min) >= (23, 30):
            days.append(today)
        for day in days:
            if day not in diary and self.cl_has_data(day):
                diary[day] = self.cl_diary_entry(day)
                written.append(day)
        if written:
            self.cl_trim(diary, self.CL_DIARY_DAYS)
            self.save()
        return written

    def cl_diary_text(self, limit=7):
        diary = self.options["cl_diary"]
        if not diary:
            return "Günlük henüz boş. Gün sonunda ilk sayfayı ben yazacağım."
        pages = []
        for day in sorted(diary, reverse=True)[:limit]:
            try:
                d = date.fromisoformat(day)
                title = f"{d.day} {self.CL_MONTHS[d.month - 1]} {d.year}"
            except ValueError:
                title = day
            pages.append(f"{title}\n{diary[day]}")
        return "\n\n".join(pages)

    def cl_diary_open(self):
        self.cl_diary_due()
        win = tk.Toplevel(self.root)
        win.title("Clawd'un günlüğü")
        win.configure(bg="#f7efe0")
        text = tk.Text(win, width=58, height=20, wrap="word", bg="#fffaf0", fg="#3b2f2f",
                       font=("Segoe UI", 10), padx=12, pady=10, relief="flat")
        scroll = tk.Scrollbar(win, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.insert("1.0", self.cl_diary_text())
        text.configure(state="disabled")
        text.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 6))
        return win

    # ---- 9–12. kısa otomatik sahneler ----
    def cl_schedule_banter(self):
        if not self.options["buddy_enabled"] or self.t < self.cl_banter_cd or self.cl_banter_step is not None:
            return False
        self.cl_banter_at = self.t + 3.7
        self.cl_banter_step = 0
        return True

    def cl_step_banter(self):
        step = self.cl_banter_step
        if step is None or self.t < self.cl_banter_at:
            return
        if (self.ag_blocks_pick() or self.house_drag or self.extras_focus
                or self.buddy_closing
                or not self.options["buddy_enabled"] or self.state in ("held", "sleep")):
            self.cl_banter_step = None
            return
        if step == 0:
            if self.state == "act" and self.act == "error":
                return  # let the existing error reaction finish first
            index = self.options["cl_banter_i"] % len(self.CL_BANTER)
            self.options["cl_banter_i"] = (index + 1) % len(self.CL_BANTER)
            self.cl_banter_pair = self.CL_BANTER[index]
            self.buddy_play("argue")  # buddy_step turns this into "peace" three seconds later
            self.tell(self.cl_banter_pair[0], 1.5)
            self.cl_banter_step, self.cl_banter_at = 1, self.t + 1.5
            self.cl_banter_cd = self.t + 90
        else:
            self.tell(self.cl_banter_pair[1], 1.5)
            self.cl_banter_step = None

    def cl_start_welcome(self):
        self.cl_welcome_pending = False
        self.cl_welcome_until = self.t + 7
        self.cl_welcome_door = None
        if self.house_position and self.options["house_enabled"] and not self.v9_away:
            self.cl_welcome_door = self.house_spot(84) - CX
        self.state, self.act, self.following, self.timer = "idle", None, None, 7.5
        self.wave = self.happy = 3.0
        self.say("heart", 2, True)
        if self.options["buddy_enabled"]:
            self.v7_tell(f"Hoş geldin {AD}! Mini Codex'le kapıda seni bekliyorduk.", 6)
        else:
            self.v7_tell(f"Hoş geldin {AD}! Seni çok özledim.", 6)

    def cl_memory_load(self):
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", wt.DWORD), ("load", wt.DWORD)] + [
                (name, ctypes.c_ulonglong) for name in
                ("total", "avail", "page_total", "page_avail", "virtual_total", "virtual_avail", "extended")]
        status = MemoryStatus()
        status.length = ctypes.sizeof(MemoryStatus)
        if not kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return int(status.load)  # read only: no process or memory is touched

    def cl_on_open(self):
        self.cl_trip_check()
        self.cl_diary_due()
        last = self.options["cl_last_seen"]
        if last and time.time() - last >= 4 * 3600:
            self.cl_welcome_pending = True
            self.v15_back(time.time() - last)
        self.options["cl_last_seen"] = float(time.time())

    def cl_step(self, dt):
        if self.ag_blocks_pick() or self.extras_focus or self.house_drag:
            self.cl_welcome_until = self.cl_broom_until = self.cl_sign_until = 0
        if self.t < self.cl_welcome_until and self.cl_welcome_door is not None and self.state in ("idle", "walk", "sit"):
            self.x += clamp(self.cl_welcome_door - self.x, -420 * dt, 420 * dt)
        self.cl_step_banter()
        if self.t < self.cl_next:
            return
        self.cl_next = self.t + 1.0
        if self.last_signal != self.cl_signal:
            self.cl_signal = self.last_signal
            kind = self.pending[0] if self.pending else self.act
            key = {"error": "err", "celebrate": "ok", "commit": "commit"}.get(kind)
            if key:
                self.cl_stats_day(self.cl_today())[key] += 1
            if kind == "error":
                self.cl_schedule_banter()
        self.cl_trip_check()
        if self.t >= self.cl_diary_next:
            self.cl_diary_next = self.t + 60
            self.cl_diary_due()
        idle = idle_seconds() if self.live else 0.0
        if self.live and self.t >= self.cl_seen_next and idle < 600:
            self.cl_seen_next = self.t + 60
            self.options["cl_last_seen"] = float(time.time())
        if idle >= 3 * 3600:
            self.cl_long_idle = True
        elif self.cl_long_idle and idle < 10:
            self.cl_long_idle = False
            self.cl_welcome_pending = True
        local = time.localtime(time.time())
        today = self.cl_today()
        quiet = not self.cl_busy() and self.caption_end <= self.t
        if self.cl_welcome_pending and quiet and self.state in ("idle", "walk", "sit"):
            if not (5 <= local.tm_hour < 12 and self.options["greeted"] != today):
                self.cl_start_welcome()
                return
        if self.live and self.t >= self.cl_ram_next:
            self.cl_ram_next = self.t + 45
            self.cl_ram = self.cl_memory_load()
        if (self.cl_ram is not None and self.cl_ram >= 88 and self.options["buddy_enabled"]
                and self.t >= self.cl_ram_cd and quiet and not self.buddy_scene):
            self.cl_broom_until = self.t + 6
            self.cl_ram_cd = self.t + 1800
            self.happy = 2.0
            self.tell(f"Mini Codex RAM'i süpürüyor… Şaka! Hiçbir şeye dokunmadı. (RAM %{self.cl_ram})", 5)
            return
        minute = local.tm_hour * 60 + local.tm_min
        if (165 <= minute < 225 and self.options["cl_bedtime"] != today and quiet
                and idle < 120 and self.state != "sleep"):
            self.options["cl_bedtime"] = today
            self.cl_sign_until = self.t + 12
            self.say("zzz", 2, True)
            self.save()
            return
        if self.cl_step_exam():
            return
        if self.t >= self.cl_recall_next and quiet and self.state in ("idle", "sit"):
            self.cl_recall_next = self.t + (random.uniform(1100, 1800) if self.cl_recall() else 600)

    # ---- menü ----
    def cl_menu(self, menu):
        panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10), postcommand=lambda: self.cl_refresh(panel))
        self.cl_panel = panel
        menu.add_cascade(label="Kişilik, günlük ve keşif", menu=panel)

    def cl_refresh(self, panel):
        self.cl_trip_check()
        panel.delete(0, "end")
        for child in panel.winfo_children():
            child.destroy()
        traits = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Kişiliği", menu=traits)
        top = self.cl_trait_top()
        traits.add_command(label=f"En belirgin özelliği: {top}" if top else "Kişiliği yeni filizleniyor",
                           state="disabled")
        for name in self.CL_TRAITS:
            value = self.options["cl_traits"][name]
            traits.add_command(label=f"{name} · {self.cl_bar(value)} {value:.0f} · {self.cl_trait_word(value)}",
                               state="disabled")
        traits.add_command(label="Birlikte yaptıklarınızla yavaşça gelişir (günde en fazla +3)", state="disabled")
        memories = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Anılarımız", menu=memories)
        today = date.fromisoformat(self.cl_today())
        stored = self.options["cl_memories"]
        for memory in reversed(stored[-10:]):
            memories.add_command(label=f"{self.cl_when(memory['d'], today).capitalize()} · {memory['t']}",
                                 command=lambda item=memory: self.cl_share_memory(item))
        if not stored:
            memories.add_command(label="Henüz birlikte anı biriktirmedik", state="disabled")
        panel.add_command(label="Çalışma istatistikleri…", command=self.cl_stats_open)
        panel.add_command(label="Günlüğü oku…", command=self.cl_diary_open)
        panel.add_separator()
        left = self.cl_exam_left()
        if left is not None:
            panel.add_command(label=f"Sınava {left} gün kaldı" if left else "Bugün sınav günü", state="disabled")
        panel.add_separator()
        amount, streak = self.cl_daily_amount()
        panel.add_command(label=f"Günlük kazancı al · +{amount} puan" if amount else
                          f"Günlük kazanç alındı · {streak} günlük seri",
                          state="normal" if amount else "disabled", command=self.cl_claim_daily)
        shop = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Günün mağazası", menu=shop)
        budget = self.cl_budget()
        shop.add_command(label=f"Harcayabileceğin puan: {budget} · liste gece yenilenir", state="disabled")
        owned = self.options["cl_owned"]
        for name, price, rarity in self.cl_store_today():
            have = name in owned
            shop.add_command(label=f"{name} · {rarity} · " + ("Alındı" if have else f"{price} puan"),
                             state="disabled" if have or budget < price else "normal",
                             command=lambda n=name: self.cl_buy(n))
        if owned:
            shop.add_separator()
            for name in owned:
                worn = " · Giyili" if self.options["cl_wear"] == name else ""
                shop.add_command(label=f"Giy · {name}{worn}", command=lambda n=name: self.cl_put_on(n))
            shop.add_command(label="Kozmetiği çıkar", command=lambda: self.cl_put_on(""))
        trip = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Keşif", menu=trip)
        if self.options["cl_trip"]:
            minutes, seconds = divmod(self.cl_trip_left(), 60)
            trip.add_command(label=f"Keşifte · dönüşe {minutes:02}:{seconds:02}", state="disabled")
            trip.add_command(label="Durumunu sor", command=self.cl_trip_status)
        else:
            for minutes in self.CL_TRIPS:
                trip.add_command(label=f"{minutes} dakikalık keşfe çıkar",
                                 command=lambda m=minutes: self.cl_trip_start(m))
        gifts = self.options["cl_gifts"]
        if gifts:
            trip.add_separator()
            trip.add_command(label="Getirdiği hediyeler", state="disabled")
            for gift in reversed(gifts[-6:]):
                extra = f" + {gift['r']}" if gift.get("r") else ""
                trip.add_command(label=f"{gift['g']}{extra}", state="disabled")

    # ---- çizim katmanı ----
    def cl_draw(self):
        c = self.c
        grounded = self.on_ground() and self.state not in ("sleep", "held")
        name = self.options["cl_wear"]
        if name and self.state != "sleep":
            self.cl_draw_cosmetic(name)
        if self.options["cl_trip"]:
            self.block(-7.4, -1.8, 2.2, 4, "#7a5a3a")
            self.block(-7.4, -1.8, 2.2, .9, "#9c7650")
            self.block(-5.6, -2.6, .5, 4.4, "#5a3f28")
        if (grounded and self.cl_exam_left() is not None
                and self.state in ("idle", "sit", "act")):
            for i, color in enumerate(("#4a78c2", "#c25b4a", "#5f9e6e")):
                self.block(7 + i * .2, 3.9 - i * 1.05, 4.2 - i * .3, 1, color)
                self.block(7.3 + i * .2, 4.2 - i * 1.05, 3.4 - i * .3, .25, "#f6ead8")
            left = self.cl_exam_left()
            x, y = self.tf(9.2 * P, -.6 * P)
            c.create_text(x, y, text="Bugün!" if left == 0 else f"{left} gün",
                          fill="#3b2f5a", font=("Segoe UI", max(7, int(P * 1.2)), "bold"))
        if self.t < self.cl_welcome_until:
            self.cl_draw_welcome()
        if self.t < self.cl_broom_until and self.options["buddy_enabled"] and self.buddy_box:
            left, top, right, bottom = self.buddy_box
            swing = math.sin(self.t * 9) * 9
            x = right + 4
            c.create_line(x, top + 6, x + swing, bottom + 2, fill="#9a6a3f", width=3, tags="cl_broom")
            c.create_polygon(x + swing - 7, bottom, x + swing + 7, bottom, x + swing + 10, bottom + 8,
                             x + swing - 10, bottom + 8, fill="#e0b34a", outline="#a57a24", tags="cl_broom")
            for i in range(3):
                r = 2 + (self.t * 6 + i) % 3
                dx = x + swing + 14 + i * 7
                c.create_oval(dx - r, bottom + 2 - r, dx + r, bottom + 2 + r, fill="#d9d2c8", outline="")
        if self.t < self.cl_sign_until:
            self.arm(1, -1.6)
            post_x, post_y = self.tf(7 * P, -1.5 * P)
            board = [self.tf(-9 * P, -13 * P), self.tf(9 * P, -7.4 * P)]
            c.create_line(post_x, post_y, post_x, board[1][1], fill="#6e4927", width=3, tags="cl_sign")
            c.create_rectangle(board[0][0], board[0][1], board[1][0], board[1][1],
                               fill="#c89a62", outline="#6e4927", width=3, tags="cl_sign")
            c.create_text((board[0][0] + board[1][0]) / 2, (board[0][1] + board[1][1]) / 2,
                          text=f"{AD} yat artık", fill="#3a2414",
                          font=("Segoe UI", max(8, int(P * 1.5)), "bold"), tags="cl_sign")

    def cl_draw_welcome(self):
        c = self.c
        ground = BODY_Y + FEET
        door = CX
        if self.house_position and self.options["house_enabled"]:
            door = clamp(self.house_spot(84) - self.x, 40, W - 40)
        else:
            c.create_rectangle(door - 78, ground - 92, door - 40, ground, fill="#8a5a3c",
                               outline="#5c3a26", width=3, tags="cl_welcome")
            c.create_oval(door - 49, ground - 50, door - 44, ground - 45, fill="#f2c14e", outline="", tags="cl_welcome")
        c.create_rectangle(door - 44, ground + 1, door + 44, ground + 7, fill="#c8574d", outline="", tags="cl_welcome")
        c.create_text(door, ground + 4, text="HOŞ GELDİN", fill="#fff1d6", font=("Segoe UI", 6, "bold"), tags="cl_welcome")
        bob = math.sin(self.t * 4) * 2
        c.create_rectangle(door - 62, BODY_Y - 108 + bob, door + 62, BODY_Y - 86 + bob, fill="#fff4dd",
                           outline="#e58fa0", width=2, tags="cl_welcome")
        c.create_text(door, BODY_Y - 97 + bob, text=f"♥ Hoş geldin {AD} ♥", fill="#c94d6b",
                      font=("Segoe UI Symbol", 9, "bold"), tags="cl_welcome")

    def cl_draw_cosmetic(self, name):
        if name == "Papyon":
            self.block(-1.4, 3.1, 1.2, 1, "#d8475d")
            self.block(.2, 3.1, 1.2, 1, "#d8475d")
            self.block(-.3, 3.3, .6, .6, "#a52f44")
        elif name == "Yaprak şapka":
            self.block(-2.5, -4.4, 5, .9, "#5f9e4e")
            self.block(-.4, -5.6, .8, 1.3, "#3f7a35")
            self.block(.4, -5.9, 2, 1, "#7cc062")
        elif name == "Gökkuşağı atkısı":
            for i, color in enumerate(("#e5484d", "#f4b400", "#5fb35f", "#4a78c2")):
                self.block(-5.5, 2.0 + i * .3, 11, .3, color)
            self.block(3, 3.2, 1.1, 1.6, "#e5484d")
        elif name == "Yıldız gözlüğü":
            for x in (-3.6, 1.4):
                self.block(x, -1.9, 2.2, 1.6, "#f4b400")
                self.block(x + .4, -1.5, 1.4, .8, "#fff3b0")
            self.block(-1.4, -1.3, 2.8, .3, "#c98f00")
        elif name == "Kar pelerini":
            self.block(-6.8, -1.5, 1.3, 5, "#dceefc")
            self.block(5.5, -1.5, 1.3, 5, "#dceefc")
            self.block(-5.5, -1.7, 11, .5, "#a9cdef")
        elif name == "Uzay kaskı":
            x0, y0 = self.tf(-7 * P, -5.4 * P)
            x1, y1 = self.tf(7 * P, 4.2 * P)
            self.c.create_oval(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), outline="#bfe6ff", width=3)
        elif name == "Altın kulaklık":
            self.block(-4.8, -4.1, 9.6, .7, "#b88a1b")
            self.block(-5.6, -2.8, 1.4, 2, "#f2c14e")
            self.block(4.2, -2.8, 1.4, 2, "#f2c14e")
        elif name == "Kristal taç":
            self.block(-3, -4.2, 6, .8, "#8fd3e8")
            for x in (-2.4, -.4, 1.6):
                self.block(x, -5.4, .8, 1.3, "#c8f1ff")
