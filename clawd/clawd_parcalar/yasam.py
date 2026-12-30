"""Ihtiyaçlar, karar motoru, bilgisayar sinyalleri, Yaşam durumu menüsü.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Yasam:
    # ================= Yaşam sistemi (life_) =================
    # Çok hafif yerel karar motoru: Clawd, Mini Codex ve kedi için ihtiyaç/eylem puanlaması,
    # ortak akşam yemeği akışı, 22 ortak olay kodu ve salt okunur bilgisayar sinyalleri.
    # Bu blok çizim yapmaz. Görseller life_snapshot() ve world_play() üzerinden world_ bölümündedir.
    LIFE_EVENTS = ("hug", "jealous", "soup", "nightmare", "art_gift", "family_photo", "dream", "fridge",
                   "book_added", "aquarium_clean", "blackout", "elevator", "swing", "solar_charge",
                   "dinner_call", "plug_in", "pdf_read", "dj", "delivery", "router", "recycle",
                   "screenshot_pose")
    LIFE_ACTIONS = ("idle", "read", "cook", "eat", "sleep", "play", "watch_fish", "charge", "rest",
                    "invite", "walk")
    LIFE_PLACES = ("desktop", "kitchen", "balcony", "aquarium", "bed", "garden", "roof", "table", "living")
    LIFE_COMPUTER = frozenset(("plug_in", "pdf_read", "dj", "delivery", "router", "screenshot_pose"))
    LIFE_QUIET = frozenset(("book_added", "aquarium_clean", "solar_charge", "elevator", "dinner_call"))
    LIFE_SLEEPY = frozenset(("nightmare", "dream"))
    LIFE_BOT_ONLY = frozenset(("soup", "jealous", "art_gift", "aquarium_clean", "solar_charge", "plug_in"))
    LIFE_HOUSE_ONLY = frozenset(("family_photo", "fridge", "book_added", "aquarium_clean", "blackout",
                                 "elevator", "swing", "solar_charge"))
    LIFE_CAT_ONLY = frozenset(("nightmare", "swing"))
    LIFE_COOLDOWN = dict(hug=3 * 3600, jealous=1800, soup=1200, nightmare=6 * 3600, art_gift=3600,
                         family_photo=3600, dream=2700, fridge=2700, book_added=0, aquarium_clean=2 * 86400,
                         blackout=3 * 86400, elevator=900, swing=4 * 3600, solar_charge=3 * 3600,
                         dinner_call=12 * 3600, plug_in=600, pdf_read=1800, dj=600, delivery=600,
                         router=900, recycle=20 * 3600, screenshot_pose=180)
    LIFE_EVENT_TR = dict(hug="Koşup sarılma", jealous="Tatlı kıskançlık", soup="Çorba ve termometre",
                         nightmare="Kâbus ve kedi", art_gift="Piksel resim hediyesi", family_photo="Aile fotoğrafı",
                         dream="Rüya baloncukları", fridge="Buzdolabı", book_added="Kütüphaneye kitap",
                         aquarium_clean="Akvaryum temizliği", blackout="Hayali elektrik kesintisi",
                         elevator="Minik asansör", swing="Bahçede salıncak", solar_charge="Güneş paneliyle şarj",
                         dinner_call="Akşam yemeği çağrısı", plug_in="Fişe takılınca şarj",
                         pdf_read="Gözlükle PDF okuma", dj="DJ sahnesi", delivery="Kargo kamyonu",
                         router="Modem tamiri şakası", recycle="Geri dönüşüm temizliği",
                         screenshot_pose="Ekran görüntüsü pozu")
    LIFE_SIGNALS = (("plug_in", "kesin", "Windows güç durumu: prize takıldı"),
                    ("router", "kesin", "Windows ağ bağlantı ipucu: internet gitti"),
                    ("delivery", "tahmini", "İndirilenler'de yeni yarım dosya (mevcut Mini Codex örneklemesi)"),
                    ("pdf_read", "tahmini", "Önde bir PDF okuyucu var (tarayıcıdaki PDF görülmez)"),
                    ("dj", "tahmini", "Spotify masaüstü uygulamasında parça değişti"),
                    ("screenshot_pose", "tahmini", "Panoya yeni görüntü geldi (içerik okunmaz)"))
    LIFE_ACTION_TR = dict(idle="Takılıyor", read="Kitap okuyor", cook="Yemek yapıyor", eat="Yemek yiyor",
                          sleep="Uyuyor", play="Oynuyor", watch_fish="Balıkları izliyor", charge="Şarj oluyor",
                          rest="Dinleniyor", invite="Birini çağırıyor", walk="Geziniyor")
    LIFE_PLACE_TR = dict(desktop="Masaüstü", kitchen="Mutfak", balcony="Balkon", aquarium="Akvaryum",
                         bed="Yatak", garden="Bahçe", roof="Çatı", table="Sofra", living="Salon")
    LIFE_SAY = dict(
        jealous="Mini Codex biraz kıskandı… Clawd sarılınca hemen barıştılar!",
        soup="Mini Codex çorba ve termometre getirdi: 36,6°. Geçmiş olsun!",
        nightmare="Kötü bir rüya… {cat} yanına kıvrıldı, şimdi rahat.",
        art_gift="Mini Codex'le gizlice bir piksel resim hazırladık. Bu senin için!",
        family_photo="Aile fotoğrafımızı evin duvarına astık!",
        dream="Rüyamda minik bir maceraya çıktım… zzz",
        fridge="Acıktım! Buzdolabında elma, çorba ve süt var. Ev menüsünden seçebilirsin.",
        book_added="Bir Pomodoro daha bitti, kütüphaneye yeni kitap koydum. ({books} kitap)",
        aquarium_clean="Mini Codex dalgıç kıyafetini giydi, akvaryumu temizliyor!",
        blackout="Hayali bir elektrik kesintisi! Mum yaktık… ve ışıklar geri geldi.",
        elevator="Minik asansörle kat değiştiriyoruz. Ding!",
        swing="{cat} ile bahçede salıncakta sallanıyoruz!",
        solar_charge="Mini Codex çatıda güneş paneliyle şarj oluyor.",
        dinner_call="Yemek hazır! Herkes sofraya!",
        plug_in="Fişe takıldın, Mini Codex de hemen şarja geçti.",
        pdf_read="PDF mi okuyoruz? Gözlüklerimi taktım.",
        dj="Yeni parça! Plakları ben çeviriyorum.",
        delivery="İndirme başladı, minik kargo kamyonu yolda!",
        router="İnternet gitti! Modemi tamir ediyormuş gibi yapıyoruz. (Ağa dokunmadık.)",
        recycle="Geri dönüşüm kutusunun yanını topluyormuş gibi yaptım. Dosyalara dokunmadım!",
        screenshot_pose="Çek çek! Poz verdim.")
    LIFE_POSE = dict(
        hug={"pet": ("invite", "desktop"), "bot": ("invite", "desktop"), "cat": ("walk", "desktop")},
        jealous={"bot": ("invite", "desktop")}, soup={"bot": ("invite", "desktop"), "pet": ("rest", "desktop")},
        nightmare={"cat": ("sleep", "bed")}, art_gift={"pet": ("play", "living"), "bot": ("play", "living")},
        family_photo={"pet": ("idle", "living"), "bot": ("idle", "living"), "cat": ("idle", "living")},
        fridge={"pet": ("eat", "kitchen")}, book_added={"pet": ("read", "living")},
        aquarium_clean={"bot": ("watch_fish", "aquarium")},
        blackout={"pet": ("rest", "living"), "bot": ("rest", "living"), "cat": ("rest", "living")},
        swing={"pet": ("play", "garden"), "cat": ("play", "garden")}, solar_charge={"bot": ("charge", "roof")},
        plug_in={"bot": ("charge", "desktop")}, pdf_read={"pet": ("read", "desktop")},
        dj={"bot": ("play", "desktop"), "pet": ("play", "desktop")}, delivery={"pet": ("walk", "desktop")},
        router={"bot": ("walk", "desktop"), "pet": ("walk", "desktop")}, recycle={"pet": ("walk", "desktop")},
        screenshot_pose={"pet": ("idle", "desktop"), "bot": ("idle", "desktop")})
    LIFE_NEEDS = {"pet": {"social": 70.0},
                  "bot": {"charge": 80.0, "energy": 80.0, "social": 70.0, "mood": 75.0},
                  "cat": {"energy": 80.0, "hunger": 25.0, "social": 65.0, "mood": 75.0}}
    # Uyanıkken saniye başına değişim. Clawd'un enerji, açlık ve mutluluğu yalnız beat() içinde azalır.
    LIFE_DRIFT = {"pet": {"social": -.002},
                  "bot": {"charge": -.004, "energy": -.002, "social": -.002, "mood": -.001},
                  "cat": {"energy": -.003, "hunger": .004, "social": -.0025, "mood": -.001}}
    LIFE_EFFECT = {"sleep": {"energy": .03}, "rest": {"energy": .012}, "charge": {"charge": .1},
                   "eat": {"hunger": -.15, "mood": .01}, "play": {"social": .05, "mood": .03, "energy": -.01},
                   "read": {"mood": .02}, "watch_fish": {"mood": .03}, "invite": {"social": .08},
                   "walk": {"mood": .02, "energy": -.008}, "cook": {"energy": -.006, "mood": .01}, "idle": {}}
    LIFE_SPAN = dict(idle=(40, 90), read=(180, 420), cook=(90, 90), eat=(90, 180), sleep=(600, 1500),
                     play=(90, 240), watch_fish=(120, 300), charge=(300, 600), rest=(120, 300),
                     invite=(30, 60), walk=(60, 180))
    LIFE_REST_AFTER = dict(play=240, walk=180, invite=300, watch_fish=180, read=120, eat=600)
    LIFE_FALLBACK = dict(kitchen=("table", "living"), balcony=("garden", "living"), aquarium=("living",),
                         garden=("living",), roof=("living",), bed=("living",), table=("living",))
    LIFE_FOOD = {"apple": ("elma", {"hunger": -15.0, "mood": 4.0}),
                 "soup": ("çorba", {"hunger": -25.0, "mood": 3.0}),
                 "milk": ("süt", {"hunger": -10.0, "mood": 3.0})}
    LIFE_PDF_APPS = frozenset(("acrord32.exe", "acrobat.exe", "sumatrapdf.exe", "foxitpdfreader.exe",
                               "foxitreader.exe", "foxitphantompdf.exe", "pdfxedit.exe", "pdfxcview.exe",
                               "nitropdf.exe", "okular.exe", "pdfgear.exe"))
    LIFE_OFFLINE_CAP = 30.0
    LIFE_OFFLINE_SECONDS = 8 * 3600
    LIFE_DINNER = (18.0, 21.5)

    def life_defaults(self):
        self.options.update(life_enabled=True, life_reactions=True, life_needs={}, life_habits={},
                            life_state={}, life_books=0, life_books_seeded=False, life_photo=[], life_art=0,
                            life_art_mark=0, life_last={}, life_saved_at=0.0, life_dinner_day="")

    def life_init(self):
        self.life_sanitize()
        now = time.time()
        self.life_clock = now
        self.life_next = 0.0
        self.life_think_at = now + 12
        self.life_sense_at = now + 8
        self.life_events_from = now + 45
        self.life_queue = []
        self.life_event = ""
        self.life_event_id = self.life_shown_id = 0
        self.life_event_until = self.life_event_last = self.life_fed_at = 0.0
        self.life_retry = {}
        self.life_recent = {}
        self.life_rest = {}
        self.life_routine = None
        self.life_sig = None
        self.life_dirty = True
        self.life_snap = None
        self.life_welcome_seen = self.cl_welcome_until
        self.life_sneezed = False
        self.life_contact = self.last_contact
        self.life_contacts = []
        self.life_sleep_since = None
        self.life_dreamt = False
        self.life_night = ""
        self.life_signal = {}
        self.life_spotify = (None, -60.0)
        self.life_offline(now)
        if not self.options["life_books_seeded"]:
            # Existing users: the stored Pomodoro history is counted exactly once.
            rounds = sum(v for v in self.options["focus_log"].values() if type(v) is int and v > 0)
            self.options["life_books"] = min(100000, self.options["life_books"] + rounds)
            self.options["life_books_seeded"] = True

    @staticmethod
    def life_number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

    def life_sanitize(self):
        o, number = self.options, self.life_number
        needs = {}
        for actor, base in self.LIFE_NEEDS.items():
            stored = o["life_needs"].get(actor)
            stored = stored if isinstance(stored, dict) else {}
            needs[actor] = {k: float(clamp(stored[k], 0, 100)) if number(stored.get(k)) else v
                            for k, v in base.items()}
        o["life_needs"] = needs
        habits = {}
        for actor in self.LIFE_NEEDS:
            table = o["life_habits"].get(actor)
            if isinstance(table, dict):
                good = {k: float(clamp(v, 0, 1)) for k, v in table.items()
                        if isinstance(k, str) and len(k) <= 24 and number(v)}
                habits[actor] = dict(sorted(good.items(), key=lambda kv: -kv[1])[:24])
        o["life_habits"] = habits
        state = {}
        for actor, row in o["life_state"].items():
            if (actor in self.LIFE_NEEDS and isinstance(row, dict) and row.get("action") in self.LIFE_ACTIONS
                    and row.get("place") in self.LIFE_PLACES and number(row.get("until"))):
                state[actor] = {"action": row["action"], "place": row["place"], "until": float(row["until"]),
                                "why": str(row.get("why", ""))[:90]}
                if row.get("food") is True:
                    state[actor]["food"] = True
        o["life_state"] = state
        for key, top in (("life_books", 100000), ("life_art", 999), ("life_art_mark", 100000)):
            o[key] = int(clamp(o[key], 0, top)) if type(o[key]) is int else 0
        o["life_photo"] = list(dict.fromkeys(m for m in o["life_photo"] if m in ("pet", "bot", "cat")))
        now = time.time()
        o["life_last"] = {k: float(v) for k, v in o["life_last"].items()
                          if k in self.LIFE_EVENTS and number(v) and 0 < v <= now + 60}
        if not number(o["life_saved_at"]) or not 0 <= o["life_saved_at"] <= now + 60:
            o["life_saved_at"] = 0.0

    def life_offline(self, now):
        """Needs change while the app was closed, but only within a hard cap."""
        saved = self.options["life_saved_at"]
        gap = now - saved if saved else 0.0
        if gap > 0:
            span = min(gap, self.LIFE_OFFLINE_SECONDS)
            for actor, drift in self.LIFE_DRIFT.items():
                needs = self.options["life_needs"][actor]
                for key, rate in drift.items():
                    change = clamp(rate * span, -self.LIFE_OFFLINE_CAP, self.LIFE_OFFLINE_CAP)
                    needs[key] = round(clamp(needs[key] + change, 0.0, 100.0), 2)
        self.options["life_saved_at"] = float(now)

    # ---- veri yardımcıları ----
    def life_actor_names(self):
        names = ["pet"]
        if self.options["buddy_enabled"]:
            names.append("bot")
        if self.options["pet_cat"]:
            names.append("cat")
        return names

    def life_actor_name(self, actor):
        if actor == "cat":
            return self.options["pet_cat"] or "Kedi"
        return "Clawd" if actor == "pet" else "Mini Codex"

    def life_need(self, actor, key):
        if actor == "pet" and key in ("energy", "hunger", "mood"):
            return float(self.options["joy" if key == "mood" else key])
        return float(self.options["life_needs"][actor].get(key, 50.0))

    def life_add(self, actor, key, delta):
        if actor == "pet":
            if key == "energy":
                return  # beat() owns Clawd's energy; never change the same need twice
            if key in ("hunger", "mood"):
                name = "joy" if key == "mood" else key
                self.options[name] = clamp(float(self.options[name]) + delta, 0.0, 100.0)
                return
        needs = self.options["life_needs"][actor]
        if key in needs:
            needs[key] = round(clamp(needs[key] + delta, 0.0, 100.0), 3)

    def life_places(self):
        """Available places and their floor. Missing rooms are simply absent."""
        if not self.options["house_enabled"]:
            return {"desktop": 0}
        items = self.options["furnishings"]
        top = 3 if "Çatı katı" in items else 2 if "Üçüncü kat" in items else 1 if "İkinci kat" in items else 0
        places = dict(desktop=0, living=0, table=0, bed=0, aquarium=0, garden=0, roof=top)
        if "Mutfak" in items:
            places["kitchen"] = 2 if "Üçüncü kat" in items else 1 if "İkinci kat" in items else 0
        if "Balkon" in items:
            places["balcony"] = 1
        return places

    def life_where(self, want, places, rainy=False):
        for place in (want, *self.LIFE_FALLBACK.get(want, ()), "desktop"):
            if place in places and not (rainy and place in ("garden", "roof", "balcony")):
                return place
        return "desktop"

    def life_rainy(self):
        return bool(self.rain) or self.ag_weather_kind() in ("rain", "snow", "storm")

    def life_context(self, now):
        local = time.localtime(now)
        hour = local.tm_hour + local.tm_min / 60
        names = self.life_actor_names()
        slot = "gece" if hour < 5 or hour >= 22 else "sabah" if hour < 12 else "öğle" if hour < 17 else "akşam"
        focus = self.extras_focus
        return dict(now=now, hour=hour, slot=slot, night=hour >= 22 or hour < 7, day=8 <= hour < 18,
                    evening=17 <= hour < 22, rainy=self.life_rainy(), focus=bool(focus),
                    working=bool(focus and focus[0] == "Çalışma") or bool(self.activity.listening),
                    places=self.life_places(), traits=self.options.get("cl_traits", {}), names=names,
                    level=self.friend_level())

    def life_mirror(self, actor):
        """When a real scene already decides what a character does, life only reports it."""
        if actor == "pet":
            places = self.life_places()
            if self.state == "sleep":
                place = "bed" if self.house_bed and "bed" in places else "desktop"
                return "sleep", place, "Uyuyor, uykusunu bölmüyoruz"
            if self.extras_focus:
                if self.extras_focus[0] == "Çalışma":
                    return "read", "desktop", "Pomodoro çalışmasında sana eşlik ediyor"
                return "rest", "desktop", "Pomodoro molasında dinleniyor"
            if self.options["cl_trip"]:
                return "walk", "desktop", "Keşifte, çantasıyla geziyor"
            if self.state not in ("idle", "walk", "sit", "act") or self.t < self.manual_end:
                return "play", "desktop", "Seninle ilgileniyor"
            if self.state == "act" and self.act == "laptop":
                return "idle", "desktop", "Sen kod yazarken yanında bekliyor"
            return None
        if actor == "bot" and self.v5_bot:
            return "walk", "desktop", "Masaüstünde kendi işine bakıyor"
        if actor == "cat":
            if self.ag_cat_state == "nap_on_pet":
                return "sleep", "desktop", "Clawd'un üstünde uyuyor"
            if self.ag_cat_is_away() or self.t < self.extras_cat_until:
                return "play", "desktop", "Masaüstünde geziniyor"
        return None

    def life_set(self, actor, action, place, span, why, now, food=False, fast=False):
        state = self.options["life_state"]
        old = state.get(actor)
        row = {"action": action, "place": place, "until": float(now + span), "why": why[:90]}
        if food:
            row["food"] = True
        if fast:
            row["fast"] = True
        state[actor] = row
        if old is None or old["action"] != action or old["place"] != place:
            self.life_dirty = True
            recent = self.life_recent.setdefault(actor, [])
            recent.append(action)
            del recent[:-3]
            if old is not None and old["action"] != action:
                self.life_rest[(actor, old["action"])] = now + self.LIFE_REST_AFTER.get(old["action"], 0)
            if old is not None and actor in ("pet", "bot") and old["place"] != place:
                floors = self.life_places()
                if ("desktop" not in (old["place"], place) and old["place"] in floors and place in floors
                        and floors[old["place"]] != floors[place]):
                    self.life_emit("elevator")
        return row

    def life_habit(self, actor, slot, action):
        table = self.options["life_habits"].setdefault(actor, {})
        key = f"{slot}:{action}"
        table[key] = round(min(1.0, table.get(key, 0.0) + .05), 3)
        if len(table) > 24:
            del table[min(table, key=table.get)]

    # ---- karar motoru ----
    def life_advance(self, now):
        dt = clamp(now - self.life_clock, 0.0, 120.0)
        self.life_clock = now
        if dt <= 0:
            return
        level = self.friend_level()
        state = self.options["life_state"]
        for actor in self.life_actor_names():
            row = state.get(actor, {})
            action = row.get("action", "idle")
            for key, rate in self.LIFE_DRIFT[actor].items():
                if action == "sleep" and key != "hunger":
                    continue
                if key == "social":
                    rate *= max(.5, 1 - .05 * level)
                self.life_add(actor, key, rate * dt)
            for key, rate in self.LIFE_EFFECT.get(action, {}).items():
                if key == "hunger" and actor == "pet" and not row.get("food"):
                    continue
                self.life_add(actor, key, rate * (2.0 if row.get("fast") else 1.0) * dt)
        if time.monotonic() - self.last_contact < 60:
            self.life_add("pet", "social", .05 * dt)

    def life_option(self, actor, action, n, ctx, rows):
        """Score one candidate. Returns (score, reason, place) or None when it does not fit."""
        places, traits = ctx["places"], ctx["traits"]
        trait = lambda name: float(traits.get(name, 0.0)) if self.life_number(traits.get(name, 0.0)) else 0.0
        rainy, working, focus = ctx["rainy"], ctx["working"], ctx["focus"]
        home = len(places) > 1
        if action == "idle":
            return .18, "Acil bir ihtiyacı yok, keyif yapıyor", "desktop" if actor == "pet" else self.life_where("living", places)
        if action in ("cook", "eat") and actor != "cat" or action == "sleep" and actor != "cat":
            return None  # Clawd's sleep is mirrored, meals come from the dinner flow or the fridge
        if action == "charge":
            if actor != "bot":
                return None
            charge = n["charge"]
            score = (100 - charge) / 100 * 1.6 - .1 + (1.0 if charge < 15 else 0)
            place = self.life_where("roof", places, rainy) if ctx["day"] and not rainy else self.life_where("living", places)
            why = f"Şarjı azalmış (%{charge:.0f})" + (", çatıda güneş paneliyle" if place == "roof" else "")
            return score, why, place
        if action == "sleep":
            energy = n["energy"]
            score = (100 - energy) / 100 * 1.1 + (.5 if ctx["night"] else 0) + (.25 if 13 <= ctx["hour"] < 16 else 0)
            why = "Gece oldu, kıvrılıp uyuyor" if ctx["night"] else f"Enerjisi düşük (%{energy:.0f}), kestiriyor"
            return score, why, self.life_where("bed", places)
        if action == "eat":
            hunger = n["hunger"]
            if hunger < 45:
                return None
            place = self.life_where("kitchen", places)
            return hunger / 100 * 1.3 - .3, f"Acıkmış (açlık %{hunger:.0f}), mama kabına gitti", place
        if action == "rest":
            energy = n["energy"]
            score = max(0.0, 70 - energy) / 100 + .1 + (.15 if working else 0)
            why = "Sen çalışırken sessizce dinleniyor" if working else f"Biraz yorgun (enerji %{energy:.0f}), dinleniyor"
            return score, why, self.life_where("living", places)
        if action == "read":
            if actor == "cat":
                return None
            curious = trait("Meraklı")
            score = .25 + curious * .006 + (.15 if ctx["evening"] else 0) + (.3 if working else 0) - (.25 if ctx["night"] else 0)
            if actor == "bot":
                score -= .1
            if working:
                why = "Sen çalışırken sessizce kitap okuyor"
            elif curious >= 10:
                why = "Meraklı kişiliği kitap istiyor"
            elif ctx["evening"]:
                why = "Akşam kitap keyfi yapıyor"
            else:
                why = "Biraz okumak istedi"
            want = "balcony" if actor == "pet" else "living"
            return score, why, self.life_where(want, places, rainy)
        if action == "watch_fish":
            if "aquarium" not in places:
                return None
            score = .2 + (100 - n["mood"]) / 100 * .4 + (.35 if actor == "cat" else 0) + trait("Sakin") * .004
            score += .1 if working else 0
            why = "Balıkları izlemeye bayılıyor" if actor == "cat" else "Balıkları izlemek onu sakinleştiriyor"
            return score, why, "aquarium"
        energy = n["energy"]
        if action == "play":
            if focus and (actor != "pet" and not home):
                return None
            friends = [a for a, row in rows.items() if a != actor and row and row["action"] == "play"]
            score = (100 - n["social"]) / 100 * .6 + (energy - 40) / 100 * .4 + (trait("Oyuncu") * .006 if actor == "pet" else 0)
            score += (.1 if actor == "cat" else 0) - (.35 if working else 0) - (.4 if ctx["night"] else 0) - (1 if focus else 0)
            if friends:
                score += .25
                return score, f"{self.life_actor_name(friends[0])} oynuyor, o da katıldı", rows[friends[0]]["place"]
            place = self.life_where("garden", places, rainy) if ctx["day"] and not rainy else self.life_where("living", places)
            if n["social"] < 50:
                why = "Canı sıkılmış, oyun arıyor"
            elif actor == "pet" and trait("Oyuncu") >= 10:
                why = "Oyuncu kişiliği oyun istiyor"
            else:
                why = "Enerjisi yerinde, oynamak istedi"
            return score, why, place
        if action == "walk":
            if energy <= 45 or (focus and actor != "pet"):
                return None
            score = (energy - 45) / 100 * .5 + .1 + (trait("Cesur") * .004 if actor == "pet" else 0)
            score -= (.3 if rainy else 0) + (.4 if ctx["night"] else 0) + (.3 if working else 0)
            if ctx["day"] and not rainy and home:
                place = "garden"
            else:
                place = "desktop" if actor == "pet" else self.life_where("living", places)
            return score, "Enerjisi yerinde, biraz geziniyor", place
        if action == "invite":
            social = n["social"]
            awake = [a for a, row in rows.items() if a != actor and row and row["action"] not in ("sleep", "charge")]
            if social >= 45 or not awake or (focus and actor != "pet"):
                return None
            target = awake[0]
            score = (45 - social) / 45 * .7 + (trait("Şefkatli") * .004 if actor == "pet" else 0)
            return score, f"Yalnız kalmış, {self.life_actor_name(target)} ile vakit geçirmek istiyor", rows[target]["place"]
        return None

    def life_choose(self, actor, now, ctx):
        rows = {a: self.options["life_state"].get(a) for a in ctx["names"]}
        n = {k: self.life_need(actor, k) for k in ("energy", "hunger", "social", "mood")}
        if actor == "bot":
            n["charge"] = self.life_need("bot", "charge")
        habits = self.options["life_habits"].get(actor, {})
        recent = self.life_recent.get(actor, [])[-2:]
        best = None
        for action in self.LIFE_ACTIONS:
            if now < self.life_rest.get((actor, action), 0):
                continue
            option = self.life_option(actor, action, n, ctx, rows)
            if option is None:
                continue
            score, why, place = option
            score += habits.get(f"{ctx['slot']}:{action}", 0.0) * .3
            score += self.v3_pref_bonus(actor, action)
            if action in recent and action != "idle":
                score -= .3
            score += random.uniform(0, .08)
            if best is None or score > best[0]:
                best = (score, action, place, why)
        if best is None:
            best = (0, "idle", "desktop" if actor == "pet" else self.life_where("living", ctx["places"]), "Biraz soluklanıyor")
        _, action, place, why = best
        low, high = self.LIFE_SPAN[action]
        self.life_set(actor, action, place, random.uniform(low, high), why, now, food=(actor == "cat" and action == "eat"))
        self.life_habit(actor, ctx["slot"], action)
        if actor == "pet" and action == "play" and place == "garden" and "cat" in ctx["names"] and self.life_mirror("cat") is None:
            cat = self.options["life_state"].get("cat")
            if not cat or cat["action"] != "sleep":
                self.life_set("cat", "play", "garden", 120, "Clawd'la bahçede salıncakta", now)
                self.life_emit("swing")
        if actor == "bot" and action == "charge" and place == "roof":
            self.life_emit("solar_charge")
        return action

    def life_think(self, now):
        self.life_advance(now)
        self.options["life_saved_at"] = float(now)
        self.life_dirty = True
        if not self.options["life_enabled"]:
            self.life_routine = None
            return
        ctx = self.life_context(now)
        names = ctx["names"]
        state = self.options["life_state"]
        for gone in [a for a in state if a not in names]:
            del state[gone]
        self.life_step_routine(now, ctx)
        busy = set(self.life_routine["members"]) if self.life_routine else set()
        for actor in names:
            if actor in busy:
                continue
            mirror = self.life_mirror(actor)
            row = state.get(actor)
            if mirror:
                action, place, why = mirror
                if not row or row["action"] != action or row["place"] != place or now >= row["until"]:
                    self.life_set(actor, action, place, 30, why, now)
                continue
            urgent = ((actor == "bot" and self.life_need("bot", "charge") < 10 and row and row["action"] != "charge")
                      or (actor == "cat" and self.life_need("cat", "hunger") > 90 and row and row["action"] != "eat"))
            stale = (not row or now >= row["until"] or row["place"] not in ctx["places"]
                     or (actor == "pet" and row["action"] == "sleep"))
            if stale or urgent:
                self.life_choose(actor, now, ctx)
        self.life_natural(now, ctx)

    def life_step_routine(self, now, ctx):
        """Short shared flow: cooking → calling the others → everyone at the table."""
        names, places = ctx["names"], ctx["places"]
        today = time.strftime("%Y-%m-%d", time.localtime(now))
        routine = self.life_routine
        if routine is None:
            start, end = self.LIFE_DINNER
            if not start <= ctx["hour"] < end or self.options["life_dinner_day"] == today:
                return
            if self.hidden:
                return
            cook = "bot" if "bot" in names else "pet"
            if cook == "pet" and self.life_mirror("pet"):
                return  # Clawd is busy with you; dinner waits
            self.options["life_dinner_day"] = today
            place = self.life_where("kitchen", places)
            why = "Akşam yemeği hazırlıyor" + ("" if place == "kitchen" else f" (mutfak yok, {self.LIFE_PLACE_TR[place].lower()})")
            self.life_routine = {"kind": "dinner", "phase": "prep", "cook": cook, "members": [cook], "until": now + 90}
            self.life_set(cook, "cook", place, 120, why, now)
            return
        cook = routine["cook"]
        if cook not in names:
            self.life_routine = None
            return
        if now < routine["until"]:
            return
        if routine["phase"] == "prep":
            others = [a for a in names if a != cook and not (a == "pet" and self.life_mirror("pet"))
                      and not (a == "cat" and self.life_mirror("cat"))]
            routine.update(phase="call", until=now + 10, members=[cook] + others)
            kitchen = self.options["life_state"].get(cook, {}).get("place", "desktop")
            table = self.life_where("table", places)
            if others:
                self.life_set(cook, "invite", kitchen, 15, "Yemek hazır, herkesi sofraya çağırıyor", now)
                for other in others:
                    self.life_set(other, "walk", table, 15, f"{self.life_actor_name(cook)} çağırdı, sofraya geliyor", now)
                self.life_emit("dinner_call")
            else:
                routine["until"] = now
        elif routine["phase"] == "call":
            routine.update(phase="table", until=now + 150)
            table = self.life_where("table", places)
            for actor in routine["members"]:
                if actor in names:
                    self.life_set(actor, "eat", table, 160, "Birlikte akşam yemeği yiyorlar", now, food=True)
        else:
            for actor in routine["members"]:
                if actor in names:
                    self.life_add(actor, "social", 15.0)
                    row = self.options["life_state"].get(actor)
                    if row:
                        row["until"] = now
            self.life_routine = None

    def life_natural(self, now, ctx):
        """Natural conditions that start the slower life events."""
        names, places, hour = ctx["names"], ctx["places"], ctx["hour"]
        if (self.life_need("pet", "hunger") >= 70 and "kitchen" in places and not self.life_routine
                and not self.life_mirror("pet") and self.life_emit("fridge")):
            hunger = self.life_need("pet", "hunger")
            self.life_set("pet", "eat", "kitchen", 60, f"Acıkmış (açlık %{hunger:.0f}), buzdolabına bakıyor", now)
        if "bot" in names:
            mark = len(self.options["friend_days"]) // 7
            if mark > self.options["life_art_mark"]:
                self.life_emit("art_gift", mark=mark)
            if (9 <= hour < 18 and (self.options["house_fish"] > 0 or self.options["rare_fish"])
                    and not self.life_routine):
                self.life_emit("aquarium_clean")
        members = sorted(names)
        if len(members) >= 2 and ctx["level"] >= 2 and set(members) - set(self.options["life_photo"]):
            self.life_emit("family_photo", members=members)
        if 19 <= hour < 23 and random.random() < .03:
            self.life_emit("blackout")
        if 9 <= hour < 22 and not self.life_mirror("pet") and random.random() < .15:
            idle = idle_seconds() if self.live else getattr(self, "life_idle_test", 0.0)
            if 180 <= idle <= 900:
                self.life_emit("recycle")

    def life_signature(self):
        return (self.state == "sleep", bool(self.extras_focus), self.hidden,
                self.options["house_enabled"], self.options["buddy_enabled"], bool(self.options["pet_cat"]),
                len(self.options["furnishings"]), self.ag_cat_state, self.options["life_enabled"])

    # ---- olaylar ----
    def life_call(self, name, *args, **kwargs):
        """Safely call a world_* method. A missing method means 'not there'."""
        method = getattr(self, name, None)
        if not callable(method):
            return None
        try:
            return method(*args, **kwargs)
        except Exception:
            return False

    def life_emit(self, event, **meta):
        if event not in self.LIFE_EVENTS:
            return False
        o = self.options
        if not o["life_reactions" if event in self.LIFE_COMPUTER else "life_enabled"]:
            return False
        if ((event in self.LIFE_BOT_ONLY and not o["buddy_enabled"])
                or (event in self.LIFE_HOUSE_ONLY and not o["house_enabled"])
                or (event in self.LIFE_CAT_ONLY and not o["pet_cat"])):
            return False
        now = time.time()
        if now - o["life_last"].get(event, 0.0) < self.LIFE_COOLDOWN[event] or now < self.life_retry.get(event, 0.0):
            return False
        if any(item["e"] == event for item in self.life_queue):
            return False
        if len(self.life_queue) >= 6:
            self.life_queue.pop(0)
        ttl = 120 if event in self.LIFE_COMPUTER else 7200 if event == "book_added" else 900
        self.life_queue.append({"e": event, "ttl": now + ttl, "try": 0, "next": now, "meta": meta})
        return True

    def life_gate(self, event, now):
        """'go', 'wait' or 'drop'. Automatic scenes never interrupt you, Pomodoro, games or sleep."""
        o = self.options
        if ((event in self.LIFE_BOT_ONLY and not o["buddy_enabled"])
                or (event in self.LIFE_CAT_ONLY and not o["pet_cat"])):
            return "drop"
        if self.buddy_closing or self.hidden:
            return "wait"
        if event != "hug" and (now < self.life_events_from or now - self.life_event_last < 45):
            return "wait"
        sleepy = event in self.LIFE_SLEEPY
        if sleepy != (self.state == "sleep"):
            return "drop" if sleepy else "wait"
        if self.ag_scene or self.ag_night_phase or self.house_drag or self.extras_drag_cookie or self.magic_star_drag:
            return "wait"
        if self.extras_focus:
            # During Pomodoro only quiet house-only routines may run, never a desktop scene.
            return "go" if event in self.LIFE_QUIET and o["house_enabled"] else "wait"
        if sleepy:
            return "go"
        if not self.on_ground() or self.state not in ("idle", "walk", "sit", "act") or self.t < self.manual_end:
            return "wait"
        if self.state == "act" and self.act not in FREE_ACTS and self.act != "laptop":
            return "wait"
        if self.ag_storm_hiding or self.magic_star or (self.buddy_scene and not (event == "delivery" and self.buddy_scene == "parcel")):
            return "wait"
        if event != "hug":
            if self.t < max(self.cl_welcome_until, self.cl_broom_until, self.cl_sign_until) or self.caption_end > self.t:
                return "wait"
            if time.monotonic() - self.last_contact < 20:
                return "wait"
        return "go"

    def life_deliver(self, item, now):
        event = item["e"]
        if callable(getattr(self, "world_play", None)):
            if self.life_call("world_busy"):
                return "defer"
            self.life_event_id += 1
            if self.life_call("world_play", event, self.life_event_id) is True:
                self.life_accept(item, now, shown=True)
                return "ok"
            return "rejected"
        self.life_event_id += 1
        self.life_accept(item, now, shown=False)
        return "ok"

    def life_tick_events(self, now):
        if self.life_event and now >= self.life_event_until:
            self.life_event = ""
            self.life_dirty = True
        if not self.life_queue:
            return
        keep, delivered = [], False
        for item in self.life_queue:
            if now >= item["ttl"]:
                continue
            if delivered or now < item["next"]:
                keep.append(item)
                continue
            gate = self.life_gate(item["e"], now)
            if gate == "drop":
                continue
            if gate == "wait":
                keep.append(item)
                continue
            result = self.life_deliver(item, now)
            if result == "ok":
                delivered = True
                continue
            if result == "defer":
                item["next"] = now + 5
                keep.append(item)
                continue
            item["try"] += 1  # rejected: no reward, no active event, and only one later retry
            if item["try"] < 2:
                item["next"] = now + 60
                keep.append(item)
            else:
                self.life_retry[item["e"]] = now + 600
        self.life_queue = keep

    def life_accept(self, item, now, shown):
        event, meta, o = item["e"], item["meta"], self.options
        self.life_event, self.life_event_until, self.life_event_last = event, now + 15, now
        self.life_shown_id = self.life_event_id
        o["life_last"][event] = now
        self.life_dirty = True
        if event == "art_gift":
            o["life_art"] = min(999, o["life_art"] + 1)
            o["life_art_mark"] = max(o["life_art_mark"], int(meta.get("mark", 0)))
        elif event == "family_photo":
            o["life_photo"] = [m for m in meta.get("members", []) if m in ("pet", "bot", "cat")]
        elif event == "hug":
            for actor in self.life_actor_names():
                self.life_add(actor, "social", 20.0)
        elif event in ("soup", "swing", "jealous", "dj", "screenshot_pose"):
            self.life_add("pet", "mood", 3.0)
            if self.options["buddy_enabled"]:
                self.life_add("bot", "social", 8.0)
        places = self.life_places()
        names = self.life_actor_names()
        for actor, (action, place) in self.LIFE_POSE.get(event, {}).items():
            if actor not in names or (actor == "pet" and self.life_mirror("pet") and event not in self.LIFE_SLEEPY):
                continue
            if event in ("dj", "router") and actor == "pet" and "bot" in names:
                continue
            fast = event == "plug_in"
            self.life_set(actor, action, self.life_where(place, places), 600 if fast else 20,
                          f"Olay: {self.LIFE_EVENT_TR[event]}", now, fast=fast)
        if event == "delivery" and shown and self.buddy_scene == "parcel":
            self.buddy_scene = ""  # the world shows the truck; avoid a second courier scene
        if not shown:
            self.life_fallback(event)
            self.v3_on_scene_finished(event, manual=False, completed=True)

    def life_fallback(self, event):
        """Without world_play: a short Turkish line or the matching existing reaction."""
        if self.extras_focus or event == "hug":
            return  # stay silent while working; the existing door greeting already shows the hug
        today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
        if event == "dream" and self.options["friend_memory"].get(today):
            return  # the existing dream bubbles already show while sleeping
        if event == "delivery" and self.buddy_scene == "parcel":
            return  # the existing Mini Codex courier scene is already playing
        text = self.LIFE_SAY[event]
        if not self.options["buddy_enabled"]:
            text = text.replace("Modemi tamir ediyormuş gibi yapıyoruz. (Ağa dokunmadık.)",
                                "Modemi tamir ediyormuş gibi yapıyorum. (Ağa dokunmadım.)")
        self.tell(text.format(cat=self.life_actor_name("cat"), books=self.options["life_books"]), 4.5)
        self.say({"dj": "note", "screenshot_pose": "sparkle", "nightmare": "heart", "dream": "zzz",
                  "book_added": "star", "router": "?"}.get(event, "heart"), 2, True)
        if event == "pdf_read" and self.state in ("idle", "sit") and self.on_ground():
            self.start_act("read")
        elif event == "screenshot_pose":
            self.happy, self.wave = 2.0, 1.5

    def life_on_focus_done(self):
        """Called once from extras_record_focus for every completed 25-minute work round."""
        if not hasattr(self, "life_queue"):
            return
        self.options["life_books"] = min(100000, self.options["life_books"] + 1)
        self.life_dirty = True
        self.life_emit("book_added")

    def life_feed(self, food):
        """Fridge choice from the house: apple, soup or milk. True when the food was eaten."""
        item = self.LIFE_FOOD.get(food) if isinstance(food, str) else None
        now = time.time()
        if item is None or now - self.life_fed_at < 8:
            return False
        self.life_fed_at = now
        label, effect = item
        for key, delta in effect.items():
            self.life_add("pet", key, delta)
        if food == "milk" and self.options["pet_cat"]:
            self.life_add("cat", "hunger", -20.0)
            self.life_add("cat", "mood", 5.0)
        if not self.life_mirror("pet"):
            self.life_set("pet", "eat", self.life_where("kitchen", self.life_places()), 60,
                          f"Buzdolabından {label} seçtin", now)
        self.bond(f"Buzdolabından {label} yedi")
        self.v3_learn_pref("pet", "food", food)
        if not callable(getattr(self, "world_play", None)):
            self.tell(f"Mmm, {label}! Teşekkürler.", 3)
        self.life_dirty = True
        return True

    # ---- adım ve gözlemler ----
    def life_step(self, dt):
        if self.t < self.life_next:
            return
        self.life_next = self.t + 1.0
        now = time.time()
        self.life_watch(now)
        if self.live and self.options["life_reactions"] and now >= self.life_sense_at:
            self.life_sense_at = now + 6
            self.life_sense(now)
        signature = self.life_signature()
        if signature != self.life_sig:
            if self.life_sig is not None:
                self.life_think_at = min(self.life_think_at, now)
            self.life_sig = signature
        if now >= self.life_think_at:
            self.life_think_at = now + random.uniform(10, 20)
            self.life_think(now)
        self.life_tick_events(now)

    def life_watch(self, now):
        """Cheap once-a-second checks on state the app already keeps."""
        if self.cl_welcome_until > self.t and self.cl_welcome_until != self.life_welcome_seen:
            self.life_welcome_seen = self.cl_welcome_until
            self.life_emit("hug")
        sneezing = self.state == "act" and self.act == "sneeze"
        if sneezing and not self.life_sneezed:
            self.life_emit("soup")
        self.life_sneezed = sneezing
        if self.last_contact != self.life_contact:
            self.life_contact = self.last_contact
            self.life_contacts = [t for t in self.life_contacts if now - t < 90] + [now]
            if len(self.life_contacts) >= 5 and self.life_emit("jealous"):
                self.life_contacts.clear()
        if self.state != "sleep":
            self.life_sleep_since = None
            return
        if self.life_sleep_since is None:
            self.life_sleep_since, self.life_dreamt = now, False
        asleep = now - self.life_sleep_since
        if asleep >= 90 and not self.life_dreamt:
            self.life_dreamt = True
            self.life_emit("dream")
        local = time.localtime(now)
        if (local.tm_hour >= 22 or local.tm_hour < 7) and asleep >= 240:
            night = self.ag_night_key(local)
            if self.life_night != night:
                self.life_night = night
                if random.Random(night).random() < .35:
                    self.life_emit("nightmare")

    def life_sense(self, now):
        """Low-cost local Windows signals. Nothing here stores titles, files, keys or screen content."""
        signal = self.life_signal
        power = self.life_read_power()
        if power is not None:
            if signal.get("power") == 0 and power == 1:
                self.life_emit("plug_in")
            signal["power"] = power
        level = self.life_read_net()
        if level is not None:
            if level >= 3:
                signal["net_ok"], signal["net_down"] = True, 0
            elif level in (1, 2) and signal.get("net_ok"):
                signal["net_down"] = signal.get("net_down", 0) + 1
                if signal["net_down"] >= 2:
                    signal["net_ok"] = False
                    self.life_emit("router")
        sequence, image = self.life_read_clip()
        if sequence is not None:
            if "clip" in signal and sequence != signal["clip"] and image:
                self.life_emit("screenshot_pose")
            signal["clip"] = sequence
        if self.life_read_app() in self.LIFE_PDF_APPS:
            signal["pdf"] = signal.get("pdf", 0) + 1
            if signal["pdf"] == 2:
                self.life_emit("pdf_read")
        else:
            signal["pdf"] = 0
        if self.playing:
            track = self.life_read_track(now)
            if track is not None:
                if signal.get("track") is not None and track != signal["track"]:
                    self.life_emit("dj")
                signal["track"] = track
        else:
            signal.pop("track", None)
        sample = self.buddy_sample
        parcel = bool(sample and sample[1])
        if parcel and signal.get("parcel") is False:
            self.life_emit("delivery")
        signal["parcel"] = parcel

    def life_read_power(self):
        data = (ctypes.c_ubyte * 12)()
        if not kernel32.GetSystemPowerStatus(data) or data[0] == 255:
            return None
        return int(data[0] == 1)

    def life_read_net(self):
        class Hint(ctypes.Structure):
            _fields_ = [("level", ctypes.c_int), ("cost", ctypes.c_int), ("near", ctypes.c_ubyte),
                        ("over", ctypes.c_ubyte), ("roaming", ctypes.c_ubyte)]
        try:
            hint_fn = ctypes.windll.iphlpapi.GetNetworkConnectivityHint
        except (AttributeError, OSError):
            return None
        hint = Hint()
        if hint_fn(ctypes.byref(hint)) != 0:
            return None
        return int(hint.level)  # Windows' cached NCSI result: no packet is sent

    def life_read_clip(self):
        try:
            sequence = user32.GetClipboardSequenceNumber()
            image = any(user32.IsClipboardFormatAvailable(kind) for kind in (2, 8, 17))
        except (AttributeError, OSError):
            return None, False
        return int(sequence), bool(image)  # the clipboard is never opened or read

    def life_read_app(self):
        try:
            return self.extras_foreground()
        except (OSError, ValueError):
            return ""

    def life_process_name(self, pid):
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = wt.HANDLE
        kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
        process = kernel.OpenProcess(0x1000, False, pid)
        if not process:
            return ""
        try:
            name = ctypes.create_unicode_buffer(512)
            size = wt.DWORD(len(name))
            if kernel.QueryFullProcessImageNameW(process, 0, name, ctypes.byref(size)):
                return Path(name.value).name.lower()
        finally:
            kernel.CloseHandle(process)
        return ""

    def life_read_track(self, now):
        hwnd, found = self.life_spotify
        if hwnd and not user32.IsWindow(wt.HWND(hwnd)):
            hwnd = None
        if not hwnd:
            if now - found < 60:
                return None
            hwnd = self.life_find_spotify()
            self.life_spotify = (hwnd, now)
            if not hwnd:
                return None
        length = user32.GetWindowTextLengthW(wt.HWND(hwnd))
        if not 0 < length <= 512:
            return None
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(wt.HWND(hwnd), buffer, length + 1)
        title = buffer.value
        if " - " not in title or title.startswith("Spotify"):
            return None
        return hash(title)  # only this number stays in memory; the title is never saved

    def life_find_spotify(self):
        found = []
        callback_type = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

        def each(hwnd, _):
            if not hwnd or not user32.IsWindowVisible(hwnd):
                return True
            name = ctypes.create_unicode_buffer(32)
            user32.GetClassNameW(hwnd, name, 32)
            if name.value != "Chrome_WidgetWin_0":
                return True
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if self.life_process_name(pid.value) == "spotify.exe":
                found.append(hwnd)
                return False
            return True

        user32.EnumWindows(callback_type(each), 0)
        return found[0] if found else None

    # ---- ortak arayüz ----
    def life_solar(self):
        row = self.options["life_state"].get("bot")
        if not (self.options["life_enabled"] and self.options["buddy_enabled"] and row
                and row["action"] == "charge" and row["place"] == "roof"):
            return False
        hour = time.localtime(time.time()).tm_hour
        return 8 <= hour < 18 and not self.life_rainy()

    def life_snapshot(self):
        """Small read-only dict for the world drawing. Rebuilt only after a change."""
        if not self.life_dirty and self.life_snap is not None:
            return self.life_snap
        self.life_dirty = False
        enabled = self.options["life_enabled"]
        places = self.life_places()
        actors = {}
        for actor in self.life_actor_names():
            row = self.options["life_state"].get(actor)
            if enabled and row:
                place = row["place"] if row["place"] in places else self.life_where(row["place"], places)
                actors[actor] = {"action": row["action"], "place": place}
            else:
                sleeping = actor == "pet" and self.state == "sleep"
                actors[actor] = {"action": "sleep" if sleeping else "idle",
                                 "place": "desktop" if actor == "pet" else self.life_where("living", places)}
        event = self.life_event if enabled or self.life_event in self.LIFE_COMPUTER else ""
        self.life_snap = {"enabled": enabled, "actors": actors, "event": event, "event_id": self.life_shown_id,
                          "library_books": self.options["life_books"], "solar": self.life_solar(),
                          "photo": list(self.options["life_photo"]), "art": self.options["life_art"]}
        return self.life_snap

    # ---- menü ----
    def life_menu(self, menu):
        panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10), postcommand=lambda: self.life_refresh(panel))
        menu.add_cascade(label="Yaşam durumu", menu=panel)

    def life_set_enabled(self, value):
        self.options["life_enabled"] = bool(value)
        if not value:
            self.life_routine = None
            self.life_queue = [item for item in self.life_queue if item["e"] in self.LIFE_COMPUTER]
            if self.life_event not in self.LIFE_COMPUTER:
                self.life_event = ""
        else:
            self.life_think_at = time.time()
        self.life_dirty = True
        self.save()

    def life_set_reactions(self, value):
        self.options["life_reactions"] = bool(value)
        self.life_signal = {}
        if not value:
            self.life_queue = [item for item in self.life_queue if item["e"] not in self.LIFE_COMPUTER]
            if self.life_event in self.LIFE_COMPUTER:
                self.life_event = ""
        self.life_dirty = True
        self.save()

    def life_refresh(self, panel):
        now = time.time()
        panel.delete(0, "end")
        for child in panel.winfo_children():
            child.destroy()  # old submenus and their Tcl callbacks must not pile up on every open
        enabled = self.options["life_enabled"]
        snap = self.life_snapshot()
        for actor, row in snap["actors"].items():
            label = f"{self.life_actor_name(actor)} · {self.LIFE_ACTION_TR[row['action']]} · {self.LIFE_PLACE_TR[row['place']]}"
            panel.add_command(label=label, state="disabled")
            why = self.options["life_state"].get(actor, {}).get("why") if enabled else "Bağımsız yaşam kapalı"
            panel.add_command(label=f"     Neden: {why or 'Henüz karar vermedi'}", state="disabled")
        needs = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="İhtiyaçlar", menu=needs)
        rows = {"pet": (("Enerji", "energy"), ("Tokluk", "hunger"), ("Mutluluk", "mood"), ("Sosyallik", "social")),
                "bot": (("Şarj", "charge"), ("Enerji", "energy"), ("Sosyallik", "social"), ("Ruh hâli", "mood")),
                "cat": (("Enerji", "energy"), ("Tokluk", "hunger"), ("Sosyallik", "social"), ("Ruh hâli", "mood"))}
        for actor in self.life_actor_names():
            parts = []
            for title, key in rows[actor]:
                value = self.life_need(actor, key)
                parts.append(f"{title} %{100 - value if key == 'hunger' else value:.0f}")
            needs.add_command(label=f"{self.life_actor_name(actor)}: " + " · ".join(parts), state="disabled")
        panel.add_separator()
        for line in (self.v5_project_status(), self.v8_big_status(), *self.v6_status()):
            panel.add_command(label=line, state="disabled")
        panel.add_command(label=f"Kütüphane: {self.options['life_books']} kitap (her 25 dakikalık Pomodoro +1)",
                          state="disabled")
        today = time.strftime("%Y-%m-%d", time.localtime(now))
        if self.life_routine:
            dinner = {"prep": "hazırlanıyor", "call": "çağrı yapılıyor", "table": "sofrada"}[self.life_routine["phase"]]
        else:
            dinner = "bugün yendi" if self.options["life_dinner_day"] == today else "18.00 ile 21.30 arasında"
        panel.add_command(label=f"Akşam yemeği: {dinner}", state="disabled")
        if self.life_event:
            panel.add_command(label=f"Şu anki olay: {self.LIFE_EVENT_TR[self.life_event]}", state="disabled")
        if self.options["life_last"]:
            event = max(self.options["life_last"], key=self.options["life_last"].get)
            minutes = max(0, int(now - self.options["life_last"][event]) // 60)
            panel.add_command(label=f"Son olay: {self.LIFE_EVENT_TR[event]} · {minutes} dk önce", state="disabled")
        self.v3_life_menu_extra(panel)
        signals = tk.Menu(panel, tearoff=0)
        panel.add_cascade(label="Bilgisayar sinyalleri", menu=signals)
        for event, kind, how in self.LIFE_SIGNALS:
            signals.add_command(label=f"{self.LIFE_EVENT_TR[event]} · {kind} · {how}", state="disabled")
        signals.add_command(label="Gerçek sinyal yoksa Sahneler > Bilgisayar menüsünden önizleyebilirsin", state="disabled")
