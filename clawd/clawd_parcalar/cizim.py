"""Clawd'ın gövdesi, kolları, etkinlikleri, balonları.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Cizim:
    # ---------------- drawing ----------------
    def tf(self, px, py):
        px *= self._sx
        py *= self._sy
        c, s = math.cos(self._rot), math.sin(self._rot)
        return (self._bx + px * c - py * s, self._by + px * s + py * c)

    def rect(self, x0, y0, x1, y1, fill):
        pts = [*self.tf(x0, y0), *self.tf(x1, y0), *self.tf(x1, y1), *self.tf(x0, y1)]
        self.c.create_polygon(pts, fill=fill, outline="")

    def block(self, x, y, w, h, color=CLAY):
        """Pixel coordinates relative to the centre of the torso."""
        self.rect(x * P, y * P, (x + w) * P, (y + h) * P, color)

    def line(self, pts, **kw):
        flat = []
        for x, y in pts:
            flat.extend(self.tf(x, y))
        self.c.create_line(flat, **kw)

    def hammer_head(self):
        ang = -1.25 + 1.55 * (0.5 - 0.5 * math.sin(self.act_t * 7))
        hx, hy = 6.6 * P, 0.6 * P
        return hx + math.cos(ang) * 3.4 * P, hy + math.sin(ang) * 3.4 * P

    def draw(self):
        c = self.c
        c.delete("all")
        if self.world_pet_in_house():
            self.world_draw_desktop_badge()
            return
        sitting = self.state in ("sit", "sleep") or (self.state == "act" and self.act in ("read", "coffee"))
        bob = 0.0
        if self.state in ("walk","approach","climb","cross"):
            bob = -abs(math.sin(self.phase)) * (3 if self.speed < 100 else 5)
        elif self.state == "sleep":
            bob = math.sin(self.t * 2) * 1.2
        pose = self.v5_pose()
        bob += pose.get("bob", 0.0)
        sq = self.squish + pose.get("sq", 0.0)
        self._sx = 1 + 0.25 * sq
        self._sy = 1 - 0.25 * sq
        self._bx = CX
        offset = bob + P * 1.25 * self.v11_sit_k(sitting)
        self._by = BODY_Y + FEET * (1 - self._sy) + offset
        self._rot = self.rot + self.buddy_rotation() + pose.get("rot", 0.0)

        self.house_back()
        if self.magic_back():
            return
        self.draw_particles()
        if self.wing > 0.01:
            self.draw_canopy()

        if self.state == "jet" and self.power > 0:
            for side in (-1, 1):
                x = side * 4 * P
                top = 5.5 * P
                L = (14 + 34 * self.power) * random.uniform(0.8, 1.15)
                outer = [*self.tf(x - 5, top), *self.tf(x + 5, top), *self.tf(x + 2.5, top + L * 0.6),
                         *self.tf(x, top + L), *self.tf(x - 2.5, top + L * 0.6)]
                inner = [*self.tf(x - 2.5, top), *self.tf(x + 2.5, top), *self.tf(x, top + L * 0.55)]
                c.create_polygon(outer, fill=FIRE_O, outline="")
                c.create_polygon(inner, fill=FIRE_Y, outline="")

        if self.act == "hammer" and self.state == "act":
            self.rect(7.4 * P, 2.6 * P, 10.8 * P, 5.5 * P, WOOD)
            self.rect(7.4 * P, 2.6 * P, 10.8 * P, 3.1 * P, WOOD_D)
            self.rect(8.9 * P, 2.6 * P, 9.3 * P, 5.5 * P, WOOD_D)

        self.v8_big_draw(False)
        self.v7_back()
        self.v13_back()
        self.v14_back()
        self.ag_back()
        self.world_back()
        self.v3_back()
        capture = self.album_pending is not None
        if capture:
            first = len(c.find_all())
        # Four alternating feet. Keep the planted pair on the floor as the body bobs.
        stride = 0.0
        if self.state in ("walk","approach","climb","cross"):
            stride = math.sin(self.phase) * (0.75 if self.speed < 100 else 1.1) * pose.get("step", 1)
        elif self.state == "held":
            stride = math.sin(self.t * 16) * 0.65
        elif self.act == "dance":
            stride = math.sin(self.act_t * 8) * 0.8
        if not self.v13_sleep_legs(pose):
            for x, sign in ((-4, 1), (-2, -1), (2, 1), (4, -1)):
                lift = max(0.0, stride * sign)
                if x == 4:
                    lift += pose.get("foot", 0.0)
                if "legs" in pose:
                    swing = math.sin(pose["legs"] * 3 + x)
                    self.block(x - 0.5 + swing * .4, 3, 1, 3.1 + swing * .5)
                    continue
                self.block(x - 0.5, 3, 1, 2.5 - lift - (offset - pose.get('air', 0.0)) / (P * self._sy))

        self.block(-5.5, -3.5, 11, 7)

        if self.jet > 0.02:
            s = self.jet
            for side in (-1, 1):
                x = side * 4 * P
                self.rect(x - 0.7 * P * s, 3.1 * P, x + 0.7 * P * s, 5.5 * P, METAL)
                self.rect(x - 0.9 * P * s, 4.95 * P, x + 0.9 * P * s, 5.5 * P, METAL_D)

        if self.act!="sulk" and not self.v10_turned():
            self.draw_face()
        if self.state == "act":
            self.draw_act()
        else:
            self.draw_arms()
        self.costume_draw()
        if capture:
            pose = self.album_capture(first)
        self.ag_on_body()
        self.world_on_body()
        self.v3_on_body()
        self.house_front()
        self.magic_front()
        self.extras_front()
        if capture:
            friend_start = len(c.find_all())
        self.buddy_draw()
        if capture:
            self.album_save_pose(pose + self.album_capture(friend_start))
        self.ag_front()
        self.cl_draw()
        self.world_front()
        self.v3_front()
        self.v6_front()
        self.v7_front()
        self.v8_big_draw(True)
        self.v10_draw()
        self.v12_draw()
        self.v13_draw()
        self.v14_draw()
        if self.caption_end>self.t:
            self.draw_caption()
        elif self.emote and not self.v7_dream:
            self.draw_emote()

    def draw_particles(self):
        c = self.c
        for p in self.particles:
            k = p[4] / p[5]
            x, y = p[0] - self.x, p[1] - self.y
            kind = p[6]
            if kind in ("smoke", "dust"):
                r = (3 + 7 * k) if kind == "smoke" else (2 + 4 * k)
                col = SMOKE[min(3, int(k * 4))]
                c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")
            elif kind.startswith("paper"):
                palette = ("#FFBE43","#77CFB0","#FC6476","#B996FA","#80C8FF")
                w = 1+abs(math.cos(15*k))*3
                c.create_rectangle(x-w,y-2,x+w,y+2,fill=palette[int(kind[-1])],outline="")
            elif kind == "spark":
                c.create_rectangle(x - 2, y - 2, x + 2, y + 2, fill="#FFD34D" if k < 0.5 else "#FF9F43", outline="")
            elif kind == "key":
                c.create_rectangle(x - 2, y - 2, x + 2, y + 2, fill="white", outline=METAL_D)
            elif kind == "steam":
                r = 2 + 3 * k
                c.create_oval(x - r, y - r, x + r, y + r, fill="#F2EFEA", outline="")

    def arm(self, side, y=0.5):
        self.block(-7.5 if side < 0 else 5.5, y - 1, 2, 2)

    def draw_arms(self):
        for side in (-1, 1):
            y = 0.5
            if self.wing > 0.3:
                y = -1.5
            elif self.state == "held":
                y = -0.5 + math.sin(self.t * 18 + side) * 1.2
            elif self.wave > 0 and side == 1:
                y = -2 + math.sin(self.t * 16) * 0.8
            elif self.state == "jet":
                y = -0.5
            elif self.state == "walk" and self.speed > 100:
                y += side * math.sin(self.phase) * 0.8
            elif self.state == "sleep":
                sy = self.v13_sleep_arm_y()
                if sy == "hide":
                    continue
                y = 1.6 if sy is None else sy
            else:
                y += self.v5_pose().get("arms", (0.0, 0.0))[side > 0]
            self.arm(side, y)

    def draw_act(self):
        a, t = self.act, self.act_t
        c = self.c
        if a == "laptop":
            self.arm(-1, 1.6)
            self.arm(1, 1.6)
            self.block(-4, 1.25, 8, 3.5, "#41434D")
            self.block(-3.7, 1.55, 7.4, 3.2, METAL_D)
            self.block(-4.7, 4.75, 9.4, 0.75, METAL)
            self.block(-1.0, 2.45, 0.4, 0.4, PAPER)
            self.block(-0.6, 2.85, 0.4, 0.4, PAPER)
            self.block(-1.0, 3.25, 0.4, 0.4, PAPER)
            self.block(0.1, 3.25, 1, 0.4, PAPER)
            tap = math.sin(t * 18) * 0.35
            for side in (-1, 1):
                self.block(side * 4.6 - 1, 2.5 + side * tap, 2, 1.35, SHADE)
                self.block(side * 4.6 - 1, 2.25 + side * tap, 2, 1.25)
        elif a == "hammer":
            self.arm(-1)
            hx, hy = 6.6 * P, 0.6 * P
            ex, ey = self.hammer_head()
            self.line([(hx, hy), (ex, ey)], width=4, fill=WOOD)
            ang = math.atan2(ey - hy, ex - hx)
            nx, ny = -math.sin(ang), math.cos(ang)
            self.line([(ex - nx * 7, ey - ny * 7), (ex + nx * 7, ey + ny * 7)], width=8, fill=METAL_D)
            self.arm(1, 0.6)
        elif a == "juggle":
            cols = ("#E5484D", "#F4B400", "#3B82F6")
            for i in range(3):
                ph = t * 5 + i * math.tau / 3
                bx = math.cos(ph) * 4.2 * P
                by = -7.2 * P + abs(math.sin(ph)) * -2.5 * P + 2.5 * P
                x, y = self.tf(bx, by)
                c.create_oval(x - 5, y - 5, x + 5, y + 5, fill=cols[i], outline="")
            up = math.sin(t * 10) > 0
            self.arm(-1, -1.5 if up else 0)
            self.arm(1, 0 if up else -1.5)
        elif a == "read":
            flip = (t % 3.0) > 2.7
            self.rect(-3.8 * P, 2.2 * P, 3.8 * P, 4.9 * P, "#5B7DB1")
            self.rect(-3.5 * P, 2.0 * P, -0.1 * P, 4.6 * P, PAPER)
            self.rect(0.1 * P, 2.0 * P, 3.5 * P, 4.6 * P, PAPER)
            for i in range(3):
                yy = (2.6 + i * 0.6) * P
                self.rect(-3.0 * P, yy, -0.7 * P, yy + 0.2 * P, "#C9C2B8")
                self.rect(0.7 * P, yy, 3.0 * P, yy + 0.2 * P, "#C9C2B8")
            if flip:
                self.rect(0.1 * P, 1.4 * P, 2.0 * P, 4.0 * P, PAPER)
            for side in (-1, 1):
                self.arm(side, 1.75)
                self.block(side * 4.5 - 1, 2.6, 2, 1.55)
        elif a == "coffee":
            sip = (t % 4.0) > 3.0
            mx, my = (3.85, 0.8) if sip else (5.0, 1.55)
            self.arm(-1)
            self.arm(1, my + 0.6)
            self.block(mx + 1, my + 0.45, 1.4, 1.5, PAPER)
            self.block(mx + 1.4, my + 0.85, 0.6, 0.7)
            self.block(mx - 1.5, my, 3, 2.45, PAPER)
            self.block(mx - 1.25, my + 0.15, 2.5, 0.5, "#c87a28" if self.v12_is_tea() else "#804529")
            if self.v12_is_tea():
                self.block(mx - 1.6, my + 0.3, 0.35, 1.3, "#e6dcc8")
                self.block(mx - 1.9, my + 1.4, 0.7, 0.7, "#e04858")
            self.block(mx - 1.25, my + 2.45, 2.5, 0.25, "#CDC3AE")
        elif a == "think":
            self.arm(-1)
            y = 1.35 + math.sin(t * 3) * 0.15
            self.block(1.0, y, 2.25, 2.15, SHADE)
            self.block(2.5, y + 1, 3.6, 1.65, SHADE)
            self.block(1.35, y + 0.35, 1.9, 1.8)
            self.block(2.5, y + 1.35, 3.6, 1.3)
        elif a == "dance":
            up = math.sin(t * 8) > 0
            self.arm(-1, -2 if up else 1)
            self.arm(1, 1 if up else -2)

        else:
            self.draw_extra()

    def draw_extra(self):
        if self.magic_pose() or self.friend_pose(self.act, self.act_t):
            return
        a,t = self.act,self.act_t
        b = self.block
        def stroke(coords,color,width=.4):
            self.line([(x*P,y*P) for x,y in coords],fill=color,width=max(1,round(width*P)))
        if a=="fish":
            self.arm(-1)
            bob = math.sin(t*3)*.5
            lift = max(0,math.sin(t*1.1)*3)
            b(8.2,4.7,8.4,.6,"#397FAB")
            b(9,4.35,6.5,.4,"#7CD1E6")
            b(10+bob,4.2,2,.35,PAPER)
            stroke([(6,1),(10,-6-lift),(13,-7-lift)],WOOD,.55)
            stroke([(13,-7-lift),(13+bob,3.6-lift*2)],"#DDD4C4",.2)
            self.arm(1)
            x,y = 13+bob,3.6-lift*2
            b(x-.45,y-1,.9,.65,"#FF6E55")
            b(x-.45,y-.35,.9,.45,PAPER)
            if lift>0:
                b(x-.9,y+.1,2,1,"#FFAD4B")
                b(x+1,y-.2,.8,1.5,"#F78D34")
                b(x-.55,y+.3,.32,.32,INK)
        elif a=="paint":
            self.arm(-1)
            for x in (9,14):
                stroke([(11.5,-5),(x,5.5)],WOOD,.6)
            b(7.8,-4.6,7.4,7.2,WOOD_D)
            b(8.2,-4.25,6.6,6.4,PAPER)
            b(8.55,-3.9,5.9,5.7,"#97D2E9")
            b(12.3,-3.2,1.25,1.25,"#FFDA55")
            for i in range(7):
                y = .25-1.55*math.sin(i*.68+t*.08)
                if i<=t*2:
                    b(8.55+i*.84,y,.88,1.82-y,"#438566")
            y = math.sin(t*6)*1.25
            self.arm(1,y)
            stroke([(6.6,y+.5),(9.8,y-1)],WOOD,.45)
            b(9.4,y-1.4,.85,.85,"#438566")
        elif a=="umbrella":
            self.arm(-1)
            stroke([(6.45,1.2),(6.45,-8.5)],"#855533",.55)
            self.arm(1)
            for i in range(-10,11):
                h = round(4*math.sqrt(max(0,1-(i/10.5)**2)))
                b(i-.5,-6.7-h,1.04,h+.7+(.55 if i%4 else 0),
                  ("#FAC04C","#FFE3A1")[(i//4)%2])
            b(-.5,-11.55,1,.95,WOOD_D)
            for i in range(9):
                x = -10+((i*7)%21)
                y = -17+(t*12+i*1.2)%6
                b(x,y,.28,.86,"#66B7EE")
        elif a=="plug":
            self.arm(-1)
            stroke([(6.6,1),(7.8,4.7),(11,4.7),(12,2.5),(12,-1)],"#A4A9B8",.55)
            self.arm(1)
            b(10.5,-3,3,2.4,"#E4E0DE")
            for x in (11,12.5):
                b(x,-4.2,.55,1.2,METAL)
            b(-2,1.45,4,1.5,PAPER)
            b(2,1.85,.45,.7,PAPER)
            b(-1.7,1.75,3.4,.9,INK)
            if math.sin(t*6)>0:
                b(-1.65,1.8,.7,.8,"#FA5045")
        elif a=="eat":
            self.arm(-1,1)
            self.arm(1,1)
            y=1.15+.8*abs(math.sin(t*4))
            b(-1.6,y,3.2,2.35,"#A36132")
            b(-1.15,y-.4,2.3,3.1,"#A36132")
            b(-1.35,y+.1,2.7,1.9,"#E8AC5B")
            b(-1,y-.25,2,2.6,"#E8AC5B")
            for x,j in ((-.9,0),(.3,.5),(-.45,1.4),(.7,1.5)):
                b(x,y+j,.45,.45,WOOD_D)
            for side in (-1,1):
                b(1.45*side-.65,y+.5,1.3,1.35)
        elif a=="error":
            self.arm(-1)
            y = -.35*math.sin(t*14)
            b(5,-3.7,2,3.9)
            b(4.3+y,-4.55,1.85,1.6)
            for x in (3.7,4.7):
                b(x+y,-5.6,.3,.65,"#F5C451")
        elif a=="yawn":
            self.arm(-1,-2)
            self.arm(1,-2)
            h=.6+1.7*abs(math.sin(t))
            b(-1,1,2,h,INK)
            b(-.5,1+h-.4,1,.4,"#FF916E")
        elif a=="sulk":
            self.arm(-1,1.6)
            self.arm(1,1.6)
            for i in range(3):
                b(2+i,-2.9+.48*i,.4,1.4,SHADE)
        elif a=="celebrate":
            for s in (-1,1):
                self.arm(s,-2+.7*math.sin(t*12))

    def draw_caption(self):
        self.v3_draw_caption()


    def draw_face(self):
        if self.magic_face():
            return
        cx, cy = self.world_center()
        lx = clamp((self.ptr[0] - cx) / 250, -1, 1) * 0.5 * P
        ly = clamp((self.ptr[1] - cy) / 250, -1, 1) * 0.4 * P
        if self.state == "walk" and self.near_t == 0:
            lx, ly = self.dir * 0.5 * P, 0
        elif self.state in ("fly", "canopy", "jet"):
            lx, ly = clamp(self.vx * 0.003, -1, 1) * 0.5 * P, 0
        elif self.state == "act" and self.near_t == 0:
            if self.act in ("laptop", "read"):
                lx, ly = 0, 0.45 * P
            elif self.act == "juggle":
                lx, ly = math.cos(self.act_t * 5) * 0.4 * P, -0.45 * P
            elif self.act == "think":
                lx, ly = -0.4 * P, -0.45 * P
            elif self.act == "hammer":
                lx, ly = 0.5 * P, 0.2 * P
            elif self.act == "coffee":
                lx, ly = 0.3 * P, 0

        pose = self.v5_pose()
        if "look" in pose:
            lx, ly = pose["look"][0] * P, pose["look"][1] * P
        dancing = self.state == "act" and self.act == "dance"
        sipping = self.state == "act" and self.act == "coffee" and (self.act_t % 4.0) > 3.0
        happy = (self.happy > 0 or self.state == "canopy" or dancing or sipping
                 or (self.emote and self.emote[0] in ("heart", "idea")))
        fast = self.state == "fly" and math.hypot(self.vx, self.vy) > 1200
        if self.state == "sleep":
            lx = ly = 0
        for side in (-1, 1):
            x = side * 3 + round(lx) / P
            y = -0.5 + round(ly) / P
            if self.state == "sleep" or self.blink > 0 or self.act=="yawn" or pose.get("shut"):
                self.block(x - 0.85, y + 0.25, 1.7, 0.5, INK)
            elif self.dizzy > 0:
                for i in range(-2, 3):
                    for sign in (-1, 1):
                        self.block(x + i * 0.4 - 0.25, y + sign * i * 0.4 - 0.25, 0.5, 0.5, INK)
            elif self.state == "held" or happy:
                for i in (-1, 0, 1):
                    if self.state == "held":
                        dx, dy = side * (abs(i) - 0.5), i
                    else:
                        dx, dy = i, abs(i) - 0.5
                    self.block(x + dx * 0.6 - 0.35, y + dy * 0.6 - 0.35, 0.7, 0.7, INK)
            else:
                height = 2.5 if fast else 2
                self.block(x - 0.5, y - height / 2, 1, height, INK)

    def draw_canopy(self):
        c = self.c
        o = self.wing
        glider = self.canopy == "glider"
        RW, RH, INNER, CELLS = (100, 26, 0.35, 7) if glider else (66, 46, 0.22, 6)
        cols = GLIDER if glider else CHUTE
        if self.state == "canopy":
            e = 1 - (1 - o) ** 3
            rw, rh, L = RW * (0.35 + 0.65 * e), RH * e, 112 * (0.6 + 0.4 * e)
            tilt = (self.gdir * 0.12 if glider else 0) + self.sway
        else:
            e = o
            rw, rh, L = RW * (0.55 + 0.45 * e), RH * e, 112 * (0.45 + 0.55 * e)
            tilt = self.sway + (1 - e) * 1.0 * self.collapse
        tilt += self.rot * 0.3
        bx, by = self._bx, self._by
        ccx = bx + math.sin(tilt) * L
        ccy = by - math.cos(tilt) * L
        ct, st = math.cos(tilt), math.sin(tilt)

        def Pt(lx, ly):
            return (ccx + lx * ct - ly * st, ccy + lx * st + ly * ct)

        hands = (self.tf(-6.5 * P, -1.5 * P), self.tf(6.5 * P, -1.5 * P))
        for th in (0.0, math.pi * 0.3, math.pi * 0.7, math.pi):
            p = Pt(rw * math.cos(th), -rh * INNER * math.sin(th))
            hand = hands[1] if math.cos(th) > 0 else hands[0]
            c.create_line(*p, *hand, fill=ROPE, width=1.5)
        for k in range(CELLS):
            a0 = math.pi * k / CELLS
            a1 = math.pi * (k + 1) / CELLS
            pts = []
            for j in range(6):
                th = a0 + (a1 - a0) * j / 5
                pts.extend(Pt(rw * math.cos(th), -rh * math.sin(th)))
            for j in range(6):
                th = a1 - (a1 - a0) * j / 5
                pts.extend(Pt(rw * math.cos(th), -rh * INNER * math.sin(th)))
            c.create_polygon(pts, fill=cols[k % 2], outline=SHADE if not glider else "#C9824A", width=1)

    def draw_emote(self):
        c = self.c
        kind, age, dur = self.emote
        sym, color = EMOTES[kind]
        if age < 0.25:
            s = clamp(age / 0.12, 0, 1) * (1 + 0.25 * math.sin(clamp(age / 0.25, 0, 1) * math.pi))
        elif dur - age < 0.2:
            s = clamp((dur - age) / 0.2, 0, 1)
        else:
            s = 1.0
        if s <= 0.05:
            return
        bx = CX + 60
        by = BODY_Y - 72 + math.sin(age * 3) * 2
        if self.wing > 0.3:
            bx, by = CX + 72, BODY_Y - 22
        w, h = 19 * s, 16 * s
        c.create_polygon([bx - w, by - h, bx + w, by - h, bx + w, by + h, bx - w, by + h],
                         smooth=True, fill="white", outline="#CFC8C2", width=2)
        c.create_polygon(bx - w * 0.55, by + h * 0.55, bx - w * 0.1, by + h * 0.8,
                         bx - w * 1.0, by + h * 1.45, fill="white", outline="")
        if kind == "zzz":
            c.create_text(bx - 5 * s, by + 3 * s, text="z", fill=color,
                          font=("Segoe UI", max(1, int(10 * s)), "bold"))
            c.create_text(bx + 5 * s, by - 4 * s, text="Z", fill=color,
                          font=("Segoe UI", max(1, int(13 * s)), "bold"))
        elif kind == "idea":
            r = 7 * s
            c.create_oval(bx - r, by - r - 3 * s, bx + r, by + r - 3 * s, fill="#FFE066", outline="#E0A800", width=2)
            c.create_rectangle(bx - 3.5 * s, by + 4 * s, bx + 3.5 * s, by + 9 * s, fill=METAL, outline="")
            for a in (-0.9, 0, 0.9):
                x0 = bx + math.sin(a) * 11 * s
                y0 = by - 3 * s - math.cos(a) * 11 * s
                x1 = bx + math.sin(a) * 14 * s
                y1 = by - 3 * s - math.cos(a) * 14 * s
                c.create_line(x0, y0, x1, y1, fill="#E0A800", width=2)
        else:
            c.create_text(bx, by, text=sym, fill=color,
                          font=("Segoe UI Symbol", max(1, int(17 * s)), "bold"))
