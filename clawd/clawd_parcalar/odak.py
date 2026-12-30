"""Pomodoro, sera, kedi, mobilya, not.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Odak:
    def extras_defaults(self):
        self.options.update(pet_cat="", garden={}, furnishings=[], spent_xp=0, mailbox=[],
                            rare_fish=[], exams=[], birthday="", milestone_gifts=0,
                            calendar_seen={}, focus_log={}, focus_checkpoint={},
                            focus_chime=False, focus_growth=0, focus_flowers=0,
                            focus_balcony=False, sticky_note="", sticky_done=False)

    def extras_init(self):
        self.temperature = None
        self.extras_cursor = None
        self.extras_second = 0
        self.extras_held = self.extras_warning = self.extras_scurry = self.extras_shelter = 0
        self.extras_corner = self.extras_tools = self.extras_cat_until = 0
        self.extras_cat_mood = self.extras_tool = ""
        self.extras_cookie = None
        self.extras_drag_cookie = False
        self.extras_focus = None
        self.extras_break_index = 0
        self.extras_study_until = 0

    def extras_menu(self, menu):
        """Kedi, Mini Codex ve ders: her canlının işi kendi başlığında, bir kez."""
        def section(title, parent=menu):
            sub = tk.Menu(parent, tearoff=0, font=("Segoe UI", 10))
            parent.add_cascade(label=title, menu=sub)
            return sub
        cat = section("Kedi")
        cat.add_command(label="Kedi sahiplen / adını değiştir", command=self.extras_name_cat)
        cat.add_separator()
        cat.add_command(label="Evde kediyle oyna", command=self.extras_cat_play)
        cat.add_command(label="Masaüstünde kediyle oyna", command=lambda: self.perform("kitten", 5.5))
        cat.add_command(label="Mama kabını doldur", command=self.home_feed_cat)
        cat.add_separator()
        cat.add_command(label="Masaüstünde gezsin", command=lambda: self.ag_cat_start_roam(manual=True, want_nap=False))
        cat.add_command(label="Üstümde uyusun", command=lambda: self.ag_cat_start_nap(manual=True))
        cat.add_command(label="Eve dönsün", command=self.ag_cat_return_home)
        cat.add_separator()
        cat.add_command(label="Klavyeye uzansın", command=lambda: self.ag_start_scene("cat_keyboard", manual=True))
        cat.add_command(label="Kurabiye kaçırsın", command=lambda: self.v3_play("v3_cookie_theft", manual=True))
        cat.add_command(label="Bahçede salıncak", command=lambda: self.world_play("swing", 0, manual=True))
        cat.add_command(label="Kâbusta teselli", command=lambda: self.world_play("nightmare", 0, manual=True))
        self.buddy_menu(menu)
        menu.add_separator()
        study = section("Ders ve takvim")
        study.add_command(label="Not alma masası", command=self.extras_notes)
        focus = section("Pomodoro", study)
        focus.add_command(label="Başlat (25/5 döngüsü)", command=self.extras_pomodoro)
        focus.add_command(label="Duraklat / devam et", command=self.extras_pause_focus)
        focus.add_command(label="Durdur", command=self.extras_cancel_focus)
        focus.add_command(label="Kalan süre", command=self.extras_focus_status)
        focus.add_separator()
        focus.add_command(label="Haftalık odak özeti", command=self.extras_focus_week)
        focus.add_command(label="Serayı göster", command=self.extras_greenhouse_status)
        focus.add_command(label="Odak çiçeğini balkona koy", command=self.extras_place_focus_flower)
        study.add_separator()
        study.add_command(label="Sınav tarihi ekle / çıkar", command=self.extras_exam)
        study.add_command(label="Doğum günü ayarla", command=self.extras_birthday)
        study.add_separator()
        study.add_command(label="Diplomaları göster", command=self.v3_show_diplomas)
        equip = section("Mühendislik kıyafeti", study)
        equip.add_command(label="Çıkar", command=lambda: self.v3_wear_eng_costume(""))
        for name in self.V3_ENG_COSTUMES:
            equip.add_command(label=name, command=lambda n=name: self.v3_wear_eng_costume(n))

    def house_furniture_press(self, event):
        self.house_drag = None
        x, y, _, _ = self.ag_house_event_coords(event)
        if self.house_screw_hit(event):
            return
        for name, x0, y0, width, height in reversed(self.HOUSE_FURNITURE):
            if name not in self.options["furnishings"] and not (name == "Saksı" and self.options["house_plant"]):
                continue
            ox, oy = self.house_furniture_position(name, x0, y0, width, height)
            if ox <= x <= ox + width and oy <= y <= oy + height:
                self.house_drag = (name, x, y, ox, oy, width, height, None)
                return

    def house_furniture_position(self, name, x, y, width, height):
        if self.house_drag and self.house_drag[0] == name and self.house_drag[-1] is not None:
            return self.house_drag[-1]
        pos = self.options["furniture_positions"].get(name)
        if isinstance(pos, list) and len(pos) == 2 and all(type(value) is int for value in pos):
            x_min, x_max, y_min, y_max = self.ag_floor_bounds(pos[1], width, height)
            return clamp(pos[0], x_min, x_max), clamp(pos[1], y_min, y_max)
        return x, y

    def house_furniture_motion(self, event):
        if not self.house_drag:
            return
        name, x, y, ox, oy, width, height, preview = self.house_drag
        ex, ey, _, _ = self.ag_house_event_coords(event)
        dx, dy = ex - x, ey - y
        if abs(dx) + abs(dy) < 3 and preview is None:
            return
        x_min, x_max, floor_top, floor_bottom = self.ag_floor_bounds(ey, width, height)
        nx = clamp(round(ox + dx), x_min, x_max)
        ny = clamp(round(oy + dy), floor_top, floor_bottom)
        self.house_drag = (name, x, y, ox, oy, width, height, (nx, ny))
        self.extras_repaint_home()

    def house_furniture_release(self, event):
        drag = self.house_drag
        self.house_drag = None
        if drag and drag[-1] is not None:
            self.options["furniture_positions"][drag[0]] = list(drag[-1])
            self.extras_repaint_home()
            self.save()
        else:
            self.extras_house_click(event)

    def house_screw_hit(self, event):
        _, _, cx, cy = self.ag_house_event_coords(event)
        return ("İkinci kat" in self.options["furnishings"] and self.t >= self.house_repair_until
                and 114 <= cx <= 124 and 18 <= cy <= 26)

    def extras_house_click(self, event):
        _, _, cx, cy = self.ag_house_event_coords(event)
        if self.house_screw_hit(event):
            self.house_repair_until = self.t + 5
            self.tell("Mini Codex tamir edildi! Clawd alkışlıyor!", 5)
            self.v3_record_milestone("first_repair", "ilk kez birlikte tamir yaptık")
            self.v3_pair_contribute("pet_bot", 1, completed=True)
            self.extras_repaint_home()
        elif self.ag_house_click(cx, cy):
            return
        elif 4 <= cx <= 18 and 92 <= cy <= 110 and "Oyuncak sandığı" in self.options["furnishings"]:
            self.home_play_toy(random.choice(("Top", "Yıldız", "Oyuncak fare")))
        elif 122 <= cx <= 138 and 106 <= cy <= 114 and "Mama kabı" in self.options["furnishings"]:
            self.home_feed_cat()
        elif self.options["pet_cat"] and 54 <= cx <= 62 and 66 <= cy <= 90 and "Tırmalama tahtası" in self.options["furnishings"]:
            self.extras_cat_mood = "tırmalama"
            self.extras_cat_until = self.t + 6
            self.bond("Kedi tırmalama tahtasını kullandı")
            self.extras_repaint_home()
        elif 150 <= cx <= 165 and 86 <= cy <= 111:
            self.extras_mail()
        elif self.options["pet_cat"] and 128 <= cx <= 158 and 99 <= cy <= 115:
            self.extras_cat_play()
        elif -25 <= cy <= 32 and cx >= 124:
            self.home_stargaze()

    def extras_home_today(self):
        return time.strftime("%Y-%m-%d", time.localtime())

    def extras_prompt(self, title, message, current=""):
        from tkinter.simpledialog import askstring
        return askstring(title, message, initialvalue=current, parent=self.root)

    def extras_name_cat(self):
        name = self.extras_prompt("Kedinin adı", "Kedine bir isim ver.", self.options["pet_cat"])
        if name is not None and name.strip():
            self.options["pet_cat"] = name.strip()[:24]
            self.extras_repaint_home()
            self.save()

    def extras_cat_play(self):
        if not self.options["pet_cat"]:
            self.tell("Önce bir kedi sahiplen.")
            return
        self.extras_cat_mood = "kavga" if self.extras_cat_mood != "kavga" else "barış"
        self.extras_cat_until = self.t + 7
        self.tell(f"{self.options['pet_cat']} ile " +
                  ("ufak bir kavga!" if self.extras_cat_mood == "kavga" else "barıştık!"))
        self.bond("Kediyle oynadı")
        self.extras_repaint_home()

    def extras_repaint_home(self):
        self.house_signature = None

    def extras_garden(self, crop):
        today = self.extras_home_today()
        stage, last = self.options["garden"].get(crop, (0, ""))
        if last == today:
            self.tell(f"{crop} bugün sulandı.")
            return
        self.options["garden"][crop] = (1 if stage == 4 else stage + 1, today)
        self.tell(f"{crop} " + ("hasat edildi!" if stage == 4 else "sulandı."))
        self.bond(f"Bahçede {crop.lower()} yetiştirdi")
        self.extras_repaint_home()

    def extras_shop(self, menu):
        menu.delete(0, "end")
        budget = self.options["friend_xp"] - self.options["spent_xp"]
        menu.add_command(label=f"Harcayabileceğin puan: {max(0, budget)}", state="disabled")
        for name, price in (("Koltuk", 12), ("TV", 16), ("Lamba", 8)) + self.HOME_UPGRADES + self.AG_HOME_UPGRADES:
            owned = name in self.options["furnishings"]
            locked = self.ag_buy_lock_reason(name)
            status = "Alındı" if owned else locked or f"{price} puan"
            menu.add_command(label=f"{name} · {status}",
                             state="disabled" if owned or locked or budget < price else "normal",
                             command=lambda n=name, p=price: self.extras_buy(n, p))

    def extras_buy(self, name, price):
        if not self.ag_can_buy(name):
            return
        if name in self.options["furnishings"] or self.options["friend_xp"] - self.options["spent_xp"] < price:
            return
        self.options["furnishings"].append(name)
        self.options["spent_xp"] += price
        self.extras_repaint_home()
        self.save()

    def extras_letter(self, body):
        self.options["mailbox"].append(body)
        del self.options["mailbox"][:-12]
        self.extras_repaint_home()
        self.save()

    def extras_mail(self):
        from tkinter.messagebox import showinfo
        letters = self.options["mailbox"]
        if not letters:
            letters.append(f"{AD}, yeni evimize hoş geldin! · Clawd")
            self.save()
        showinfo("Posta kutusu", "\n\n".join(reversed(letters)), parent=self.root)

    def extras_catch(self):
        if random.random() >= .24:
            return
        collection = self.options["rare_fish"]
        choices = [name for name in ("Altın", "Mercan", "Mor", "Turkuaz") if name not in collection]
        if choices:
            fish = random.choice(choices)
            collection.append(fish)
            self.tell(f"Nadir balık: {fish}!")
            self.extras_repaint_home()
            self.save()

    def extras_fish(self):
        fish = self.options["rare_fish"]
        self.tell("Renkli balıklar: " + ", ".join(fish) if fish else "Henüz nadir balık yok.", 5)

    def extras_pomodoro(self):
        self.ag_abort_auto_scene()
        if self.extras_focus:
            self.extras_focus_status()
            return
        phase, remaining = self.extras_saved_focus() or ("Çalışma", self.POMODORO_WORK_SECONDS)
        self.extras_focus = (phase, time.monotonic() + remaining)
        if self.options["focus_checkpoint"]:
            self.options["focus_checkpoint"] = {}
            self.save()
        if self.on_ground():
            self.state, self.act, self.following, self.timer = "idle", None, None, 1.0
        self.extras_focus_status()

    def extras_focus_status(self):
        saved = self.extras_saved_focus()
        if self.extras_focus:
            title, end = self.extras_focus
            remaining = max(0, math.ceil(end - time.monotonic()))
        elif saved:
            title, remaining = saved
            title = f"Duraklatıldı · {title}"
        else:
            self.tell("Etkin Pomodoro yok.")
            return
        self.tell(f"Pomodoro · {title} {remaining // 60:02}:{remaining % 60:02}", 5)

    def extras_saved_focus(self):
        checkpoint = self.options["focus_checkpoint"]
        phase, remaining = checkpoint.get("phase"), checkpoint.get("remaining")
        durations = {"Çalışma": self.POMODORO_WORK_SECONDS, "Mola": self.POMODORO_BREAK_SECONDS}
        if isinstance(phase, str) and phase in durations and type(remaining) is int and 0 <= remaining <= durations[phase]:
            return phase, remaining
        return None

    def extras_store_focus(self):
        phase, end = self.extras_focus
        self.options["focus_checkpoint"] = {
            "phase": phase, "remaining": max(0, math.ceil(end - time.monotonic()))
        }

    def extras_pause_focus(self):
        if self.extras_focus:
            self.extras_store_focus()
            self.extras_focus = None
            self.save()
            self.extras_focus_status()
        elif self.extras_saved_focus():
            self.extras_pomodoro()
        else:
            self.tell("Önce Pomodoro başlat.")

    def extras_cancel_focus(self):
        self.extras_focus = None
        self.options["focus_checkpoint"] = {}
        self.save()
        self.tell("Pomodoro durduruldu.")

    def extras_step_pomodoro(self):
        if not self.extras_focus or self.buddy_closing:
            return
        phase, deadline = self.extras_focus
        now = time.monotonic()
        if now < deadline:
            return
        if phase == "Çalışma":
            self.extras_focus = ("Mola", now + self.POMODORO_BREAK_SECONDS)
            self.extras_record_focus()
            self.extras_break_scene()
        else:
            self.extras_focus = ("Çalışma", now + self.POMODORO_WORK_SECONDS)
            self.tell("Pomodoro · 25 dakika çalışma başladı!", 6)
            self.bond("Pomodoro tamamladı")

    def extras_record_focus(self):
        today = date.today()
        cutoff = (today - timedelta(days=90)).isoformat()
        log = {day: rounds for day, rounds in self.options["focus_log"].items()
               if cutoff <= day <= today.isoformat() and type(rounds) is int and rounds > 0}
        day = today.isoformat()
        log[day] = log.get(day, 0) + 1
        self.options["focus_log"] = log
        flowers, growth = divmod(self.options["focus_growth"] + 1, 3)
        self.options["focus_growth"] = growth
        self.options["focus_flowers"] += flowers
        self.life_on_focus_done()
        self.v3_on_focus_done()
        self.save()
        self.extras_repaint_home()

    def extras_focus_week(self):
        from tkinter import messagebox

        today = date.today()
        monday = today - timedelta(days=today.weekday())
        labels = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
        counts = []
        for offset in range(7):
            day = monday + timedelta(days=offset)
            rounds = self.options["focus_log"].get(day.isoformat(), 0) if day <= today else 0
            counts.append(rounds if type(rounds) is int and rounds > 0 else 0)
        total = sum(counts)
        minutes = self.POMODORO_WORK_SECONDS // 60
        lines = [f"{total} tamamlanan tur · {total * minutes} dk odak", ""]
        lines.extend(f"{label} · {count} tur · {count * minutes} dk"
                     for label, count in zip(labels, counts))
        messagebox.showinfo("Haftalık odak özeti", "\n".join(lines), parent=self.root)

    def extras_greenhouse_status(self):
        growth = self.options["focus_growth"]
        flowers = self.options["focus_flowers"]
        self.tell(f"Sera · {growth}/3 tur · {flowers} hazır çiçek", 6)

    def extras_draw_greenhouse(self, pixel):
        def plant(x, y, stage):
            pixel(x, y - 1, 6, 2, "#c68468")
            pixel(x + 1, y + 1, 4, 4, "#9f5b59")
            if stage:
                pixel(x + 2, y - 2 - 2 * stage, 2, 2 + 2 * stage, "#50875b")
                pixel(x, y - 2 - stage, 2, 1, "#6da862")
            if stage >= 2:
                pixel(x + 3, y - 5, 3, 1, "#83b36a")
            if stage == 3:
                pixel(x + 1, y - 9, 4, 3, "#f1a2bc")
                pixel(x + 2, y - 10, 2, 5, "#f1a2bc")
                pixel(x + 2, y - 8, 2, 2, "#ffe0a0")

        stage = 3 if self.options["focus_flowers"] else self.options["focus_growth"]
        pixel(16, 37, 12, 1, "#c59d75")
        plant(20, 36, stage)
        if "Balkon" in self.options["furnishings"]:
            if self.options["focus_balcony"]:
                plant(77, 10, 3)
            if self.buddy_scene == "coffee" and self.extras_focus and self.extras_focus[0] == "Mola":
                pixel(67, 6, 5, 5, "#e68e67")
                pixel(74, 6, 4, 5, "#e7edf7")
                pixel(75, 7, 2, 1, "#51516d")
                pixel(72, 9, 2, 2, "#f6deb0")

    def extras_place_focus_flower(self):
        if "Balkon" not in self.options["furnishings"]:
            self.tell("Çiçeği koymak için önce balkonu al.")
        elif self.options["focus_balcony"]:
            self.tell("Odak çiçeğin balkonda.")
        elif self.options["focus_flowers"] > 0:
            self.options["focus_flowers"] -= 1
            self.options["focus_balcony"] = True
            self.extras_repaint_home()
            self.save()
            self.tell("Odak çiçeğin balkona taşındı!")
        else:
            self.tell("Bir çiçek için üç çalışma turu tamamla.")

    def extras_set_chime(self, enabled):
        self.options["focus_chime"] = enabled
        self.save()

    def extras_break_scene(self):
        self.extras_break_index += 1
        if self.options["focus_chime"]:
            self.root.bell()
        scene = ""
        if self.options["buddy_enabled"]:
            if self.extras_break_index % 2 == 0:
                scene = "break_cat" if self.options["pet_cat"] else "peace"
            else:
                scene = "coffee"
            self.buddy_play(scene)
            self.extras_repaint_home()
        activity = {"coffee": "İki kupa çay", "break_cat": "Kedi peşinde",
                    "peace": "Mini Codex'le çak bir beşlik"}.get(scene, "Dinlenme vakti")
        self.tell(f"5 dakika mola · {activity}!", 6)

    def extras_notes(self):
        self.extras_study_until = self.t + 10
        if self.state in ("idle", "walk", "sit"):
            self.state, self.timer = "idle", 1.0
        self.tell("Not alıyorum…")
        self.bond("Birlikte not aldı")

    def extras_exam(self):
        raw = self.extras_prompt("Sınav tarihi", "Tarihi YYYY-AA-GG olarak yaz. Aynı tarihi tekrar yazmak kaldırır.")
        if not raw:
            return
        try:
            value = date.fromisoformat(raw.strip()).isoformat()
        except ValueError:
            self.tell("Tarih biçimi: YYYY-AA-GG")
            return
        exams = self.options["exams"]
        if value in exams:
            exams.remove(value)
            self.tell("Sınav tarihi kaldırıldı.")
        else:
            exams.append(value)
            self.tell("Sınav tarihi kaydedildi.")
        self.save()

    def extras_birthday(self):
        raw = self.extras_prompt("Doğum günü", "Ay ve günü AA-GG olarak yaz. Silmek için boş bırak.",
                                 self.options["birthday"])
        if raw is None:
            return
        try:
            self.options["birthday"] = date.fromisoformat("2000-" + raw.strip()).isoformat()[5:] if raw.strip() else ""
        except ValueError:
            self.tell("Tarih biçimi: AA-GG")
            return
        self.save()

    def extras_calendar(self, today):
        opt = self.options
        seen = opt["calendar_seen"]
        days = len(opt["friend_days"])
        age = days // 10
        if days and days % 3 == 0 and seen.get("letter_day") != days:
            seen["letter_day"] = days
            self.extras_letter(f"{AD}, bugün evin posta kutusuna bir selam bıraktım. · Clawd")
        if age > opt["milestone_gifts"] and not self.extras_focus and not self.total_on_stage():
            opt["milestone_gifts"] = age
            self.extras_letter(f"{AD}, birlikte geçirdiğimiz {age * 10} gün için bir hediyem var!")
            self.perform("gift")
        for key, active, msg in (
            ("exam", today in opt["exams"], f"Sınavında başarılar, {AD}!"),
            ("birthday", today[5:] == opt["birthday"], f"Doğum günün kutlu olsun, {AD}!"),
        ):
            if active and seen.get(key) != today:
                seen[key] = today
                self.extras_letter(msg)
                self.tell(msg, 6)
                if key == "birthday":
                    self.extras_tools = self.t + 12
                    self.extras_tool = "cake"

    def extras_foreground(self):
        hwnd = user32.GetForegroundWindow()
        proc_id = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = wt.HANDLE
        kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
        kernel.QueryFullProcessImageNameW.argtypes = (wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD))
        kernel.CloseHandle.argtypes = (wt.HANDLE,)
        process = kernel.OpenProcess(0x1000, False, proc_id)
        if process:
            try:
                name = ctypes.create_unicode_buffer(512)
                size = wt.DWORD(len(name))
                if kernel.QueryFullProcessImageNameW(process, 0, name, ctypes.byref(size)):
                    return Path(name.value).name.lower()
            finally:
                kernel.CloseHandle(process)
        return ""

    def extras_spawn_cookie(self):
        left, _, _, _ = self.area
        self.extras_cookie = (CX + (85 if self.x + CX - 109 < left else -85), BODY_Y + 15)
        self.extras_cookie_pull = self.t + 5
        self.extras_drag_cookie = False
        self.tell("Kurabiyeyi bana sürükle!")

    def extras_press(self, e):
        x, y = e.x_root - self.x, e.y_root - self.y
        if self.extras_cookie and math.hypot(x-self.extras_cookie[0], y-self.extras_cookie[1]) < 23:
            self.extras_drag_cookie = True
            return True
        self.extras_held = self.t
        self.extras_warning = self.t + 3.5
        return False

    def extras_motion(self, e):
        if not self.extras_drag_cookie:
            return False
        self.extras_cookie = (e.x_root-self.x, e.y_root-self.y)
        return True

    def extras_release(self, e):
        if not self.extras_drag_cookie:
            return False
        self.extras_drag_cookie = False
        self.extras_cookie = (e.x_root-self.x, e.y_root-self.y)
        if math.hypot(self.extras_cookie[0]-CX, self.extras_cookie[1]-BODY_Y) < 55:
            self.extras_cookie = None
            self.feed()
        return True

    def extras_step(self, dt):
        if self.extras_cat_mood == "kavga" and self.extras_cat_until - 4 <= self.t < self.extras_cat_until:
            self.extras_cat_mood = "barış"
            self.say("heart", 2, True)
            self.tell(f"{self.options['pet_cat']} ile barıştık!")
        if (self.extras_cookie and not self.extras_drag_cookie
                and self.on_ground() and self.t >= self.extras_cookie_pull):
            x, y = self.extras_cookie
            dx, dy = CX-x, BODY_Y-y
            distance = math.hypot(dx, dy)
            if distance <= 19:
                self.extras_cookie = None
                self.feed()
            else:
                self.extras_cookie = (x + dx/distance*74*dt, y + dy/distance*74*dt)
        if self.state == "held" and self.t >= self.extras_warning:
            self.extras_warning = self.t + 2
            self.say("!", 1.2, True)
        if not self.live:
            return
        previous = self.extras_cursor
        self.extras_cursor = self.ptr
        if (previous and not self.extras_focus
                and self.state in ("idle", "walk", "sit") and self.t >= self.extras_scurry
                and self.house_position and self.options["house_enabled"] and not self.v9_away
                and math.dist(previous, self.ptr) > max(65, 2800*dt)
                and math.dist(self.ptr, self.world_center()) < 105):
            self.extras_scurry = self.t + 14
            if self.perch:
                self.leave_perch()
                self.y = self.ground
            self.state, self.timer = "idle", 1.0
            distance = abs(self.house_spot(84) - CX - self.x)
            self.extras_shelter = self.t + distance / 420 + .2
        if (self.t < self.extras_shelter and not self.v9_away
                and not self.extras_focus and self.state in ("idle", "walk", "sit")):
            target = self.house_spot(84) - CX
            self.x += clamp(target-self.x, -420*dt, 420*dt)
            self.say("!", .7)
        if self.t >= self.extras_second:
            self.extras_second = self.t + 2
            today = self.extras_home_today()
            self.extras_calendar(today)
            if self.extras_foreground() in ("ltspice.exe", "ltspice64.exe", "xvii.exe", "kicad.exe",
                                            "eeschema.exe", "pcbnew.exe"):
                if self.extras_tools < self.t or self.extras_tool != "cake":
                    self.extras_tools, self.extras_tool = self.t + 3, "solder"
            left, _, right, _ = self.area
            if self.t > self.extras_corner and self.on_ground():
                if min(abs(self.x + CX-left), abs(right-self.x-CX)) < 83:
                    self.wave = 2
                    self.extras_corner = self.t + 30

    def house_draw_furniture(self, pixel):
        items = self.options["furnishings"]
        lamp_on = time.localtime().tm_hour >= 19 or time.localtime().tm_hour < 7
        lamp_on = lamp_on and self.state != "sleep" and not self.ag_lights_off
        growth = self.options["house_plant"]
        shapes = {
            "Koltuk": ((0, 0, 18, 7, "#ab5568"), (2, 4, 14, 4, "#dc7d8f")),
            "TV": ((0, 0, 13, 8, "#513944"),
                   (1, 1, 11, 6, "#6f95a4" if self.state != "sleep" else "#2d323d")),
            "Lamba": ((3, 2, 1, 12, "#926065"), (0, 0, 7, 4, "#ffe27f" if lamp_on else "#ab8066")),
        }
        for name, x0, y0, width, height in self.HOUSE_FURNITURE:
            x, y = self.house_furniture_position(name, x0, y0, width, height)
            if name == "Saksı" and growth:
                self.house_draw_plant(pixel, x, y, growth)
            elif name in shapes and (name in items or name == "Lamba" and lamp_on):
                for dx, dy, w, h, color in shapes[name]:
                    pixel(x + dx, y + dy, w, h, color)

    def house_draw_plant(self, pixel, x, y, growth):
        pixel(x + 1, y + 16, 8, 5, "#bc6758")
        pixel(x, y + 15, 10, 2, "#d58a6f")
        pixel(x + 1, y + 15, 8, 1, "#6f554e")
        stem = 2 + growth
        pixel(x + 4, y + 15 - stem, 1, stem, "#56895b")
        pixel(x + 1, y + 13 - stem // 2, 3, 1, "#6e9e57")
        if growth >= 3:
            pixel(x + 5, y + 11 - stem // 2, 3, 1, "#6e9e57")
        if growth >= 5:
            pixel(x + 2, y + 14 - stem, 5, 2, "#ed8291")
            pixel(x + 3, y + 13 - stem, 3, 4, "#ed8291")
            pixel(x + 4, y + 14 - stem, 1, 2, "#ffde79")
        if self.t < self.house_water_until:
            for i in range(3):
                pixel(x + 3 + i*2, y + 5 + (int(self.t*12) + i*3) % 9, 1, 2, "#61a7ca")

    def extras_house_draw(self, pixel):
        clock = time.localtime()
        night = clock.tm_hour >= 19 or clock.tm_hour < 7
        lamp_on = night and self.state != "sleep" and not self.ag_lights_off
        if night:
            pixel(15, 27, 12, 10, "#223251" if lamp_on else "#151827")
            pixel(19, 29, 3, 3, "#e8e1ba")
            pixel(24, 34, 1, 1, "#e8e1ba")
        items = self.options["furnishings"]
        garden = self.options["garden"]
        for i, (crop, color) in enumerate((("Domates", "#f05542"), ("Çilek", "#eb557e"),
                                            ("Papatya", "#fff6d4"), ("Lale", "#c270d1"))):
            stage = garden.get(crop, (0, ""))[0]
            if stage:
                x = 8 + i*8
                pixel(x, 56, 6, 3, "#935440")
                pixel(x+2, 56-stage*2, 2, stage*2, "#5aab63")
                if stage >= 3:
                    pixel(x+1, 54-stage*2, 4, 3, color)
        month = clock.tm_mon
        if month in (12, 1, 2):
            if "İkinci kat" not in items:
                for row in range(5):
                    x = 35 - 2*row
                    pixel(x, 5+row, 84-2*x, 1, "#e0edf1")
            pixel(4, 57, 76, 2, "#c3dce6")
        elif month in (3, 4, 5):
            for x in range(5, 82, 13):
                pixel(x, 54, 1, 4, "#659968")
                pixel(x-1, 53, 3, 2, "#e498ab")
        elif month in (6, 7, 8):
            pixel(75, 6, 5, 5, "#ffd376")
            pixel(76, 5, 3, 7, "#ffd376")
        else:
            for x, y in ((5, 45), (10, 51), (2, 56), (34, 58), (71, 58), (79, 27), (82, 33)):
                pixel(x, y, 3, 2, "#d59964")
        if (clock.tm_mon, clock.tm_mday) >= (12, 20) or (clock.tm_mon == 1 and clock.tm_mday <= 6):
            for i in range(9):
                pixel(9+8*i, 19, 2, 2, ("#f7d36a","#82c8ab","#f27690")[i%3])
        pixel(75, 44, 7, 5, "#83465b")
        pixel(77, 49, 2, 7, "#835755")
        if self.options["mailbox"]:
            pixel(77, 44, 4, 2, "#fff1ce")
        palettes = {"Altın":"#fff17d", "Mercan":"#ff7198", "Mor":"#a664e4", "Turkuaz":"#28e5ce"}
        for i, name in enumerate(self.options["rare_fish"]):
            x = 11 + (i*4 + int(self.t*3)) % 13
            pixel(x, 46+i%3, 3, 1, palettes.get(name, "#fff17d"))
        active = self.t < self.extras_cat_until
        home_mood = self.extras_cat_mood if active else ""
        if self.options["pet_cat"] and not self.ag_cat_is_away() and (not active or home_mood in ("mama", "tırmalama")):
            awake = active
            x = 22 if home_mood == "tırmalama" else 62 if home_mood == "mama" else 68
            y = 45 - int(abs(math.sin(self.t * 8)) * 4) if home_mood == "tırmalama" else 53
            pixel(x, y, 9, 3, "#69505f")
            pixel(x+6, y-2, 4, 4, "#806476")
            pixel(x+6, y-3, 1, 1, "#806476")
            pixel(x+9, y-3, 1, 1, "#806476")
            if awake:
                pixel(x+8, y, 1, 1, "#f4ce83")
            else:
                pixel(x+10, y-5, 2, 1, "#e6d0ed")

    def extras_front(self):
        if self.extras_focus:
            phase, deadline = self.extras_focus
            mins, secs = divmod(max(0, math.ceil(deadline - time.monotonic())), 60)
            self.c.create_rectangle(5, BODY_Y-78, 129, BODY_Y-58, fill="#524259", outline="")
            self.c.create_text(67, BODY_Y-68, text=f"{phase}  {mins:02}:{secs:02}",
                               fill="#fff1da", font=("Segoe UI", 10, "bold"))
        if self.extras_cookie:
            x, y = self.extras_cookie
            self.c.create_oval(x-21, y-21, x+21, y+21, fill="#d29861", outline="#985a43", width=3)
            for dx,dy in ((-9,-4),(5,-10),(8,6),(-6,10)):
                self.c.create_rectangle(x+dx-2,y+dy-2,x+dx+2,y+dy+2,fill="#774736",outline="")
        if self.state == "held" and self.t - self.extras_held > 3:
            for side in (-1, 1):
                self.arm(side, -1 + 1.5*math.sin(self.t*27+side))
        if (self.t < self.extras_cat_until and self.options["pet_cat"] and self.on_ground()
                and not self.total_cat_on_stage()
                and not (self.options["house_enabled"] and self.extras_cat_mood in ("mama", "tırmalama"))):
            x = 10 + 1.5*math.sin(self.t*8)
            self.block(x, 3.7, 4, 1.5, "#69505f")
            self.block(x+2.9, 2.5, 2, 2.1, "#806476")
            self.block(x+3, 1.9, .6, .8, "#806476")
            self.block(x+4.4, 1.9, .6, .8, "#806476")
            self.block(x+4, 3.1, .4, .4, "#f4ce83")
        if self.options["weather"] and self.temperature is not None and self.state not in ("sleep", "held"):
            if self.temperature <= 10:
                self.block(-5, 1.9, 10, .7, "#d84e65")
                self.block(3.2, 2.3, 1.3, 2.7, "#e97588")
            elif self.temperature >= 31:
                self.block(-13, 4.7, 4.2, .8, "#557893")
                self.block(-11.2, 1.4, .7, 3.7, "#557893")
                cx,cy = self.tf(-11*P, P)
                r = 2.25*P
                self.c.create_oval(cx-r,cy-r,cx+r,cy+r,fill="#92cadd",outline="#557893")
                for i in range(3):
                    a = self.t*18 + i*math.tau/3
                    self.c.create_line(cx,cy,cx+r*.8*math.cos(a),cy+r*.8*math.sin(a),
                                       width=3,fill="#557893")
        if self.state not in ("sleep", "held") and self.on_ground():
            if self.t < self.extras_tools:
                if self.extras_tool == "cake":
                    self.block(-3.7, 1.7, 7.4, 3.4, "#c88260")
                    self.block(-3.7, 1.6, 7.4, 1.0, "#f4a5be")
                    for x in (-2.2, 0, 2.2):
                        self.block(x, .1, .4, 1.7, "#faf3d2")
                        self.block(x, -.65, .5, .75, "#ffc55b")
                else:
                    self.block(5.8, 1.1, 4, 1, "#596473")
                    self.block(9.7, 1.4, 2.1, .35, "#e7a457")
                    self.block(10.6, .6-math.sin(self.t*8), .5, .5, "#f8d574")
            if self.t < self.extras_study_until or (self.extras_focus and self.extras_focus[0] == "Çalışma"):
                self.block(-7, 3.4, 14, 1.1, "#835951")
                self.block(-5, 4.2, 1, 2.1, "#835951")
                self.block(4, 4.2, 1, 2.1, "#835951")
                self.block(-3.2, 2.8, 6.4, .7, "#faf2da")
                self.block(1.7 + math.sin(self.t*11), 2.4, 1.3, .35, "#393143")
