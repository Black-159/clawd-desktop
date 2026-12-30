# Clawd Desktop

Windows masaüstünde kendi başına yaşayan bir piksel maskot. Yürür, kod yazar, kahve içer, pencerelerin üstüne çıkar, evine gidip uyur.

> **English summary:** An unofficial Clawd desktop pet for Windows, written in Python with only the standard library (Tkinter and ctypes). Clawd wanders around, sits on your windows, types along while you code, has a house, a cat and a robot friend, and can tell you when Claude Code or Codex finishes a job. The interface is in Turkish.

![Clawd'ın evi, kedisi, hediyesi ve yıldız tacı](docs/ev.png)

![Clawd resim yaparken, balık tutarken, şemsiyeyle ve kurabiye yerken](docs/etkinlikler.png)

> Bu resmî olmayan bir hayran projesidir. Clawd karakteri [Anthropic](https://www.anthropic.com)'e aittir. Projenin Anthropic ile bağı yoktur.

## Neler yapıyor

- **Kendi hayatı var:** Gezer, kitap okur, kamp kurar, kaykaya biner. Alışkanlıkları zamanla değişir.
- **Sana tepki verir:** Editörde yazarken o da laptopunu açar. Bilgisayar boşta kalınca uyur. Nazik davrandıkça sana alışır.
- **Ona alışkanlık öğretebilirsin:** Bir şey yaparken okşarsan onu daha sık yapar. Güveni arttıkça karnını açar, sana cebinden hediye bırakır. Uzun süre ilgilenmezsen güveni azalır.
- **Fırlatabilirsin:** Yüksekten bırakırsan paraşüt açar, aşağı fırlatırsan jetpack'ini çalıştırır.
- **Evi ve arkadaşları:** Büyüyen bir ev, bir kedi ve Mini Codex adlı robot.
- **İşe de yarar:** Pomodoro, hatırlatma, pil ve disk uyarısı. Haberleri ses çıkarmadan, küçük bir tabelayla verir.

![İki katlı ev ve Clawd'ın Mini Codex ile kod yazması, kahve içmesi, fotoğraf çekmesi](docs/mini-codex.png)

## Çalıştırma

Windows ve Python 3 gerekir. Python 3.13 ile denendi. Ek paket gerekmez.

```powershell
git clone https://github.com/Black-159/clawd-desktop.git
cd clawd-desktop
pythonw clawd\Clawd.pyw
```

Tek tık sever, sağ tık menüyü açar. Kapatmak için menüden **Kapat**'ı seç.

## İsteğe bağlı ayarlar

**Adın ve hava durumu.** Clawd sana Windows kullanıcı adınla seslenir. Değiştirmek ya da yağmurda şemsiye açmasını istersen `%LOCALAPPDATA%\ClawdDesktop\kisisel.json` dosyasını oluştur ve Clawd'ı yeniden aç:

```json
{"ad": "Ada", "enlem": 41.0, "boylam": 29.0}
```

**Claude Code haberleri.** İş bitince ya da onay gerekince Clawd haber verir. Önce `.clawd` klasörünü oluştur:

```powershell
mkdir $HOME\.clawd
```

Sonra bunu `~/.claude/settings.json` dosyana ekle (Git Bash gerekir):

```json
{
  "hooks": {
    "UserPromptSubmit": [{"hooks": [{"type": "command", "shell": "bash", "command": "touch ~/.clawd/claude-basla"}]}],
    "Stop": [{"hooks": [{"type": "command", "shell": "bash", "command": "touch ~/.clawd/claude-bitti"}]}],
    "PermissionRequest": [{"hooks": [{"type": "command", "shell": "bash", "command": "touch ~/.clawd/claude-onay"}]}]
  }
}
```

Codex için de aynı yöntem geçerli: `codex-basla`, `codex-bitti`, `codex-onay`.

**VS Code tepkileri.** `vscode-extension` klasöründeki küçük eklenti hata, geçen test ve commit olunca Clawd'a haber verir. Klasörü `%USERPROFILE%\.vscode\extensions\clawd-reactions` olarak kopyalayıp VS Code'u yeniden başlat.

## Gizlilik

- Hangi tuşa bastığını okumaz. Editör öndeyken klavyenin kullanıldığını, bir de son girişin zamanını fark eder; yazıyorsan sakinleşir.
- Pencerelerin yerine ve öndeki programın adına bakar. Başlığını okuduğu tek pencere Spotify'dır: şarkının değiştiğini anlamak için. Şarkı adını kaydetmez.
- İndirme bitince haber vermek için İndirilenler klasöründeki dosya adlarına ve tarihlerine bakar. Dosyaları açmaz, adlarını kaydetmez.
- İnternete yalnızca konum yazdıysan bağlanır: o konumu hava durumu için [Open-Meteo](https://open-meteo.com)'ya gönderir.
- Kayıtlar `%LOCALAPPDATA%\ClawdDesktop` klasöründe kalır.

## Kod

| Dosya | İçinde ne var |
|---|---|
| `clawd/Clawd.pyw` | Başlatıcı |
| `clawd/clawd_govde.py` | Parçaları tek Clawd'da birleştirir |
| `clawd/clawd_parcalar/` | Davranışlar ve çizimler, konusuna göre ayrı dosyalar. Resim dosyası yok, pikseller kodla çizilir |
| `vscode-extension/` | VS Code eklentisi |
| `tests/` | Testler: `python tests/calistir.py` |

Yeni parça eklemek için dosyayı `clawd_parcalar/` içine koy, adını `PARCALAR` listesine, sınıfını `class Clawd(...)` listesine ekle. Parçalar aynı ad alanını paylaşır, içlerinde `import` gerekmez. `python tests/test_denetim.py` çakışan ya da tanımsız adları bulur.

## Lisans

Kaynak kod [MIT](LICENSE) lisanslıdır. Lisans Clawd karakterini kapsamaz.
