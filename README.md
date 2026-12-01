# Fish Listener for Linux (Bazzite Edition)

**Kompaktní desktopová aplikace pro lokální zachytávání zvuku hry, rozpoznávání zvukových událostí a automatizaci rybářské sekvence na Linuxu.** Primárně je připravena pro Bazzite KDE, PipeWire a Wayland.

> **Upozornění:** Jde o neoficiální komunitní projekt. Není vytvořen, podporován ani schválen společností Blizzard Entertainment ani autory původního Fish Listeneru. Používej jej pouze v souladu s pravidly hry a serveru, na kterém hraješ.

## Funkce

- Automatické nalezení zvukového streamu World of Warcraft přes PipeWire.
- Lokální analýza zvukových dat a porovnávání s referenčními šablonami.
- Automatická sekvence nahození, čekání na zvukový záběr, zaseknutí a dalšího nahození.
- Záložní opakované nahození při absenci rozpoznaného záběru: **30, 35, 40, 45, 60, 75 nebo 90 sekund**; výchozí hodnota je 35 sekund.
- Kompaktní rozhraní o velikosti přibližně **400 × 650 px** se záložkami Přehled a Log.
- Provozní log v aplikaci a volitelný výpis stejných událostí do terminálu.
- Statistiky nahození a záběrů.
- Pět jazyků rozhraní: čeština, angličtina, němčina, španělština a francouzština.
- Nastavitelná klávesa pro nahození/zásek, automatické vypnutí relace a volitelné krátké pohyby proti odpojení.
- Ukládání nastavení a statistik lokálně do domovské složky uživatele.

## Kompatibilita

| Prostředí | Stav / poznámka |
|---|---|
| Bazzite KDE + Wayland + PipeWire | Primární cílové prostředí |
| Linux s PipeWire + KDE Wayland | Mělo by fungovat při splnění závislostí; nebylo ověřeno na všech distribucích |
| X11 | Podpora vstupu přes `xdotool`; zachytávání zvuku stále vyžaduje PipeWire |
| Windows | Tato verze není Windows `.exe` a není určena pro Windows |

### Důležité omezení KDE Wayland

Zvuk hry lze zachytávat i v době, kdy okno hry není aktivní. `ydotool` ale odesílá klávesy jako globální vstup do právě aktivního okna. **Při automatickém nahození nebo záseku proto musí být World of Warcraft v popředí.** Aplikace obsahuje bezpečnostní kontrolu fokusu a při přepnutí do okna Fish Listeneru automatizaci zastaví. Tato verze neumí bezpečně posílat klávesy přímo do neaktivního/skrytého okna hry.

## Požadavky

- Bazzite KDE nebo jiná distribuce Linuxu s PipeWire a WirePlumber.
- Python 3.
- Tkinter pro Python.
- PipeWire nástroje `pw-record` a `pw-dump`.
- NumPy (instalační skript jej nainstaluje do lokálního virtuálního prostředí `.venv`).
- KDE Wayland: `ydotool` a běžící služba `ydotoold` s přístupem k `/dev/uinput`.
- X11: `xdotool`.

## Instalace na Bazzite KDE

### 1. Rozbal projekt

Rozbal archiv projektu do složky, ve které jej chceš používat. Příklad:

```bash
mkdir -p ~/Applications
unzip FishListener-Linux-Bazzite.zip -d ~/Applications
cd ~/Applications/FishListener-Linux-Bazzite
```

Pokud ZIP obsahuje nadřazenou složku s jiným názvem, přejdi do složky, ve které leží `spustit.sh` a `app.py`.

### 2. Doinstaluj systémové závislosti

Na Bazzite lze chybějící Tkinter a ydotool doinstalovat přes `rpm-ostree`:

```bash
sudo rpm-ostree install python3-tkinter ydotool
```

Po instalaci systémových balíčků restartuj počítač:

```bash
systemctl reboot
```

Ověř, že jsou dostupné potřebné programy:

