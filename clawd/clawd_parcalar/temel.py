"""Kurulum, kayıt, kapanış, boyut, ayarlar, sağ tık menüsü, konuşma.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""


class Temel:
    def __init__(self, live=False):
        self.root = tk.Tk()
        self.root.title("Clawd")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", TRANS)
        self.root.config(bg=TRANS)
        self.c = tk.Canvas(self.root, width=W, height=H, bg=TRANS, highlightthickness=0)
        self.c.pack()
        self.c.bind("<ButtonPress-1>", self.press)
        self.c.bind("<B1-Motion>", self.motion)
        self.c.bind("<ButtonRelease-1>", self.release)
        self.c.bind("<Button-3>", self.popup)

        self.setup(live)
        self.extras_init()
        self.house_init()
        self.magic_init()
        ACTIONS.update(self.magic_actions())
        self.make_menu()

        self.update_bounds()
        self.x = random.uniform(self.xmin + 150, self.xmax - 150)
        self.y = self.ymin + 40
        self.vx = random.uniform(-60, 60)
        self.vy = 0.0
        self.state = "fly"
        self.glide_pending = False
        self.t = 0.0
        self.timer = 0.0
        self.rot = 0.0
        self.squish = 0.0
        self.canopy = "chute"     # chute | glider
        self.wing = 0.0
        self.gdir = 1
        self.sway = 0.0
        self.collapse = 1
        self.jet = 0.0
        self.power = 0.0
        self.jet_mode = "brake"
        self.dir = 1
        self.speed = 55
        self.phase = 0.0
        self.act = None
        self.act_t = 0.0
        self.prev_swing = 0.0
        self.blink = 0.0
        self.next_blink = 2.0
        self.happy = 0.0
        self.dizzy = 0.0
        self.wave = 0.0
        self.emote = None
        self.next_emote = random.uniform(6, 12)
        self.near_t = 0.0
        self.heart_cd = 0.0
        self.zzz_t = 0.0
        self.activity = Activity(self.root)
        self.next_poll = 0.0
        self.following = None
        self.particles = []
        self.hist = []
        self.ptr = (0, 0)
        self.bounds_t = 0.0
        self.lift_t = 0.0
        self.last = time.perf_counter()
        self.total_hidden_next = 0.0
        if self.live:
            self.friend_visit(time.strftime("%Y-%m-%d", time.localtime()))
        self.buddy_init()
        self.ag_init()
        self.cl_init()
        self.world_init()
        self.life_init()
        self.v3_init()
        self.v5_init()
        self.v6_init()
        self.v7_init()
        self.v8_init()
        self.v10_init()
        self.v11_init()
        self.v12_init()
        self.v13_init()
        self.v14_init()
        self.v15_init()
        self.tick()

    def setup(self, live):
        self.live = live
        self.options = dict(size=6, level=1, music=True, weather=True, hide=True,
                            ledges=True, breaks=True, reactions=True, hunger=20.,
                            energy=90., joy=80., greeted="", greeting=-1)
        self.friend_defaults()
        self.house_defaults()
        self.magic_defaults()
        self.extras_defaults()
        self.progress_defaults()
        self.buddy_defaults()
        self.ag_defaults()
        self.cl_defaults()
        self.world_defaults()
        self.life_defaults()
        self.v3_defaults()
        self.save_blocked = False
        if live:
            self.total_load()
        self.total_sanitize()
        if self.options["size"] not in (4,6,8):
            self.options["size"] = 6
        if self.options["level"] not in (0,1,2):
            self.options["level"] = 1
        self.scale_pet(self.options["size"])
        self.extras_focus = None  # save() reads it before extras_init()
        self.stop = threading.Event()
        self.hidden = self.playing = self.music_ok = self.rain = False
        self.perch = self.candidate = None
        self.edge = self.destination = 0
        self.chasing = False
        self.throws = []
        self.sulk = False
        self.caption = ""
        self.caption_end = self.manual_end = 0
        self.last_contact = self.last_beat = self.saved = time.monotonic()
        self.attention = self.last_contact + 900
        self.work_seconds = self.next_weather = self.next_dance = 0
        self.last_signal = time.time_ns()
        self.pending = None
        self.low = False
        self.weather_ok = None
        self.prefs = {}
        self.next_beat = 0
        self.last_follow = None
        self.last_walk = 0
        self.next_rain = 0
        self.root.protocol("WM_DELETE_WINDOW", self.close_pet)
        if live:
            threading.Thread(target=music_worker,args=(self,),daemon=True).start()

    def save(self):
        if not self.live or self.save_blocked:
            return
        data = self.options
        if self.extras_focus:  # a crash or forced shutdown keeps the remaining time too
            phase, end = self.extras_focus
            data = dict(data, focus_checkpoint={"phase": phase, "remaining": max(0, math.ceil(end - time.monotonic()))})
        try:
            HOME.mkdir(parents=True,exist_ok=True)
            temp = PREFS.with_suffix(".tmp")
            temp.write_text(json.dumps(data),encoding="utf8")
            temp.replace(PREFS)
        except OSError:
            self.tell("Ayarlar kaydedilemedi")

    def close_pet(self):
        self.v3_close()
        self.ag_close()
        self.buddy_close()
        self.stop.set()
        if self.extras_focus:
            self.extras_store_focus()
        self.save()
        self.root.destroy()

    def scale_pet(self, size):
        global P, HW, FEET, TOP
        P = size
        HW, FEET, TOP = 6.5 * P, 5.5 * P, 3.5 * P
        if hasattr(self,"state"):
            self.update_bounds()
            self.x = clamp(self.x,self.xmin,self.xmax)
            if self.on_ground():
                self.y = self.ground

    def setting(self,k):
        v = self.prefs[k].get()
        if k == "startup":
            try:
                startup_change(v)
                if startup_on() != v:
                    raise ValueError
                self.tell("Açılışta gelirim!" if v else "Otomatik açılış kapalı")
            except (OSError,ValueError):
                self.prefs[k].set(startup_on())
                self.tell("Açılış ayarı değişmedi")
            return
        self.options[k] = v
        if k == "size":
            self.scale_pet(v)
        if k == "weather":
            self.next_weather = 0
            self.rain = False
            self.ag_weather_reset()
        if k == "ledges" and not v:
            self.leave_perch(True)
        if k == "breaks":
            self.work_seconds = 0
        if k == "reactions":
            self.pending = None
            self.last_signal = time.time_ns()
        self.save()

    def make_menu(self):
        def sub():
            return tk.Menu(self.root, tearoff=0, font=("Segoe UI",10))
        m = sub()
        self.menu = m
        m.add_command(label="Clawd",state="disabled")
        m.add_command(label="Kurabiye ver",command=self.feed)
        m.add_command(label="Uyu / Uyan",command=self.toggle_sleep)
        m.add_command(label="Yaz: hatırlat veya listeye ekle…",command=self.v8_write)
        m.add_command(label="Listemi göster",command=self.v8_board)
        m.add_separator()
        self.life_menu(m)
        play = sub()
        magic = self.magic_actions()
        def acts(title, *names):
            menu = sub()
            for a in names:
                if a in magic:
                    menu.add_command(label=magic[a][0], command=lambda a=a: self.perform(a, 5.5))
                else:
                    label = ACTIONS[a][0]
                    menu.add_command(label=label, command=lambda a=a, l=label: self.play_together(l, self.perform, a))
            play.add_cascade(label=title, menu=menu)
        acts("Bir şey yap", "laptop", "hammer", "read", "coffee", "paint", "fish", "juggle", "dance", "think", "plug")
        acts("Mimik", "yawn", "error", "sneeze", "sulk", "celebrate", "umbrella")
        acts("Benimle", "highfive", "welcome", "gift", "peek", "rainshare", "fallstar")
        moves = sub()
        for label,fn in (("Zıpla",lambda:self.hop(-650)),("Roketle uç",self.rocket_up),
                         ("Paraşütle at",self.drop_from_top),("Fareyi kovala",self.chase),
                         ("Kenara tırman",self.climb),("Pencerenin üstüne çık",self.visit),
                         ("Yere in",lambda:self.leave_perch(True))):
            moves.add_command(label=label,command=lambda l=label, f=fn:self.play_together(l,f))
        play.add_cascade(label="Hareket", menu=moves)
        m.add_cascade(label="Yaptır", menu=play)
        self.world_menu(m)
        m.add_separator()
        self.house_menu(m)
        self.extras_menu(m)
        bond = sub()
        self.friend_menu(bond)
        self.cl_menu(bond)
        self.progress_menu(bond)
        m.add_cascade(label="Arkadaşlık ve ödüller", menu=bond)
        m.add_separator()
        settings = sub()
        for key,title,choices in (("size","Boyut",((4,"Küçük"),(6,"Normal"),(8,"Büyük"))),
                                  ("level","Hareketlilik",((0,"Sakin"),(1,"Normal"),(2,"Enerjik")))):
            menu = sub()
            var = self.prefs[key] = tk.IntVar(self.root,self.options[key])
            for value,label in choices:
                menu.add_radiobutton(label=label,variable=var,value=value,command=lambda k=key:self.setting(k))
            settings.add_cascade(label=title,menu=menu)
        talk = tk.Menu(settings, tearoff=0, postcommand=lambda: self.v7_talk_refresh(talk))
        settings.add_cascade(label="Konuşma", menu=talk)
        settings.add_separator()
        for k,label in (("music","Müzikle dans et"),("v3_osc","Müzikte sinyal dalgası göster"),
                        ("ledges","Pencerelerde dolaş"),
                        ("hide","Tam ekranda gizlen"),("breaks","50 dakikada bir mola hatırlat"),
                        ("weather","Yağmuru takip et · Open-Meteo"),("reactions","VS Code tepkileri"),
                        ("startup","Windows açılınca başlat")):
            var = self.prefs[k] = tk.BooleanVar(self.root,startup_on() if k=="startup" else self.options[k])
            settings.add_checkbutton(label=label,variable=var,command=lambda k=k:self.setting(k))
        self.total_settings(settings, sub)
        m.add_cascade(label="Ayarlar",menu=settings)
        m.add_separator()
        m.add_command(label="Kapat",command=self.buddy_farewell)

    def tell(self,text,duration=3):
        if self.v7_auto and self.v7_hush(text):
            return
        self.caption, self.caption_end = text, self.t + duration

    def contact(self):
        self.last_contact = time.monotonic()
        self.options["v15_alone"] = 0.0
        self.attention = self.last_contact+900
        self.options["joy"] = min(100.,self.options["joy"]+4.)

    def feed(self):
        self.contact()
        self.options["hunger"] = max(0.,self.options["hunger"]-35.)
        self.options["energy"] = min(100.,self.options["energy"]+9.)
        self.throws.clear()
        self.sulk = False
        self.happy = 2.2
        self.perform("eat")
        self.tell("Kıtır kıtır!",2.2)
        self.bond("Kurabiye molası")

    def perform(self,a,duration=None):
        if not self.on_ground():
            self.pending = (a,time.monotonic()+15)
            return
        self.start_act(a)
        self.timer = duration or {"celebrate":3.2,"error":3.5,"eat":3.5,"yawn":3.2,
                                  "sulk":6.0,"plug":6.0,"umbrella":10.0}.get(a,self.timer)
        self.manual_end = self.t+self.timer
        if a in ("celebrate", "commit"):
            self.happy = 3.
            self.tell("Git commit başarılı!" if a == "commit" else "Testler geçti!",2.3)
            for _ in range(54 if a == "commit" else 45):
                self.add_particle(0,-P*2,random.uniform(-140,140),random.uniform(-360,-170),
                                  "paper"+str(random.randrange(5)),random.uniform(.8,1.6),520)
        if a == "error":
            self.tell("Bir hata var…",2.5)
