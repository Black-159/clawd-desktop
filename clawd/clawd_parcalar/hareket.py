"""Kovalama, tırmanma, pencereye çıkma, zıplama, uyku aç/kapat, tempo (beat).

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Hareket:
    def chase(self):
        if not self.on_ground():
            return
        if self.v9_many:
            there = self.v9_at(*self.ptr)
            if there and there != self.area and self.v9_cross(there, self.chase):
                return
        self.poke()
        self.act = None
        self.chasing = True
        self.state = "walk"
        self.timer = 6.
        self.speed = 180
        self.manual_end = self.t+6
        self.say("!",1,True)

    def climb(self):
        if not self.on_ground():
            return
        self.leave_perch(False)
        self.poke()
        self.act = None
        self.state = "approach"
        self.edge = -1 if self.x < (self.xmin+self.xmax)/2 else 1
        self.dir = self.edge
        self.speed = 220
        self.destination = max(self.ymin+48,self.y-random.uniform(220,420))
        self.say("star")

    def step_climb(self,dt):
        wall = self.xmin if self.edge<0 else self.xmax
        self.phase += dt*16
        if self.state == "approach":
            self.x += clamp(wall-self.x,-220*dt,220*dt)
            if abs(wall-self.x)<1:
                self.state = "climb"
                self.timer = 0.
        else:
            self.timer += dt
            self.rot = self.edge*math.pi*.5*min(1,self.timer*4)
            self.x = wall+self.edge*2*P*min(1,self.timer*4)
            self.y -= dt*112
            if self.y<=self.destination:
                self.state = "fly"
                self.vy = -170
                self.vx = -self.edge*220
                self.glide_pending = False
                self.say("sparkle",1.3,True)

    def ledge(self,hwnd,cut=True):
        if hwnd == self.V7_CLOUD:
            return self.v7_cloud
        r = bounds(hwnd)
        if r is None:
            return None
        wl,wt,wr,wb = self.area
        a = max(wl,r.left)+HW+P-CX
        b = min(wr,r.right)-HW-P-CX
        if cut and hwnd in self.v7_segs:
            a, b = max(a, self.v7_segs[hwnd][0]), min(b, self.v7_segs[hwnd][1])
        if r.top < wt+10*P+8 or r.top > wb-40 or b-a<36:
            return None
        return a,b,r.top-BODY_Y-FEET

    def leave_perch(self,fall=False):
        if self.perch:
            self.perch = None
            self.update_bounds()
            if fall and self.on_ground():
                self.poke()
                self.act = None
                self.state = "fly"
                self.vx = self.vy = 0
                self.glide_pending = False
                self.candidate = None
                self.last_walk = self.t+3

    def visit(self,manual=True):
        if not self.on_ground():
            return False
        goal = self.v7_place()
        where = self.ledge(goal)
        if not where:
            return False
        self.leave_perch()
        self.poke()
        self.act = None
        self.state = "visit"
        self.perch = goal
        self.timer = 0.
        self.launch = self.x,self.y
        self.aim = clamp(self.x,where[0],where[1])
        self.say("star")
        return True

    def walk_ledge(self):
        self.state = "walk"
        self.act = None
        self.dir = 1 if self.x<(self.xmax+self.xmin)/2 else -1
        self.speed = 55
        self.timer = 5
        self.last_walk = self.t+12

    def step_visit(self,dt):
        point = self.ledge(self.perch)
        if not point:
            self.leave_perch()
            self.state = "fly"
            self.vx = self.vy = 0
            return
        self.timer += dt
        f = min(1,self.timer/.82)
        q = f*f*(3-2*f)
        self.x = self.launch[0]*(1-q)+clamp(self.aim,*point[:2])*q
        self.y = max(self.ymin,self.launch[1]*(1-q)+point[2]*q-120*math.sin(f*math.pi))
        if f>=1:
            self.state = "walk"
            self.update_bounds()
            self.y = self.ground
            self.walk_ledge()

    def platform_check(self,old_y):
        if (not self.options["ledges"] or self.perch or self.t<self.last_walk or
                self.vy<=0 or self.state not in ("fly","jet","canopy")):
            return
        for hwnd in {self.candidate, *self.v7_segs} - {None}:
            point = self.ledge(hwnd)
            if point and point[0]<=self.x<=point[1] and old_y<=point[2]<=self.y:
                self.perch = hwnd
                self.update_bounds()
                self.land(.2)
                self.walk_ledge()
                return

    def refresh_weather(self):
        try:
            result = weather()
            if isinstance(result, tuple):
                self.rain = bool(result[0])
                self.temperature = result[1] if len(result) > 1 else None
                code = result[2] if len(result) > 2 else 0
            else:
                self.rain = bool(result)
                self.temperature = None
                code = 0
            self.ag_weather_updated(code)
            self.weather_ok = True
        except (OSError,ValueError,KeyError,TypeError):
            self.weather_ok = False
            self.rain = False
            self.temperature = None
            self.ag_weather_updated(0)

    def beat(self,now):
        opt = self.options
        interval = clamp(now-self.last_beat,0,3)
        local = time.localtime()
        today = time.strftime("%Y-%m-%d",local)
        self.friend_visit(today)
        self.last_beat = now
        idle = idle_seconds()
        resting = self.state=="sleep"
        opt["energy"] = clamp(opt["energy"]+interval*(.15 if resting else -.006),0.,100.)
        opt["hunger"] = min(100.,opt["hunger"]+interval*.007)
        opt["joy"] = max(0.,opt["joy"]-interval*(.006 if opt["hunger"]>75 else .0015))
        if idle>=90:
            self.work_seconds = 0
        elif idle<60 and opt["breaks"]:
            self.work_seconds += interval
        if now-self.saved>=60:
            self.save()
            self.saved=now
        if now>=self.next_weather and opt["weather"]:
            self.next_weather = now+1200
            threading.Thread(target=self.refresh_weather,daemon=True).start()
        if opt["reactions"]:
            try:
                stamp = SIGNAL.stat().st_mtime_ns
                if stamp>self.last_signal:
                    with SIGNAL.open("r",encoding="ascii") as f:
                        signal = f.read(12).strip()
                    if signal in ("error","passed","commit"):
                        self.pending = ("celebrate" if signal=="passed" else signal,now+15)
                        self.last_signal = stamp
            except (OSError,ValueError):
                pass
        low = battery_low()
        if not low:
            self.low = False
        if resting or not self.on_ground() or self.state=="land" or idle>=90:
            return
        if self.extras_focus:
            self.work_seconds = 0  # Pomodoro already plans the breaks
        if self.total_on_stage():
            return  # a waiting VS Code reaction still expires on its own
        if self.pending:
            a,expiry = self.pending
            self.pending = None
            if now<expiry:
                self.perform(a)
                return
        if self.t<self.manual_end:
            return
        if low and not self.low:
            self.low=True
            self.perform("plug")
            if not self.options["v8_watch"]:
                self.tell("Şarjım azalıyor!",4)
            return
        if self.work_seconds >= 3000:
            self.work_seconds = 0
            self.tell("Biraz mola verelim mi?",7)
            self.say("coffee",3,True)
            return
        if 5<=local.tm_hour<12 and opt["greeted"]!=today:
            msgs = (f"Günaydın {AD}!", f"{AD}, bugün ne yapıyoruz?",
                    f"{AD}, kahveler benden!", f"{AD}, yeni güne hazırız!")
            yesterday = self.friend_yesterday(today)
            opt["greeting"] = (opt["greeting"]+random.randint(1,len(msgs)-1))%len(msgs)
            opt["greeted"] = today
            self.wave = 2
            self.say("sun",2,True)
            if yesterday:
                self.tell(f"{AD}, dünkü etkinliğimiz\n{yesterday[-1]}", 6)
            else:
                self.tell(msgs[opt["greeting"]],5)
            self.save()
            return
        if self.extras_focus or self.following or self.caption_end>self.t or self.world_busy():
            return
        if now>self.attention:
            self.attention = now+900
            self.wave = 2
            self.say("heart",2,True)
            self.tell(f"{AD}, kurabiye var mı?" if opt["hunger"]>65 else f"{AD}, buradayım!",4)
        elif self.playing and opt["music"] and now>=self.next_dance:
            self.next_dance = now+25
            self.perform("dance",7)
            self.manual_end = 0
        elif self.rain and opt["weather"] and now>=self.next_rain:
            self.next_rain = now+65
            self.perform("umbrella")
            self.manual_end = 0



    # ---------------- helpers ----------------
    def update_bounds(self):
        lost = self.v9_check()
        wl, wt, wr, wb = self.area
        self.xmin = wl - (CX - HW - P)
        self.xmax = wr - (CX + HW + P)
        self.ground = wb - (BODY_Y + FEET)
        self.ymin = wt - (BODY_Y - TOP)
        if lost and not self.perch:
            self.x = clamp(self.x, self.xmin, self.xmax)
            if self.on_ground():
                self.y = self.ground
        if self.perch and getattr(self,"state",None)!="visit":
            ledge = self.ledge(self.perch) or self.v9_carried(self.perch)
            if ledge:
                self.xmin,self.xmax,self.ground = ledge
                self.x = clamp(self.x,self.xmin,self.xmax)
                self.y = self.ground
            else:
                self.v6_fell = self.t
                self.v10_lost_seat(self.perch)

    def say(self, kind, dur=1.8, force=False):
        if self.emote and not force and self.emote[1] < 0.6:
            return
        self.emote = [kind, 0.0, dur]

    def poke(self):
        self.chasing = False
        self.following = None
        self.activity.reset()

    def follow_activity(self, target):
        if self.v10_show or self.extras_focus or self.t < self.extras_shelter or self.ag_blocks_follow(target):
            return
        if target != "sleep" and self.magic_wake():
            return
        if not self.on_ground() or self.state == "land":
            return
        if self.state == "sleep" and self.following != "sleep":
            return  # a nap explicitly chosen from the right-click menu
        if target=="laptop" and self.t<self.manual_end and self.act not in ("dance","umbrella"):
            return
        if target == self.following:
            return
        if target == "sleep":
            self.act = None
            self.state = "sleep"
            self.zzz_t = 0.0
            self.wave = self.happy = 0.0
        elif target == "laptop":
            self.start_act("laptop")
        else:
            self.state = "idle"
            self.act = None
            self.timer = 1.5
            self.wave = 1.0 if self.following == "sleep" else 0.0
            self.say("sun" if self.wave else "sparkle", 1.2, force=True)
        if target:
            self.timer = math.inf  # the next activity change ends this animation
        self.following = target

    def on_ground(self):
        return self.state in ("idle", "walk", "sit", "sleep", "act", "land")

    def hop(self, vy):
        self.leave_perch()
        self.act = None
        self.state = "fly"
        self.glide_pending = False
        self.vy = vy
        self.vx = random.uniform(-120, 120)
        self.happy = 0.8
        self.poke()

    def rocket_up(self):
        self.leave_perch()
        self.act = None
        self.state = "jet"
        self.jet_mode = "up"
        self.timer = random.uniform(0.6, 0.9)
        self.vx = random.uniform(-150, 150)
        self.say("!")
        self.poke()

    def drop_from_top(self):
        self.leave_perch()
        self.poke()
        self.act = None
        self.y = self.ymin + 20
        self.vx = random.uniform(-80, 80)
        self.vy = 0
        self.wing = 0.0
        self.glide_pending = False
        self.state = "fly"

    def toggle_sleep(self):
        if self.state == "sleep":
            self.state = "idle"
            self.timer = 1.0
            self.ag_on_manual_wake()
            self.bond("Uyandırma")
            self.say("sun")
        elif self.on_ground():
            self.act = None
            self.state = "sleep"
            self.timer = random.uniform(25, 45)
            self.bond("Uyku vakti")
        self.poke()

    def start_act(self, kind):
        if not self.on_ground():
            return
        self.following = None
        self.state = "act"
        self.act = kind
        self.act_t = 0.0
        self.timer = random.uniform(5, 9) if kind != "dance" else random.uniform(3.5, 5)
        self.say(ACTIONS[kind][1], 2.0, force=True)
