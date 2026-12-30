"""Huy, küslük, misafir, saat alışkanlığı, yardımcı pencereler.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Huylar:
    # ---------------- v6_: Clawd's world remembers ----------------
    V6_NATURE = {  # strongest trait -> (how it is said, what it changes)
        "Meraklı": ("meraklı", {"think": 1.8, "read": 1.8, "fish": 1.3}),
        "Çalışkan": ("titiz", {"hammer": 2.0, "laptop": 2.0, "coffee": 1.2}),
        "Oyuncu": ("oyunbaz", {"dance": 2.0, "juggle": 2.0}),
        "Sakin": ("ağırkanlı", {"coffee": 1.8, "fish": 1.8, "read": 1.4, "dance": .5}),
        "Cesur": ("gözü pek", {"juggle": 1.6, "hammer": 1.4}),
        "Şefkatli": ("yufka yürekli", {"paint": 2.0, "think": 1.2}),
    }
    V6_TEACHES = {"read": "Meraklı", "think": "Meraklı", "hammer": "Çalışkan", "laptop": "Çalışkan",
                  "dance": "Oyuncu", "juggle": "Oyuncu", "coffee": "Sakin", "fish": "Sakin", "paint": "Şefkatli"}
    V6_POSES = {
        "dangle": lambda t, side, arc: {"bob": P * .75, "legs": t, "look": (math.sin(t * .8) * .7, .35)},
        "lean": lambda t, side, arc: {"rot": side * .3 * arc, "look": (side * .8, .8), "arms": (-.8 * arc, -.8 * arc)},
        "doze": lambda t, side, arc: {"shut": True, "rot": .1 * max(0.0, math.sin(t * 1.6)) * side, "sq": .2 * arc},
        "huff": lambda t, side, arc: {"rot": -side * .06 * arc, "look": (-side * .9, -.5), "sq": .25 * arc, "arms": (.7, .7)},
        "sniff": lambda t, side, arc: {"rot": side * .17 * arc, "look": (side * .9, .1), "bob": -1.5 * abs(math.sin(t * 9)) * arc},
        "purr": lambda t, side, arc: {"shut": True, "rot": .08 * math.sin(t * 4) * arc, "sq": .14 * arc + .03 * math.sin(t * 40)},
        "gidik": lambda t, side, arc: {"rot": .11 * math.sin(t * 22) * arc, "bob": -2.5 * abs(math.sin(t * 11)) * arc, "arms": (-1.1 + .7 * math.sin(t * 19), -1.1 - .7 * math.sin(t * 19))},
        "ayak": lambda t, side, arc: {"foot": 1.7 * arc, "rot": -.09 * arc, "look": (.7, .8)},
        "karin": lambda t, side, arc: {"up": True, "sq": .18, "bob": P * .65, "rot": .04 * math.sin(t * 3), "arms": (-.5 + .3 * math.sin(t * 3), -.5 - .3 * math.sin(t * 3))},
        "rub": lambda t, side, arc: {"shut": True, "sq": .12 * arc, "rot": .05 * math.sin(t * 6) * arc, "arms": (-1.8 + .55 * math.sin(t * 14), -1.8 - .55 * math.sin(t * 14))},
        "snoop": lambda t, side, arc: {"rot": side * (.24 * arc if t % 1.7 < 1.2 else .05), "look": (side * .9, -.5), "arms": (-.7, 0.0) if side < 0 else (0.0, -.7)},
        "nod": lambda t, side, arc: {"bob": 4 * abs(math.sin(t * 7)) * arc, "look": (0, .4)},
        "clap": lambda t, side, arc: {"arms": (-1.6 * abs(math.sin(t * 13)),) * 2, "bob": -2 * abs(math.sin(t * 6.5))},
        "shrug": lambda t, side, arc: {"arms": (-1.5 * arc, -1.5 * arc), "rot": side * .07 * arc, "look": (side * .6, -.4)},
        "shake": lambda t, side, arc: {"rot": .13 * math.sin(t * 20) * arc, "shut": True},
        "wiggle": lambda t, side, arc: {"rot": .1 * math.sin(t * 9) * arc, "foot": .7 * max(0.0, math.sin(t * 9))},
        "Meraklı": lambda t, side, arc: {"look": (.9, .5), "rot": .1 * arc, "arms": (0.0, -.6 * arc)},
        "Çalışkan": lambda t, side, arc: {"look": (.6, .6), "arms": (0.0, .3 * math.sin(t * 14))},
        "Oyuncu": lambda t, side, arc: {"look": (.7, -.8 * abs(math.sin(t * 4.2))), "arms": (0.0, -1.2 * abs(math.cos(t * 4.2)))},
        "Sakin": lambda t, side, arc: {"shut": t % 1.8 > .9, "arms": (0.0, -1.0 * arc)},
        "Cesur": lambda t, side, arc: {"arms": (-2.6 * arc, -2.6 * arc), "sq": -.2 * arc},
        "Şefkatli": lambda t, side, arc: {"shut": True, "arms": (-.6 * arc, -.6 * arc), "rot": .05 * math.sin(t * 4)},
    }
    V6_TREE_LINES = ("Ağacımız geldi, mis gibi.", "Kırmızı toplar tamam.", "Biraz da altın rengi.", "Şerit sarıyorum.",
                     "Işıklar yanıyor!", "Hediyeleri dizdim. Bakmak yok!", "Ve yıldız!")
    V6_SEASONS = {
        "ilkbahar": ("Toprak uyandı, ekim vakti!", "Tohumlar yerinde, biraz su.", "Bak, filiz verdi bile!"),
        "yaz": ("Çok sıcak, dondurma şart.", "Külah eriyor, çabuk!", "Burnuma damladı."),
        "sonbahar": ("Yaprakları topluyorum.", "Kocaman bir yığın oldu…", "Atladım!"),
        "kış": ("Sıcak çikolata yaptım.", "Bir marşmelov, bir tane daha.", "İçim ısındı."),
    }
    # code: (name, speed, when, lines for the 1st / 2nd / later visits)
    V6_GUESTS = {
        "posta": ("Postacı kuş", 120, "gündüz", ("Mektup var! İmza lütfen.", "Yine ben! Bu sefer kartpostal.", "Sana özel, elden teslim.")),
        "salyangoz": ("Salyangoz", 24, "", ("Pardon, deniz ne tarafta?", "Hâlâ yoldayım. Acelem yok.", "Denizi buldum! Selam söylemeye döndüm.")),
        "gezgin": ("Gezgin robot", 62, "", ("Bip. Dünya turundayım.", "Bip! Seni haritama işaretlemiştim.", "Bip bip! En sevdiğim durak burası.")),
        "ordek": ("Ördek ailesi", 46, "gündüz", ("Vak! Sırayı bozmayın çocuklar.", "Vak! Ufaklıklar seni özlemiş.", "Vak! Bak, artık yüzebiliyorlar.")),
        "penguen": ("Penguen", 52, "kış", ("Burası az serinmiş, sevdim.", "Geri geldim, balık getirdim.", "Seneye yine gelirim!")),
        "ates": ("Ateş böcekleri", 58, "gece", ("…parıl parıl…", "…yine karanlık, yine biz…", "…senin için dans ediyoruz…")),
    }
    V6_HELLO = (("Aa, bir misafir!", "Hoş geldin! Yolun açık olsun."), ("Seni hatırlıyorum!", "Yine beklerim."),
                ("Eski dostum gelmiş!", "Kendi evin gibi, biliyorsun."))

    def v6_init(self):
        self.v6_fell = self.v6_fell_next = self.v6_moved_next = self.v6_perch_until = self.v6_second = 0.0
        self.v6_window_next = self.t + random.uniform(15, 40)
        self.v6_seat = None
        self.v6_corner = False
        self.v6_cast = "bot"
        self.v6_later = []
        self.v6_waiting = None
        self.v6_wait_next = 0.0
        self.v6_doze_until = 0.0
        self.v6_guest = None
        self.v6_guest_next = self.t + random.uniform(420, 900)
        self.v6_tree_next = self.t + random.uniform(60, 150)
        self.v6_windows = {}  # name -> [window, canvas, geometry, visible]
        o = self.options
        num = lambda v: type(v) in (int, float) and math.isfinite(v)
        if o["v6_nature"] not in self.V6_NATURE:
            o["v6_nature"] = ""
        o["v6_guests"] = {k: min(999, v) for k, v in o["v6_guests"].items() if k in self.V6_GUESTS and type(v) is int and v > 0}
        o["v6_rel"] = {k: float(clamp(o["v6_rel"][k], -100, 100)) if num(o["v6_rel"].get(k)) else 0.0 for k in ("bot", "cat")}
        g = o["v6_grudge"]
        if not (g.get("who") in ("bot", "cat") and num(g.get("t")) and isinstance(g.get("why"), str) and isinstance(g.get("d"), str)):
            o["v6_grudge"] = {}
        row = o["v6_hours"]
        if not (isinstance(row.get("h"), list) and len(row["h"]) == 24 and all(num(x) and 0 <= x <= 11 for x in row["h"])
                and isinstance(row.get("seen"), list) and isinstance(row.get("d"), str) and type(row.get("n")) is int and row["n"] >= 0):
            o["v6_hours"] = {"h": [0.0] * 24, "seen": [], "d": "", "n": 0}
        tree = o["v6_tree"]
        if not (type(tree.get("y")) is int and type(tree.get("n")) is int and 0 <= tree["n"] <= 7 and isinstance(tree.get("d"), str)):
            o["v6_tree"] = {}

    def v6_say_later(self, text, wait=0.0):
        self.v6_later = (self.v6_later + [(self.t + wait, text)])[-3:]

    # ---- windows are places: sit on the edge, look over it, complain when it goes away
    def v6_pick(self):
        o = self.options
        if self.perch:
            if self.v6_seat != self.perch:
                self.v6_seat, self.v6_perch_until = self.perch, self.t + random.uniform(80, 150)
                self.v6_corner = False
            if self.v6_corner:
                self.v6_corner = False
                self.state, self.timer = "idle", 5.0
                self.v5_do_gesture("lean")
                self.v5_side = self.dir
                return True
            if self.t >= self.v6_perch_until:
                self.v6_seat = None
                self.v6_window_next = self.t + random.uniform(100, 190)
                self.v13_descend()
                return True
            if self.v13_pick():
                return True
            if random.random() < .4:  # the view is good for quiet things
                self.start_act(self.v7_high_act())
                return True
            choice = random.random()
            if choice < .55:
                self.state, self.timer = "sit", 9.5
                self.v5_do_gesture("dangle" if choice < .42 or self.t < self.v6_perch_until - 40 else "doze")
            elif self.xmax - self.xmin > 60:
                self.dir = 1 if self.x > (self.xmin + self.xmax) / 2 else -1
                edge = self.xmax if self.dir > 0 else self.xmin
                self.speed = 55
                self.state, self.timer = "walk", max(.1, abs(edge - self.x) / 55)
                self.v6_corner = True
            else:
                self.timer = 3.0
            return True
        waiting = o["life_enabled"] and o["ag_scenes_auto"] and self.t >= self.v5_project_next  # work first, then up again
        if o["ledges"] and self.t >= self.v6_window_next and self.t > self.last_walk and self.on_ground() and not waiting:
            self.v6_window_next = self.t + random.uniform(100, 190)
            if self.visit(False):
                self.cl_grow("Cesur", .1)
                return True
        if self.v6_tree_due() and self.t >= self.v6_tree_next and o["ag_scenes_auto"]:
            started = self.v3_play("v6_tree")
            self.v6_tree_next = self.t + (3600 if started else 20)
            return started
        return False

    def v6_window_step(self):
        if self.perch and self.state != "visit":
            seat = (self.perch, round(self.ground), round(self.xmin))
            old = getattr(self, "v6_seat_at", None)
            self.v6_seat_at = seat
            if old and old[0] == seat[0] and abs(old[1] - seat[1]) + abs(old[2] - seat[2]) > 8:
                self.squish = max(self.squish, .5)
                if self.t >= self.v6_moved_next:
                    self.v6_moved_next = self.t + 60
                    self.say("!", 1.2, True)
                    self.tell(random.choice(("Hop! Yer oynuyor!", "Deprem mi oluyor?", "Sıkı tutundum, devam et.")), 2.2)
        else:
            self.v6_seat_at = None
        if self.v6_fell and self.on_ground() and self.state in ("land", "idle") and not self.perch:
            soon = self.t - self.v6_fell < 6
            self.v6_fell = 0.0
            if soon and self.t >= self.v6_fell_next and self.caption_end <= self.t:
                self.v6_fell_next = self.t + 240
                self.tell(random.choice(("Orada oturuyordum ama…", "Haber verseydin keşke.", "Manzaram gitti.")), 2.4)

    # ---- how the three get along; a quarrel today is still felt tomorrow
    def v6_who(self):
        """The friend Clawd is upset with, or an empty string."""
        who = self.options["v6_grudge"].get("who", "")
        return who if who == "bot" and self.options["buddy_enabled"] or who == "cat" and self.options["pet_cat"] else ""

    def v6_name(self, who):
        return "Mini Codex" if who == "bot" else self.options["pet_cat"] or "Kedi"

    def v6_feel(self, who, amount):
        rel = self.options["v6_rel"]
        rel[who] = clamp(rel[who] + amount, -100.0, 100.0)

    def v6_hurt(self, who, why, amount):
        self.v6_feel(who, -amount)
        self.options["v6_grudge"] = {"who": who, "why": why, "t": time.time(), "d": self.cl_today()}

    def v6_ready_to_forgive(self):
        g = self.options["v6_grudge"]
        wait = 2.0 if self.options["v6_rel"][g["who"]] > 0 else 4.0  # good friends forgive sooner
        return not 0 <= time.time() - g["t"] < wait * 3600

    def v6_pool(self):
        o, today = self.options, self.cl_today()
        if self.v6_who():
            return ["v6_makeup"] * 9 if self.v6_ready_to_forgive() else ["v6_sulk"] * 2
        pool = ["v6_season"] * 2 if o["v6_season_day"] != today else []
        try:
            calm = (date.fromisoformat(today) - date.fromisoformat(o["v6_trouble"])).days
        except ValueError:
            calm = 9
        if not 0 <= calm < 3:  # quarrels are only worth something when they are rare
            if o["pet_cat"] and o["v5_project"].get("n", 0) >= 1:
                pool += ["v6_knock"] * 2
            if o["buddy_enabled"]:
                pool.append("v6_prank")
        return pool

    def v6_after(self, scene, manual, completed):
        self.v6_settle(scene, manual, completed)
        self.v7_after(scene, manual, completed)

    def v6_settle(self, scene, manual, completed):
        o = self.options
        if scene == "v6_tree" and completed and self.v6_tree_due():
            tree, today = self.v6_tree_row(), self.cl_today()
            tree.update(n=tree["n"] + 1, c=(tree.get("c", 0) if tree["d"] == today else 0) + 1, d=today)
        elif scene == "v6_makeup" and completed and self.v6_who():
            who = self.v6_who()
            o["v6_grudge"] = {}
            self.v6_feel(who, 18)
            self.cl_grow("Şefkatli", .2)
            self.cl_remember(f"{self.v6_name(who)} ile barıştık")
        if manual or not completed:
            return
        if scene == "v6_season":
            o["v6_season_day"] = self.cl_today()
        elif scene == "v6_knock" and o["pet_cat"]:
            o["v6_trouble"] = self.cl_today()
            self.v6_hurt("cat", "projemi devirdi", 20)
            if o["buddy_enabled"]:
                self.v6_feel("bot", 10)
            self.cl_remember(f"{o['pet_cat']} projemi devirdi, toparladık")
        elif scene == "v6_prank" and o["buddy_enabled"]:
            o["v6_trouble"] = self.cl_today()
            if self.v6_prank_hurts():
                self.v6_hurt("bot", "beni korkuttu", 14)
            else:
                self.v6_feel("bot", 6)
        elif scene in self.V4_STORIES and not scene.startswith("v6_"):
            for who, there in (("bot", o["buddy_enabled"]), ("cat", o["pet_cat"] and scene in self.V4_CAT_SCENES)):
                if there:
                    self.v6_feel(who, 3)

    def v6_prank_hurts(self):
        return self.options["v6_rel"]["bot"] < 12  # a joke between good friends stays a joke

    def v6_says(self, key):
        who = getattr(self, "v6_cast", "bot")
        name, why = self.v6_name(who), self.options["v6_grudge"].get("why", "")
        if key.startswith("mevsim"):
            return self.V6_SEASONS[self.v6_season()][int(key[-1])]
        if key == "süs":
            return self.V6_TREE_LINES[min(6, self.v6_tree_row()["n"])]
        if key == "kırıldı":
            return "Oldu. Ama sana kırgınım {cat}." if self.options["pet_cat"] else "Oldu. Eskisinden sağlam."
        if key == "şaka":
            return "Hiç komik değildi. Küstüm." if self.options["buddy_enabled"] and self.v6_prank_hurts() else "Tamam… biraz komikti."
        if key == "küs":
            return f"{name} {why}. Konuşmuyorum." if why else f"Bugün {name} ile konuşmuyorum."
        if key == "gelen":
            return f"{name} bana doğru mu geliyor?"
        return "Mini Codex çiçek getirmiş: “Özür dilerim. Bip.”" if who == "bot" else f"{name} en sevdiği balığı bana getirmiş."

    # ---- nature grows out of what he does
    def v6_nature(self):
        traits, name, now = self.options["cl_traits"], self.cl_trait_top(), self.options["v6_nature"]
        if not name or traits[name] < 5:
            return ""
        return now if now in self.V6_NATURE and traits[name] - traits.get(now, 0) < 4 else name  # nobody changes overnight

    def v6_pace(self):
        return {"Sakin": .8, "Oyuncu": 1.2, "Cesur": 1.1}.get(self.v6_nature(), 1.0) * self.v10_pace()

    def v6_learn(self, act):
        self.v7_learn(act)
        if act in self.V6_TEACHES:
            self.cl_grow(self.V6_TEACHES[act], .03)

    def v6_gestures(self):
        nature = self.v6_nature()
        out = ([nature] * 2 if nature else []) + ["nod", "wiggle" if self.options["joy"] > 50 else "shrug"]
        if self.t < self.v7_upset_until:
            out += ["huff"] * 3
        if self.v6_who():
            out += ["huff"] * 2
        if self.t < self.v6_doze_until:
            out += ["doze"] * 6 + ["yawn"] * 2
        return out

    def v6_status(self):
        o, nature = self.options, self.v6_nature()
        out = [self.v7_habit_line(), f"Huyu: {self.V6_NATURE[nature][0]} ({self.cl_trait_word(o['cl_traits'][nature])})" if nature else "Huyu: daha yeni şekilleniyor"]
        out += self.v12_status() + self.v15_status()
        for who, there in (("bot", o["buddy_enabled"]), ("cat", o["pet_cat"])):
            if there:
                v = o["v6_rel"][who]
                word = f"kırgın, {o['v6_grudge']['why']}" if self.v6_who() == who else "çok iyi" if v >= 40 else "iyi" if v >= 12 else "biraz soğuk" if v <= -20 else "sakin"
                out.append(f"{self.v6_name(who)} ile arası: {word}")
        if o["v6_guests"]:
            out.append("Misafir defteri: " + ", ".join(f"{self.V6_GUESTS[k][0]} ×{n}" for k, n in o["v6_guests"].items()))
        return out

    # ---- knowing the user: only which hours the PC is in use, kept as 24 numbers
    def v6_usual(self, hour):
        row = self.options["v6_hours"]
        return row["n"] >= 4 and row["h"][hour] >= .5 * (1 - .9 ** row["n"]) / .1

    def v6_presence(self, now, idle):
        o, local = self.options, time.localtime(now)
        row, hour, today = o["v6_hours"], local.tm_hour, time.strftime("%Y-%m-%d", local)
        if idle < 60:
            if row["d"] != today:
                usual = [h for h in range(5, 24) if self.v6_usual(h)]
                if usual and 5 <= hour <= usual[0] - 2:
                    self.v6_say_later("Bugün erkencisin.", 8)
                row.update(h=[x * .9 for x in row["h"]], seen=[], d=today, n=min(9999, row["n"] + 1))
                self.v6_new_day(today)
                self.v8_new_day(today)
                if usual and usual[0] + 2 <= hour < 23:
                    self.v6_say_later("Geç kaldın, kapıda bekledim seni.", 8)
            if hour not in row["seen"]:
                row["seen"].append(hour)
                row["h"][hour] = min(10.0, row["h"][hour] + 1)
            if hour < 5 and row["n"] >= 4 and not self.v6_usual(hour) and o["v6_night"] != today:
                o["v6_night"] = today
                self.v6_doze_until = self.t + 2400
                self.v6_say_later("Bu saatte genelde uyurduk… Yanındayım ama.", 3)
        if self.v6_waiting is not None and idle < 5:
            away, self.v6_waiting = now - self.v6_waiting, None
            if away >= 900:
                self.v6_say_later("Seni kapıda beklerken uyuyakalmışım.", 4)
        elif (self.v6_waiting is None and 55 <= idle < 80 and self.t >= self.v6_wait_next and self.v6_usual(hour)
              and self.on_ground() and not self.perch
              and self.state in ("idle", "sit", "walk") and not self.total_on_stage() and not self.extras_focus):
            self.v6_waiting, self.v6_wait_next = now - idle, self.t + 5400
            left, _, right, _ = self.area
            door = (self.house_position[0] - 30) if o["house_enabled"] and self.house_position and not self.v9_away else left + 130 if o["v3_house_side"] == "left" else right - 130
            gap = clamp(door - CX, self.xmin, self.xmax) - self.x
            self.state, self.act, self.chasing = "walk", None, False
            self.dir, self.speed, self.timer = (1 if gap >= 0 else -1), 95, min(20.0, abs(gap) / 95)

    def v6_new_day(self, today):
        rel, g = self.options["v6_rel"], self.options["v6_grudge"]
        self.v6_tree_next = self.t + random.uniform(60, 150)
        for who in rel:
            rel[who] = round(rel[who] * .93, 2)
        if self.v6_who() and g["d"] != today:
            self.v6_say_later(f"{self.v6_name(g['who'])} geçen gün {g['why']}. Hâlâ biraz kırgınım.", 25)
        nature = self.v6_nature()
        if nature and nature != self.options["v6_nature"]:
            self.options["v6_nature"] = nature
            word = self.V6_NATURE[nature][0]
            self.v6_say_later(f"Düşündüm de, ben galiba {word} biriyim.", 60)
            self.cl_remember(f"{word} biri olduğumu fark ettim")

    # ---- seasons and special days
    def v6_season(self, month=None):
        month = month or time.localtime(time.time()).tm_mon
        return ("kış", "ilkbahar", "yaz", "sonbahar")[month % 12 // 3]

    def v6_tree_time(self):
        d = time.localtime(time.time())
        return (d.tm_mon == 12 and d.tm_mday >= 15) or (d.tm_mon == 1 and d.tm_mday <= 6)

    def v6_tree_row(self):
        d = time.localtime(time.time())
        year = d.tm_year - (d.tm_mon == 1)
        if self.options["v6_tree"].get("y") != year:
            self.options["v6_tree"] = {"y": year, "n": 0, "d": "", "c": 0}
        return self.options["v6_tree"]

    def v6_tree_due(self):
        if not self.v6_tree_time():
            return False
        row = self.v6_tree_row()
        d = time.localtime(time.time())
        behind = d.tm_mon == 1 or row["n"] < d.tm_mday - 24
        done = row.get("c", 0) if row["d"] == self.cl_today() else 0
        return row["n"] < 7 and done < (2 if behind else 1)

    def v6_special(self, now, idle):
        d, o = time.localtime(now), self.options
        if idle >= 60 or not o["ag_scenes_auto"]:
            return
        if (d.tm_mon, d.tm_mday) == (1, 1) and o["v6_ny"] != d.tm_year and self.ag_can_start_auto():
            if self.v3_play("v6_newyear"):
                o["v6_ny"] = d.tm_year
        if self.ag_weather_kind() == "snow" and self.ag_can_start_auto():
            try:
                fresh = (date.fromisoformat(self.cl_today()) - date.fromisoformat(o["v6_snow"])).days > 60
            except ValueError:
                fresh = True
            if fresh and self.v3_play("v4_snowman"):
                self.tell("İlk kar! Koş, dışarı!", 3.0)
            if not fresh or self.v3_scene:
                o["v6_snow"] = self.cl_today()

    # ---- one step for all of it
    def v6_step(self, dt):
        self.v6_window_step()
        self.v6_guest_step(dt)
        if self.t < self.v6_second:
            return
        self.v6_second = self.t + 1.0
        now, idle = time.time(), idle_seconds()
        if self.options["v3_learn_enabled"]:
            self.v6_presence(now, idle)
        self.v6_special(now, idle)
        if (self.v6_later and self.t >= self.v6_later[0][0] and self.caption_end <= self.t and idle < 60
                and self.state in ("idle", "sit", "walk") and not self.extras_focus and not self.total_on_stage()):
            self.v7_tell(self.v6_later.pop(0)[1], 4.0)

    # ---- small helper windows
    def v6_open(self, name, width, height):
        row = self.v6_windows.get(name)
        if row is None:
            win = tk.Toplevel(self.root)
            win.withdraw()
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.attributes("-transparentcolor", TRANS)
            canvas = tk.Canvas(win, width=width, height=height, bg=TRANS, highlightthickness=0)
            canvas.pack()
            canvas.bind("<Button-3>", self.popup)
            win.update_idletasks()
            hwnd = user32.GetParent(win.winfo_id())
            if hwnd:
                user32.SetWindowLongW(hwnd, -20, user32.GetWindowLongW(hwnd, -20) | 0x08000000)
            row = self.v6_windows[name] = [win, canvas, None, False]
        return row

    def v6_put(self, row, x, y):
        if row[2] != (x, y):
            row[2] = (x, y)
            row[0].geometry(f"{x:+d}{y:+d}")
        if not row[3]:
            row[0].deiconify()
            row[3] = True

    def v6_window_hide(self, name):
        row = self.v6_windows.get(name)
        if row and row[3]:
            row[0].withdraw()
            row[3] = False

    def v6_hide(self):
        self.v6_window_hide("guest")
        self.v6_window_hide("not")
        self.v6_window_hide("tabela")
        self.v6_window_hide("kamp")
        self.v6_window_hide("ucak")
        self.v6_window_hide("esya")
        self.v6_window_hide("kedi_kov")
        self.v6_window_hide("hediye")

    def v6_close(self):
        self.v6_guest = None
        for row in self.v6_windows.values():
            row[0].destroy()
        self.v6_windows = {}

    def v6_draw_tree(self, px, n, t):
        """n of 7 steps done; units, ground = 0."""
        px(-.6, -1.6, 1.2, 1.6, "#835951")
        for y, w in ((-4.2, 8.0), (-6.6, 6.2), (-8.8, 4.2), (-10.4, 2.0)):
            px(-w / 2, y, w, 2.8, "#3f7d4e")
            px(-w / 2, y + 2.3, w, .5, "#2f6440")
        if n > 1:
            for x, y in ((-3, -2.6), (1.6, -3.2), (-1.2, -5.2), (1.4, -7.4)):
                px(x, y, .9, .9, "#e04858")
        if n > 2:
            for x, y in ((-.7, -2.5), (2.8, -2.4), (.9, -5.6), (-1.6, -7.6)):
                px(x, y, .9, .9, "#ffcf4d")
        if n > 3:
            for i in range(6):
                px(-3.4 + i * 1.15, -3.7 + i * .2, 1.0, .4, "#fff6e6")
                px(-2.4 + i * .8, -6.2 + i * .2, .8, .4, "#fff6e6")
        if n > 4:
            for i, (x, y) in enumerate(((-3.6, -1.9), (.4, -3.9), (2.0, -5.0), (-2.2, -4.4), (-.4, -8.4), (.6, -9.6))):
                px(x, y, .6, .6, ("#fff3a6", "#9ef8ff", "#ff9fc0")[(i + int(t * 2)) % 3])
        if n > 5:
            for x, w, h, color, tape in ((-4.6, 2.0, 1.6, "#7794dc", "#fff6e6"), (2.2, 2.4, 2.0, "#e85d75", "#ffe066"), (-2.4, 1.4, 1.1, "#ffcf4d", "#e04858")):
                px(x, -h, w, h, color)
                px(x + w / 2 - .2, -h, .4, h, tape)
        if n > 6:
            px(-.5, -12.4, 1.0, 2.2, "#ffe066")
            px(-1.1, -11.8, 2.2, 1.0, "#ffe066")

    # ---- guests walk in, talk, go; some come back
    def v6_guest_pool(self):
        d = time.localtime(time.time())
        night = d.tm_hour >= 20 or d.tm_hour < 6
        ok = {"": True, "gündüz": not night, "gece": night, "kış": self.v6_season(d.tm_mon) == "kış"}
        return [k for k, row in self.V6_GUESTS.items() if ok[row[2]]]

    def v6_guest_start(self, manual=False, code=None):
        busy = self.v6_guest or self.v5_bot or self.hidden or self.house_fullscreen or self.extras_focus or self.state in ("held", "sleep")
        if busy or not self.on_ground() or self.perch or self.total_on_stage() or self.buddy_scene:
            if manual:
                self.tell("Şimdi misafir ağırlayamam.", 2.4)
            return False
        left, _, right, bottom = self.ag_active_monitor_area(self.x + CX, self.y + BODY_Y)
        me = self.x + CX
        side = 1 if self.options["v3_house_side"] == "left" else -1  # from the side without the house
        code = code or random.choice(self.v6_guest_pool())
        start = right + 60 if side > 0 else left - 60
        stop = clamp(me + side * 130, left + 80, right - 80)
        if self.V6_GUESTS[code][1] < 40:
            start = clamp(me + side * 420, left - 60, right + 60)
        visits = self.options["v6_guests"].get(code, 0)
        if not manual:
            self.v7_happened("misafir")
        self.v6_guest = {"code": code, "x": float(start), "from": float(start), "to": float(stop), "y": bottom, "phase": "in",
                         "t": 0.0, "n": min(2, visits), "say": "", "frame": 0.0, "dir": 1 if stop > start else -1, "manual": manual}
        return True

    def v6_guest_end(self):
        self.v6_guest = None
        self.v6_guest_next = self.t + random.uniform(900, 1800)
        self.v6_window_hide("guest")

    def v6_guest_step(self, dt):
        g = self.v6_guest
        if not g:
            if self.t >= self.v6_guest_next:
                self.v6_guest_next = self.t + 15
                if self.options["v6_guests_on"] and self.options["life_enabled"] and self.ag_can_start_auto():
                    self.v6_guest_start()
            return
        if self.hidden or self.house_fullscreen or self.extras_focus or self.v3_scene or self.ag_scene or self.world_scene:
            self.v6_guest_end()
            return
        g["t"] += dt
        name, speed, _, lines = self.V6_GUESTS[g["code"]]
        if g["phase"] == "talk":
            self.near_t = 0
            if g["t"] >= 3.4 and g["say"]:
                g["say"] = ""
                if self.state in ("idle", "sit", "walk"):
                    self.tell(self.V6_HELLO[g["n"]][1], 2.6)
                    self.happy = 1.4
            if g["t"] >= 7:
                g.update(phase="out", t=0.0, dir=-g["dir"])
        else:
            goal = g["to"] if g["phase"] == "in" else g["from"]
            gap = goal - g["x"]
            g["x"] += clamp(gap, -speed * dt, speed * dt)
            if abs(gap) < 2 or g["t"] > 22:
                if g["phase"] == "out":
                    self.v6_guest_end()
                    return
                g.update(phase="talk", t=0.0, say=lines[g["n"]])
                if not g["manual"]:
                    count = self.options["v6_guests"].get(g["code"], 0) + 1
                    self.options["v6_guests"][g["code"]] = min(999, count)
                    if count in (1, 3):
                        self.cl_remember(f"{name} ilk kez uğradı" if count == 1 else f"{name} artık eski dostumuz")
                if self.state in ("idle", "sit", "walk") and self.on_ground():
                    self.state, self.act, self.timer = "idle", None, 8.0
                    self.wave = 1.6
                    self.tell(self.V6_HELLO[g["n"]][0], 2.4)
        if self.live:
            row = self.v6_open("guest", 200, 96)
            if self.t >= g["frame"]:
                g["frame"] = self.t + .07
                self.v6_put(row, int(g["x"]) - 100, int(g["y"]) - 96)
                self.v6_guest_draw(row[1], g)

    def v6_guest_draw(self, c, g):
        c.delete("all")
        u, d, t, code = 3, g["dir"], g["t"], g["code"]
        moving = g["phase"] != "talk"

        def px(x, y, w, h, color, ox=100):  # units, ground = 0, drawn facing right
            x0 = ox + x * u if d > 0 else ox - (x + w) * u
            c.create_rectangle(round(x0), round(96 + y * u), round(x0 + w * u), round(96 + (y + h) * u), fill=color, width=0)

        step = int(t * 8) % 2 if moving else 0
        if code == "posta":
            hop = abs(math.sin(t * 7)) * 5 if moving else 0
            wing = -2.4 if moving and step else 0
            px(-3, -6 - hop, 6, 4, "#64a8db"); px(1.5, -8.4 - hop, 3.4, 3.4, "#7dbbe8"); px(4.9, -7.2 - hop, 1.4, .9, "#f4b400")
            px(3.2, -7.6 - hop, .7, .7, INK); px(1.2, -9.4 - hop, 4, 1.1, "#3f5f9c"); px(-2.4, -5.6 + wing - hop, 3.4, 2, "#4b8dc0")
            px(-4.6, -5.4 - hop, 1.8, 1.2, "#4b8dc0"); px(-1, -2 - hop, .7, 2, "#f4b400"); px(1, -2 - hop, .7, 2, "#f4b400")
            px(-3.2, -3.6 - hop, 3, 2.2, "#c98a5b")
            if not moving:
                px(6.6, -5.2, 3.4, 2.4, "#fffdf6"); px(8, -4.4, .8, .8, "#e04858")
        elif code == "salyangoz":
            squeeze = .8 * math.sin(t * 3) if moving else 0
            px(-5 - squeeze, -1.4, 11 + squeeze, 1.4, "#d9b98a"); px(4.6, -3.6, 1.8, 2.6, "#d9b98a")
            px(4.8, -5.4, .5, 2, "#d9b98a"); px(6, -5.2, .5, 1.8, "#d9b98a"); px(4.6, -6, .9, .9, INK); px(5.9, -5.8, .9, .9, INK)
            px(-3.4, -6, 6.4, 4.8, "#b5714e"); px(-2.4, -7, 4.4, 1.2, "#b5714e"); px(-1.8, -4.8, 3.2, 2.6, "#d9976c"); px(-.8, -4, 1.2, 1.2, "#8b5038")
            px(-1.2, -8.6, 2.4, 1.6, "#e04858")
        elif code == "gezgin":
            tilt = .3 * math.sin(t * 9) if moving else 0
            px(-2, -4.2, 4.2, 4.2, "#30344c"); px(-1, -3.2, 2.2, 2.2, "#9ca9bc")
            px(-2.6, -9.2 + tilt, 5.6, 5, "#f0a35e"); px(-1.4, -13 + tilt, 5, 3.8, "#ffd08f"); px(-.6, -12 + tilt, 3.6, 1.8, "#30344c")
            px(.2, -11.6 + tilt, .8, .9, "#9effc2"); px(1.8, -11.6 + tilt, .8, .9, "#9effc2"); px(-4.8, -9 + tilt, 2.2, 4.4, "#8a5a3c")
            px(-4.8, -10 + tilt, 2.2, 1, "#5fa86c"); px(.8, -14.6 + tilt, .4, 1.6, "#596473"); px(.4, -15.2 + tilt, 1.2, .8, "#ff5c5c")
            px(3, -8.4 + (-3 * abs(math.sin(t * 6)) if not moving else 0), 1.6, 1.2, "#ffd08f")
        elif code == "ordek":
            for ox, k, color in ((108, 1.0, "#fffdf6"), (108 - d * 26, .55, "#ffe066"), (108 - d * 42, .55, "#ffe066")):
                bob = .5 * (int(t * 6 + ox) % 2) if moving else 0
                px(-3 * k, (-5 * k) - bob, 6 * k, 3.4 * k, color, ox); px(1.6 * k, (-8.4 * k) - bob, 3 * k, 4 * k, color, ox)
                px(4.4 * k, (-6.8 * k) - bob, 1.8 * k, .9 * k, "#ff9f43", ox); px(3 * k, (-7.4 * k) - bob, .7 * k, .7 * k, INK, ox)
                px(-1 * k, -1.7 * k, .8 * k, 1.7 * k, "#ff9f43", ox); px(1 * k, -1.7 * k, .8 * k, 1.7 * k, "#ff9f43", ox)
        elif code == "penguen":
            sway = .5 if step else -.5
            sway = sway if moving else 0
            px(-3 + sway, -11, 6, 10, "#30344c"); px(-1.6 + sway, -8, 4.4, 6.6, "#fffdf6"); px(-.6 + sway, -10, .8, .9, "#ffffff"); px(1.4 + sway, -10, .8, .9, "#ffffff")
            px(-.4 + sway, -9.8, .5, .6, INK); px(1.7 + sway, -9.8, .5, .6, INK); px(2.6 + sway, -9, 1.8, .9, "#ff9f43")
            px(-4 + sway, -8 - (2 * abs(math.sin(t * 6)) if not moving else 0), 1.2, 4.4, "#30344c"); px(-2, -1, 2, 1, "#ff9f43"); px(1, -1, 2, 1, "#ff9f43")
            px(-3 + sway, -7.4, 6.2, 1.2, "#e04858")
        else:
            for i in range(7):
                a = t * (1.1 + i * .13) + i * .9
                glow = (math.sin(t * 5 + i * 1.7) + 1) / 2
                x, y = math.sin(a) * (9 + i), -9 + math.cos(a * 1.3) * 6
                if glow > .25:
                    px(x - .5, y - .5, 1.9, 1.9, "#d8c94a")
                px(x, y, .9, .9, "#fff7a8")
        if g["say"]:
            text = c.create_text(100, 12, text=g["say"], width=188, justify="center", font=("Segoe UI", -11, "bold"), fill="#3A2921")
            l, top, r, b = c.bbox(text)
            if top < 2:
                c.move(text, 0, 2 - top); l, top, r, b = c.bbox(text)
            c.tag_lower(c.create_rectangle(l - 5, top - 2, r + 5, b + 2, fill="#FFF7E9", outline="#D99979"), text)

    # ---- props for the new gestures
    def v6_left(self):
        return bool(self.buddy_box and sum(self.buddy_box[::2]) / 2 > CX)

    def v6_front(self):
        name, t, b = self.v5_gesture, self.v5_gesture_t, self.block
        if name in self.V6_NATURE and self.v6_left():
            def b(x, y, w, h, color):
                self.block(-x - w, y, w, h, color)
        if name == "doze":
            for i in range(2):
                rise = (t * 1.6 + i * 1.5) % 3
                self.c.create_text(*self.tf((6.2 + rise) * P, (-4 - rise * 1.6) * P), text="z", fill="#b9c6ff", font=("Segoe UI", 9 + i * 2, "bold"))
        elif name == "huff":
            for i in range(3):
                b(self.v5_side * (6 + i * 1.1) - .4, -4.4 - i * .5 - t % .6, .8, .8, "#cfc6bb")
        elif name == "Meraklı":
            b(8.2, 2.0, .7, 2.0, "#8a5a3c")
            b(7.0, -1.4, 3.2, 3.2, "#c9a24d")
            b(7.5, -.9, 2.2, 2.2, "#cfeef7")
        elif name == "Çalışkan":
            b(7.0, -1.2, 4.0, 4.6, "#a56a44")
            b(7.4, -.7, 3.2, 3.8, "#fffdf6")
            for i in range(3):
                b(7.7, -.2 + i, .6, .5, "#5fa86c" if t > .7 + i * .7 else "#d9d2c6")
                b(8.6, -.1 + i, 1.7, .3, "#9c938a")
        elif name == "Oyuncu":
            y = -1.0 - 5.5 * abs(math.sin(t * 4.2))
            b(7.4, y, 1.8, 1.8, "#e04858")
            b(7.4, y + .6, 1.8, .6, "#fff6e6")
        elif name == "Sakin":
            b(6.8, -.9, 2.2, 2.0, "#fff6e6")
            b(9.0, -.5, .7, 1.0, "#fff6e6")
            b(7.5, -2.4 - (t * 1.5) % 1.2, .4, .9, "#f2efea")
        elif name == "Cesur":
            b(-7.4, -3.4, 1.4, .5, "#ffe066"); b(6.0, -3.4, 1.4, .5, "#ffe066"); b(-.3, -6.6, .6, 1.4, "#ffe066")
        elif name == "Şefkatli":
            y = -5.2 - t * 1.2
            for x, dy, w in ((-1.6, 0, 1.4), (.2, 0, 1.4), (-1.8, .7, 3.6), (-1.2, 1.5, 2.4), (-.5, 2.2, 1.0)):
                b(x, y + dy, w, .9, "#f0718d")

    # ---- the seven new stories
    def v6_scene(self, sc, phase, age, unit, buddy, cat):
        b, c, bx, by = self.block, self.c, self._bx, self._by
        who = getattr(self, "v6_cast", "bot")

        def bot(x, y=3.4, **kw):
            if buddy:
                self.ag_draw_buddy(bx + x * P, by + y * P, unit, **kw)

        def kitty(x, y=3.7, **kw):
            if cat:
                self.ag_draw_mini_cat(bx + x * P, by + y * P, unit * 1.2, **kw)

        if sc == "v6_knock":
            row = self.options["v5_project"]
            code, n = (row["k"], max(1, row["n"])) if row else ("kale", 4)
            chaos = 0.0 if phase in ("start", "run", "fixed") else min(1.0, (age - 3.8) * 3) if age < 6.6 else max(0.0, 1 - (age - 6.6) / 3.4)
            i = 0
            for _, blocks in self.V5_PROJECTS[code][1][:n]:
                for x, y, w, h, color in blocks:
                    i += 1
                    fx, fy = 8.4 + i * 37 % 71 / 10, 5.5 - h - i % 3 * .3
                    b(x + 1 + (fx - x - 1) * chaos, y + (fy - y) * chaos, w, h, color)
            bot(-11.6, arm_lift=2.0 if phase == "help" else 2.4 if phase == "crash" else 0.2)
            if phase == "run":
                kitty(-9 + (age - 2.4) * 12, 3.7 - abs(math.sin(age * 9)) * 1.6)
            elif phase == "crash":
                kitty(11.0, 3.7)
            elif phase in ("help", "fixed"):
                kitty(-6.4 if not buddy else -16.0, 4.0)
        elif sc == "v6_prank":
            out = phase != "start"
            b(7.6, 1.4, 6.0, 4.1, "#c49a6c"); b(10.2, 1.4, .8, 4.1, "#e2c79a")
            if not out:
                b(7.6, 1.1 - (.5 * abs(math.sin(age * 12)) if age > 1.8 else 0), 6.0, .7, "#a67c52")
                if buddy and age > 1.8:
                    b(9.4, .8, .6, .4, "#9EF8FF"); b(11.2, .8, .6, .4, "#9EF8FF")
            else:
                b(5.8, 1.0, 1.8, .7, "#a67c52"); b(13.6, 1.0, 1.8, .7, "#a67c52")
                y = -1.4 - (1.6 * math.sin((age - 3) * 3) if age < 4 else abs(math.sin(age * 9)) * .5 if phase == "laugh" else 0)
                if buddy:
                    bot(10.6, y, arm_lift=2.6 if phase != "end" else .2)
                else:
                    b(9.4, y, 2.6, 2.6, "#fff6e6"); b(10.4, y + 1.0, .7, .7, "#e04858"); b(9.0, y - 1.0, 3.4, 1.0, "#73d6c8")
                b(7.6, 1.4, 6.0, 1.6, "#c49a6c")
        elif sc in ("v6_sulk", "v6_makeup"):
            sulk = sc == "v6_sulk"
            if sulk:
                x = 11.6
                c.create_text(*self.tf(8.4 * P, -4.6 * P), text="…", fill="#fff6e6", font=("Segoe UI", 16, "bold"))
                b(6.9, -3.0, .3, 8.4, "#cfc6bb") if phase == "turn" else None
            else:
                x = 17 - min(1.0, age / 3.0) * 6 if phase == "start" else 11.0 if phase == "gift" else 9.6
            bounce = 3.4 - (abs(math.sin(age * 9)) * .8 if not sulk and phase == "start" else 0)
            if who == "bot":
                bot(x, bounce, arm_lift=1.8 if phase == "gift" else 0.0, eye_color="#9EB4FF" if sulk else "#9EF8FF")
                if phase == "gift":
                    b(8.2, .6, .4, 2.6, "#5fa86c"); b(7.6, -.8, 1.6, 1.5, "#f0718d"); b(8.1, -.3, .6, .5, "#ffe066")
            else:
                kitty(x, bounce + .3)
                if phase == "gift":
                    self.v4_fish(7.2, 4.4)
            if phase == "hug":
                for i in range(4):
                    rise = (age * 2 + i * 1.6) % 6
                    c.create_text(*self.tf((4 + i * 2.2) * P, (-3 - rise) * P), text="♥", fill="#f0718d", font=("Segoe UI Symbol", 9 + i % 2 * 4))
        elif sc == "v6_tree":
            n = self.v6_tree_row()["n"] + (phase != "start")
            if n:
                self.v6_draw_tree(lambda x, y, w, h, color: b(12 + x, 5.5 + y, w, h, color), min(7, n), age)
            if phase == "start":
                b(6.6, 2.6, 2.4, 2.0, "#e85d75"); b(7.6, 2.6, .4, 2.0, "#ffe066")
            bot(-11.6, arm_lift=2.4 if phase == "add" else .6)
            kitty(6.4, 4.2) if phase == "lights" else None
        elif sc == "v6_newyear":
            bot(-11.6, arm_lift=2.6 if phase != "start" else .3)
            kitty(10.6)
            b(-2.2, -6.0, 4.4, .6, "#7794dc"); b(-1.5, -7.6, 3.0, 1.6, "#e85d75"); b(-.7, -9.0, 1.4, 1.4, "#ffe066")
            if phase == "start":
                c.create_text(*self.tf(0, -12.6 * P), text=str(max(1, 3 - int(age / 1.07))), fill="#ffe066", font=("Consolas", 20, "bold"))
            else:
                for k, (x, y, color) in enumerate(((-12, -14, "#ff7a9c"), (0, -17, "#ffe066"), (12, -14, "#9ef8ff"), (6, -10, "#b58ee5"))):
                    r = ((age - 3.2) * 1.1 + k * .33) % 1.4
                    if r < 1.1:
                        for i in range(8):
                            a = i * math.tau / 8
                            b(x + math.cos(a) * r * 4.4 - .3, y + math.sin(a) * r * 4.4 + r * r - .3, .7, .7, color)
        elif sc == "v6_season":
            season = self.v6_season()
            if season == "ilkbahar":
                b(7.4, 4.4, 9.4, 1.1, "#5b3d2e")
                for i in range(4):
                    grow = 0 if phase == "start" else .5 if phase == "mid" else 2.4
                    b(8.4 + i * 2.2, 4.4 - grow, .6, grow, "#4f9a55")
                    if phase == "end":
                        b(7.9 + i * 2.2, 1.0, 1.6, 1.2, ("#f0718d", "#ffe066", "#b58ee5", "#f7b6c6")[i])
                if phase == "mid":
                    b(7.2, -1.6, 2.6, 2.0, "#4f98c9")
                    for i in range(4):
                        b(10.2 + i * .9, -.6 + (age * 6 + i) % 4.4, .35, .7, "#a9d9f2")
            elif season == "yaz":
                b(13.4, -12.4, 3.4, 3.4, "#ffd34d")
                melt = min(1.6, age * .18)
                b(7.4, .2, 1.4, 2.4, "#d9a066"); b(6.8, -1.8 + melt * .5, 2.6, 2.2 - melt * .5, "#f7b6c6"); b(7.0, -3.2 + melt, 2.2, 1.6, "#fff6e6")
                if phase != "start":
                    b(8.6, 1.0 + age * 3 % 4, .5, .8, "#f7b6c6")
                if phase == "end":
                    b(-.5, .6, 1.0, .8, "#f7b6c6")
            elif season == "sonbahar":
                size = min(1.0, .3 + age / 6)
                for i in range(34):
                    x, y = (i * .618) % 1 * 8 - 4, (i * .755) % 1 * 4
                    fly = (age - 7) * 5 if phase == "end" else 0
                    b(11.4 + x * size * (1 + fly * .12), 5.0 - max(0, y - abs(x) * .7) * size - fly * (i % 5) * .35, 1.2, .8, ("#d9713c", "#e2bd74", "#b84c4c")[i % 3])
                if phase == "start":
                    self.line([(6.6 * P, .4 * P), ((9.4 + math.sin(age * 5)) * P, 4.8 * P)], fill="#8a5a3c", width=3)
            else:
                b(6.9, .2, 2.8, 2.6, "#e04858"); b(9.7, .8, .8, 1.2, "#e04858"); b(7.1, .2, 2.4, .5, "#5b3d2e")
                for i in range(0 if phase == "start" else 1 if phase == "mid" and age < 5.2 else 2):
                    b(7.3 + i * 1.1, -.2, .9, .7, "#fff6e6")
                for i in range(3):
                    b(7.4 + i * .8, -1.6 - (age * 1.6 + i) % 2.4, .35, .9, "#f2efea")
                b(-5.5, 2.2, 11, 1.2, "#7794dc"); b(3.0, 3.2, 1.6, 2.0, "#7794dc")
            bot(-11.6, arm_lift=1.6 if phase == "mid" else .2)
