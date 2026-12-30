"""Ölçüler, renkler, etkinlik adları.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""

# ---------------- look ----------------
TRANS = "#ff00fe"
P = 6
W, H = 300, 360
CX = W / 2
BODY_Y = H - 90
HW = 6.5 * P  # update_bounds adds one more pixel on each side
FEET = 5.5 * P
TOP = 3.5 * P

CLAY = "#DE886D"
SHADE = "#AF553D"
INK = "#000000"
ROPE = "#604A41"
METAL = "#8C96A3"
METAL_D = "#5E6773"
FIRE_O = "#FF8A3D"
FIRE_Y = "#FFE066"
WOOD = "#9A6A3F"
WOOD_D = "#6E4927"
PAPER = "#FFFDF6"
SMOKE = ["#E4E0DC", "#D3CEC9", "#BDB6B0", "#A39B94"]
CHUTE = (CLAY, "#FFF4E0")
GLIDER = ("#FFC857", "#FF7B7B")

EMOTES = {
    "heart": ("♥", "#E5484D"),
    "note": ("♪", "#6C5CE7"),
    "zzz": ("z", "#5B7DB1"),
    "!": ("!", "#E5484D"),
    "?": ("?", "#D9822B"),
    "sparkle": ("✦", "#F4B400"),
    "dizzy": ("@", "#8A8A8A"),
    "dots": ("…", INK),
    "sun": ("☀", "#F4B400"),
    "star": ("★", "#F4B400"),
    "flower": ("✿", "#E86A9A"),
    "coffee": ("☕", "#8A5A2B"),
    "idea": ("", "#F4B400"),
}

ACTIONS = {
    "laptop":("Laptopta yaz","dots"), "hammer":("Bir şeyler inşa et","star"),
    "juggle":("Hokkabazlık","sparkle"), "read":("Kitap oku","flower"),
    "coffee":("Kahve iç","coffee"), "think":("Düşün","?"), "dance":("Dans et","note"),
    "paint":("Resim yap","flower"), "fish":("Balık tut","?"),
    "yawn":("Esne","zzz"), "umbrella":("Şemsiye aç","dots"),
    "plug":("Şarj kablosu getir","!"), "error":("Kafanı kaşı","?"),
    "celebrate":("Konfeti patlat","star"), "eat":("Kurabiye ye","heart"),
    "sulk":("Küs","dots")
}
ACTS = list(ACTIONS)
ACTIONS["commit"] = ("Git commit", "star")
ACTIONS.update(friend_flip=("Kalp taklası","heart"), friend_stars=("Yıldız yağmuru","star"),
               friend_kite=("Yıldızlı uçurtma","star"))
FREE_ACTS = ["hammer","juggle","read","coffee","think","dance","paint","fish"]
GRAVITY = 2100
