"""Nefes, dönüş, kayarak durma, yarım kalan işler.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class BedenDili:
    # ---------------- v11_: subtle body language, micro-transitions, idle breath, unfinished small tasks ----------------
    V11_PROP = (44, 34)

    def v11_init(self):
        t = self.t
        self.v11_facing = self.dir
        self.v11_turn = None
        self.v11_was_sit = False
        self.v11_sit_t = 0.0
        self.v11_sit_to = False
        self.v11_prev_state = self.state
        self.v11_prev_speed = self.speed
        self.v11_prev_dir = self.dir
        self.v11_skid = None
        self.v11_walk_t = 0.0
        self.v11_bail_next = t + random.uniform(70, 160)
        self.v11_leave_next = t + random.uniform(110, 220)
        self.v11_left = None
        self.v11_second = 0.0

    def v11_clear(self, keep_left=False):
        self.v11_turn = None
        self.v11_sit_t = 0.0
        if self.v11_skid:
            self.v11_skid = None
            if self.on_ground():
                self.rot = 0.0
        if not keep_left and self.v11_left:
            self.v11_left = None
            self.v6_window_hide("esya")

    def v11_sitting(self):
        return self.state in ("sit", "sleep") or (self.state == "act" and self.act in ("read", "coffee"))

    def v11_sit_k(self, sitting):
        """Smooth 0..1 seat height factor during sit/stand transition; snaps when not transitioning."""
        if self.v11_sit_t <= 0.0:
            return 1.0 if sitting else 0.0
        p = clamp(1.0 - self.v11_sit_t / 0.28, 0.0, 1.0)
        q = p * p * (3.0 - 2.0 * p)
        return q if self.v11_sit_to else 1.0 - q

    def v11_walk_scale(self):
        """Eyes shift first on a turn; body commits after ~0.13s."""
        if self.v11_turn and self.v11_turn["t"] < 0.13:
            return 0.18
        return 1.0

    def v11_step(self, dt):
        busy = bool(self.hidden or self.state == "held" or self.v8_sign or self.extras_focus
                    or self.world_pet_in_house() or self.house_fullscreen)
        if busy:
            self.v11_clear(keep_left=False)
            self.v11_was_sit = self.v11_sitting()
            self.v11_prev_state, self.v11_prev_speed, self.v11_prev_dir = self.state, self.speed, self.dir
            self.v11_walk_t = 0.0
            return

        # 1. Sit / stand short transition
        sitting = self.v11_sitting()
        grounded = self.state in ("idle", "sit", "sleep", "act", "walk") and self.on_ground()
        if not grounded:
            self.v11_sit_t = 0.0
            self.v11_was_sit = self.v11_sit_to = sitting
        else:
            if sitting != self.v11_was_sit:
                self.v11_was_sit = self.v11_sit_to = sitting
                self.v11_sit_t = 0.28
            if self.v11_sit_t > 0.0:
                self.v11_sit_t = max(0.0, self.v11_sit_t - dt)

        # 2. Eyes-first turn when changing walk direction
        if (self.state == "walk" and self.on_ground() and not self.perch and not self.chasing
                and not self.v7_woozy_until and not self.total_on_stage()):
            if self.dir != self.v11_facing and (not self.v11_turn or self.v11_turn["to"] != self.dir):
                self.v11_turn = {"to": self.dir, "t": 0.0, "dur": 0.24}
            if self.v11_turn:
                self.v11_turn["t"] += dt
                if self.v11_turn["t"] >= self.v11_turn["dur"]:
                    self.v11_facing = self.v11_turn["to"]
                    self.v11_turn = None
        else:
            self.v11_turn = None
            if self.state in ("walk", "cross", "approach", "climb"):
                self.v11_facing = self.dir

        # 3. Skid-stop when a run ends into idle
        if (self.v11_prev_state == "walk" and self.v11_prev_speed > 100 and self.state == "idle"
                and self.on_ground() and not self.perch and not self.total_on_stage() and not self.v5_gesture):
            self.v11_skid = {"dir": self.v11_prev_dir, "vx": self.v11_prev_dir * min(self.v11_prev_speed, 175.0),
                             "t": 0.0, "dur": 0.36, "puff": 0}
            self.timer = max(self.timer, 0.6)
        if self.v11_skid:
            if self.state != "idle" or not self.on_ground() or self.perch or self.total_on_stage() or self.v5_gesture:
                self.v11_skid = None
                if self.on_ground():
                    self.rot = 0.0
            else:
                sk = self.v11_skid
                sk["t"] += dt
                f = clamp(sk["t"] / sk["dur"], 0.0, 1.0)
                nx = self.x + sk["vx"] * (1.0 - f) * dt
                if nx <= self.xmin or nx >= self.xmax:
                    self.x = clamp(nx, self.xmin, self.xmax)
                    self.v11_skid = None
                    self.rot = 0.0
                else:
                    self.x = nx
                    if f < 0.65 and int(sk["t"] * 12) > sk["puff"]:
                        sk["puff"] = int(sk["t"] * 12)
                        d = sk["dir"]
                        self.puff(d * HW * 0.55, FEET, d * random.uniform(25, 65), random.uniform(-45, -15))
                    if f >= 1.0:
                        self.v11_skid = None
                        self.rot = 0.0

        # 4. Unfinished tasks: sometimes abandon a walk, or pause book/coffee to resume later
        if self.state == "walk":
            self.v11_walk_t += dt
            if (self.v11_walk_t >= 0.8 and self.timer > 0.8 and self.speed <= 100 and not self.chasing
                    and not self.v10_plan and not self.v7_settle and not self.v7_woozy_until
                    and self.v10_calm() and self.t >= self.v11_bail_next and random.random() < dt * 0.14):
                self.v11_bail_next = self.t + random.uniform(90, 220)
                self.v11_walk_t = 0.0
                self.state, self.timer = "idle", 2.6
                self.v5_do_gesture(random.choice(("shrug", "look")))
                self.say(random.choice(("?", "dots")), 1.4)
        else:
            self.v11_walk_t = 0.0

        if (self.state == "act" and self.act in ("read", "coffee") and self.act_t >= 2.2 and self.timer >= 1.8
                and not self.v11_left and self.on_ground() and not self.perch and not self.total_on_stage()
                and self.t >= self.manual_end and not self.house_bed and self.t >= self.v11_leave_next
                and random.random() < dt * 0.12):
            self.v11_put_down()

        self.v11_prev_state, self.v11_prev_speed, self.v11_prev_dir = self.state, self.speed, self.dir

        if self.t < self.v11_second:
            return
        self.v11_second = self.t + 1.0
        left = self.v11_left
        if left:
            left["gone"] = left["gone"] + 1 if self.area != left["area"] else 0
            if left["gone"] > 15 or left["area"] not in screens() or self.t > left["until"]:
                self.v11_left = None
                self.v6_window_hide("esya")

    def v11_put_down(self):
        kind = self.act
        if kind not in ("read", "coffee"):
            return False
        area = self.area
        w = self.V11_PROP[0]
        side = 1 if self.x + CX + HW + w + 12 < area[2] else -1
        px = round(clamp(self.x + CX + (HW + 8 if side > 0 else -HW - 8 - w), area[0] + 6, area[2] - w - 6))
        self.v11_left = {
            "kind": kind, "x": px, "area": area,
            "left": max(3.5, self.timer), "act_t": self.act_t,
            "ready": self.t + random.uniform(14, 28), "until": self.t + random.uniform(60, 110),
            "gone": 0, "sig": None,
        }
        self.v11_leave_next = self.t + random.uniform(140, 280)
        self.act = None
        self.state, self.timer = "idle", random.uniform(1.6, 3.0)
        return True

    def v11_pick(self):
        left = self.v11_left
        if not left or self.t < left["ready"] or self.area != left["area"] or not self.v10_calm() or self.v10_show or self.v8_show:
            return False
        mid = left["x"] + self.V11_PROP[0] / 2
        side = -1 if self.x + CX < mid else 1
        target = clamp(mid + side * (HW + 10) - CX, self.xmin, self.xmax)
        self.v10_go(target, self.v11_resume, 80)
        return True

    def v11_resume(self):
        left, self.v11_left = self.v11_left, None
        self.v6_window_hide("esya")
        if (left and self.on_ground() and not self.perch and not self.total_on_stage()
                and not self.extras_focus and not self.v8_sign and not self.hidden):
            self.start_act(left["kind"])
            self.act_t = left["act_t"]
            self.timer = max(3.0, left["left"])
            self.happy = 0.8

    def v11_prop_show(self):
        left = self.v11_left
        if not self.live or not left:
            return
        if self.hidden or self.house_fullscreen or self.extras_focus or self.v8_sign or self.world_pet_in_house():
            self.v6_window_hide("esya")
            return
        row = self.v6_open("esya", *self.V11_PROP)
        warm = left["kind"] == "coffee" and self.t < left["until"] - 25
        beat = int(self.t * 2) % 3 if warm else -1
        sig = (left["kind"], beat)
        if sig != left["sig"]:
            left["sig"] = sig
            self.v11_prop_draw(row[1], left["kind"], beat)
        fresh = not row[3]
        self.v6_put(row, left["x"], left["area"][3] - self.V11_PROP[1])
        if fresh:
            self.root.lift(row[0])

    def v11_prop_draw(self, c, kind, beat):
        c.delete("all")
        def px(x, y, w, h, color):
            c.create_rectangle(x, y, x + w, y + h, fill=color, outline="")
        if kind == "read":
            # Resting open book with red bookmark ribbon
            px(6, 30, 32, 3, "#5a4e46")
            px(5, 22, 34, 9, "#5B7DB1")
            px(7, 20, 14, 9, PAPER)
            px(23, 20, 14, 9, PAPER)
            px(21, 21, 2, 9, "#3d5985")
            for i in range(3):
                px(9, 22 + i * 2, 10, 1, "#c9c2b8")
                px(25, 22 + i * 2, 10, 1, "#c9c2b8")
            px(21, 20, 2, 12, "#e04858")
            px(20, 31, 2, 2, "#e04858")
        else:
            # Coffee mug with handle and optional gentle steam
            px(12, 30, 18, 3, "#5a4e46")
            px(13, 17, 15, 14, PAPER)
            px(14, 18, 13, 3, "#804529")
            px(28, 20, 5, 2, PAPER)
            px(31, 22, 2, 4, PAPER)
            px(28, 26, 5, 2, PAPER)
            px(14, 30, 13, 2, "#cdc3ae")
            if beat >= 0:
                dy = beat * 2
                px(17, 11 - dy, 2, 4, "#f2efea")
                px(22, 9 - (2 - beat) * 2, 2, 4, "#f2efea")

    def v11_breath_values(self):
        """Quantized idle breathing & weight shift at <= 6 Hz so redraws stay cheap."""
        if (self.state not in ("idle", "sit") or not self.on_ground() or self.world_pet_in_house()
                or self.total_on_stage() or self.v5_gesture or self.v10_show or self.v10_turned()
                or self.v11_skid or self.v11_sit_t > 0.0):
            return None
        qt = int(self.t * 6) / 6.0  # hard cap: at most 6 visual steps per second
        b = round(math.sin(qt * 1.75) * 3) / 3.0
        s = round(clamp(math.sin(qt * 0.75) * 1.35, -1.0, 1.0) * 2) / 2.0
        if self.state == "sit":
            s *= 0.5
        return (b, s)

    def v11_turn_pose(self):
        turn = self.v11_turn
        if not turn:
            return None
        f = clamp(turn["t"] / turn["dur"], 0.0, 1.0)
        to = turn["to"]
        if f < 0.54:
            # Eyes look toward the new direction before the body turns
            return {"look": (to * 0.9, 0.0), "rot": -to * 0.03 * math.sin(f / 0.54 * math.pi), "step": 0.25}
        u = (f - 0.54) / 0.46
        return {"look": (to * 0.9, 0.0), "rot": to * 0.11 * math.sin(u * math.pi), "sq": 0.08 * math.sin(u * math.pi)}

    def v11_pose(self):
        p13 = self.v13_pose()
        if p13 is not None:
            return p13
        p14 = self.v14_pose()
        if p14 is not None:
            return p14
        p12 = self.v12_pose()
        if p12 is not None:
            return p12
        if self.v11_skid:
            sk = self.v11_skid
            rem = 1.0 - clamp(sk["t"] / sk["dur"], 0.0, 1.0)
            d = sk["dir"]
            return {"rot": -d * 0.18 * rem, "sq": 0.16 * rem, "arms": (-0.9 * rem, -0.9 * rem), "look": (d * 0.75, 0.2)}
        if self.v11_turn and self.state == "walk":
            return self.v14_merge_pose(self.v11_turn_pose())
        if self.v11_sit_t > 0.0 and self.state in ("idle", "sit", "act", "walk"):
            p = clamp(1.0 - self.v11_sit_t / 0.28, 0.0, 1.0)
            arc = math.sin(p * math.pi)
            if self.v11_sit_to:
                return {"sq": 0.16 * arc, "rot": self.v11_facing * 0.05 * arc, "arms": (0.45 * arc, 0.45 * arc)}
            return {"sq": (0.16 if p < 0.45 else -0.11) * arc, "arms": (0.5 * arc, 0.5 * arc)}
        br = self.v11_breath_values()
        if br is not None:
            b, s = br
            return {"sq": b * 0.055, "bob": -b * 0.55, "rot": s * 0.032, "arms": (s * 0.14, -s * 0.14)}
        return self.v14_merge_pose({})

    def v11_merge_pose(self, base):
        """Overlay eyes-first turn onto walk gait without replacing v10_gait."""
        if self.v13_skate and self.state == "walk":
            return self.v13_pose()
        if self.v11_turn and self.state == "walk":
            tp = self.v11_turn_pose()
            out = dict(base)
            out["look"] = tp["look"]
            out["rot"] = out.get("rot", 0.0) + tp.get("rot", 0.0)
            if "sq" in tp:
                out["sq"] = out.get("sq", 0.0) + tp["sq"]
            if "step" in tp:
                out["step"] = out.get("step", 1.0) * tp["step"]
            return out
        return self.v14_merge_pose(base)

    def v11_redraw(self):
        return bool(self.v11_skid or self.v11_turn or self.v11_sit_t > 0.0)

    def v11_fast(self):
        return bool(self.v11_skid or self.v11_sit_t > 0.0)
