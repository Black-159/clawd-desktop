"""Ortak olaylar ve ev içi sahneler.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Dunya:
    # ---------------- world visual & games integration (world_) ----------------
    WORLD_EVENTS = (
        "hug", "jealous", "soup", "nightmare", "art_gift", "family_photo",
        "dream", "fridge", "book_added", "aquarium_clean", "blackout",
        "elevator", "swing", "solar_charge", "dinner_call", "plug_in",
        "pdf_read", "dj", "delivery", "router", "recycle", "screenshot_pose",
    )
    WORLD_SLEEP_EVENTS = ("nightmare", "dream")
    WORLD_HOUSE_EVENTS = ("aquarium_clean", "blackout", "elevator", "solar_charge", "dinner_call", "book_added")

    def world_defaults(self):
        self.options.update(
            world_family_photo={"shown": False, "bot": False, "cat": False},
            world_books=0,
            world_fridge_food="",
        )

    def world_init(self):
        self.world_scene = ""
        self.world_scene_t = 0.0
        self.world_scene_dur = 0.0
        self.world_scene_manual = False
        self.world_scene_meta = {}
        self.world_last_event_id = 0
        self.world_seen_ids = []
        self.world_snap = None
        self.world_snap_next = 0.0
        self.world_menu_open = False
        self.world_fridge_menu = None
        self.world_pet_called_until = 0.0
        # Normalize persisted family photo & books
        photo = self.options.get("world_family_photo")
        if not isinstance(photo, dict):
            self.options["world_family_photo"] = {"shown": False, "bot": False, "cat": False}
        else:
            self.options["world_family_photo"] = {
                "shown": bool(photo.get("shown", False)),
                "bot": bool(photo.get("bot", False)),
                "cat": bool(photo.get("cat", False)),
            }
        books = self.options.get("world_books", 0)
        self.options["world_books"] = max(0, int(books)) if type(books) is int else 0

    def world_on_user_action(self):
        self.world_pet_called_until = self.t + 15.0
        if self.world_scene and not self.world_scene_manual:
            self.world_end_scene()

    def world_busy(self) -> bool:
        return bool(
            self.world_scene
            or self.v3_scene
            or self.world_menu_open
            or self.ag_blocks_pick()
            or self.buddy_scene
            or self.buddy_closing
            or self.house_drag
            or self.extras_drag_cookie
            or self.magic_star_drag
            or self.hidden
            or self.state == "held"
            or self.t < self.manual_end
            or self.t < max(self.cl_welcome_until, self.cl_broom_until, self.cl_sign_until)
        )

    def world_needs_fast_tick(self):
        return bool(self.world_scene)

    def world_poll_snapshot(self, force=False):
        if not force and self.t < self.world_snap_next:
            return self.world_snap
        self.world_snap_next = self.t + 0.45
        fn = getattr(self, "life_snapshot", None)
        if not callable(fn):
            self.world_snap = None
            return None
        try:
            data = fn()
            self.world_snap = data if isinstance(data, dict) else None
        except Exception:
            self.world_snap = None
        return self.world_snap

    def world_snap_actors(self):
        if not self.options["house_enabled"]:
            return {}
        snap = self.world_snap
        if not isinstance(snap, dict) or not snap.get("enabled", True):
            return {}
        raw = snap.get("actors")
        if not isinstance(raw, dict):
            return {}
        out = {}
        for key in ("pet", "bot", "cat"):
            if key == "bot" and not self.options["buddy_enabled"]:
                continue
            if key == "cat" and not self.options["pet_cat"]:
                continue
            info = raw.get(key)
            if isinstance(info, dict):
                out[key] = (str(info.get("action", "idle")), str(info.get("place", "living")))
        return out

    def world_pet_in_house(self):
        if not self.options["house_enabled"] or self.hidden or self.v3_scene:
            return False
        if self.house_bed:
            return self.house_mini_bed() and self.house_visible and not self.ag_night_phase
        if (self.buddy_scene or self.ag_scene or self.ag_night_phase
                or self.ag_storm_hiding or self.state not in ("idle", "sit", "walk")
                or self.t < self.world_pet_called_until or self.t < self.manual_end
                or self.extras_cookie or self.magic_star or self.album_pending is not None
                or self.t < self.extras_study_until
                or (self.t < self.extras_cat_until and self.extras_cat_mood in ("kavga", "barış"))):
            return False
        if self.world_scene:
            return self.world_scene in ("dinner_call", "elevator")
        actors = self.world_snap_actors()
        pet = actors.get("pet")
        return bool(pet and pet[1] != "desktop")

    def world_bot_in_house(self):
        if self.v5_bot:
            return False
        if not self.options["buddy_enabled"] or not self.options["house_enabled"] or self.v3_hides_desktop_buddy():
            return False
        if self.ag_scene or self.buddy_scene:
            return False
        if self.world_scene in ("aquarium_clean", "solar_charge", "dinner_call", "elevator"):
            return True
        if self.world_scene:
            return False
        actors = self.world_snap_actors()
        bot = actors.get("bot")
        return bool(bot and bot[1] != "desktop")

    def world_cat_in_house(self):
        if not self.options["pet_cat"] or not self.options["house_enabled"]:
            return False
        if self.ag_cat_state != "home" or self.t < self.extras_cat_until:
            return False
        if self.world_scene in ("nightmare", "family_photo"):
            return False
        if self.world_scene in ("dinner_call", "swing"):
            return True
        actors = self.world_snap_actors()
        cat = actors.get("cat")
        return bool(cat and cat[1] != "desktop")

    def world_cat_override(self):
        return bool(self.world_cat_in_house() or self.world_scene in ("nightmare", "swing", "family_photo"))

    def world_hides_desktop_buddy(self):
        return bool(
            self.world_bot_in_house()
            or self.world_scene in (
                "hug", "jealous", "soup", "art_gift", "family_photo", "plug_in",
                "dj", "router", "dinner_call", "aquarium_clean", "solar_charge", "elevator",
            )
        )

    def world_end_scene(self):
        was = self.world_scene
        was_manual = self.world_scene_manual
        self.world_scene = ""
        self.world_scene_t = 0.0
        self.world_scene_dur = 0.0
        self.world_scene_manual = False
        self.world_scene_meta = {}
        if was_manual and self.manual_end > self.t:
            self.manual_end = self.t
        if was:
            self.extras_repaint_home()

    def world_play(self, event, event_id, *, manual=False) -> bool:
        if event not in self.WORLD_EVENTS:
            return False
        if self.buddy_closing or self.state == "held":
            return False
        if not manual:
            # Strict monotonic/duplicate rejection for automatic events
            if event_id in self.world_seen_ids:
                return False
            if isinstance(event_id, int) and event_id > 0 and event_id <= self.world_last_event_id:
                return False
            # Sleep-only vs awake-only separation (never wake sleeping Clawd)
            if event in self.WORLD_SLEEP_EVENTS:
                if self.state != "sleep":
                    return False
                if self.world_scene or self.world_menu_open or self.hidden:
                    return False
            else:
                if self.state == "sleep":
                    return False
                if self.extras_focus and event != "book_added":
                    return False
                if event != "book_added" and self.world_busy():
                    return False
                if event != "book_added" and self.state not in ("idle", "sit", "walk", "act"):
                    return False
            # Avoid duplicating existing reactions for the same cue
            if event == "hug" and (self.act == "welcome" or self.t < self.cl_welcome_until):
                return False
            if event == "delivery" and self.buddy_scene == "parcel":
                return False
            if event == "plug_in" and (self.act == "plug" or self.ag_scene == "charge"):
                return False
            self.world_seen_ids.append(event_id)
            del self.world_seen_ids[:-64]
            if isinstance(event_id, int) and event_id > self.world_last_event_id:
                self.world_last_event_id = event_id
        else:
            # Manual preview runs cleanly without consuming the life event_id
            if self.v3_scene:
                self.v3_end_scene(completed=False)
            if self.world_scene:
                self.world_end_scene()
            if self.ag_scene:
                self.ag_end_scene()
            if self.ag_night_phase:
                self.ag_night_phase = ""

        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])
        durations = {
            "hug": 5.5, "jealous": 7.0, "soup": 7.5, "nightmare": 7.5,
            "art_gift": 7.0, "family_photo": 6.0, "dream": 8.0, "fridge": 5.0,
            "book_added": 4.5, "aquarium_clean": 7.5, "blackout": 8.0,
            "elevator": 6.5, "swing": 7.5, "solar_charge": 6.5, "dinner_call": 8.5,
            "plug_in": 6.0, "pdf_read": 7.0, "dj": 7.0, "delivery": 6.5,
            "router": 7.0, "recycle": 6.5, "screenshot_pose": 5.0,
        }
        captions = {
            "hug": "Seni çok özledim! ♥",
            "jealous": "Hıh! Beni de sev!" if (buddy or has_cat) else "Ben de biraz ilgi isterim!",
            "soup": "Sıcak çorba ve termometre getirdim!" if buddy else "Sıcak çorba iyi gelecek!",
            "nightmare": f"{self.options['pet_cat']} yanına kıvrıldı…" if has_cat else "Yıldızlı yastıkla rahat uyku…",
            "art_gift": "Sana gizlice bir piksel resim çizdik!" if buddy else "Sana sürpriz bir resim çizdim!",
            "family_photo": "Aile fotoğrafımız duvara asıldı!",
            "dream": "Minik bir macera rüyası…",
            "fridge": "Buzdolabından taze atıştırmalık!",
            "book_added": "Kütüphaneye yeni bir kitap eklendi!",
            "aquarium_clean": "Mini Codex dalgıç olup akvaryumu temizliyor!" if buddy else "Akvaryum pırıl pırıl oldu!",
            "blackout": "Eyvah, elektrikler kesildi! Mum yakalım…",
            "elevator": "Minik asansör katlar arasında!",
            "swing": f"Bahçede {self.options['pet_cat']} ile salıncak!" if has_cat else "Bahçede salıncak keyfi!",
            "solar_charge": "Çatıdaki güneş paneli şarj ediyor!",
            "dinner_call": "Yemek hazır! Haydi sofraya!",
            "plug_in": "Fiş takıldı, Mini Codex de şarja geçti!" if buddy else "Güç geldi, enerji doluyor!",
            "pdf_read": "Gözlükleri taktım, PDF'i inceliyorum…",
            "dj": "DJ sahnesi! Yeni parça çalıyor ♪",
            "delivery": "Küçük kargo kamyonu yolda!",
            "router": "İnternet mi gitti? Modemi kontrol ediyorum!",
            "recycle": "Çöp kutusunu toparlıyormuş gibi yapıyorum…",
            "screenshot_pose": "Peynir! Ekran görüntüsü pozu!",
        }

        if event in ("nightmare", "swing", "family_photo", "dinner_call") and self.ag_cat_state != "home":
            self.ag_cat_return_home()
        if event == "family_photo":
            self.options["world_family_photo"] = {"shown": True, "bot": bool(buddy), "cat": bool(has_cat)}
            self.save()
        if event == "book_added" and not callable(getattr(self, "life_snapshot", None)):
            self.options["world_books"] = min(999, self.options["world_books"] + 1)
            self.save()

        self.world_scene = event
        self.world_scene_t = 0.0
        self.world_scene_dur = durations[event]
        self.world_scene_manual = bool(manual)
        self.world_scene_meta = {"food": self.options.get("world_fridge_food", "apple") or "apple"}
        if event not in self.WORLD_SLEEP_EVENTS and event != "book_added" and self.on_ground():
            if self.perch:
                self.leave_perch()
                self.y = self.ground
            if event in ("pdf_read", "dj", "art_gift", "family_photo", "dinner_call"):
                self.state, self.act, self.following = "sit", None, None
            elif self.state != "sleep":
                self.state, self.act, self.following = "idle", None, None
            self.timer = max(self.timer, self.world_scene_dur)
        if manual and event not in self.WORLD_SLEEP_EVENTS:
            self.manual_end = max(self.manual_end, self.t + self.world_scene_dur)
        self.tell(captions[event], 3.0)
        self.extras_repaint_home()
        return True

    def world_step(self, dt):
        prev_snap = self.world_snap
        snap = self.world_poll_snapshot()
        if snap != prev_snap:
            self.extras_repaint_home()
        if not self.world_scene:
            return
        if self.state == "held":
            self.world_end_scene()
            return
        self.world_scene_t += dt
        ev = self.world_scene
        age = self.world_scene_t
        if ev == "hug" and age < 2.2:
            gap = clamp(self.ptr[0] - CX, self.xmin, self.xmax) - self.x
            self.x += clamp(gap, -220 * dt, 220 * dt)
            if abs(gap) < 20:
                self.happy = 1.5
        elif ev == "jealous" and age >= 3.8 and not self.world_scene_meta.get("made_up"):
            self.world_scene_meta["made_up"] = True
            self.happy = 2.0
            self.say("heart", 2.0, True)
            self.tell("Tamam, barıştık! ♥", 2.4)
        elif ev == "blackout" and age >= 6.0 and not self.world_scene_meta.get("restored"):
            self.world_scene_meta["restored"] = True
            self.happy = 1.8
            self.tell("Elektrikler geldi!", 2.2)
            self.extras_repaint_home()
        elif ev == "router" and age >= 4.2 and not self.world_scene_meta.get("fixed"):
            self.world_scene_meta["fixed"] = True
            self.happy = 1.8
            self.tell("Modemi açıp kapattım, yeşil ışık yandı!", 2.5)
        elif ev == "dinner_call" and age >= 3.0 and not self.world_scene_meta.get("seated"):
            self.world_scene_meta["seated"] = True
            self.tell("Herkes sofrada, afiyet olsun!", 2.8)
            self.extras_repaint_home()
        if self.world_scene_t >= self.world_scene_dur:
            self.v3_on_scene_finished(ev, self.world_scene_manual, completed=True)
            self.world_end_scene()

    # ---------------- menus & refrigerator interaction ----------------
    def world_menu(self, menu):
        """Bütün sahneler tek başlıkta: (başlık, başlatan, (kod, ad)…)."""
        panel = tk.Menu(menu, tearoff=0, font=("Segoe UI", 10))
        def section(title):
            sub = tk.Menu(panel, tearoff=0, font=("Segoe UI", 10))
            panel.add_cascade(label=title, menu=sub)
            return sub
        def world(sub, *rows):
            for code, label in rows:
                sub.add_command(label=label, command=lambda c=code: self.world_play(c, 0, manual=True))
        stories = section("Kısa hikâyeler")
        for code, row in self.V4_STORIES.items():
            stories.add_command(label=row[0], command=lambda c=code: self.v3_play(c, manual=True))
        world(section("Duygular"), ("hug", "Ayrılık sonrası sarılma"), ("jealous", "Tatlı kıskançlık ve barışma"),
              ("soup", "Hapşırıkta çorba ve termometre"), ("art_gift", "Gizli piksel resim hediyesi"),
              ("family_photo", "Aile fotoğrafını duvara as"), ("dream", "Macera rüya baloncuğu"))
        home = section("Evde")
        home.add_command(label="Gece rutini", command=lambda: self.ag_start_night_routine(manual=True))
        home.add_command(label="Yumurta pişir", command=lambda: self.ag_start_scene("kitchen", manual=True, burnt=False))
        home.add_command(label="Yumurta yakıp toparla", command=lambda: self.ag_start_scene("kitchen", manual=True, burnt=True))
        home.add_command(label="Film gecesi", command=lambda: self.ag_start_scene("movie", manual=True))
        world(home, ("dinner_call", "Akşam yemeği çağrısı ve sofra"), ("book_added", "Kütüphaneye kitap ekle"),
              ("aquarium_clean", "Dalgıç akvaryum temizliği"), ("blackout", "Elektrik kesintisi ve mum"),
              ("elevator", "Minik asansör turu"), ("solar_charge", "Çatı güneş paneli şarjı"))
        out = section("Dışarıda")
        for code, label in (("car", "Minik arabayla gezinti"), ("camp", "Gece kampı ve marshmallow"),
                            ("cursor_heist", "Sahte imleci kapıp kaç")):
            out.add_command(label=label, command=lambda c=code: self.ag_start_scene(c, manual=True))
        world(section("Bilgisayar"), ("plug_in", "Fişe takılınca şarj"), ("pdf_read", "Gözlükle PDF okuma"),
              ("dj", "Spotify DJ sahnesi"), ("delivery", "Küçük kargo kamyonu"), ("router", "Modem tamir şakası"),
              ("recycle", "Çöp kutusu toplama şakası"), ("screenshot_pose", "Ekran görüntüsü pozu"))
        sky = section("Hava")
        for code, label in (("rain", "Camda yağmur"), ("snow", "Kar yağışı ve birikme"),
                            ("storm", "Fırtınada saklanma"), ("", "Önizlemeyi kapat")):
            sky.add_command(label=label, command=lambda c=code: self.ag_weather_preview_set(c))
        panel.add_separator()
        panel.add_command(label="Clawd'ın kendi projesi", command=lambda: self.v3_play("v5_project", manual=True))
        panel.add_command(label="Büyük projesi", command=lambda: self.v8_big_play(manual=True))
        panel.add_command(label="Bana bir not bıraksın", command=lambda: self.v7_leave_note(manual=True))
        panel.add_command(label="Bir ziyaretçi gelsin", command=lambda: self.v6_guest_start(manual=True))
        menu.add_cascade(label="Sahneler", menu=panel)

    def world_open_main_menu(self):
        self.world_menu_open = True
        try:
            px, py = self.root.winfo_pointerxy()
            self.menu.tk_popup(px, py)
        except tk.TclError:
            pass
        finally:
            self.world_menu_open = False
            try:
                self.menu.grab_release()
            except tk.TclError:
                pass

    def world_fridge_box(self):
        items = self.options["furnishings"]
        if "Üçüncü kat" in items and "Mutfak" in items:
            return (14, -35, 22, -19)
        if "İkinci kat" in items:
            return (13, 3, 20, 14)
        return (2, 35, 8, 45)

    def world_fridge_choose(self, food):
        if food not in ("apple", "soup", "milk"):
            return False
        self.options["world_fridge_food"] = food
        self.v3_learn_pref("pet", "food", food)
        if self.options["buddy_enabled"]:
            self.v3_learn_pref("bot", "food", food)
        if self.options["pet_cat"] and food == "milk":
            self.v3_learn_pref("cat", "food", food)
        fn = getattr(self, "life_feed", None)
        if callable(fn):
            try:
                fn(food)
            except Exception:
                pass
        ok = self.world_play("fridge", 0, manual=True)
        if ok:
            self.world_scene_meta["food"] = food
            names = {"apple": "Kıtır elma seçildi!", "soup": "Sıcak çorba seçildi!", "milk": "Taze süt seçildi!"}
            self.tell(names[food], 2.8)
        return ok

    def world_house_click(self, cx, cy):
        hx, hy = cx / 2.0, cy / 2.0
        # 1. Clickable refrigerator
        x0, y0, x1, y1 = self.world_fridge_box()
        if x0 <= hx <= x1 and y0 <= hy <= y1:
            if self.world_fridge_menu is not None and self.live:
                self.world_menu_open = True
                try:
                    px, py = self.root.winfo_pointerxy()
                    self.world_fridge_menu.tk_popup(px, py)
                except tk.TclError:
                    pass
                finally:
                    self.world_menu_open = False
                    try:
                        self.world_fridge_menu.grab_release()
                    except tk.TclError:
                        pass
            else:
                self.world_fridge_choose("apple")
            return True
        # 2. Clicking Clawd inside house calls Clawd back to desktop
        if self.world_pet_in_house():
            actors = self.world_snap_actors()
            place = actors.get("pet", ("idle", "living"))[1]
            ax, ay = self.world_room_anchor(place, "pet")
            if ax - 6 <= hx <= ax + 8 and ay - 6 <= hy <= ay + 8:
                self.world_pet_called_until = self.t + 15.0
                self.tell("Masaüstüne geldim!", 2.0)
                self.extras_repaint_home()
                return True
        return False

    def world_house_signature(self):
        snap = self.world_snap
        actors = tuple(sorted(self.world_snap_actors().items()))
        books = self.world_book_count()
        solar = self.world_solar_active()
        photo = self.options["world_family_photo"]
        ev = self.world_scene
        animated = ev in ("aquarium_clean", "blackout", "elevator", "swing", "solar_charge", "dinner_call", "book_added")
        return (
            animated,
            ev,
            bool(self.world_scene_meta.get("restored")) if ev == "blackout" else False,
            bool(self.world_scene_meta.get("seated")) if ev == "dinner_call" else False,
            actors,
            books,
            solar,
            (photo.get("shown"), photo.get("bot"), photo.get("cat")),
            self.world_pet_in_house(),
            self.world_bot_in_house(),
        )

    def world_book_count(self):
        snap = self.world_snap
        if isinstance(snap, dict) and isinstance(snap.get("library_books"), int):
            return max(0, snap["library_books"])
        return max(0, int(self.options.get("world_books", 0)))

    def world_solar_active(self):
        if self.world_scene == "solar_charge":
            return True
        snap = self.world_snap
        if isinstance(snap, dict) and snap.get("solar"):
            return True
        return False

    # ---------------- living house drawing ----------------
    def world_room_anchor(self, place, actor):
        items = self.options["furnishings"]
        has2 = "İkinci kat" in items
        has3 = "Üçüncü kat" in items
        has_bal = "Balkon" in items
        has_kit = "Mutfak" in items
        has_attic = "Çatı katı" in items
        has_pool = "Küçük havuz" in items
        anchors = {
            "aquarium": (18, 43),
            "bed": (45, 42),
            "living": (28, 7) if has2 else (36, 48),
            "table": (46, -23) if has3 else ((50, 7) if has2 else (46, 47)),
            "kitchen": (30, -23) if (has3 and has_kit) else ((19, 7) if has2 else (60, 48)),
            "balcony": (71, 7) if has_bal else ((26, 7) if has2 else (20, 34)),
            "garden": (-11, 47) if has_pool else (5, 51),
            "roof": (41, -77) if has_attic else ((41, -52) if has3 else ((41, -20) if has2 else (41, 12))),
            "desktop": (42, 48),
        }
        ax, ay = anchors.get(place, anchors["living"])
        shift = {"pet": -3, "bot": 3, "cat": 6}.get(actor, 0)
        return ax + shift, ay

    def world_draw_house_actor(self, p, actor, action, ax, ay):
        if actor == "pet":
            # Small readable Clawd (7x5) + tiny action prop
            p(ax - 3, ay - 3, 7, 4, CLAY)
            p(ax - 2, ay + 1, 1, 2, CLAY)
            p(ax + 2, ay + 1, 1, 2, CLAY)
            p(ax - 2, ay - 2, 1, 1, INK)
            p(ax + 1, ay - 2, 1, 1, INK)
            if action == "read":
                p(ax - 2, ay, 4, 2, "#fffdf6")
                p(ax, ay, 1, 2, "#5b7db1")
            elif action == "cook":
                p(ax - 2, ay - 5, 5, 2, "#ffffff")
                p(ax + 4, ay - 1, 3, 1, "#3a3846")
            elif action == "eat":
                p(ax - 2, ay + 1, 4, 1, "#fff6dc")
            elif action == "sleep":
                p(ax + 4, ay - 5, 2, 1, "#9cc2ff")
            elif action == "invite":
                p(ax + 4, ay - 5, 3, 2, "#ffe066")
        elif actor == "bot":
            # Small readable Mini Codex (6x6) + action prop
            p(ax - 3, ay - 4, 6, 4, "#f4f8fb")
            p(ax - 2, ay - 3, 4, 2, "#30344c")
            p(ax - 1, ay - 3, 1, 1, "#9ef8ff")
            p(ax + 1, ay - 3, 1, 1, "#9ef8ff")
            p(ax - 2, ay, 4, 2, "#9ca9bc")
            p(ax + 1, ay - 6, 1, 2, "#72a5d0")
            if action == "cook":
                p(ax + 3, ay - 1, 3, 1, "#3a3846")
                p(ax + 4, ay - 2, 2, 1, "#ffd24c")
            elif action == "charge":
                p(ax - 1, ay - 7, 3, 1, "#66d98a")
            elif action == "read":
                p(ax - 2, ay, 4, 2, "#fffdf6")
            elif action == "invite":
                p(ax + 3, ay - 6, 3, 2, "#ffe066")
        elif actor == "cat":
            # Small readable Cat (6x4) + action cue
            p(ax - 3, ay, 6, 2, "#69505f")
            p(ax + 1, ay - 2, 3, 3, "#806476")
            p(ax + 1, ay - 3, 1, 1, "#806476")
            p(ax + 3, ay - 3, 1, 1, "#806476")
            if action != "sleep":
                p(ax + 2, ay - 1, 1, 1, "#f4ce83")
            else:
                p(ax + 4, ay - 4, 2, 1, "#e6d0ed")
            if action == "watch_fish":
                p(ax - 4, ay - 2, 1, 1, "#86cacc")

    def world_house_draw(self, p):
        items = self.options["furnishings"]
        has2 = "İkinci kat" in items
        has3 = "Üçüncü kat" in items
        has_attic = "Çatı katı" in items
        has_kit = "Mutfak" in items
        ev = self.world_scene
        age = self.world_scene_t

        # 1. Clickable compact mini-fridge when 3rd-floor kitchen isn't built yet (#8)
        if not (has3 and has_kit):
            fx0, fy0, fx1, fy1 = self.world_fridge_box()
            fw, fh = fx1 - fx0, fy1 - fy0
            p(fx0, fy0, fw, fh, "#dce6ee")
            p(fx0 + 1, fy0 + 1, fw - 2, fh // 2 - 1, "#eef4f8")
            p(fx0 + 1, fy0 + fh // 2 + 1, fw - 2, fh - fh // 2 - 2, "#e5eef4")
            p(fx1 - 2, fy0 + 2, 1, 2, "#8a98a8")
            p(fx1 - 2, fy0 + fh // 2 + 2, 1, 2, "#8a98a8")

        # 2. Persistent Family Photo on wall (#6)
        photo = self.options["world_family_photo"]
        if photo.get("shown"):
            px, py = (41, -10) if has2 else (65, 22)
            p(px, py, 9, 8, "#d9a44a")
            p(px + 1, py + 1, 7, 6, "#fff2d4")
            p(px + 2, py + 3, 2, 3, CLAY)
            if photo.get("bot"):
                p(px + 5, py + 3, 2, 3, "#9ef8ff")
            if photo.get("cat"):
                p(px + 3, py + 5, 2, 1, "#69505f")

        # 3. Bookshelf with bounded book spines (#9)
        books = self.world_book_count()
        if books > 0 or ev == "book_added":
            bx, by = (51, -10) if has2 else (50, 35)
            p(bx, by + 4, 15, 1, "#875a53")
            p(bx, by + 9, 15, 1, "#875a53")
            palette = ("#d96b6b", "#6ea8c9", "#e6b85c", "#7cb585", "#9d7bc4", "#e69a6e")
            shown = min(14, books)
            for idx in range(shown):
                row = idx // 7
                col = idx % 7
                p(bx + 1 + col * 2, by + 1 + row * 5, 1, 3, palette[idx % len(palette)])
            if ev == "book_added":
                spark = int(age * 6) % 2
                p(bx + 6, by - 2 - spark, 3, 1, "#ffe066")
                p(bx + 7, by - 3 - spark, 1, 3, "#ffe066")

        # 4. Roof Solar Panel (#14)
        solar = self.world_solar_active()
        if solar:
            ry = -83 if has_attic else (-58 if has3 else (-26 if has2 else 8))
            p(24, ry, 18, 5, "#2c4c7a")
            p(25, ry + 1, 16, 3, "#4980ba")
            for sx in (29, 33, 37):
                p(sx, ry + 1, 1, 3, "#8dc6ef")
            if self.options["buddy_enabled"] and ev == "solar_charge":
                bx, by = self.world_room_anchor("roof", "bot")
                self.world_draw_house_actor(p, "bot", "charge", bx, by)
                beam = int(age * 8) % 3
                p(35 + beam * 2, ry + 2, 2, 1, "#ffe066")

        # 5. Mini Elevator between unlocked floors (#12)
        if ev == "elevator":
            stops = [46]
            if has2:
                stops.append(8)
            if has3:
                stops.append(-24)
            if has_attic:
                stops.append(-54)
            if len(stops) == 1:
                stops = [48, 12]
            prog = (math.sin(age * 1.4 - math.pi / 2) + 1) / 2
            ey = round(stops[0] + (stops[-1] - stops[0]) * prog)
            top_y = min(stops) - 4
            bot_y = max(stops) + 8
            p(6, top_y, 7, bot_y - top_y, "#4d3e54")
            p(7, top_y + 1, 5, bot_y - top_y - 2, "#6c5973")
            p(7, ey, 5, 7, "#e5b869")
            p(8, ey + 1, 3, 4, "#fff2cc")
            p(9, ey + 2, 2, 2, CLAY)

        # 6. Scuba Aquarium Cleaning (#10)
        if ev == "aquarium_clean":
            sw = int(math.sin(age * 6) * 3)
            ax = 16 + sw
            if self.options["buddy_enabled"]:
                p(ax, 45, 5, 4, "#f4f8fb")
                p(ax + 1, 46, 3, 2, "#59c4d6")  # scuba mask
                p(ax + 4, 43, 1, 3, "#f2c14e")  # snorkel
            else:
                p(ax, 45, 5, 4, CLAY)
            for i in range(3):
                p(13 + i * 4, 45 + (int(age * 8) + i) % 5, 1, 1, "#e6ffff")

        # 7. Garden Swing with Cat (#13)
        if ev == "swing":
            sx = -14 if "Küçük havuz" in items else 2
            p(sx, 36, 1, 20, "#7c4e30")
            p(sx + 10, 36, 1, 20, "#7c4e30")
            p(sx, 36, 11, 2, "#9a6a3f")
            sway = int(math.sin(age * 4) * 2)
            p(sx + 4 + sway, 38, 1, 11, "#d4c3a3")
            p(sx + 7 + sway, 38, 1, 11, "#d4c3a3")
            p(sx + 2 + sway, 49, 7, 2, "#b5744a")
            if self.options["pet_cat"]:
                p(sx + 3 + sway, 46, 5, 3, "#806476")

        # 8. Dinner Table & Gathering (#15)
        if ev == "dinner_call":
            tx, ty = self.world_room_anchor("table", "pet")
            p(tx - 6, ty + 3, 14, 2, "#9a6a3f")
            p(tx - 5, ty + 5, 2, 4, "#6e4927")
            p(tx + 5, ty + 5, 2, 4, "#6e4927")
            p(tx - 3, ty + 2, 3, 1, "#fff6dc")
            p(tx + 2, ty + 2, 3, 1, "#fff6dc")
            if age >= 3.0:
                self.world_draw_house_actor(p, "pet", "eat", tx - 3, ty)
                if self.options["buddy_enabled"]:
                    self.world_draw_house_actor(p, "bot", "eat", tx + 4, ty)
                if self.options["pet_cat"]:
                    self.world_draw_house_actor(p, "cat", "eat", tx + 9, ty + 4)
            else:
                self.world_draw_house_actor(p, "pet", "invite", tx - 3, ty)
                if self.options["buddy_enabled"]:
                    bx, by = self.world_room_anchor("kitchen", "bot")
                    self.world_draw_house_actor(p, "bot", "cook", bx, by)
                if self.options["pet_cat"]:
                    cx, cy = self.world_room_anchor("aquarium", "cat")
                    self.world_draw_house_actor(p, "cat", "watch_fish", cx, cy)

        # 9. Living House Independent Actors from life_snapshot (up to 3 simultaneous rooms!)
        if ev not in ("dinner_call", "elevator", "aquarium_clean", "solar_charge"):
            actors = self.world_snap_actors()
            for who, (action, place) in actors.items():
                if place == "desktop":
                    continue
                if who == "pet" and (self.house_mini_bed() or not self.world_pet_in_house()):
                    continue
                if who == "bot" and not self.world_bot_in_house():
                    continue
                if who == "cat" and not self.world_cat_in_house():
                    continue
                ax, ay = self.world_room_anchor(place, who)
                self.world_draw_house_actor(p, who, action, ax, ay)

        # 10. Blackout dim + warm candle glow (#11)
        if ev == "blackout" and not self.world_scene_meta.get("restored"):
            p(14, 26, 14, 11, "#141626")
            if has2:
                p(22, -8, 16, 12, "#141626")
            # Warm candle inside living room
            flicker = int(age * 10) % 2
            p(44, 38, 2, 4, "#fff2cc")
            p(44, 36 - flicker, 2, 2, "#ffbe43")
            p(42, 34, 6, 2, "#ffe89e")

    def world_draw_desktop_badge(self):
        c = self.c
        # Compact clickable badge so user always has direct menu & call-back access
        x0, y0, x1, y1 = CX - 42, BODY_Y + 8, CX + 42, BODY_Y + 30
        c.create_rectangle(x0, y0, x1, y1, fill="#fff6e6", outline="#b57a67", width=2, tags="world_badge")
        c.create_text(CX, (y0 + y1) / 2, text="Evde · Çağır", fill="#4a312c",
                      font=("Segoe UI", 8, "bold"), tags="world_badge")
        if self.extras_focus:
            phase, deadline = self.extras_focus
            mins, secs = divmod(max(0, math.ceil(deadline - time.monotonic())), 60)
            c.create_rectangle(5, BODY_Y - 78, 129, BODY_Y - 58, fill="#524259", outline="")
            c.create_text(67, BODY_Y - 68, text=f"{phase}  {mins:02}:{secs:02}",
                          fill="#fff1da", font=("Segoe UI", 10, "bold"))
        if self.caption_end > self.t:
            self.draw_caption()

    # ---------------- desktop scene drawings for all 22 events ----------------
    def world_back(self):
        ev = self.world_scene
        if not ev:
            return
        c = self.c
        bx, by = self._bx, self._by
        age = self.world_scene_t
        if ev == "dj":
            # Pixel DJ desk behind/front with equalizer bars
            self.block(-10, 1.5, 20, 4.2, "#2f2c42")
            for i in range(7):
                h = 1.0 + abs(math.sin(age * 12 + i * 0.9)) * 3.0
                col = ("#73f0c8", "#ffe066", "#f0718d", "#79a9ed")[i % 4]
                self.block(-8.5 + i * 2.6, 1.4 - h, 1.8, h, col)
        elif ev == "swing" and not self.options["house_enabled"]:
            c.create_line(bx - 52, by - 75, bx - 52, by + 35, fill=WOOD, width=4)
            c.create_line(bx + 52, by - 75, bx + 52, by + 35, fill=WOOD, width=4)
            c.create_line(bx - 56, by - 75, bx + 56, by - 75, fill=WOOD_D, width=5)
        elif ev == "blackout" and not self.world_scene_meta.get("restored"):
            c.create_oval(bx - 62, by - 58, bx + 62, by + 48, fill="#222036", outline="#3c3757", width=2)

    def world_on_body(self):
        ev = self.world_scene
        if ev == "pdf_read":
            # Cute pixel reading glasses
            self.block(-4.4, -1.4, 3.2, 1.8, "#2c344a")
            self.block(-3.9, -1.0, 2.2, 1.0, "#c8e9fa")
            self.block(1.2, -1.4, 3.2, 1.8, "#2c344a")
            self.block(1.7, -1.0, 2.2, 1.0, "#c8e9fa")
            self.block(-1.2, -0.8, 2.4, 0.4, "#2c344a")
        elif ev == "dj":
            # DJ headphones
            self.block(-5.0, -4.1, 10.0, 0.8, "#2c2f42")
            self.block(-5.8, -2.8, 1.5, 2.2, "#73f0c8")
            self.block(4.3, -2.8, 1.5, 2.2, "#73f0c8")

    def world_front(self):
        ev = self.world_scene
        if not ev:
            return
        c = self.c
        bx, by = self._bx, self._by
        unit = max(2, round(P * 0.48))
        age = self.world_scene_t
        buddy = self.options["buddy_enabled"]
        has_cat = bool(self.options["pet_cat"])

        if ev == "hug":
            for side in (-1, 1):
                self.arm(side, -1.2 + math.sin(age * 10) * 0.3)
            if buddy:
                self.ag_draw_buddy(bx + 6.4 * P, by + 2.8 * P, unit, arm_lift=2.0)
            for i in range(3):
                hx = bx + (i - 1) * 26
                hy = by - 58 - (age * 18 + i * 10) % 24
                c.create_text(hx, hy, text="♥", fill="#f0617c", font=("Segoe UI Symbol", 12, "bold"))

        elif ev == "jealous":
            made_up = self.world_scene_meta.get("made_up", False)
            if buddy:
                mx = bx + (8.6 if not made_up else 6.8) * P
                self.ag_draw_buddy(mx, by + 3.0 * P, unit,
                                   eye_color="#ffb765" if not made_up else "#9ef8ff",
                                   arm_lift=2.0 if made_up else 0.0)
                c.create_text(mx, by - 14 * unit, text="♥" if made_up else "Hıh!",
                              fill="#f0617c" if made_up else "#ffb765", font=("Segoe UI", 9, "bold"))
            elif has_cat:
                self.ag_draw_mini_cat(bx + 7.2 * P, by + 3.4 * P, unit * 1.2, sleeping=made_up)
                c.create_text(bx + 8.5 * P, by - 18, text="♥" if made_up else "Hıh!",
                              fill="#f0617c" if made_up else "#ffb765", font=("Segoe UI", 9, "bold"))
            else:
                c.create_text(bx + 5 * P, by - 5 * P, text="♥" if made_up else "Hıh!",
                              fill="#f0617c" if made_up else "#ffb765", font=("Segoe UI", 9, "bold"))

        elif ev == "soup":
            # Thermometer + steaming soup bowl
            self.block(-2.2, 1.0, 4.4, 0.7, "#eef4f8")
            self.block(-2.0, 1.15, 2.2, 0.4, "#e85a5a")
            self.block(5.4, 2.2, 4.4, 2.4, "#e69a6e")
            self.block(5.8, 2.0, 3.6, 0.6, "#f4cf6a")
            for i in range(2):
                self.block(6.6 + i * 1.6, 0.5 - (age * 3 + i) % 1.8, 0.6, 0.8, "#f4f0e8")
            if buddy:
                self.ag_draw_buddy(bx + 10.6 * P, by + 3.0 * P, unit, arm_lift=1.8)

        elif ev == "nightmare":
            # Plays during sleep WITHOUT waking Clawd!
            calmed = age >= 3.2
            cx, cy = bx - 36, by - 56
            c.create_oval(cx - 28, cy - 16, cx + 28, cy + 16,
                          fill="#dce9ff" if calmed else "#3d425c",
                          outline="#738ab8" if calmed else "#686e8f", width=2)
            c.create_text(cx, cy, text="♥" if calmed else "⚡",
                          fill="#f0617c" if calmed else "#ffe066", font=("Segoe UI Symbol", 12, "bold"))
            if has_cat:
                self.ag_draw_mini_cat(bx + 6.4 * P, by + 3.6 * P, unit * 1.25, sleeping=True)
            else:
                self.block(5.6, 2.4, 4.2, 2.6, "#ffe494")
                self.magic_draw_star(*self.tf(7.7 * P, 3.7 * P), P * 0.55)

        elif ev == "art_gift":
            # Original pixel easel painting revealed with ribbon
            self.block(6.4, -3.4, 6.8, 6.4, WOOD_D)
            self.block(6.9, -2.9, 5.8, 5.4, "#fff8e8")
            self.block(7.3, -2.4, 5.0, 2.6, "#8ecbe6")
            self.block(7.3, 0.2, 5.0, 1.8, "#6ab072")
            self.block(8.4, -1.6, 1.2, 1.2, "#ffe066")
            self.block(10.0, 0.4, 1.4, 1.2, CLAY)
            self.block(9.2, -3.8, 1.2, 0.8, "#f0617c")
            if buddy:
                self.ag_draw_buddy(bx - 8.2 * P, by + 3.0 * P, unit, arm_lift=1.6)

        elif ev == "family_photo":
            # Soft golden star shutter + portrait preview frame
            if 0.6 < age < 1.2:
                self.magic_draw_star(bx, by - 46, P * 1.4)
            if buddy:
                self.ag_draw_buddy(bx + 7.4 * P, by + 3.0 * P, unit, arm_lift=1.5)
            if has_cat:
                self.ag_draw_mini_cat(bx - 8.2 * P, by + 3.6 * P, unit * 1.2, sleeping=False)
            c.create_rectangle(bx - 70, by - 58, bx + 70, by + 40, outline="#f4d06f", width=2, dash=(6, 4))

        elif ev == "dream":
            # Adventure dream bubble while sleeping (never wakes Clawd)
            cx, cy = bx - 36, by - 58 + math.sin(age * 2.4) * 3
            for ox, oy, r in ((22, 22, 3), (14, 15, 5)):
                c.create_oval(cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r, fill="#eef5ff", outline="#6c82b5")
            c.create_oval(cx - 38, cy - 20, cx + 38, cy + 20, fill="#eef5ff", outline="#6c82b5", width=2)
            # Pixel mini-rocket & star adventure icon inside dream cloud
            stage = int(age / 2.6) % 2
            if stage == 0:
                c.create_rectangle(cx - 10, cy - 6, cx + 8, cy + 4, fill="#e05d5d", outline="")
                c.create_polygon(cx + 8, cy - 6, cx + 16, cy - 1, cx + 8, cy + 4, fill="#ffe066", outline="")
                c.create_text(cx - 20, cy - 4, text="★", fill="#f4b400", font=("Segoe UI Symbol", 10, "bold"))
            else:
                c.create_rectangle(cx - 14, cy + 2, cx + 14, cy + 8, fill="#7c4e30", outline="")
                c.create_polygon(cx - 2, cy - 12, cx - 2, cy + 2, cx + 12, cy + 2, fill="#fffdf6", outline="#79a9ed")

        elif ev == "fridge":
            food = self.world_scene_meta.get("food", "apple")
            if food == "apple":
                self.block(5.6, 1.4, 2.6, 2.4, "#e04f58")
                self.block(6.6, 0.6, 0.6, 0.9, "#5fa35b")
            elif food == "soup":
                self.block(5.0, 2.0, 4.0, 2.2, "#e69a6e")
                self.block(5.4, 1.8, 3.2, 0.6, "#f4cf6a")
            else:
                self.block(5.8, 1.2, 2.4, 3.0, "#eef7fc")
                self.block(5.8, 2.0, 2.4, 0.8, "#7ab8e0")

        elif ev == "book_added":
            # Floating tiny pixel book + sparkle
            by_f = -6.4 - abs(math.sin(age * 4)) * 1.4
            self.block(-1.8, by_f, 3.6, 2.4, "#5b7db1")
            self.block(-1.3, by_f + 0.3, 2.6, 1.8, "#fffdf6")
            self.magic_draw_star(*self.tf(3.2 * P, (by_f - 0.5) * P), P * 0.65)

        elif ev == "blackout":
            if not self.world_scene_meta.get("restored"):
                # Flickering pixel candle held by Clawd
                self.block(6.0, 1.4, 1.6, 3.4, "#fff2cc")
                fl = int(age * 10) % 2
                self.block(6.2, -0.2 - fl * 0.4, 1.2, 1.6, "#ffbe43")
                self.block(6.4, 0.3, 0.7, 0.8, "#fff8d6")
            else:
                self.magic_draw_star(bx, by - 56, P * 1.1)

        elif ev == "swing" and not self.options["house_enabled"]:
            if has_cat:
                self.ag_draw_mini_cat(bx + 6.0 * P, by + 3.2 * P, unit * 1.15, sleeping=False)

        elif ev == "aquarium_clean" and not self.options["house_enabled"]:
            self.block(5.5, 0.8, 7.2, 4.4, "#466f8b")
            self.block(5.9, 1.2, 6.4, 3.6, "#86cacc")
            if buddy:
                self.ag_draw_buddy(bx + 9.2 * P, by + 2.8 * P, unit * 0.85, eye_color="#59c4d6")

        elif ev == "solar_charge" and not self.options["house_enabled"]:
            self.block(5.6, -2.4, 6.4, 2.8, "#2c4c7a")
            self.block(6.0, -2.0, 5.6, 2.0, "#4980ba")
            if buddy:
                self.ag_draw_buddy(bx + 8.8 * P, by + 3.0 * P, unit, eye_color="#73f0c8", antenna_color="#ffe066")

        elif ev == "dinner_call" and not self.options["house_enabled"]:
            self.block(-5.0, 3.2, 10.0, 1.4, WOOD)
            self.block(-3.2, 2.4, 2.6, 0.8, "#fff6dc")
            self.block(0.8, 2.4, 2.6, 0.8, "#fff6dc")
            if buddy:
                self.ag_draw_buddy(bx + 8.6 * P, by + 3.0 * P, unit)
            if has_cat:
                self.ag_draw_mini_cat(bx - 8.2 * P, by + 3.8 * P, unit * 1.15, sleeping=False)

        elif ev == "elevator" and not self.options["house_enabled"]:
            lift = math.sin(age * 2.0) * 2.5
            self.block(6.5, -3.5 + lift, 5.5, 6.5, "#6c5973")
            self.block(7.2, -2.8 + lift, 4.1, 5.1, "#e5b869")

        elif ev == "plug_in":
            if buddy:
                mx, my = bx + 9.2 * P, by + 3.0 * P
                self.ag_draw_buddy(mx, my, unit, eye_color="#73f0c8", antenna_color="#66d98a")
                c.create_rectangle(mx - 14, my - 17 * unit, mx + 14, my - 14 * unit, fill="#222536", outline="#d8dee9")
                fill_w = int(24 * min(1.0, (age % 2.4) / 2.0))
                c.create_rectangle(mx - 12, my - 16.5 * unit, mx - 12 + fill_w, my - 14.5 * unit, fill="#66d98a", outline="")
            else:
                self.block(6.4, 1.6, 3.2, 2.2, "#66d98a")

        elif ev == "pdf_read":
            # Open PDF page with tiny header, lines, yellow highlighter & note pad
            self.block(-3.6, 1.8, 7.2, 3.6, "#fffdf6")
            self.block(-3.2, 2.1, 2.2, 0.7, "#e05d5d")
            hi = min(2, int(age / 2.0))
            for row in range(3):
                if row <= hi:
                    self.block(-3.1, 3.0 + row * 0.7, 5.9, 0.5, "#fff07c")
                self.block(-3.0, 3.1 + row * 0.7, 5.8, 0.3, "#9ca9bc")
            # Pixel highlighter pen + mini sticky notebook on right
            hx = -2.2 + ((age * 3.5) % 4.6)
            self.block(hx, 2.5 + hi * 0.7, 1.4, 0.5, "#f5d742")
            self.block(hx + 1.2, 2.5 + hi * 0.7, 0.4, 0.5, "#3a3846")
            self.block(5.4, 2.6, 3.2, 2.6, "#ffe9a8")
            self.block(5.8, 3.2, 2.2, 0.3, "#6b5b4f")
            self.block(5.8, 3.9, 1.8, 0.3, "#6b5b4f")

        elif ev == "dj":
            # Turntable platter + floating musical notes
            self.block(-4.2, 2.4, 8.4, 2.2, "#46425e")
            self.block(-2.6, 2.7, 2.2, 1.6, "#1f1d2b")
            self.block(0.8, 2.7, 2.2, 1.6, "#1f1d2b")
            if buddy:
                self.ag_draw_buddy(bx + 9.4 * P, by + 3.0 * P - abs(math.sin(age * 10)) * 5, unit, arm_lift=2.2)
            for i in range(3):
                c.create_text(bx - 30 + i * 32, by - 58 - (age * 20 + i * 12) % 24,
                              text="♪", fill=("#73f0c8", "#ffe066", "#f0718d")[i], font=("Segoe UI", 12, "bold"))

        elif ev == "delivery":
            # Tiny pixel delivery truck driving smoothly across bottom of canvas
            tx = -12 + (age / max(0.1, self.world_scene_dur)) * 24
            self.block(tx - 4, 1.8, 5.6, 3.2, "#e0b36a")  # cargo box
            self.block(tx + 1.6, 2.6, 2.8, 2.4, "#5d92c9")  # cab
            self.block(tx + 2.4, 2.9, 1.4, 1.0, "#c8ecff")  # window
            self.block(tx - 3.0, 4.6, 1.6, 1.3, "#2b2a36")  # rear wheel
            self.block(tx + 2.2, 4.6, 1.6, 1.3, "#2b2a36")  # front wheel

        elif ev == "router":
            fixed = self.world_scene_meta.get("fixed", False)
            self.block(6.2, 3.2, 6.2, 2.4, "#3b4254")
            self.block(7.0, 0.8, 0.5, 2.4, "#67728a")
            self.block(11.0, 0.8, 0.5, 2.4, "#67728a")
            led = "#66d98a" if fixed else ("#e85a5a" if int(age * 6) % 2 else "#5c2a30")
            self.block(7.2, 4.0, 1.0, 0.8, led)
            self.block(9.0, 4.0, 1.0, 0.8, led)
            if buddy:
                self.ag_draw_buddy(bx - 8.4 * P, by + 3.0 * P, unit, arm_lift=1.5)

        elif ev == "recycle":
            # Purely visual pixel recycle bin + paper ball toss
            self.block(7.0, 1.6, 4.6, 4.0, "#639c73")
            self.block(6.6, 1.2, 5.4, 0.7, "#4b7d59")
            p_t = (age * 1.4) % 1.0
            px = 2.0 + 7.2 * p_t
            py = 1.0 - 4.2 * math.sin(math.pi * p_t)
            self.block(px, py, 1.2, 1.2, "#fffdf6")

        elif ev == "screenshot_pose":
            self.arm(-1, -1.6)
            self.arm(1, -1.8)
            self.happy = 1.2
            # Subtle camera viewfinder corner brackets
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                cx0, cy0 = bx + sx * 56, by + sy * 44
                c.create_line(cx0, cy0, cx0 - sx * 14, cy0, fill="#ffe066", width=2)
                c.create_line(cx0, cy0, cx0, cy0 - sy * 14, fill="#ffe066", width=2)
