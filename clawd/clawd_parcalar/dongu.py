"""Fare girdisi, ana döngü (tick), fizik, ne yapacağını seçme (pick_action), parçacıklar.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Dongu:
    # ---------------- input ----------------
    def press(self, e):
        if self.magic_press(e) or self.buddy_press(e):
            return
        if self.extras_press(e):
            return
        self.contact()
        self.manual_end = self.caption_end = 0
        self.leave_perch()
        if self.state == "sleep":
            self.ag_on_manual_wake()
            self.say("!", force=True)
        self.ag_on_press()
        self.v11_clear()
        self.v12_clear()
        self.v13_clear()
        self.v14_clear()
        self.v15_clear()
        self.act = None
        self.state = "held"
        self.glide_pending = False
        self.wing = 0.0
        self.off = (e.x_root - self.x, e.y_root - self.y)
        self.press_pos = (e.x_root, e.y_root)
        self.moved = False
        self.v7_press_t, self.v7_flight, self.v7_thanks, self.v7_woozy_until = self.t, None, False, 0.0
        self.hist = [(time.perf_counter(), e.x_root, e.y_root)]
        self.poke()

    def motion(self, e):
        if self.magic_motion(e):
            return
        if self.extras_motion(e):
            return
        if self.state != "held":
            return
        if self.v9_many:
            under = self.v9_at(e.x_root, e.y_root)
            if under and under != self.area:
                self.v9_set(under)
        self.x = e.x_root - self.off[0]
        self.y = min(self.ground, e.y_root - self.off[1])
        now = time.perf_counter()
        self.hist.append((now, e.x_root, e.y_root))
        self.hist = [h for h in self.hist if now - h[0] < 0.12]
        if not self.moved and math.hypot(e.x_root - self.press_pos[0],
                                         e.y_root - self.press_pos[1]) > 5:
            self.moved = True
            self.say("!", 1.0, force=True)

    def release(self, e):
        if self.magic_release(e):
            return
        if self.extras_release(e):
            return
        if self.state != "held":
            return
        self.poke()
        if not self.moved:
            if self.v7_click():
                return
            self.say("heart", force=True)
            self.bond("Sevme")
            self.happy = 1.5
            self.wave = 1.2
            if self.v15_clicked(e.y_root - self.world_center()[1]):
                return
            self.hop(-380)
            return
        now = time.perf_counter()
        pts = [h for h in self.hist if now - h[0] < 0.12]
        vx = vy = 0.0
        if len(pts) >= 2 and pts[-1][0] - pts[0][0] > 0.005:
            dt = pts[-1][0] - pts[0][0]
            vx = (pts[-1][1] - pts[0][1]) / dt
            vy = (pts[-1][2] - pts[0][2]) / dt
        sp = math.hypot(vx, vy)
        if sp>650:
            self.throws = [v for v in self.throws if now-v<25]+[now]
            if len(self.throws)>=3:
                self.sulk = True
                self.throws.clear()
                self.options["joy"] = max(0.,self.options["joy"]-15.)
        if sp > 3400:
            vx, vy = vx * 3400 / sp, vy * 3400 / sp
        self.vx, self.vy = vx, vy
        self.v7_released(sp)
        if vy > 300:
            self.state = "jet"
            self.jet_mode = "brake"
            self.rot = wrap(self.rot)
        else:
            self.state = "fly"
            self.glide_pending = vy < -1000

    def popup(self, e):
        self.contact()
        v=self.options
        self.menu.entryconfigure(0,label=f"Açlık %{v['hunger']:.0f}   ·   Enerji %{v['energy']:.0f}   ·   Mutluluk %{v['joy']:.0f}")
        self.prefs["startup"].set(startup_on())
        self.total_sync()
        self.world_menu_open = True
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.world_menu_open = False
            self.menu.grab_release()

    # ---------------- loop ----------------
    def tick(self):
        delay = 500  # after an unexpected error the pet keeps living instead of freezing for good
        try:
            delay = self.tick_once()
        finally:
            if not self.stop.is_set():
                self.root.after(delay, self.tick)

    def tick_once(self):
        now = time.perf_counter()
        gap = now - self.last
        dt = min(0.05, gap)
        self.last = now
        if gap > 90 and self.extras_focus:  # the PC slept: that time was not spent studying
            self.extras_focus = (self.extras_focus[0], self.extras_focus[1] + gap)
        self.extras_step_pomodoro()
        if now>=self.next_poll:
            self.next_poll = now + 0.15
            hwnd = user32.GetForegroundWindow()
            hide = self.live and self.options["hide"] and self.state!="held" and fullscreen(hwnd) and self.v9_must_hide(hwnd)
            if hide and not self.hidden:
                self.hidden = True
                self.root.withdraw()
                self.house_hide()
                self.ag_hide_windows()
                self.v5_bot_hide()
                self.v6_hide()
                self.activity.listen(False)
                self.activity.focus = None
                self.activity.reset()
            if hide:
                if self.live:
                    self.cl_trip_check()
                    if now >= self.total_hidden_next:  # self.t stands still while hidden
                        self.total_hidden_next = now + 5
                        self.life_next = self.t
                        self.life_step(5)
                        if time.monotonic() - self.saved >= 60:
                            self.saved = time.monotonic()
                            self.save()
                return 420
            if self.hidden:
                self.hidden = False
                self.root.deiconify()
                self.root.attributes("-topmost",True)
            if self.live:
                r = bounds(hwnd)
                if r and hwnd != self.candidate:
                    if self.perch and self.perch!=hwnd and self.state!="visit" and not self.v7_seat_ok():
                        self.v6_fell = self.t
                        self.leave_perch(True)
                    self.candidate = hwnd
                if self.perch and self.state!="visit":
                    self.update_bounds()
                target = self.activity.poll(time.monotonic())
                self.cl_activity(target)
                if self.sulk and self.on_ground() and self.state!="land":
                    self.sulk = False
                    self.perform("sulk")
                    self.tell("Küstüm işte…")
                    self.v7_upset()
                self.follow_activity(target)
                if now>=self.next_beat:
                    self.next_beat = now+1
                    self.beat(time.monotonic())
        self.t += dt
        self.bounds_t += dt
        if self.bounds_t > 1.0:
            self.bounds_t = 0.0
            self.update_bounds()
        try:
            self.ptr = self.root.winfo_pointerxy()
        except tk.TclError:
            pass
        old_y = self.y
        self.v7_auto = True
        try:
            self.step(dt)
        finally:
            self.v7_auto = False
        if self.live:
            self.platform_check(old_y)
        self.step_particles(dt)
        self.house_step(dt)
        self.magic_step(dt)
        self.extras_step(dt)
        self.buddy_step(dt)
        self.v7_auto = True  # from here on he speaks on his own account
        try:
            self.ag_step(dt)
            self.cl_step(dt)
            self.world_step(dt)
            self.life_step(dt)
            self.v3_step(dt)
            self.v5_step(dt)
            self.v6_step(dt)
            self.v7_step(dt)
            self.v8_step(dt)
            self.v10_step(dt)
            self.v11_step(dt)
            self.v12_step(dt)
            self.v13_step(dt)
            self.v14_step(dt)
            self.v15_step(dt)
        finally:
            self.v7_auto = False
        self.v10_camp_show()
        self.v11_prop_show()
        self.v15_gift_show()
        if self.v3_should_redraw():
            self.draw()
        geom = (int(self.x), int(self.y))
        if geom != getattr(self, "v3_last_geom", None):
            self.v3_last_geom = geom
            self.root.geometry(f"+{geom[0]}+{geom[1]}")
        if self.state == "act" and self.act in self.V5_CALM_ACTS and not self.v3_scene and not self.world_scene and not self.ag_scene:
            return 33  # reading does not need 60 frames a second
        return 45 if self.state in ("sleep","sit","idle") and not self.particles and not self.ag_needs_fast_tick() and not self.world_needs_fast_tick() and not self.v3_needs_fast_tick() and not self.v8_show and not self.v10_fast() and not self.v11_fast() and not self.v13_fast() else 16

    def walls(self):
        if self.v9_over():
            return
        if self.x < self.xmin:
            self.x = self.xmin
            self.v7_bump(abs(self.vx))
            self.vx = abs(self.vx) * 0.6
            self.gdir = 1
        elif self.x > self.xmax:
            self.x = self.xmax
            self.v7_bump(abs(self.vx))
            self.vx = -abs(self.vx) * 0.6
            self.gdir = -1
        if self.y < self.ymin:
            self.y = self.ymin
            self.vy = abs(self.vy) * 0.4

    def land(self, squish, hold=0.5):
        self.y = self.ground
        self.vx = self.vy = 0.0
        self.state = "land"
        self.timer = hold
        self.squish = max(self.squish, squish)
        self.glide_pending = False
        for _ in range(8):
            self.puff(random.uniform(-HW, HW), FEET, random.uniform(-90, 90), random.uniform(-60, -10))

    def open_canopy(self, kind):
        self.state = "canopy"
        self.canopy = kind
        self.wing = 0.0
        self.gdir = 1 if self.vx >= 0 else -1
        self.rot = wrap(self.rot)

    def step(self, dt):
        st = self.state
        height = self.ground - self.y

        if st in ("approach","climb"):
            self.step_climb(dt)
        elif st == "descend":
            self.v13_descend_step(dt)
        elif st == "hang":
            self.v10_hang_step(dt)
        elif st == "cross":
            self.v9_cross_step(dt)
        elif st == "visit":
            self.step_visit(dt)
        elif st == "fly":
            self.vy += GRAVITY * dt
            self.rot += self.vx * dt * 0.011
            if self.vy > 0 and height > 140 and self.glide_pending:
                self.open_canopy("glider")
                self.say("note", 2.2)
            elif self.vy > 320 and height > 380:
                self.open_canopy("chute")
                self.say("sparkle", 1.5)
            elif self.vy > 650 and height < 60 + self.vy * 0.28:
                self.state = "jet"
                self.jet_mode = "brake"
                self.rot = wrap(self.rot)
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.walls()
            if self.y >= self.ground:
                if self.vy > 420:
                    self.y = self.ground
                    self.squish = min(1.0, self.vy / 1600)
                    self.vy = -self.vy * 0.32
                    self.vx *= 0.7
                    if self.squish > 0.6:
                        self.dizzy = 1.4
                        self.say("dizzy", 1.4)
                else:
                    self.land(0.35, 0.3)

        elif st == "jet":
            self.jet = min(1.0, self.jet + dt * 6)
            if self.jet_mode == "up":
                self.vy += (-650 - self.vy) * min(1.0, dt * 4)
                self.power = 1.0
                self.timer -= dt
                if self.timer <= 0 or self.y < self.ymin + 30:
                    self.state = "fly"
                    self.glide_pending = random.random() < 0.6
            else:
                target = 170 if height > 140 else 55
                self.vy += (target - self.vy) * min(1.0, dt * 4.5)
                self.power = clamp((self.vy - target) / 500 + 0.35, 0.3, 1.0)
                self.vx *= 1 - min(1.0, dt * 2)
            self.rot *= 1 - min(1.0, dt * 7)
            self.rot += math.sin(self.t * 30) * 0.004
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.walls()
            self.spawn_smoke()
            if self.y >= self.ground:
                self.land(0.3, 0.6)
                if random.random() < 0.6:
                    self.say("sparkle")

        elif st == "canopy":
            self.wing = min(1.0, self.wing + dt * 3)
            if self.canopy == "glider":
                self.vy += (75 - self.vy) * min(1.0, dt * 3)
                self.vx += (self.gdir * 150 - self.vx) * min(1.0, dt * 1.2)
                self.sway = math.sin(self.t * 1.8) * 0.12 * self.wing
                self.rot += (self.gdir * 0.12 - self.rot) * min(1.0, dt * 4)
                if random.random() < dt * 0.25:
                    self.say("note", 1.6)
            else:
                self.vy += (115 - self.vy) * min(1.0, dt * 3.5)
                self.vx += (math.sin(self.t * 1.1) * 45 - self.vx) * min(1.0, dt * 1.5)
                self.sway = math.sin(self.t * 2.0) * 0.2 * self.wing
                self.rot *= 1 - min(1.0, dt * 5)
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.walls()
            if self.y >= self.ground:
                self.collapse = self.gdir if self.canopy == "glider" else random.choice((-1, 1))
                self.land(0.25, 0.7)
                self.happy = 1.2
                self.say(random.choice(["sparkle", "star", "heart"]))

        elif st == "land":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = random.uniform(0.8, 2.0)

        elif st == "idle":
            self.timer -= dt
            if self.timer <= 0:
                self.pick_action()

        elif st == "walk":
            if self.chasing:
                gap = self.ptr[0]-self.x-CX
                self.dir = 1 if gap>=0 else -1
                if abs(gap)<HW and abs(self.ptr[1]-self.y-BODY_Y)<100:
                    self.wave = self.happy = 1.2
                    self.say("heart",1.5,True)
                    self.timer=0
                    self.chasing=False
            self.x += self.dir * self.speed * self.v11_walk_scale() * dt
            self.phase += dt * (10 if self.speed < 100 else 20)
            if self.speed > 100 and random.random() < dt * 14:
                self.puff(-self.dir * HW * 0.6, FEET, -self.dir * random.uniform(30, 80),
                          random.uniform(-50, -15))
            if self.x < self.xmin:
                self.x, self.dir = self.xmin, 1
            elif self.x > self.xmax:
                self.x, self.dir = self.xmax, -1
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = random.uniform(1.0, 3.0)

        elif st == "act":
            self.act_t += dt
            self.step_act(dt)
            self.timer -= dt
            if self.timer <= 0:
                done = self.act
                self.house_finish(done)
                self.act = None
                self.state = "idle"
                self.timer = random.uniform(1.5, 3.0)
                if done == "think":
                    self.say("idea", 1.8, force=True)
                    self.happy = 1.0
                elif done in ("hammer", "laptop"):
                    self.say(random.choice(["star", "sparkle"]), force=True)
                    self.happy = 1.0

        elif st == "sit":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = 1.0

        elif st == "sleep":
            self.zzz_t -= dt
            if self.zzz_t <= 0:
                self.zzz_t = 2.6
                self.say("zzz", 2.2, force=True)
            self.timer -= dt
            if self.timer <= 0:
                self.state = "idle"
                self.timer = 1.0
                self.say("sun", force=True)
                self.wave = 1.0

        # shared easing
        if self.state != "jet":
            self.jet = max(0.0, self.jet - dt * 4)
            self.power = 0.0
        if self.state != "canopy" and self.wing > 0:
            self.wing = max(0.0, self.wing - dt * 1.6)
            self.sway *= 1 - min(1.0, dt * 3)
        if self.state == "act" and self.act == "friend_flip":
            self.rot = math.tau * clamp(self.act_t / 2.8, 0, 1)
        elif self.on_ground() and not (self.state == "act" and self.act == "dance"):
            self.rot = wrap(self.rot)
            self.rot *= 1 - min(1.0, dt * 8)
        if self.state == "held":
            mvx = 0.0
            if len(self.hist) >= 2:
                d = self.hist[-1][0] - self.hist[0][0]
                if d > 0.005:
                    mvx = (self.hist[-1][1] - self.hist[0][1]) / d
            self.rot += (clamp(-mvx * 0.0005, -0.6, 0.6) - self.rot) * min(1.0, dt * 10)

        # cursor nearby
        cx, cy = self.world_center()
        near = math.hypot(self.ptr[0] - cx, self.ptr[1] - cy) < 120
        if near and self.state in ("idle", "walk", "sit", "act"):
            self.near_t += dt
            if self.state == "walk" and not self.chasing and not self.v10_plan:
                self.state = "idle"
                self.timer = 2.0
            if self.near_t > 1.2 and self.heart_cd <= 0:
                self.say("heart")
                self.wave = 1.0
                self.heart_cd = 12.0
        else:
            self.near_t = 0.0
        self.heart_cd -= dt

        if self.state in ("idle", "walk", "sit"):
            self.next_emote -= dt
            if self.next_emote <= 0:
                self.next_emote = random.uniform(8, 18)
                self.say(random.choice(["note", "heart", "?", "sparkle", "dots", "sun", "flower", "star"]))

        if self.emote:
            self.emote[1] += dt
            if self.emote[1] >= self.emote[2]:
                self.emote = None

        self.squish = max(0.0, self.squish - dt * 3)
        self.dizzy = max(0.0, self.dizzy - dt)
        self.happy = max(0.0, self.happy - dt)
        self.wave = max(0.0, self.wave - dt)
        self.next_blink -= dt
        if self.next_blink <= 0:
            self.blink = 0.13
            self.next_blink = random.uniform(2.0, 5.0)
        self.blink = max(0.0, self.blink - dt)

    def step_act(self, dt):
        a = self.act
        if a == "laptop":
            if random.random() < dt * 9:
                self.spark(random.uniform(-2.5 * P, 2.5 * P), 4.2 * P, random.uniform(-30, 30),
                           random.uniform(-120, -70), "key")
            if random.random() < dt * 0.3:
                self.say(random.choice(["dots", "?", "!"]), 1.2)
        elif a == "hammer":
            s = math.sin(self.act_t * 7)
            if s < -0.97 and self.prev_swing >= -0.97:
                hx, hy = self.hammer_head()
                for _ in range(6):
                    self.spark(hx, hy, random.uniform(-160, 160), random.uniform(-260, -60), "spark")
                self.squish = max(self.squish, 0.08)
            self.prev_swing = s
        elif a == "coffee":
            if random.random() < dt * 4:
                self.spark(5.2 * P + random.uniform(-3, 3), 1.0 * P, random.uniform(-10, 10),
                           random.uniform(-60, -35), "steam")
        elif a == "dance":
            if self.squish == 0 and random.random() < dt * 2.5:
                self.squish = 0.25
            self.rot = math.sin(self.act_t * 8) * 0.18
            if random.random() < dt * 0.8:
                self.say(random.choice(["note", "sparkle", "heart"]), 1.2)
        elif a == "think":
            if self.act_t > 1.0 and random.random() < dt * 0.4:
                self.say("dots", 1.5)

    def pick_action(self):
        if self.extras_focus or self.t < max(self.extras_study_until, self.extras_shelter) or self.ag_blocks_pick():
            self.state, self.timer = "idle", 1.0
            return
        if self.v15_pick() or self.v11_pick() or self.v12_pick() or self.v14_pick() or self.v10_pick() or self.v9_pick() or self.v7_pick() or self.v6_pick() or self.v5_pick() or self.magic_pick():
            return
        self.chasing = False
        level = self.options["level"]
        if self.perch and self.t>self.last_walk and random.random()<.42:
            self.v13_descend()
            return
        if time.localtime().tm_hour in (23,0,1,2,3,4) and random.random()<.18:
            self.start_act(random.choice(("yawn","coffee")))
            return
        if (level==0 or self.options["energy"]<20) and random.random()<.72:
            self.state = "sit"
            self.timer = random.uniform(5,12)
            return
        if level and random.random() < (.12 if level==1 else .27):
            if self.options["ledges"] and not self.perch and self.t>self.last_walk and self.visit(False):
                return
            random.choice([self.climb,self.chase])()
            return
        r = random.random()
        if r < 0.30:
            self.state = "walk"
            self.dir = random.choice((-1, 1))
            self.speed = (140 if random.random() < (0,.3,.75)[level] else 55) * self.v6_pace()
            self.timer = random.uniform(1.5, 5.0) if self.speed < 100 else random.uniform(1.0, 2.5)
        elif r < 0.62:
            self.start_act(self.v5_choose_act())
        elif r < 0.70:
            self.hop(-500)
        elif r < 0.75:
            self.rocket_up()
        elif r < 0.87:
            self.state = "sit"
            self.timer = random.uniform(3, 8)
        else:
            self.timer = random.uniform(1.5, 4.0)

    def world_center(self):
        return self.x + CX, self.y + BODY_Y

    # ---------------- particles (world coords) ----------------
    def add_particle(self, lx, ly, vx, vy, kind, life, grav=0.0):
        px, py = self.tf(lx, ly)
        self.particles.append([self.x + px, self.y + py, vx, vy, 0.0, life, kind, grav])

    def spawn_smoke(self):
        for side in (-1, 1):
            if random.random() < 0.7:
                self.add_particle(side * 4 * P, 5.5 * P + 22 * self.power,
                                  random.uniform(-40, 40) + self.vx * 0.2,
                                  self.vy * 0.3 + random.uniform(180, 260), "smoke",
                                  random.uniform(0.35, 0.6))

    def puff(self, lx, ly, vx, vy):
        self.add_particle(lx, ly, vx, vy, "dust", random.uniform(0.3, 0.5))

    def spark(self, lx, ly, vx, vy, kind):
        if kind == "spark":
            self.add_particle(lx, ly, vx, vy, kind, random.uniform(0.25, 0.45), 900)
        elif kind == "key":
            self.add_particle(lx, ly, vx, vy, kind, 0.5, 200)
        else:
            self.add_particle(lx, ly, vx, vy, kind, random.uniform(0.7, 1.1))

    def step_particles(self, dt):
        keep = []
        for p in self.particles:
            p[4] += dt
            if p[4] < p[5]:
                p[3] += p[7] * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                if p[6] in ("smoke", "dust"):
                    p[2] *= 0.95
                    p[3] *= 0.92
                keep.append(p)
        self.particles = keep[-120:]
