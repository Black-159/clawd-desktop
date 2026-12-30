"""Ayar listesi, sahne önceliği, bozuk kayıt temizliği, run.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class OrtakAyarlar:
    # ---------------- total_: shared settings, priorities and save safety ----------------
    TOTAL_SWITCHES = (
        ("Yaşam ve sahneler", (
            ("life_enabled", "Bağımsız yaşam"), ("life_reactions", "Bilgisayar tepkileri"),
            ("ag_scenes_auto", "Otomatik kısa sahneler"), ("v3_spontaneous_mem", "Kendiliğinden anı diyaloğu"),
            ("v3_learn_enabled", "Çalışma saatimi öğren"), ("v6_guests_on", "Ziyaretçiler gelsin"),
            ("v7_mouse", "Fareye tepki versin"), ("v7_notes", "Bana küçük notlar bıraksın"),
            ("v8_news", "Claude ve Codex işlerini haber versin"), ("v8_watch", "Pil, disk ve indirmeyi haber versin"))),
        ("Karakterler ve hayvanlar", (
            ("buddy_enabled", "Mini Codex eşlik etsin"), ("ag_cat_roam_enabled", "Kedi masaüstünde gezebilsin"),
            ("v5_bot_roam", "Mini Codex kendi başına gezsin"), ("pet:turtle", "Kaplumbağa"), ("pet:hamster", "Hamster"), ("pet:bird", "Muhabbet kuşu"))),
        ("Ev görünümü", (
            ("side", "Ev sol kenarda dursun"),
            ("v3_basement", "Gizli bodrum"), ("v3_train", "Oyuncak tren"))),
        ("Ders ve odak", (
            ("cl_exam_mode", "Sınav modu"), ("focus_chime", "Mola başlayınca ses çal"))),
    )

    def total_value(self, key):
        if key == "side":
            return self.options["v3_house_side"] == "left"
        if key.startswith("pet:"):
            return self.options["v3_pets"].get(key[4:]) is True  # the menu is built before v3_sanitize()
        return self.options[key]

    def total_check(self, menu, key, label):
        """One shared variable per option, so the same switch agrees in every menu."""
        table = self.__dict__.setdefault("total_vars", {})
        if key not in table:
            table[key] = tk.BooleanVar(self.root, self.total_value(key))
        menu.add_checkbutton(label=label, variable=table[key],
                             command=lambda: self.total_set(key, bool(table[key].get())))

    def total_sync(self):
        for key, var in self.total_vars.items():
            var.set(self.total_value(key))

    def total_set(self, key, value):
        if value == self.total_value(key):
            return
        if key == "side":
            self.v3_set_house_side("left" if value else "right")
        elif key.startswith("pet:"):
            self.v3_toggle_pet(key[4:])
        elif key == "house_enabled":
            self.house_toggle()
        elif key == "v3_basement":
            self.v3_toggle_basement()
        elif key == "v3_train":
            self.v3_toggle_train()
        elif key == "life_enabled":
            self.life_set_enabled(value)
        elif key == "life_reactions":
            self.life_set_reactions(value)
        else:
            self.options[key] = value
            if key == "buddy_enabled" and not value:
                self.buddy_scene = ""
            if key == "ag_cat_roam_enabled" and not value:
                self.ag_cat_return_home()
            if key == "v6_guests_on" and not value:
                self.v6_guest_end()
            if key == "v5_bot_roam" and not value:
                self.v5_bot_home()
            self.save()
        self.total_sync()

    def total_settings(self, settings, sub):
        settings.add_separator()
        for title, rows in self.TOTAL_SWITCHES:
            panel = sub()
            panel.configure(postcommand=self.total_sync)
            for key, label in rows:
                self.total_check(panel, key, label)
            settings.add_cascade(label=title, menu=panel)

    def total_on_stage(self):
        """A game or a scene is on screen; automatic reactions wait for it."""
        return bool(self.ag_scene or self.ag_night_phase or self.world_scene or self.v3_scene or self.v8_show or self.v10_show)

    def total_cat_on_stage(self):
        """A scene is already drawing the cat, so no second cat may appear."""
        return bool(self.ag_scene in ("movie", "cat_keyboard")
                    or self.buddy_scene == "break_cat" or self.v3_cat_override()
                    or self.world_scene in ("nightmare", "swing", "family_photo", "dinner_call")
                    or (self.state == "act" and self.act == "kitten")
                    or bool(self.v10_show and self.v10_show["k"] == "catchase"))

    def total_load(self):
        for attempt in range(4):
            try:
                raw = PREFS.read_bytes()
                break
            except FileNotFoundError:
                return
            except OSError:
                time.sleep(.1)
        else:
            self.save_blocked = True  # never write defaults over a file we could not read
            return
        try:
            stored = json.loads(raw.decode("utf8"))
            if not isinstance(stored, dict):
                raise ValueError("not a settings object")
        except (ValueError, RecursionError):
            try:
                PREFS.with_name("clawd.bozuk.json").write_bytes(raw)
            except OSError:
                self.save_blocked = True
            return
        for key, default in self.options.items():
            value = stored.get(key)
            if type(default) is float and type(value) is int:
                value = float(value)
            if isinstance(value, type(default)) and not (type(default) is int and type(value) is bool):
                self.options[key] = value

    def total_sanitize(self):
        """Old, hand-edited or damaged records fall back field by field; good entries stay."""
        o = self.options

        def day(value):
            try:
                return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
            except ValueError:
                return False

        def texts(key):
            o[key] = list(dict.fromkeys(v for v in o[key] if isinstance(v, str)))

        for key, default in (("hunger", 20.), ("energy", 90.), ("joy", 80.)):
            o[key] = clamp(o[key], 0., 100.) if math.isfinite(o[key]) else default
        for key in ("magic_seen", "cl_last_seen", "life_saved_at"):
            if not math.isfinite(o[key]):
                o[key] = 0.0
        for key in ("friend_xp", "spent_xp", "milestone_gifts", "focus_flowers", "life_books"):
            o[key] = max(0, o[key])
        o["focus_growth"] = clamp(o["focus_growth"], 0, 2)
        o["friend_days"] = [d for d in dict.fromkeys(v for v in o["friend_days"] if isinstance(v, str)) if day(d)]
        o["friend_memory"] = {d: [a for a in acts if isinstance(a, str)]
                              for d, acts in o["friend_memory"].items() if day(d) and isinstance(acts, list)}
        o["exams"] = [d for d in dict.fromkeys(v for v in o["exams"] if isinstance(v, str)) if day(d)]
        for key in ("furnishings", "rare_fish", "v3_diplomas", "v3_exam_celebrated"):
            texts(key)
        o["mailbox"] = [v for v in o["mailbox"] if isinstance(v, str)][-12:]
        o["garden"] = {crop: (clamp(row[0], 0, 4), row[1]) for crop, row in o["garden"].items()
                       if isinstance(row, (list, tuple)) and len(row) == 2
                       and type(row[0]) is int and isinstance(row[1], str)}
        o["focus_log"] = {d: n for d, n in o["focus_log"].items() if day(d) and type(n) is int and n > 0}

        def shape(row):
            return (isinstance(row, (list, tuple)) and len(row) == 5
                    and row[0] in ("rectangle", "polygon", "oval", "line")
                    and isinstance(row[1], (list, tuple)) and len(row[1]) >= 4 and len(row[1]) % 2 == 0
                    and all(isinstance(v, (int, float)) for v in row[1])
                    and isinstance(row[2], str) and isinstance(row[3], str) and isinstance(row[4], (int, float)))

        o["album"] = [e for e in o["album"] if isinstance(e, dict) and isinstance(e.get("label"), str)
                      and isinstance(e.get("date"), str) and isinstance(e.get("pose"), list)
                      and all(shape(row) for row in e["pose"])]
        plan = o["v3_plan"]
        if not (isinstance(plan.get("items"), list) and all(
                isinstance(row, dict) and all(isinstance(row.get(k), str) for k in ("slot", "what", "why"))
                for row in plan["items"])):
            o["v3_plan"] = {"date": "", "items": []}

    def run(self):
        self.root.mainloop()
