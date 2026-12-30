"""Kısa hikâyeler: seçim, akış, ilişkiler, bodrum, diploma.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Hikayeler:
    # ---------------- v3 behaviors, interactions, home life & EE (v3_) ----------------
    V3_SCENES = (
        "v3_hide_seek", "v3_pillow_fight", "v3_mimic", "v3_paint_duo",
        "v3_cookie_theft", "v3_umbrella_duo", "v3_bday_prep",
        "v4_rocket", "v4_fishing", "v4_concert",
        "v4_snowman", "v4_magic", "v4_tea", "v4_chess", "v5_project",
        "v6_knock", "v6_prank", "v6_sulk", "v6_makeup", "v6_tree", "v6_newyear", "v6_season",
    )
    # code: menu label, favourite name, seconds, life action, first-time memory, opening line,
    #       story beats (second, phase, line). {cat} = the cat's name; a list holds (with, without) variants.
    V4_STORIES = {
        "v4_rocket": ("Mini roket fırlatma", "roket fırlatma", 10.0, "play", "ilk mini roketimizi fırlattık",
                      "Geri sayım başladı!", (
                          (3.2, "launch", "Ateşleme! Kalktı!"),
                          (6.0, "return", "Kapsül paraşütle dönüyor!"),
                          (8.6, "landed", "Yumuşak iniş, görev başarılı!"))),
        "v4_fishing": ("Balık tutma", "balık tutma", 10.5, "rest", "ilk kez balık tuttuk",
                       "Oltayı attım, şimdi sessizlik…", (
                           (2.8, "bite", "Bir şey takıldı!"),
                           (4.2, "boot", "Hay aksi, eski bir çizme."),
                           (6.8, "fish", "Bu sefer gerçek balık!"),
                           (8.4, "end", ("{cat} balığı kapıp kaçtı!", "Seni suya geri bırakıyorum.")))),
        "v4_concert": ("Mini konser", "mini konser", 10.0, "play", "ilk konserimizi verdik",
                       "Bir, iki, üç… müzik!", (
                           (3.2, "chorus", "Nakarat geliyor!"),
                           (7.8, "bow", "Teşekkürler! Harika bir seyirciydin!"))),
        "v4_snowman": ("Kardan adam", "kardan adam yapma", 9.5, "play", "ilk kardan adamımızı yaptık",
                       "Kocaman bir kartopu yuvarlıyorum!", (
                           (2.4, "body", "Gövde tamam, sıra ortasında."),
                           (4.2, "head", "Şimdi de kafası!"),
                           (6.0, "done", "Havuç burun, işte bu kadar!"))),
        "v4_magic": ("Sihirbazlık gösterisi", "sihirbazlık", 10.0, "play", "ilk sihirbazlık gösterimizi yaptık",
                     "Bayanlar baylar, şapkam bomboş!", (
                         (2.4, "wand", "Abra… kadabra!"),
                         (4.2, "poof", ("Şapkadan {cat} çıktı!", "Şapkadan çiçek çıktı!")),
                         (6.6, "vanish", ["Şimdi Mini Codex'i yok ediyorum…", "Şimdi asam yok olacak…"]),
                         (8.4, "tada", "Ta-daa! Alkışlar lütfen!"))),
        "v4_tea": ("Çay ve simit", "çay molası", 9.5, "eat", "ilk çay simit molamızı verdik",
                   "Çay demlendi, buyurun!", (
                       (3.0, "sip", ["Mini Codex çay yerine şarj alıyor.", "Oh, tam kıvamında."]),
                       (6.2, "more", "Simidin yarısı senin."))),
        "v4_chess": ("Satranç", "satranç", 10.5, "play", "ilk satranç maçımızı oynadık",
                     "Beyazlar bende, başlıyorum!", (
                         (2.8, "move", "Hmm… at f3."),
                         (5.4, "check", "Şah!"),
                         (7.8, "end", ("{cat} bütün taşları devirdi!", "Berabere! Rövanş isterim.")))),
        # a line that starts with @ is chosen by v6_says()
        "v6_knock": ("Kedi projeyi devirdi", "projeyi beraber tamir etme", 12.5, "play", "projem ilk kez devrildi",
                     "Şuraya bir parça daha…", (
                         (2.4, "run", ("Dur {cat}, oraya değil!", "Bir rüzgâr mı çıktı?")),
                         (3.8, "crash", "PROJEM!"),
                         (6.4, "help", ["Mini Codex yardıma geldi.", "Tamam. Derin nefes. Baştan."]),
                         (10.2, "fixed", "@kırıldı"))),
        "v6_prank": ("Kutudan çıkan şaka", "şakalaşma", 10.0, "play", "ilk büyük şakayı yedim",
                     "Bu kutu da nereden çıktı?", (
                         (3.0, "boo", "Ödüm koptu!"),
                         (5.4, "laugh", ["Mini Codex gülmekten kısa devre yapacak.", "Kutudan palyaço çıktı."]),
                         (8.0, "end", "@şaka"))),
        "v6_sulk": ("Küslük", "somurtma", 9.5, "rest", "ilk kez küstüm", "@küs", (
                         (3.4, "look", "…bana mı bakıyor?"),
                         (6.4, "turn", "Hıh."))),
        "v6_makeup": ("Barışma", "barışma", 10.0, "play", "ilk kez barıştık", "@gelen", (
                         (3.2, "gift", "@özür"),
                         (6.4, "hug", "Tamam, barıştık."))),
        "v6_tree": ("Yılbaşı ağacı", "ağaç süsleme", 9.0, "play", "yılbaşı ağacını süslemeye başladık",
                    "Ağacın başına!", (
                        (3.2, "add", "@süs"),
                        (6.6, "lights", "Biraz geriden bakayım… güzel."))),
        "v6_newyear": ("Yılbaşı gecesi", "havai fişek izleme", 12.0, "play", "yeni yıla birlikte girdik",
                       "Üç… iki… bir…", (
                           (3.2, "boom", "Mutlu yıllar!"),
                           (8.6, "wish", "Bu yıl da beraberiz."))),
        "v6_season": ("Mevsim keyfi", "mevsimin tadını çıkarma", 10.0, "play", "mevsimin tadını çıkardık",
                      "@mevsim0", ((3.4, "mid", "@mevsim1"), (7.0, "end", "@mevsim2"))),
    }
    V4_CAT_SCENES = ("v4_fishing", "v4_concert", "v4_magic", "v4_chess", "v6_knock", "v6_sulk", "v6_makeup")
    V3_ENG_COSTUMES = ("Baret", "Önlük", "Multimetre", "Lehim gözlüğü")
    V3_DIPLOMAS = (
        (1.0, "Temel Odak Sertifikası"),
        (5.0, "Devre Tasarımı Diploması"),
        (15.0, "Gömülü Sistemler Diploması"),
        (30.0, "Yüksek Mühendislik Diploması"),
    )

    def v3_defaults(self):
        self.options.update(
            v3_pairs={"pet_bot": 0, "pet_cat": 0, "bot_cat": 0},
            v3_pair_day={"date": "", "pet_bot": 0, "pet_cat": 0, "bot_cat": 0},
            v3_prefs={
                "pet": {"food": {}, "toy": {}, "act": {}},
                "bot": {"food": {}, "toy": {}, "act": {}},
                "cat": {"food": {}, "toy": {}, "act": {}},
            },
            v3_learn_enabled=True,
            v3_osc=False,
            v3_work_hours={},
            v3_work_samples=0,
            v3_plan={"date": "", "items": []},
            v3_spontaneous_mem=True,
            v3_dialog_recent=[],
            v3_milestones={},
            v3_pets={"turtle": False, "hamster": False, "bird": False},
            v3_basement=False,
            v3_train=False,
            v3_house_side="right",
            v3_exam_celebrated=[],
            v3_diplomas=[],
            v3_eng_costume="",
            v5_bot_roam=True,
            v5_project={},
            v5_done=[],
            v8_items=[], v8_big={}, v8_news=True, v8_watch=True,
            v7_mouse=True, v7_notes=True, v7_talk=1, v7_habits={}, v7_day={}, v7_note={},
            v15_taught={}, v15_gifts={}, v15_story={}, v15_day="", v15_alone=0.0,
            v12_trust=50.0, v12_trust_day={}, v12_curio={}, v12_pocket=[],
            v6_guests_on=True, v6_guests={}, v6_rel={}, v6_grudge={}, v6_trouble="",
            v6_hours={}, v6_night="", v6_tree={}, v6_ny=0, v6_snow="", v6_season_day="", v6_nature="",
        )

    def v3_init(self):
        self.v3_scene = ""
        self.v3_scene_t = 0.0
        self.v3_scene_dur = 0.0
        self.v3_scene_manual = False
        self.v3_scene_meta = {}
        self.v3_pair_cd = {}
        self.v3_action_log = []
        self.v4_recent = []
        self.v3_last_pose = ""
        self.v3_second_t = 0.0
        self.v3_spont_next = self.t + random.uniform(700, 1200)
        self.v3_work_prep_day = ""
        self.v3_bday_prep_day = ""
        self.v3_bird_until = 0.0
        self.v3_house_issue = ""
        self.v3_visitors = []
        self.v3_visitor_until = 0.0
        self.v3_draw_sig = None
        self.v3_last_geom = None
        self.v3_res_panel = None
        self.v3_sanitize()
        self.v3_ensure_plan()

    def v3_close(self):
        win = getattr(self, "album_win", None)
        if win is not None:
            try:
                win.destroy()
            except tk.TclError:
                pass
            self.album_win = None

    def v3_sanitize(self):
        o = self.options
        pairs = o.get("v3_pairs")
        if not isinstance(pairs, dict):
            pairs = {}
        o["v3_pairs"] = {
            k: clamp(int(pairs.get(k, 0)) if isinstance(pairs.get(k, 0), (int, float)) else 0, 0, 100)
            for k in ("pet_bot", "pet_cat", "bot_cat")
        }
        pday = o.get("v3_pair_day")
        if not isinstance(pday, dict):
            pday = {}
        o["v3_pair_day"] = {
            "date": str(pday.get("date", ""))[:10],
            "pet_bot": clamp(int(pday.get("pet_bot", 0)) if isinstance(pday.get("pet_bot", 0), int) else 0, 0, 10),
            "pet_cat": clamp(int(pday.get("pet_cat", 0)) if isinstance(pday.get("pet_cat", 0), int) else 0, 0, 10),
            "bot_cat": clamp(int(pday.get("bot_cat", 0)) if isinstance(pday.get("bot_cat", 0), int) else 0, 0, 10),
        }
        prefs = o.get("v3_prefs")
        clean_prefs = {}
        for actor in ("pet", "bot", "cat"):
            arow = prefs.get(actor, {}) if isinstance(prefs, dict) else {}
            clean_prefs[actor] = {}
            for cat in ("food", "toy", "act"):
                crow = arow.get(cat, {}) if isinstance(arow, dict) else {}
                items = [(str(k)[:24], clamp(int(v), 0, 50)) for k, v in crow.items()
                         if isinstance(v, (int, float)) and v > 0 and k != "v4_circuit"]
                items.sort(key=lambda kv: kv[1], reverse=True)
                clean_prefs[actor][cat] = dict(items[:8])
        o["v3_prefs"] = clean_prefs
        wh = o.get("v3_work_hours")
        clean_wh = {}
        if isinstance(wh, dict):
            for k, v in list(wh.items())[:24]:
                if str(k).isdigit() and 0 <= int(k) < 24 and isinstance(v, (int, float)) and v > 0:
                    clean_wh[f"{int(k):02d}"] = round(min(50.0, float(v)), 3)
        o["v3_work_hours"] = clean_wh
        o["v3_work_samples"] = max(0, int(o["v3_work_samples"])) if isinstance(o.get("v3_work_samples"), int) else 0
        pets = o.get("v3_pets")
        o["v3_pets"] = {
            k: bool(pets.get(k, False)) if isinstance(pets, dict) else False
            for k in ("turtle", "hamster", "bird")
        }
        if o.get("v3_house_side") not in ("left", "right"):
            o["v3_house_side"] = "right"
        if o.get("v3_eng_costume") not in ("",) + self.V3_ENG_COSTUMES:
            o["v3_eng_costume"] = ""
        if not isinstance(o.get("v3_exam_celebrated"), list):
            o["v3_exam_celebrated"] = []
        del o["v3_exam_celebrated"][:-30]
        if not isinstance(o.get("v3_diplomas"), list):
            o["v3_diplomas"] = []
        del o["v3_diplomas"][:-8]
        if not isinstance(o.get("v3_milestones"), dict):
            o["v3_milestones"] = {}
        if not isinstance(o.get("v3_dialog_recent"), list):
            o["v3_dialog_recent"] = []
        del o["v3_dialog_recent"][:-8]

    # ---- Stage A: Pairwise relationships, favorites, work-habit learning, daily plan, dialogues ----
    def v3_today(self):
        return time.strftime("%Y-%m-%d", time.localtime(time.time()))

    def v3_pair_tier(self, pair):
        score = self.options["v3_pairs"].get(pair, 0)
        if score >= 35:
            return "Sıkı dostlar"
        if score >= 18:
            return "Yakın arkadaş"
        if score >= 6:
            return "İyi anlaşır"
        return "Yeni tanışık"

    def v3_pair_contribute(self, pair, points=1, *, completed=True, manual_preview=False, cancelled=False):
        if not completed or manual_preview or cancelled or points <= 0:
            return False
        if pair not in ("pet_bot", "pet_cat", "bot_cat"):
            return False
        if "bot" in pair and not self.options["buddy_enabled"]:
            return False
        if "cat" in pair and not self.options["pet_cat"]:
            return False
        now = time.time()
        if now < self.v3_pair_cd.get(pair, 0.0):
            return False
        today = self.v3_today()
        pday = self.options["v3_pair_day"]
        if pday.get("date") != today:
            pday.clear()
            pday.update(date=today, pet_bot=0, pet_cat=0, bot_cat=0)
        room = 3 - pday.get(pair, 0)
        if room <= 0:
            return False
        gain = min(int(points), room)
        pday[pair] = pday.get(pair, 0) + gain
        self.options["v3_pairs"][pair] = min(100, self.options["v3_pairs"].get(pair, 0) + gain)
        self.v3_pair_cd[pair] = now + 120.0
        return True

    def v3_learn_pref(self, actor, category, item):
        if actor not in ("pet", "bot", "cat") or category not in ("food", "toy", "act") or not item:
            return
        if actor == "bot" and not self.options["buddy_enabled"]:
            return
        if actor == "cat" and not self.options["pet_cat"]:
            return
        bucket = self.options["v3_prefs"][actor][category]
        key = str(item)[:24]
        bucket[key] = min(50, int(bucket.get(key, 0)) + 1)
        if len(bucket) > 8:
            lowest = min(bucket, key=bucket.get)
            del bucket[lowest]

    def v3_favorite(self, actor, category):
        bucket = self.options["v3_prefs"].get(actor, {}).get(category, {})
        if not bucket:
            return ""
        best = max(bucket, key=bucket.get)
        return best if bucket[best] >= 2 else ""

    V3_ACT_GROUP = {  # finished scene -> the life action it says something about
        "movie": "rest", "camp": "rest", "blanket": "rest", "car": "walk", "elevator": "walk", "cursor_heist": "play",
        "kitchen": "cook", "soup": "eat", "fridge": "eat", "dinner_call": "eat", "swing": "play", "dj": "play",
        "cat_keyboard": "play", "v3_hide_seek": "play", "v3_pillow_fight": "play", "v3_mimic": "play",
        "v3_cookie_theft": "play", "v3_paint_duo": "play", "pdf_read": "read", "book_added": "read",
        "aquarium_clean": "watch_fish", "hug": "invite", "jealous": "invite", "whisper": "invite",
        "charge": "charge", "plug_in": "charge", "solar_charge": "charge",
    }
    V3_LABELS = {
        "apple": "elma", "soup": "çorba", "milk": "süt", "movie": "film gecesi", "camp": "gece kampı",
        "car": "araba gezisi", "kitchen": "yumurta pişirme", "blanket": "battaniye keyfi", "charge": "şarj molası",
        "cursor_heist": "imleç şakası", "cat_keyboard": "klavyedeki kedi", "whisper": "fısıldaşma",
        "v3_hide_seek": "saklambaç", "v3_pillow_fight": "yastık savaşı", "v3_mimic": "taklit oyunu",
        "v3_paint_duo": "birlikte resim", "v3_cookie_theft": "kurabiye kovalamaca",
        "v3_umbrella_duo": "şemsiye paylaşma", "v3_bday_prep": "doğum günü hazırlığı",
    }

    def v3_label(self, code):
        """User-facing Turkish name for a stored preference code."""
        if code in self.V4_STORIES:
            return self.V4_STORIES[code][1]
        if code == "v5_project":
            return "kendi projesiyle uğraşmak"
        name = self.V3_LABELS.get(code) or self.LIFE_EVENT_TR.get(code) or self.LIFE_ACTION_TR.get(code) or code
        return name if name == code else name.lower()

    def v3_pref_bonus(self, actor, action):
        fav = self.v3_favorite(actor, "act")
        if fav and (self.V4_STORIES[fav][3] if fav in self.V4_STORIES else self.V3_ACT_GROUP.get(fav, fav)) == action and random.random() < 0.65:
            return 0.12
        return 0.0

    def v3_record_milestone(self, key, text):
        ms = self.options["v3_milestones"]
        if key in ms:
            return False
        ms[key] = {"d": self.v3_today(), "t": str(text)[:80]}
        self.cl_remember(text)
        return True

    def v3_on_scene_finished(self, kind, manual, completed):
        if not completed:
            return
        # Learn activity preference for real completed scenes
        self.v3_learn_pref("pet", "act", kind)
        if not manual:
            if kind in ("movie", "camp", "car", "dinner_call", "art_gift", "hug", "soup", "dj", "jealous",
                        "v3_hide_seek", "v3_pillow_fight", "v3_mimic", "v3_paint_duo", "v3_umbrella_duo") or kind in self.V4_STORIES:
                self.v3_pair_contribute("pet_bot", 1, completed=True, manual_preview=False)
            if kind in ("movie", "swing", "nightmare", "dinner_call", "cat_keyboard", "v3_cookie_theft") or kind in self.V4_CAT_SCENES:
                self.v3_pair_contribute("pet_cat", 1, completed=True, manual_preview=False)
                self.v3_pair_contribute("bot_cat", 1, completed=True, manual_preview=False)
        # Real first-time milestones (never invented)
        if kind == "dinner_call":
            self.v3_record_milestone("first_meal", "ilk kez birlikte akşam yemeği yedik")
        elif kind == "swing":
            self.v3_record_milestone("first_swing", "ilk kez bahçede salıncakta sallandık")
        elif kind == "camp":
            self.v3_record_milestone("first_camp", "ilk kez gece kampı kurduk")
        elif kind == "v3_paint_duo":
            self.v3_record_milestone("first_paint", "ilk kez aynı tuvale birlikte resim yaptık")
        elif kind in self.V4_STORIES:
            self.v3_record_milestone("first_" + kind, self.V4_STORIES[kind][4])

    def v3_on_focus_done(self):
        # 1. Work-habit learning (completed focus round + local hour only)
        if self.options["v3_learn_enabled"]:
            hour = f"{time.localtime(time.time()).tm_hour:02d}"
            wh = self.options["v3_work_hours"]
            for k in list(wh):
                wh[k] = round(wh[k] * 0.94, 3)
                if wh[k] < 0.15:
                    del wh[k]
            wh[hour] = round(min(50.0, wh.get(hour, 0.0) + 1.0), 3)
            self.options["v3_work_samples"] += 1
        # 2. Collectible diplomas from total completed focus hours
        total_rounds = sum(v for v in self.options["focus_log"].values() if type(v) is int and v > 0)
        hours = total_rounds * (self.POMODORO_WORK_SECONDS / 3600.0)
        earned = self.options["v3_diplomas"]
        for req_h, title in self.V3_DIPLOMAS:
            if hours >= req_h and title not in earned:
                earned.append(title)
                self.cl_remember(f"{title} kazandık")
                self.v7_tell(f"Yeni diploma kazanıldı: {title}!", 4.5)

    def v3_learned_peak_hour(self):
        if not self.options["v3_learn_enabled"] or self.options["v3_work_samples"] < 4:
            return None
        wh = self.options["v3_work_hours"]
        if not wh:
            return None
        best = max(wh, key=wh.get)
        return int(best) if wh[best] >= 2.0 else None

    def v3_set_learning(self, enabled):
        self.options["v3_learn_enabled"] = bool(enabled)
        self.save()

    def v3_reset_learned(self):
        self.options["v3_work_hours"] = {}
        self.options["v3_work_samples"] = 0
        self.options["v3_prefs"] = {
            "pet": {"food": {}, "toy": {}, "act": {}},
            "bot": {"food": {}, "toy": {}, "act": {}},
            "cat": {"food": {}, "toy": {}, "act": {}},
        }
        self.save()
        self.tell("Öğrenilmiş saat ve favori istatistikleri sıfırlandı.", 3.5)

    def v3_ensure_plan(self, now=None, force=False):
        now = time.time() if now is None else now
        today = time.strftime("%Y-%m-%d", time.localtime(now))
        plan = self.options.get("v3_plan")
        rainy = self.life_rainy() or self.ag_weather_kind() in ("rain", "storm")
        energy = self.life_need("pet", "energy") if hasattr(self, "life_need") else self.options.get("energy", 80.0)
        places = self.life_places() if hasattr(self, "life_places") else set()
        sig = (today, rainy, energy < 40, "kitchen" in places, "balcony" in places,
               self.options["buddy_enabled"], bool(self.options["pet_cat"]))
        if not force and isinstance(plan, dict) and plan.get("date") == today and plan.get("sig") == list(sig):
            return plan["items"]
        items = []
        fav_food = self.v3_favorite("pet", "food")
        food_tr = {"apple": "elma", "soup": "çorba", "milk": "süt"}.get(fav_food, "kahvaltı")
        if "kitchen" in places:
            items.append({"slot": "Sabah", "what": f"Mutfakta {food_tr}", "why": "Mutfak açık ve güne enerji toplamak için"})
        else:
            items.append({"slot": "Sabah", "what": "Kahve ve masa hazırlığı", "why": "Sakin başlangıç için"})
        if rainy:
            items.append({"slot": "Öğle", "what": "İçeride kitap ve resim", "why": "Dışarıda yağmur var"})
        elif energy < 40:
            items.append({"slot": "Öğle", "what": "Kısa şekerleme", "why": "Enerji düşük"})
        elif "balcony" in places:
            items.append({"slot": "Öğle", "what": "Balkonda mola", "why": "Hava açık ve balkon hazır"})
        else:
            items.append({"slot": "Öğle", "what": "Oyun ve kısa yürüyüş", "why": "Enerji yerinde"})
        if self.options["buddy_enabled"] and self.options["pet_cat"]:
            items.append({"slot": "Akşam", "what": "Hep birlikte sofra ve sohbet", "why": "Üçlü ekip evde"})
        elif self.options["buddy_enabled"]:
            items.append({"slot": "Akşam", "what": "Mini Codex ile akşam molası", "why": "İkili sohbet zamanı"})
        else:
            items.append({"slot": "Akşam", "what": "Sakin okuma ve uyku rutini", "why": "Günü huzurla kapatmak için"})
        self.options["v3_plan"] = {"date": today, "sig": list(sig), "items": items[:4]}
        return items[:4]

    def v3_pick_dialogue(self, manual=False):
        buddy = self.options["buddy_enabled"]
        candidates = []
        # 1. Real milestones ONLY (never invent unrecorded memories)
        ms = self.options["v3_milestones"]
        if "first_meal" in ms:
            candidates.append(("ms_meal", "İlk birlikte yemeğimizi hatırlıyor musun?", "Evet, masa sıcacıktı!"))
        if "first_swing" in ms:
            candidates.append(("ms_swing", "Bahçedeki ilk salıncak turumuz çok keyifliydi.", "Bir daha sallanalım!"))
        if "first_repair" in ms:
            candidates.append(("ms_repair", "İlk tamirimizi hâlâ unutmadım.", "Vidayı tam kıvamında sıktık!"))
        if "first_camp" in ms:
            candidates.append(("ms_camp", "İlk kamp ateşinde marshmallow şahaneydi.", "Yıldızlar da çok parlaktı!"))
        # 2. Daily plan & mood & relationship tier
        plan = self.v3_ensure_plan()
        if plan:
            p0 = plan[0]
            candidates.append(("plan_0", f"Bugünün planı: {p0['what'].lower()}.", f"Harika, {p0['why'].lower()}!"))
        tier = self.v3_pair_tier("pet_bot")
        if self.options["v3_pairs"].get("pet_bot", 0) >= 6:
            candidates.append(("tier_pb", f"Seninle artık {tier.lower()} olduk.", "Aynı masada kod yazmak çok güzel!"))
        fav_act = self.v3_favorite("pet", "act")
        if fav_act:
            candidates.append(("fav_act", f"Bu aralar en çok {self.v3_label(fav_act)} hoşuma gidiyor.", "Bence de çok yakışıyor!"))
        if self.options["pet_cat"]:
            cat = self.options["pet_cat"]
            candidates.append(("cat_talk", f"{cat} bugün çok keyifli görünüyor.", "Akvaryumu izlemeye bayılıyor."))
        candidates.append(("calm_1", "Bugün tempo gayet güzel gidiyor.", "Arada kısa mola vermeyi unutmayalım."))
        recent = self.options["v3_dialog_recent"]
        fresh = [c for c in candidates if c[0] not in recent[-4:]] or candidates
        key, line1, line2 = random.choice(fresh)
        recent.append(key)
        del recent[:-8]
        text = f"Clawd: {line1}\nMini Codex: {line2}" if buddy else f"Clawd: {line1}"
        self.tell(text, 5.5)
        return text

    def v3_draw_caption(self):
        if self.caption_end <= self.t or not self.caption:
            return
        wl, wt, wr, wb = self.area
        max_w = min(228, max(120, wr - wl - 24))
        c = self.c
        tmp_x = clamp(CX, wl - self.x + max_w / 2 + 12, wr - self.x - max_w / 2 - 12)
        tmp_x = clamp(tmp_x, max_w / 2 + 8, W - max_w / 2 - 8)
        # Avoid overlapping Pomodoro/sticky top bar (BODY_Y - 78..-58) and doorstep badge (BODY_Y + 8..30)
        has_top_bar = bool(self.extras_focus)
        y = BODY_Y - (106 if has_top_bar else 12 * P)
        text = c.create_text(tmp_x, y, text=self.caption, font=("Segoe UI", -12, "bold"),
                             fill="#3A2921", width=max_w, justify="center")
        left, top, right, bottom = c.bbox(text)
        # Keep box completely inside screen work_area vertical & horizontal bounds
        dx = 0.0
        if self.x + left - 10 < wl + 4:
            dx = (wl + 4) - (self.x + left - 10)
        elif self.x + right + 10 > wr - 4:
            dx = (wr - 4) - (self.x + right + 10)
        dy = 0.0
        if self.y + top - 6 < wt + 4:
            # Place below character/badge instead of clipping off screen top
            below_y = BODY_Y + (52 if self.world_pet_in_house() else FEET + 24)
            dy = below_y - top
        if self.y + bottom + dy + 6 > wb - 4:
            dy -= (self.y + bottom + dy + 6) - (wb - 4)
        if dx or dy:
            c.move(text, dx, dy)
            left, top, right, bottom = c.bbox(text)
        shape = c.create_rectangle(left - 9, top - 5, right + 9, bottom + 5,
                                   fill="#FFF7E9", outline="#D99979", width=2)
        c.tag_lower(shape, text)

    # ---- Stage B: 7 New Character Interaction Scenes ----
    def v3_hides_desktop_buddy(self):
        return self.v3_scene in ("v3_hide_seek", "v3_pillow_fight", "v3_mimic", "v3_paint_duo", "v3_umbrella_duo", "v3_bday_prep") or self.v3_scene in self.V4_STORIES or self.v3_scene == "v5_project"

    def v3_cat_override(self):
        return self.v3_scene == "v3_cookie_theft" or self.v3_scene in self.V4_CAT_SCENES

    def v3_on_user_action(self):
        if self.v3_scene and not self.v3_scene_manual:
            self.v3_end_scene(completed=False)

    def v3_end_scene(self, completed=False):
        was = self.v3_scene
        was_manual = self.v3_scene_manual
        self.v3_scene = ""
        self.v3_scene_t = 0.0
        self.v3_scene_dur = 0.0
        self.v3_scene_manual = False
        self.v3_scene_meta = {}
        if was_manual and self.manual_end > self.t:
            self.manual_end = self.t
        if was:
            self.v3_on_scene_finished(was, was_manual, completed=completed)
            self.v6_after(was, was_manual, completed)
            self.extras_repaint_home()

    def v3_days_until_birthday(self, now=None):
        bday = self.options.get("birthday", "")
        if not bday or len(bday) != 5 or bday[2] != "-":
            return None
        try:
            mm, dd = int(bday[:2]), int(bday[3:])
            now_s = time.localtime(time.time() if now is None else now)
            today = date(now_s.tm_year, now_s.tm_mon, now_s.tm_mday)
            target = date(today.year, mm, dd)
            if target < today:
                target = date(today.year + 1, mm, dd)
            return (target - today).days
        except ValueError:
            return None

    def v3_play(self, scene, manual=False) -> bool:
        if scene not in self.V3_SCENES:
            return False
        if self.buddy_closing or self.state == "held":
            return False
        # Birthday secret prep NEVER asks for a date or runs if birthday is unset
        if scene == "v3_bday_prep" and not self.options.get("birthday"):
            if manual:
                self.tell("Doğum günü ayarlı değil — gizli hazırlık kapalı.", 3.0)
            return False
        if not manual:
            if self.world_busy() or self.extras_focus or self.state not in ("idle", "sit"):
                return False
        else:
            if self.world_scene:
                self.world_end_scene()
            if self.ag_scene:
                self.ag_end_scene()
            if self.v3_scene:
                self.v3_end_scene(completed=False)
        if not self.on_ground():
            return False
        if scene in ("v6_sulk", "v6_makeup") and not (self.options["buddy_enabled"] or self.options["pet_cat"]):
            if manual:
                self.tell("Küsecek kimsem yok ki.", 2.4)
            return False
        if self.perch:
            self.leave_perch()
            self.y = self.ground
        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])
        durs = {
            "v3_hide_seek": 7.5, "v3_pillow_fight": 7.0, "v3_mimic": 7.0,
            "v3_paint_duo": 8.0, "v3_cookie_theft": 7.5, "v3_umbrella_duo": 7.5,
            "v3_bday_prep": 7.0,
        }
        caps = {
            "v3_hide_seek": "Saklambaç! 1… 2… 3… geliyorum!",
            "v3_pillow_fight": "Yastık savaşı başladı!" if buddy else "Yumuşacık yastık keyfi!",
            "v3_mimic": "Mini Codex hareketlerimi taklit ediyor!" if buddy else "Kendi hareketimi deniyorum!",
            "v3_paint_duo": "Aynı tuvale birlikte resim yapıyoruz!" if buddy else "Yeni bir tablo çiziyorum!",
            "v3_cookie_theft": f"{self.options['pet_cat']} kurabiyeyi kaptı kaçıyor!" if has_cat else "Kurabiye yuvarlandı, yakalıyorum!",
            "v3_umbrella_duo": "Yağmurda şemsiyeyi paylaşıyoruz!" if buddy else "Yağmurda şemsiyemi açtım!",
            "v3_bday_prep": "Şşş… doğum günü için gizli hazırlık!",
        }
        if scene == "v5_project":
            caps[scene] = self.v7_opening()
            durs[scene] = 12.0 if self.v7_turn == "fail" else 10.0
        durs.update({code: row[2] for code, row in self.V4_STORIES.items()})
        caps.update({code: row[5] for code, row in self.V4_STORIES.items()})
        if (scene == "v3_cookie_theft" or scene in self.V4_CAT_SCENES) and self.ag_cat_state != "home":
            self.ag_cat_return_home()
        self.v3_scene = scene
        self.v3_scene_t = 0.0
        self.v3_scene_dur = durs[scene]
        self.v3_scene_manual = bool(manual)
        self.v4_recent = (self.v4_recent + [scene])[-4:]
        self.v3_scene_meta = {
            "beat": 0,
            "phase": "start",
            "log": list(self.v3_action_log[-4:]) or ["wave", "hop", "sit"],
        }
        self.state, self.act, self.following, self.timer = "idle", None, None, self.v3_scene_dur
        if manual:
            self.manual_end = max(self.manual_end, self.t + self.v3_scene_dur)
        self.v6_cast = self.v6_who() or ("bot" if buddy else "cat")
        self.tell(self.v4_line(caps[scene]), 3.0)
        self.extras_repaint_home()
        return True

    def v3_step(self, dt):
        # Record short bounded pose log for delayed mimic (NO keystrokes/screen)
        pose = self.act if (self.state == "act" and self.act) else self.state
        if pose != self.v3_last_pose and pose in ("walk", "sit", "fly", "dance", "coffee", "read", "idle"):
            self.v3_last_pose = pose
            self.v3_action_log.append(pose)
            del self.v3_action_log[:-6]

        # Active v3 scene step
        if self.v3_scene:
            if self.state == "held" or (not self.v3_scene_manual and (self.extras_focus)):
                self.v3_end_scene(completed=False)
            else:
                self.v3_scene_t += dt
                sc, age = self.v3_scene, self.v3_scene_t
                if sc == "v3_hide_seek" and age >= 3.6 and self.v3_scene_meta.get("phase") == "start":
                    self.v3_scene_meta["phase"] = "found"
                    self.happy = 2.0
                    self.say("!", 1.4, True)
                    self.tell("Sobe! Seni buldum!", 2.5)
                elif sc == "v3_pillow_fight" and age >= 4.2 and self.v3_scene_meta.get("phase") == "start":
                    self.v3_scene_meta["phase"] = "truce"
                    self.happy = 2.0
                    self.say("heart", 1.8, True)
                    self.tell("Tüyler uçuştu, ateşkes!", 2.4)
                elif sc == "v3_paint_duo" and age >= 5.2 and self.v3_scene_meta.get("phase") == "start":
                    self.v3_scene_meta["phase"] = "done"
                    self.happy = 2.0
                    self.tell("Tablomuz harika oldu!", 2.4)
                elif sc == "v3_cookie_theft":
                    if age < 4.5:
                        self.x = clamp(self.x + 95 * dt, self.xmin, self.xmax)
                    elif self.v3_scene_meta.get("phase") == "start":
                        self.v3_scene_meta["phase"] = "share"
                        self.happy = 1.8
                        self.tell("Tamam, kurabiyeyi paylaşalım!", 2.5)
                elif sc in self.V4_STORIES:
                    self.v4_step(sc, age, dt)
                elif sc == "v5_project":
                    self.v5_project_step(age, dt)
                if self.v3_scene_t >= self.v3_scene_dur:
                    self.v3_end_scene(completed=True)

        # Once-per-second lightweight periodic checks
        if self.t < self.v3_second_t:
            return
        self.v3_second_t = self.t + 1.0
        now = time.time()
        local = time.localtime(now)
        today = time.strftime("%Y-%m-%d", local)
        self.v3_ensure_plan(now)

        # Post-exam one-time celebration (Stage D)
        self.v3_check_exam_celebration(today)

        # Clear expired visitors
        if self.v3_visitors and self.t >= self.v3_visitor_until:
            self.v3_visitors = []
            self.extras_repaint_home()

        if self.world_busy() or self.extras_focus or self.state not in ("idle", "sit"):
            return

        # Learned work-hour optional coffee & desk prep (NEVER starts Pomodoro)
        peak = self.v3_learned_peak_hour()
        if peak is not None and local.tm_hour == peak and self.v3_work_prep_day != today:
            self.v3_work_prep_day = today
            self.extras_study_until = max(self.extras_study_until, self.t + 10.0)
            self.say("coffee", 2.5, True)
            self.tell("Alışık olduğun çalışma saati, masanı ve kahveni hazırladım!", 4.5)
            return

        # Secret birthday prep 1-3 days before set birthday (NEVER asks if unset)
        days_bday = self.v3_days_until_birthday(now)
        if days_bday is not None and 1 <= days_bday <= 3 and self.v3_bday_prep_day != today:
            self.v3_bday_prep_day = today
            if self.v3_play("v3_bday_prep", manual=False):
                return

        # Rare spontaneous memory/plan dialogue (toggleable)
        if self.options["v3_spontaneous_mem"] and self.t >= self.v3_spont_next and self.caption_end <= self.t:
            self.v3_spont_next = self.t + random.uniform(900, 1500)
            self.v3_pick_dialogue(manual=False)

    def v3_check_exam_celebration(self, today_str):
        exams = self.options.get("exams", [])
        if not exams:
            return False
        try:
            today = date.fromisoformat(today_str)
        except ValueError:
            return False
        celebrated = self.options["v3_exam_celebrated"]
        for raw in exams:
            if raw in celebrated:
                continue
            try:
                ex_day = date.fromisoformat(raw)
            except ValueError:
                continue
            gap = (today - ex_day).days
            if 1 <= gap <= 3:
                celebrated.append(raw)
                del celebrated[:-30]
                self.save()
                if self.on_ground() and not self.world_busy() and not self.extras_focus:
                    self.happy = 3.0
                    self.say("star", 2.5, True)
                    self.v7_tell(f"{raw} sınavını atlattın, tebrikler {AD}!", 5.0)
                    for _ in range(18):
                        self.add_particle(0, -P * 2, random.uniform(-120, 120),
                                          random.uniform(-280, -120), "paper" + str(random.randrange(5)),
                                          random.uniform(0.8, 1.4), 520)
                return True
        return False

    # ---- Stage C: Home life, optional house pets, secret basement, toy train, maintenance ----
    def v3_house_bottom_pad(self):
        return 34 if self.options.get("v3_basement") else 0

    def v3_toggle_basement(self):
        self.options["v3_basement"] = not self.options["v3_basement"]
        self.extras_repaint_home()
        self.save()
        self.tell("Gizli bodrum açıldı!" if self.options["v3_basement"] else "Gizli bodrum kapatıldı.", 2.6)

    def v3_toggle_train(self):
        self.options["v3_train"] = not self.options["v3_train"]
        self.extras_repaint_home()
        self.save()

    def v3_toggle_pet(self, kind):
        if kind in self.options["v3_pets"]:
            self.options["v3_pets"][kind] = not self.options["v3_pets"][kind]
            self.extras_repaint_home()
            self.save()

    def v3_set_house_side(self, side):
        if side in ("left", "right"):
            self.options["v3_house_side"] = side
            self.house_geometry = None
            self.house_check = 0.0
            self.extras_repaint_home()
            self.save()

    def v3_trigger_bird(self):
        self.v3_bird_until = self.t + 6.5
        self.tell("Postacı kuş mektup getirdi!", 3.0)
        self.extras_repaint_home()

    def v3_trigger_issue(self, kind="faucet"):
        self.v3_house_issue = kind if kind in ("faucet", "bulb") else "faucet"
        msg = "Mutfak musluğu damlıyor! Tıklayıp sıkabilirsin." if self.v3_house_issue == "faucet" else "Ampul titriyor! Tıklayıp değiştirebilirsin."
        self.tell(msg, 3.2)
        self.extras_repaint_home()

    def v3_summon_visitor(self):
        pool = ("Kirpi", "Kurbağa", "Baykuş")
        pick = random.choice([g for g in pool if g not in self.v3_visitors] or list(pool))
        self.v3_visitors = (self.v3_visitors + [pick])[-2:]  # bounded max 2 concurrent visitors
        self.v3_visitor_until = self.t + 16.0
        self.tell(f"Kapıya minik bir {pick.lower()} misafir geldi!", 3.0)
        self.extras_repaint_home()

    def v3_issue_box(self):
        items = self.options["furnishings"]
        if self.v3_house_issue == "faucet":
            if "Üçüncü kat" in items and "Mutfak" in items:
                return (37, -33, 45, -24)
            return (10, 38, 18, 45)
        if self.v3_house_issue == "bulb":
            return (36, 19, 44, 26)
        return None

    def v3_house_click(self, cx, cy):
        hx, hy = cx / 2.0, cy / 2.0
        box = self.v3_issue_box()
        if box is not None and box[0] <= hx <= box[2] and box[1] <= hy <= box[3]:
            fixed = self.v3_house_issue
            self.v3_house_issue = ""
            self.v3_record_milestone("first_repair", "ilk kez birlikte tamir yaptık")
            self.v3_pair_contribute("pet_bot", 1, completed=True)
            self.tell("Musluğu sıktım, artık damlamıyor!" if fixed == "faucet" else "Yeni ampulü taktım, pırıl pırıl!", 3.0)
            self.extras_repaint_home()
            return True
        return False

    def v3_house_signature(self):
        pets = self.options["v3_pets"]
        animated = (
            self.options["v3_train"]
            or self.t < self.v3_bird_until
            or bool(self.v3_house_issue)
            or bool(self.v3_visitors)
            or any(pets.values())
        )
        return (
            animated,
            self.options["v3_basement"],
            self.options["v3_train"],
            self.options["v3_house_side"],
            self.v3_house_issue,
            tuple(self.v3_visitors),
            tuple(sorted(pets.items())),
            self.t < self.v3_bird_until,
        )
