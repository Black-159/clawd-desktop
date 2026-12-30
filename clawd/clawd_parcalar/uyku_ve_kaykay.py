"""Uyku pozları, pencereden iniş, kaykay, silme.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class UykuVeKaykay:
    # ---------------- v13_: sleep poses, voluntary perch descent, skateboard, window-edge wiping ----------------
    def v13_init(self):
        t = self.t
        self.v13_sleep_pose = ""   # "", "front", "back", "curl", "perch"
        self.v13_desc = None       # {"k": "rope"|"umbrella"|"slide", "y0": float, "x0": float, "t": float, "side": int, "edge_x": float}
        self.v13_skate = None      # {"t": float, "wobble": float, "wobbled": bool}
        self.v13_skate_next = t + random.uniform(90, 210)
        self.v13_wipe = None       # {"t": float, "dur": float, "proud": bool}
        self.v13_wipe_next = t + random.uniform(80, 180)

    def v13_clear(self):
        if self.v13_desc:
            self.v13_desc = None
            self.rot = 0.0
            if self.state == "descend":
                self.state, self.vx, self.vy = ("idle", 0.0, 0.0) if self.on_ground() else ("fly", 0.0, 0.0)
        if self.v13_skate:
            self.v13_skate = None
            if self.on_ground():
                self.rot = 0.0
        self.v13_wipe = None

    def v13_pick_sleep_pose(self):
        if self.house_bed or self.world_pet_in_house():
            self.v13_sleep_pose = ""
            return ""
        if self.perch:
            self.v13_sleep_pose = "perch"
        elif self.v12_mouse_mode == "nap":
            self.v13_sleep_pose = random.choice(("curl", "front"))
        else:
            self.v13_sleep_pose = random.choice(("front", "back", "curl"))
        return self.v13_sleep_pose

    # ---- voluntary descent from a window or cloud (never replaces v10_lost_seat)
    def v13_descend(self, force_kind=None):
        """Voluntary descent with rope, umbrella, or sliding down the window edge."""
        if not self.perch:
            return False
        if self.hidden or self.total_on_stage() or self.extras_focus or self.v8_sign:
            self.leave_perch(True)
            return True
        from_cloud = self.perch == self.V7_CLOUD
        win_bounds = None if from_cloud else bounds(self.perch)
        start_x, start_y = self.x, self.y
        self.perch = None
        self.update_bounds()
        if start_y >= self.ground - 65:
            self.y = self.ground
            self.state, self.timer = "idle", 1.5
            return True
        self.poke()
        self.act, self.following, self.chasing, self.v5_gesture = None, None, False, ""
        self.v13_wipe = None
        self.candidate = None
        self.last_walk = self.t + 3.0

        side, edge_x = 1, start_x
        can_slide = False
        if win_bounds is not None:
            l_edge = win_bounds.left - HW - 4 - CX
            r_edge = win_bounds.right + HW + 4 - CX
            opts = []
            if self.xmin <= l_edge <= self.xmax:
                opts.append((abs(start_x - l_edge), -1, l_edge))
            if self.xmin <= r_edge <= self.xmax:
                opts.append((abs(start_x - r_edge), 1, r_edge))
            if opts:
                _, side, edge_x = min(opts, key=lambda row: row[0])
                can_slide = True

        choices = ["rope", "umbrella"] + (["slide"] if can_slide else [])
        kind = force_kind if force_kind in choices else random.choice(choices)
        if kind == "slide" and not can_slide:
            kind = "rope"
        self.state = "descend"
        self.vx = self.vy = self.rot = 0.0
        self.v13_desc = {"k": kind, "y0": start_y, "x0": start_x, "t": 0.0, "side": side, "edge_x": edge_x, "at_edge": False}
        return True

    def v13_descend_step(self, dt):
        d = self.v13_desc
        if not d or self.hidden or self.v8_sign or self.extras_focus or self.total_on_stage():
            self.v13_clear()
            return
        d["t"] += dt
        k, t = d["k"], d["t"]
        if k == "rope":
            self.y += 145.0 * dt
            self.x = clamp(d["x0"] + math.sin(t * 4.0) * 5.0, self.xmin, self.xmax)
            self.rot = math.sin(t * 4.0) * 0.06
        elif k == "umbrella":
            self.y += 105.0 * dt
            self.x = clamp(self.x + math.sin(t * 2.5) * 45.0 * dt, self.xmin, self.xmax)
            self.rot = math.sin(t * 2.5) * 0.14
        else:  # slide down the side of the window
            if not d["at_edge"]:
                gap = d["edge_x"] - self.x
                step = clamp(gap, -180.0 * dt, 180.0 * dt)
                self.x = clamp(self.x + step, self.xmin, self.xmax)
                self.rot = d["side"] * 0.12
                if abs(d["edge_x"] - self.x) < 4.0 or t > 1.2:
                    d["at_edge"] = True
            else:
                self.y += 220.0 * dt
                self.rot = -d["side"] * 0.18
                if random.random() < dt * 10:
                    self.puff(-d["side"] * HW * 0.9, 0, -d["side"] * 25, -35)
        if self.y >= self.ground:
            self.v13_desc = None
            self.rot = 0.0
            self.land(0.18 if k == "umbrella" else 0.28, 0.38)
            if k == "umbrella":
                self.happy = 1.0

    # ---- window-edge wiping
    def v13_wipe_start(self):
        if (not self.perch or self.perch == self.V7_CLOUD or not self.on_ground()
                or self.total_on_stage() or self.extras_focus or self.v8_sign or self.hidden):
            return False
        self.v5_gesture = ""
        self.act = None
        self.state, self.timer = "sit", 6.2
        self.v13_wipe = {"t": 0.0, "dur": 4.2, "proud": False}
        self.v13_wipe_next = self.t + random.uniform(160, 320)
        return True

    def v13_pick(self):
        if (self.perch and self.perch != self.V7_CLOUD and self.on_ground() and not self.v13_wipe
                and not self.total_on_stage() and not self.v8_sign and not self.extras_focus
                and self.t >= self.v13_wipe_next and self.t < self.v6_perch_until - 8 and random.random() < 0.24 * self.v15_factor("silme")):
            return self.v13_wipe_start()
        return False

    # ---- step
    def v13_step(self, dt):
        busy = bool(self.hidden or self.state == "held" or self.v8_sign or self.extras_focus
                    or self.world_pet_in_house() or self.house_fullscreen or self.total_on_stage())
        if busy:
            self.v13_clear()
            if self.state != "sleep" or self.house_bed:
                self.v13_sleep_pose = ""
            return

        # 1. Sleep pose selection (house bed stays untouched)
        if self.state == "sleep" and not self.house_bed:
            if not self.v13_sleep_pose or (self.perch and self.v13_sleep_pose != "perch") or (not self.perch and self.v13_sleep_pose == "perch"):
                self.v13_pick_sleep_pose()
        else:
            self.v13_sleep_pose = ""

        # 2. Skateboard on long desktop walks (with rare balance wobble)
        if (self.state == "walk" and self.on_ground() and not self.perch and not self.chasing
                and not self.v10_plan and not self.v7_woozy_until and not self.v11_turn):
            if self.v13_skate:
                sk = self.v13_skate
                sk["t"] += dt
                if sk["wobble"] > 0.0:
                    sk["wobble"] = max(0.0, sk["wobble"] - dt)
                    if sk["wobble"] == 0.0:
                        self.squish = max(self.squish, 0.18)
                elif not sk["wobbled"] and sk["t"] > 1.0 and self.timer > 1.0 and random.random() < dt * 0.16:
                    sk["wobble"] = 0.95
                    sk["wobbled"] = True
                    self.say("!", 0.9)
            elif (self.timer >= 2.2 and self.v11_walk_t < 0.6 and self.xmax - self.xmin > 320
                  and self.v10_calm() and self.t >= self.v13_skate_next and random.random() < dt * 0.22 * self.v15_factor("kaykay")):
                self.v13_skate_next = self.t + random.uniform(180, 360)
                self.v13_skate = {"t": 0.0, "wobble": 0.0, "wobbled": False}
                self.speed = clamp(125.0 * self.v6_pace(), 95.0, 165.0)
        elif self.v13_skate:
            self.v13_skate = None
            if self.on_ground():
                self.rot = 0.0

        # 3. Window-edge wiping
        if self.v13_wipe:
            if not self.perch or self.state != "sit" or not self.on_ground():
                self.v13_wipe = None
            else:
                w = self.v13_wipe
                w["t"] += dt
                self.timer = max(self.timer, 1.5)
                if w["t"] >= w["dur"] and not w["proud"]:
                    w["proud"] = True
                    self.happy = 1.8
                    self.say("sparkle", 1.8, True)
                if w["t"] >= w["dur"] + 1.8:
                    self.v13_wipe = None
                    self.state, self.timer = "idle", 2.0

    # ---- pose & drawing
    def v13_pose(self):
        if self.state == "descend" and self.v13_desc:
            d = self.v13_desc
            k, t = d["k"], d["t"]
            if k == "rope":
                a = math.sin(t * 12) * 0.7
                return {"arms": (-2.2 + a, -2.2 - a), "look": (0.0, -0.5)}
            if k == "umbrella":
                return {"arms": (0.2, -2.5), "look": (0.25, 0.35)}
            return {"arms": (-0.6, -0.6), "look": (d["side"] * 0.5, 0.6)}
        if self.v13_wipe:
            w = self.v13_wipe
            t = w["t"]
            if not w["proud"]:
                sw = math.sin(t * 9)
                return {"rot": 0.07 * sw, "arms": (0.5, 1.3 + 0.5 * sw), "look": (0.45 * sw, 0.75)}
            return {"sq": -0.18, "arms": (-0.95, -0.95), "look": (0.0, -0.25)}
        if self.v13_skate and self.state == "walk":
            sk = self.v13_skate
            if sk["wobble"] > 0.0:
                t = sk["t"]
                return {"rot": math.sin(t * 18) * 0.28, "arms": (-2.2 + math.sin(t * 22), -2.2 - math.sin(t * 22)),
                        "step": 0.1, "bob": -11.0, "air": -11.0, "look": (self.dir * 0.4, 0.5)}
            push = 0.55 if (sk["t"] % 1.8) < 0.32 else 0.08
            return {"rot": self.dir * 0.08, "arms": (-0.45, -0.45), "step": push, "bob": -11.0, "air": -11.0}
        if self.state == "sleep" and not self.house_bed and self.v13_sleep_pose:
            sp = self.v13_sleep_pose
            lean = self.v12_mouse_side * 0.09 if self.v12_mouse_mode == "nap" and self.options["v12_trust"] >= 70 else 0.0
            if sp == "front":
                return {"sq": 0.34, "bob": P * 0.55, "look": (0.0, 0.45), **({"rot": lean} if lean else {})}
            if sp == "back":
                return {"sq": 0.18, "bob": P * 0.65, "look": (0.0, -0.1), **({"rot": lean} if lean else {})}
            if sp == "curl":
                return {"sq": -0.22, "bob": P * 0.35, "rot": lean or 0.10}
            if sp == "perch":
                return {"bob": 0.0}
        return None

    def v13_sleep_legs(self, pose):
        """Custom pixel leg layout for non-bed sleep poses; returns False to use normal legs."""
        if pose.get("up"):
            sp = "back"  # awake, showing his belly
        elif self.state != "sleep" or self.house_bed or not self.v13_sleep_pose:
            return False
        else:
            sp = self.v13_sleep_pose
        if sp == "back":
            # Lying on back: 4 stubby legs sticking up into the air with tiny sleep twitch
            for x in (-4, -2, 2, 4):
                tw = math.sin(self.t * 2.2 + x) * 0.18
                self.block(x - 0.5 + tw, -4.9, 1.0, 1.5)
            return True
        if sp == "front":
            # Face-down sploot: tiny flat stubs resting low
            for x in (-4.5, -2.2, 2.2, 4.5):
                self.block(x - 0.5, 3.1, 1.0, 0.65)
            return True
        if sp == "curl":
            # Curled up tightly: legs tucked inward
            for x in (-2.6, -1.1, 1.1, 2.6):
                self.block(x - 0.45, 3.0, 0.9, 0.9)
            return True
        if sp == "perch":
            # On top of a window: three legs seated, one outer leg dangling down over the edge
            for x in (-4, -2, 2):
                self.block(x - 0.5, 3.0, 1.0, 1.25)
            sway = math.sin(self.t * 1.6) * 0.28
            self.block(3.5 + sway * 0.4, 3.0, 1.0, 4.3)
            return True
        return False

    def v13_sleep_arm_y(self):
        if self.state != "sleep" or self.house_bed or not self.v13_sleep_pose:
            return None
        sp = self.v13_sleep_pose
        if sp == "curl":
            return "hide"  # drawn tucked in front of body by v13_draw
        return {"front": 2.35, "back": 0.85, "perch": 1.6}.get(sp)

    def v13_back(self):
        c = self.c
        if self.state == "descend" and self.v13_desc and self.v13_desc["k"] == "rope":
            top_y = max(0.0, BODY_Y - max(0.0, self.y - self.v13_desc["y0"]) - 36)
            x = CX
            c.create_line(x, top_y, x, BODY_Y + 42, width=3, fill="#a58862")
            c.create_line(x + 1, top_y, x + 1, BODY_Y + 42, width=1, fill="#cbb18c")
        if self.v13_skate and self.state == "walk":
            b = self.block
            spin = int(self.t * 14) % 2
            # Skateboard deck flush beneath feet (y=5.5) with wheels resting on floor
            b(-6.8, 5.1, 1.4, 0.65, "#c98a5b")
            b(5.4, 5.1, 1.4, 0.65, "#c98a5b")
            b(-5.7, 5.5, 11.4, 0.65, "#c98a5b")
            b(-5.5, 5.35, 11.0, 0.22, "#3b3946")
            for wx in (-3.6, 3.6):
                b(wx - 0.35, 6.1, 0.7, 0.35, "#9ca9bc")
                b(wx - 0.7, 6.25, 1.4, 1.0, "#e04858" if spin else "#c93848")
                b(wx - 0.3, 6.5, 0.6, 0.5, "#ffd34d")

    def v13_draw(self):
        b = self.block
        if self.state == "sleep" and not self.house_bed and self.v13_sleep_pose == "curl":
            # Tucked-in cozy arms over chest
            b(-4.4, 0.8, 2.0, 1.5, SHADE)
            b(-4.2, 0.6, 1.9, 1.4)
            b(2.4, 0.8, 2.0, 1.5, SHADE)
            b(2.3, 0.6, 1.9, 1.4)
        if self.state == "descend" and self.v13_desc and self.v13_desc["k"] == "umbrella":
            # Pixel striped umbrella held by raised right hand
            hx, hy = 6.2, -1.6
            b(hx - 0.25, hy - 8.2, 0.5, 9.4, "#8a5a3c")
            b(hx - 0.25, hy + 0.9, 1.3, 0.5, "#8a5a3c")
            b(hx - 0.3, hy - 9.2, 0.6, 1.1, "#ffd34d")
            # Curved striped dome
            b(hx - 4.2, hy - 8.2, 8.4, 1.1, "#e04858")
            b(hx - 6.2, hy - 7.1, 12.4, 1.3, "#e04858")
            b(hx - 7.4, hy - 5.8, 14.8, 1.2, "#e04858")
            for sx in (-4.4, 0.0, 4.4):
                b(hx + sx - 1.0, hy - 7.8, 2.0, 3.2, "#fff6e6")
            b(hx - 7.4, hy - 4.7, 14.8, 0.35, "#b83645")
        if self.v13_wipe and self.perch:
            w = self.v13_wipe
            t = w["t"]
            if not w["proud"]:
                cx = 5.4 + 2.4 * math.sin(t * 9)
                b(cx - 1.3, 4.1, 2.6, 1.2, "#a9d9f2")
                b(cx - 1.3, 4.1, 2.6, 0.35, "#dff2fc")
                if int(t * 5) % 2 == 0:
                    b(cx - 2.6, 3.4, 0.5, 0.5, "#fff6e6")
            else:
                # Sparkling clean window edge!
                for i, sx in enumerate((-5.2, 0.0, 5.2)):
                    b(sx - 0.25, 4.0, 0.5, 0.5, "#ffd34d")
                    if (int(t * 6) + i) % 2 == 0:
                        b(sx - 0.55, 4.15, 1.1, 0.2, "#fff6e6")
                        b(sx - 0.1, 3.7, 0.2, 1.1, "#fff6e6")

    def v13_redraw(self):
        return bool(self.state == "descend" or self.v13_wipe or self.v13_skate)

    def v13_fast(self):
        return bool(self.state == "descend" or self.v13_wipe)