```bash
python3 -c "import tkinter; print('Tkinter OK')"
command -v pw-record
command -v pw-dump
command -v ydotool
command -v ydotoold
```

Pokud `pw-record` nebo `pw-dump` chybí, doinstaluj PipeWire command-line utilities dostupné pro svou verzi Bazzite.

### 3. Nastav službu ydotool pro uživatele

Na některých instalacích může mít výchozí socket ydotool oprávnění, která uživateli nedovolí připojení. Následující konfigurace nastaví socket `/tmp/.ydotool_socket` na UID/GID aktuálního uživatele `admin` (příkazy automaticky použijí UID/GID právě přihlášeného uživatele):

```bash
sudo mkdir -p /etc/systemd/system/ydotool.service.d

printf '[Service]\nExecStart=\nExecStart=/usr/bin/ydotoold --socket-path=/tmp/.ydotool_socket --socket-own=%s:%s\n' \
  "$(id -u)" "$(id -g)" | sudo tee /etc/systemd/system/ydotool.service.d/override.conf

sudo systemctl daemon-reload
sudo systemctl enable --now ydotool
```

Ověř službu a přístup k socketu:

```bash
systemctl is-active ydotool
systemctl is-enabled ydotool
YDOTOOL_SOCKET=/tmp/.ydotool_socket ydotool key 0
echo $?
```

Očekávaný výstup prvních dvou příkazů je `active` a `enabled`; poslední příkaz má vrátit `0`. `ydotool key 0` je ne-klávesový test spojení se službou.

### 4. Spusť aplikaci

```bash
chmod +x spustit.sh instalovat_spoustec.sh
./spustit.sh
```

Při prvním spuštění skript vytvoří lokální `.venv` a nainstaluje do ní NumPy. Proto je při prvním spuštění potřeba internetové připojení. Další spuštění už používají připravené lokální prostředí.

### 5. Volitelně přidej ikonu do nabídky KDE

```bash
./instalovat_spoustec.sh
```

Spouštěč se přidá do nabídky aplikací KDE.

## První spuštění a používání

1. Spusť World of Warcraft a ověř, že hra přehrává zvuk.
2. Spusť Fish Listener.
3. V Nastavení zkontroluj klávesu pro nahození/zásek. Výchozí klávesa je `F`.
4. Zvol interval opakovaného nahození při absenci záběru.
5. Klikni na **Spustit rybaření**.
6. Během odpočtu přepni do WoW a nech hru v popředí.
7. Rybaření zastav tlačítkem **Zastavit** v aplikaci.

### Opakované nahození a herní makro

Opakované nahození používá **stejnou klávesu** jako běžné nahození a zaseknutí. Pokud máš v herním addonu nebo makru na této klávese navázanou kombinaci (například použití návnady a Fishing), při opakovaném nahození se spustí znovu tato stejná klávesa/makro. Aplikace nepoužívá samostatnou klávesu pro předmět.

### Provozní log

Záložka **LOG** zobrazuje události aktuální relace. Zaškrtni **Vypisovat log také do terminálu**, pokud chceš stejné události sledovat i v terminálu, ze kterého byla aplikace spuštěna. V okně aplikace se zobrazuje maximálně posledních 500 událostí.

### Jazyky

Jazyk se mění v **Nastavení → Jazyk**. K dispozici jsou:

- Čeština
- English
- Deutsch
- Español
- Français

Po změně jazyka aplikaci restartuj, aby se změna plně projevila.

## Ukládání nastavení a statistik

Aplikace ukládá uživatelská data mimo složku projektu:

```text
~/.config/fish-listener-linux/settings.json
~/.config/fish-listener-linux/stats.json
```

Při aktualizaci projektu tak lze nahradit soubory aplikace, aniž by se běžně smazalo uživatelské nastavení a statistiky. Pro jistotu doporučujeme před aktualizací udělat zálohu této složky.

## Aktualizace

