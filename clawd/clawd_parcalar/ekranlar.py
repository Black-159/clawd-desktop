"""Ikinci ekran.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Ekranlar:
    # ---------------- v9_: more than one screen. Without a second one nothing here ever runs. ----------------
    v9_away = None  # work area of the screen he is on; None on the main one, where the house is
    v9_many = False
    v9_next = 45.0
    v9_leap = None

    @property
    def area(self):
        return self.v9_away or work_area()

    def v9_at(self, x, y):
        """The screen under this point; None in the taskbar or between screens."""
        return next((a for a in screens() if a[0] <= x < a[2] and a[1] <= y < a[3]), None)

    def v9_set(self, area):
        self.v9_away = None if area == work_area() else area
        self.buddy_area = area
        self.update_bounds()

    def v9_check(self):
        """Once a second: is his screen still plugged in, and still the same size?"""
        areas = screens()
        self.v9_many = len(areas) > 1
        if self.v9_away and self.v9_away not in areas:
            l, t, r, b = self.v9_away
            near = min(areas, key=lambda a: abs(a[0] + a[2] - l - r) + abs(a[1] + a[3] - t - b))
            self.v9_away = None if near == areas[0] else near
            return True
        return False

    def v9_carried(self, hwnd):
        """The window he sits on was moved to another screen: ride along."""
        if self.v9_many:
            here = self.v9_away
            for a in screens():
                self.v9_away = None if a == work_area() else a
                seg = self.v7_segs.pop(hwnd, None)
                ledge = self.ledge(hwnd)
                if ledge:
                    return ledge
                if seg:
                    self.v7_segs[hwnd] = seg
            self.v9_away = here
        return None

    def v9_on(self, hwnd, area):
        r = bounds(hwnd)
        return r is None or (area[0] <= (r.left + r.right) / 2 < area[2] and area[1] <= (r.top + r.bottom) / 2 < area[3])

    def v9_covered(self, area):
        hwnd = user32.GetForegroundWindow()
        return fullscreen(hwnd) and self.v9_on(hwnd, area)

    def v9_must_hide(self, hwnd):
        """A film covers his screen: over to the other one. He only disappears when there is none."""
        if not self.v9_on(hwnd, self.area):
            return False
        free = [a for a in screens() if a != self.area]
        if not free:
            return True
        self.leave_perch()
        self.v9_set(free[0])
        self.x = clamp(self.x, self.xmin, self.xmax)
        self.v9_next = self.t + random.uniform(70, 130)
        self.drop_from_top()
        return False

    def v9_over(self):
        """Thrown or gliding over the seam between two screens."""
        side = 1 if self.x > self.xmax and self.vx > 60 else -1 if self.x < self.xmin and self.vx < -60 else 0
        if not side or not self.v9_many:
            return False
        l, _, r, _ = self.area
        for a in screens():
            if abs(a[0] - r if side > 0 else a[2] - l) < 90 and a[1] <= self.y + BODY_Y and self.y <= a[3] - BODY_Y - FEET:
                self.v9_set(a)
                self.vx = side * max(abs(self.vx), 200)
                self.xmin, self.xmax = min(self.xmin, self.x), max(self.xmax, self.x)  # still half on the old one
                self.bounds_t = 0.0
                self.v9_next = self.t + random.uniform(70, 130)
                return True
        return False

    def v9_cross(self, to=None, then=None):
        """Run to the edge and leap over; the floors may be at different heights."""
        others = [a for a in screens() if a != self.area]
        if not others or not self.on_ground():
            return False
        goal = to if to in others else random.choice(others)
        if self.v9_covered(goal):
            return False
        self.leave_perch()
        self.poke()
        l, _, r, _ = self.area
        side = 1 if goal[0] >= r - 90 else -1 if goal[2] <= l + 90 else 0
        self.state, self.act, self.y = "cross", None, self.ground
        self.dir, self.speed = side or self.dir, 300
        self.v9_leap = {"to": goal, "side": side, "t": None, "then": then}
        self.v9_next = self.t + random.uniform(70, 130)
        self.say("star")
        return True

    def v9_go_home(self, then=None):
        return bool(self.v9_away) and self.v9_cross(work_area(), then)

    def v9_cross_step(self, dt):
        leap, self.rot = self.v9_leap, 0.0
        self.phase += dt * 18
        side, goal = leap["side"], leap["to"]
        if leap["t"] is None:
            edge = self.xmax if side > 0 else self.xmin if side < 0 else self.x
            self.x += clamp(edge - self.x, -300 * dt, 300 * dt)
            self.y = self.ground
            if abs(edge - self.x) < 1:
                low, high = goal[0] - (CX - HW - P), goal[2] - (CX + HW + P)
                leap.update(t=0.0, a=(self.x, self.y), b=(clamp(self.x + side * random.uniform(180, 280), low, high), goal[3] - BODY_Y - FEET))
                self.squish = .3
                for _ in range(6):
                    self.puff(random.uniform(-HW, HW), FEET, random.uniform(-90, 90), random.uniform(-60, -10))
            return
        leap["t"] += dt
        f = min(1.0, leap["t"] / .9)
        q = f * f * (3 - 2 * f)
        (x0, y0), (x1, y1) = leap["a"], leap["b"]
        self.x, self.y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q - 150 * math.sin(f * math.pi)
        if f >= 1:
            self.v9_set(goal)
            self.x = clamp(self.x, self.xmin, self.xmax)
            self.land(.35, .5)
            self.happy = 1.5
            self.v10_cat_at = self.t + 1.5 if random.random() < .6 else 0.0
            if leap["then"]:
                leap["then"]()

    def v9_pick(self):
        """Follows the mouse to its screen; otherwise changes screens now and then."""
        if not self.v9_many or self.v10_camp or self.perch or not self.on_ground() or self.t < self.v9_next:
            return False
        there = self.v9_at(*self.ptr)
        if there in (None, self.area):
            if self.t < self.v9_next + (420, 210, 120)[self.options["level"]]:
                return False
            there = None
        return self.v10_leave(there)
