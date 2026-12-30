"""Sürpriz etkileşimler, yıldız.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Sihir:
    def magic_defaults(self):
        self.options["magic_seen"] = 0.0

    def magic_init(self):
        self.magic_previous_seen = self.options["magic_seen"]
        self.magic_idle = False
        self.magic_return = (
            self.live and self.magic_previous_seen > 0
            and time.time() - self.magic_previous_seen >= 1800
        )
        self.magic_next_poll = 0
        self.magic_next_event = 110
        self.magic_hide_after_visit = False
        self.magic_wink_until = 0
        self.magic_auto_wake = None
        self.magic_hug_leap = False
        self.magic_palm_ready = 0
        self.magic_rain_ready = 0
        self.magic_star = None
        self.magic_star_drag = None
        self.magic_crown_until = 0
        self.magic_coffee_time = -100
        self.magic_coffee_act_t = None
        self.magic_boost_until = 0
        self.magic_sprinting = False

    def magic_actions(self):
        return {
            "peek": ("Saklambaç oyna", "?"),
            "highfive": ("Çak bir beşlik", "sparkle"),
            "rainshare": ("Şemsiyeyi paylaş", "heart"),
            "welcome": ("Hoş geldin sarılması", "heart"),
            "fallstar": ("Yıldız düşür", "star"),
            "gift": ("Hediye getir", "heart"),
            "kitten": ("Kediyle oyna", "heart"),
            "sneeze": ("Hapşır", "!"),
        }

    def magic_sleep(self):
        if self.on_ground():
            self.act = None
            self.state = "sleep"
            self.following = None
            self.timer = 36
            self.poke()

    def magic_wake(self):
        """Allow a pointed-at balloon to be popped before releasing automatic sleep."""
        if self.state != "sleep" or self.following != "sleep":
            self.magic_auto_wake = None
            return False
        if self.magic_auto_wake is None:
            cx, cy = self.world_center()
            px, py = self.root.winfo_pointerxy()
            self.magic_auto_wake = self.t + (.8 if math.hypot(px-cx, py-cy) < 11*P else 0)
        return self.t < self.magic_auto_wake or self.t < self.magic_wink_until

    def magic_press(self, e):
        if self.magic_star:
            sx, sy, born = self.magic_star
            if self.t - born > 1 and math.hypot(e.x_root - sx, e.y_root - sy) < 2.7 * P:
                self.contact()
                self.magic_star_drag = born
                return True
        if self.state == "act" and self.act == "peek":
            self.contact()
            self.state = "idle"
            self.act = None
            self.hop(-380)
            self.say("!", 1.1, True)
            self.bond("Saklambaçta yakalandı")
            return True
        cx, cy = self.world_center()
        if (self.state == "sleep" and self.t >= self.magic_wink_until
                and math.hypot(e.x_root - cx - P, e.y_root - cy - 2.9 * P) < 2.2 * P):
            self.contact()
            self.magic_wink_until = self.t + 1.25
            if self.following == "sleep":
                self.following = None
                self.timer = 12
            self.timer = max(self.timer, 4)
            for i in range(7):
                angle = i * math.tau / 7
                self.spark(0, 1.5 * P, math.cos(angle) * 100,
                           math.sin(angle) * 100, "spark")
            self.say("!", .65, True)
            self.bond("Burun balonu patladı")
            return True
        return False

    def magic_motion(self, e):
        if self.magic_star_drag is None:
            return False
        self.magic_star = (e.x_root, e.y_root, self.magic_star_drag)
        return True

    def magic_release(self, e):
        if self.magic_star_drag is None:
            return False
        self.magic_star_drag = None
        cx, cy = self.world_center()
        if math.hypot(e.x_root - cx, e.y_root - cy) < 7 * P:
            self.magic_collect_star()
        return True

    def magic_collect_star(self):
        self.magic_star = None
        self.magic_crown_until = self.t + 60
        self.say("star", 2, True)
        self.bond("Yıldızı taç yaptı", 2)

    def magic_pick(self):
        if self.t < self.magic_next_event:
            return False
        self.magic_next_event = self.t + random.uniform(120, 240)
        events = ["fallstar", "gift", "kitten", "sneeze"]
        if self.options["ledges"] and (self.perch or self.candidate):
            events.append("peek")
        self.perform(random.choice(events), 5.5)
        return True

    def magic_step(self, dt):
        if self.live and self.t >= self.magic_next_poll:
            self.magic_next_poll = self.t + 1
            self.options["magic_seen"] = time.time()
            idle = idle_seconds()
            if self.magic_idle and idle < 5:
                self.magic_return = True
            if idle >= 300:
                self.magic_idle = True
            elif idle < 5:
                self.magic_idle = False

        grounded = self.on_ground() and self.state not in ("land", "sleep")
        cx, cy = self.world_center()
        dx, dy = self.ptr[0] - cx, self.ptr[1] - cy
        near = math.hypot(dx, dy)
        side = 1 if dx >= 0 else -1
        if self.magic_return and self.on_ground():
            self.magic_return = False
            if not self.extras_focus and not self.total_on_stage():
                self.perform("welcome", 5.5)
        if grounded and (self.state in ("idle", "sit", "walk") or self.act == "umbrella"):
            if (self.options["weather"] and self.rain and near < 145 and self.t >= self.magic_rain_ready
                    and not self.extras_focus and not self.total_on_stage()):
                self.magic_rain_ready = self.t + 22
                self.perform("rainshare", 4.5)
                self.bond("Şemsiyesini paylaştı")
            elif self.act != "umbrella" and abs(abs(dx) - 6.5 * P) < .85 * P and abs(dy - .5 * P) < 1.3 * P and self.t >= self.magic_palm_ready:
                self.magic_palm_ready = self.t + 12
                self.perform("highfive", 1.25)
                self.happy = 1.3
                self.squish = .35
                for i in range(7):
                    self.spark(side * 6.5 * P, -P, side * (35 + 12 * i),
                               -120 + 20 * i, "spark")
                self.bond("Beşlik çaktı")

        if self.magic_hide_after_visit and self.state != "visit":
            self.magic_hide_after_visit = False
            if self.perch and grounded:
                self.perform("peek", 6.0)
        doing = self.act if self.state == "act" else None
        if doing == "peek" and not self.perch and self.act_t < .2:
            if self.options["ledges"] and self.visit(False):
                self.magic_hide_after_visit = True
            else:
                self.tell("Saklanacak bir pencere arıyor", 2.2)
                self.timer = min(self.timer, 2)

        if doing == "coffee":
            if self.magic_coffee_act_t is None or self.act_t < self.magic_coffee_act_t:
                if self.t - self.magic_coffee_time <= 35:
                    self.magic_boost_until = self.t + 9
                    self.tell("Çifte espresso!", 2.1)
                    self.bond("İki fincan kahve içti")
                self.magic_coffee_time = self.t
            self.magic_coffee_act_t = self.act_t
        else:
            self.magic_coffee_act_t = None
        if self.t < self.magic_boost_until and grounded and doing in (None, "coffee"):
            if doing != "coffee" or self.act_t > 1.2:
                self.act = None
                self.state = "walk"
                self.chasing = False
                self.speed = 360
                if not self.magic_sprinting:
                    self.dir = 1 if self.x < (self.xmin + self.xmax) / 2 else -1
                self.magic_sprinting = True
                self.timer = 1.0
        elif self.magic_sprinting:
            self.magic_sprinting = False
            if self.state == "walk":
                self.speed = 70

        if doing == "fallstar" and self.act_t < .18 and self.magic_star is None:
            star_side = -1 if cx > (self.xmin + self.xmax) / 2 + CX else 1
            self.magic_star = (cx + star_side * 12 * P, cy + 3.7 * P, self.t)
            self.tell("Yıldızı bana sürükle!", 3)
        if self.magic_star:
            sx, sy, born = self.magic_star
            if self.magic_star_drag is None and self.t - born > 18:
                self.magic_star = None
            elif self.t - born > 1 and self.state == "held" and math.hypot(cx - sx, cy - sy) < 5 * P:
                self.magic_collect_star()

        if grounded and doing != "welcome" and self.magic_hug_leap:
            self.y = self.ground
            self.magic_hug_leap = False
        if doing == "welcome" and self.act_t < 4.65:
            if self.perch and abs(dx) > P and (self.x + dx < self.xmin or self.x + dx > self.xmax):
                self.leave_perch()
            goal_x = clamp(self.ptr[0] - CX, self.xmin, self.xmax)
            gap = goal_x - self.x
            speed = max(250, abs(gap) / max(.05, 2.9 - self.act_t))
            self.x += clamp(gap, -speed * dt, speed * dt)
            if abs(goal_x - self.x) <= 2.5 * P or self.act_t >= 3.2:
                if not self.magic_hug_leap:
                    self.bond("Karşılamaya koşup sarıldı", 2)
                    self.act_t = max(self.act_t, 3.4)
                    self.timer = 1.8
                self.magic_hug_leap = True
                goal_y = clamp(self.ptr[1] - BODY_Y, self.ymin, self.ground)
                age = self.act_t - 3.4
                reach = min(1, age / .32, max(0, (1.25 - age) / .42))
                self.y = self.ground + (goal_y - self.ground) * reach
            else:
                self.y = min(self.ground, self.y + 480 * dt)
        if doing == "welcome" and self.act_t >= 4.65:
            self.y = self.ground
            self.magic_hug_leap = False
        if doing == "sneeze" and self.act_t >= 1.25:
            self.act = None
            self.state = "idle"
            self.hop(-540)
            self.vx = -side * 490
            self.say("!", 1.1, True)
            for i in range(10):
                self.spark(side * 3 * P, 1.4 * P, side * (100 + 15 * i),
                           -120 + 20 * i, "spark")
            self.bond("Hapşırıp geriye uçtu")
        if doing in ("gift", "kitten") and self.act_t - dt <= .8 < self.act_t:
            self.bond("Hediye getirdi" if doing == "gift" else "Kediyle oynadı")

    def magic_back(self):
        if self.state != "act" or self.act != "peek" or not self.perch:
            return False
        blink = .4 if self.blink > 0 else 1.6
        shift = math.sin(self.act_t * 2.2) * 1.6
        for x in (-2.8, 2.8):
            self.block(x + shift - .9, 3.7, 1.8, 1.65, SHADE)
            self.block(x + shift - .65, 4 - blink, 1.3, blink, "#FFF6DC")
            self.block(x + shift - .2, 4 - blink, .45, blink, INK)
        return True

    def magic_face(self):
        if self.state != "sleep" or self.t >= self.magic_wink_until:
            return False
        self.block(-3.8, -.25, 1.6, .5, INK)
        self.block(2.5, -1.5, 1, 2, INK)
        return True

    def magic_front(self):
        if self.state == "sleep" and self.t >= self.magic_wink_until:
            scale = .55 + .55 * (1 + math.sin(self.t * 2.7)) / 2
            x, y = .35 + scale, 1.65
            self.block(x-scale, y-scale*.6, scale*2, scale*1.35, "#8DC6DF")
            self.block(x-scale*.62, y-scale, scale*1.25, scale*2, "#ABDDEF")
            self.block(x+.15, y-scale*.57, scale*.5, scale*.4, "#F0FFFF")
        if self.magic_star:
            sx, sy, born = self.magic_star
            age = self.t - born
            sy -= 17 * P * (1 - min(1, age)) ** 2
            self.magic_draw_star(sx - self.x, sy - self.y, P * (1.1 + .15 * math.sin(age * 7)))
        if self.t < self.magic_crown_until:
            for x, y in ((-2, -4.8), (0, -5.2), (2, -4.8)):
                sx, sy = self.tf(x * P, y * P)
                self.magic_draw_star(sx, sy, P * (.95 if x == 0 else .7))
            self.block(-2.65, -4.25, 5.3, .6, "#E99D39")

    def magic_draw_star(self, x, y, size):
        for a, b, w, h, color in (
            (-.4,-1.6,.8,3.2,"#FFD054"),
            (-1.6,-.4,3.2,.8,"#FFD054"),
            (-.85,-.85,1.7,1.7,"#FFD054"),
            (-.32,-.36,.64,.72,"#FFF9C3"),
        ):
            self.c.create_rectangle(x + a*size, y+b*size, x+(a+w)*size,
                                    y+(b+h)*size, fill=color, outline="")

    def magic_pose(self):
        a, t = self.act, self.act_t
        if a not in self.magic_actions():
            return False
        b = self.block
        side = 1 if self.ptr[0] >= self.x + CX else -1
        if a == "highfive":
            self.arm(-side)
            self.arm(side, -2.3 + .45 * math.sin(t * 15))
            b(side * 6.4 - .5, -4.1, 1, 1, SHADE)
        elif a == "rainshare":
            self.arm(-side)
            self.arm(side, 0)
            stem = side * (7 + 4 * min(1, t * 2))
            b(min(stem, side * 7) - .4, -.65, abs(stem - side * 7) + .8, 1.35, CLAY)
            b(stem - .25, -5.6, .5, 6, "#747084")
            b(stem - .55, -.6, 1.1, .9, CLAY)
            b(stem - 6, -6.3, 12, 1.45, "#8F72CE")
            b(stem - 4.7, -7.7, 9.4, 1.4, "#AE91E9")
            b(stem - 2.7, -8.5, 5.4, .8, "#D5BCFF")
            for i in range(4):
                b(stem - 5 + 3.3*i, -4 + (t*9 + i*1.8)%6, .35, .77, "#86BFE7")
        elif a == "welcome":
            for hand in (-1, 1):
                self.arm(hand, -1.0 if t >= 3.4 else math.sin(t * 26 + hand * math.pi / 2))
            if t >= 3.4:
                b(-1.7, 1.9, 3.4, .8, SHADE)
        elif a == "gift":
            self.arm(-1, .9)
            self.arm(1, .9)
            y = 1.4 - .5 * math.sin(t * 5)
            b(-2.6, y, 5.2, 3.4, "#4A9D85")
            b(-2.8, y, 5.6, 1, "#65BE9E")
            b(-.45, y - .2, .9, 3.6, "#FFE082")
            b(-1.45, y - .95, 1.1, .85, "#FFE082")
            b(.35, y - .95, 1.1, .85, "#FFE082")
        elif a == "kitten":
            self.arm(-1)
            self.arm(1, .8 + math.sin(t * 9))
            x = 8 + 2.5 * (1 + math.cos(t * 4)) / 2
            if self.x + 20 * P > self.xmax:
                x = -x - 5.3
            y = 3.65 - 2.1 * abs(math.sin(t * 4))
            fur = "#645063"
            b(x+.7, y, 3.7, 1.5, fur)
            b(x, y-1.45, 2.65, 2.15, fur)
            b(x, y-1.95, .65, .7, fur)
            b(x+1.95, y-1.95, .65, .7, fur)
            b(x+.45, y-.85, .45, .5, "#F5DC9E")
            b(x+1.6, y-.85, .45, .5, "#F5DC9E")
            b(x+.9, y+1.25, .6, .7, fur)
            b(x+3.35, y+1.25, .6, .7, fur)
            b(x+4.2, y-.75 + .3 * math.sin(t * 9), 1.35, .65, fur)
        elif a == "sneeze":
            self.arm(side, 1.2 - min(t, 1) * 2)
            self.arm(-side)
            b(-.5, 1.2, 1, .65 + t, SHADE)
        else:
            self.draw_arms()
        return True