1. Ukonči Fish Listener.
2. Rozbal novou verzi do stejné projektové složky a povol přepsání souborů.
3. Zachovej skrytou složku `.venv`, pokud nechceš znovu připravovat Python prostředí.
4. Spusť znovu `./spustit.sh`.

Nastavení a statistiky v `~/.config/fish-listener-linux/` zůstávají oddělené od souborů aplikace.

## Řešení problémů

### `Permission denied` při spuštění `./spustit.sh`

```bash
chmod +x spustit.sh instalovat_spoustec.sh
./spustit.sh
```

### Aplikace hlásí chybějící Tkinter

```bash
sudo rpm-ostree install python3-tkinter
systemctl reboot
```

### Aplikace hlásí problém s ovládáním kláves

Ověř, zda běží služba `ydotool` a zda funguje test socketu popsaný výše. Pokud se objeví `Permission denied`, zkontroluj systemd override a oprávnění socketu `/tmp/.ydotool_socket`.

### Zvuk WoW nebyl nalezen

- Spusť WoW a přehraj zvuk (například herní zvukové efekty).
- Ověř, že běží PipeWire a WirePlumber.
- Ověř dostupnost `pw-record` a `pw-dump`.
- Zkontroluj, zda výstup hry není ztlumený nebo přesměrovaný do jiného nečekaného audio zařízení.

### Automatické klávesy se neodesílají do hry

Na KDE Wayland nech WoW v popředí. Tato verze neposílá klávesy do neaktivního okna hry.

## Struktura projektu

```text
FishListener-Linux-Bazzite/
├── app.py                 # Grafické rozhraní, nastavení, log a řízení relace
├── audio.py               # Zachytávání zvuku přes PipeWire
├── detector.py            # Analýza zvuku a porovnávání šablon
├── input_linux.py         # Odesílání kláves přes ydotool / xdotool
├── sequence.py            # Stavová logika rybářské sekvence
├── spustit.sh             # Vytvoření .venv, kontrola závislostí a spuštění
├── instalovat_spoustec.sh # Přidání spouštěče do KDE
├── requirements.txt       # Python závislosti
└── assets/
    ├── reference.json     # Zvukové referenční šablony
    ├── fish-header.png
    └── fish.ico
```

## Soukromí

Zachytávání a analýza zvuku probíhají lokálně na počítači. Aplikace nemá v tomto buildu uživatelský účet ani vlastní online synchronizaci. Při prvním spuštění se ale NumPy instaluje z Python Package Indexu do lokálního `.venv`.

## Licence a původ dat

**Tento build zatím nemá deklarovanou otevřenou licenci.** Nepřidávej automaticky licenci MIT, GPL ani jinou licenci, dokud nebude ověřeno, že máš právo ji udělit ke všem částem repozitáře.

Soubor `assets/reference.json` a grafické soubory `assets/fish-header.png` / `assets/fish.ico` pocházejí z archivu dodaného správcem projektu. Práva k jejich dalšímu veřejnému šíření nebyla v rámci tohoto README ověřena. Před zveřejněním veřejného repozitáře nebo veřejných release balíčků je potřeba vyřešit jejich licenci, získat svolení, nebo je nahradit vlastními či vhodně licencovanými soubory.

## English

Fish Listener for Linux is a compact desktop application intended primarily for Bazzite KDE with PipeWire. It captures the game's audio stream locally, compares audio features with reference templates, runs a cast/listen/hook/recast sequence, and provides a compact dashboard, activity log, optional terminal logging, statistics, automatic session timeout, and a five-language interface (Czech, English, German, Spanish, French).

**Wayland limitation:** audio capture can continue while the game is not focused, but `ydotool` sends keyboard input to the currently focused window. Keep the game in the foreground whenever an automatic cast or hook may occur. This build cannot safely target an inactive game window.

See the Czech sections above for installation, configuration, troubleshooting, and project details. The project currently has **no declared open-source license**. The redistribution rights for the included reference audio templates and artwork have not been independently verified; resolve those rights before publishing a public repository or release.
