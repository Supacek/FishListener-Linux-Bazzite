FISH LISTENER 2.5.8 — LINUX / BAZZITE
====================================

Samostatna nativni linuxova implementace funkcnich casti analyzovanych z
uzivatelem dodaneho FishListeneru 2.5.8. Nespousti puvodni Windows EXE
ani Wine. Neobsahuje prihlaseni, ucet, subscription, licencni kontrolu,
online overovani, licencni casovac ani automaticky updater.

CO JE PRENESENO Z ORIGINALU
---------------------------
- assets/reference.json je prevzat primo z dodaneho archivu (shodny SHA-256):
  1 848 pozitivnich a 1 215 negativnich zvukovych sablon.
- Format zvukoveho vzoru: 20 ms, 32 logaritmickych pasem, 8 navazujicich
  snimku pri 48 kHz.
- Porovnani proti pozitivnim i negativnim sablonam (cosine/dot-product);
  pouzita je puvodni vychozi uzivatelska citlivost 92 %.
- Puvodni kratke okno zvukoveho nastupu: median okolniho sumu z poslednich
  25 snimku, nasobek 3x, minimalni uroven 1e-5, attack okno 3 snimku,
  negativni odstup 0.015 a kratka blokace opakovane detekce.
- Sekvence nahodit -> cekat 2 s -> rozpoznat zvuk -> zaseknout po
  50-200 ms -> dalsi nahozeni po 1.1-1.5 s; fallback po 35 s.
- Anti-disconnect pohyb v intervalu 600 s (volitelny), statistiky, klavesa,
  automaticke vypnuti, okno vzdy navrchu.
- Bez posuvniku citlivosti a bez rucniho uceni zvuku. Detektor rovnou pouziva
  sablony z puvodni databaze.

INSTALACE / AKTUALIZACE ZE STARE SLOZKY BITECHO-LINUX
----------------------------------------------------
Doporuceny postup zachova existujici .venv a NumPy, ktere uz byly
nainstalovany pri testu predchozi aplikace:

1. Rozbal ZIP primo do ~/Downloads/BiteEcho-Linux a povol prepsani
   stejnojmennych souboru.
2. Otevri terminal a spust:

   cd ~/Downloads/BiteEcho-Linux
   ./spustit.sh

ZIP obsahuje soubory projektu v koreni archivu, ne v dalsi vnitrni slozce.
Skryta slozka .venv se neprepisuje.

POZADAVKY
---------
- Bazzite s KDE a bezicim PipeWire / WirePlumber.
- pw-dump a pw-record (PipeWire utilities).
- Python 3, Tkinter a NumPy. NumPy se instaluje pouze do .venv.
- KDE Wayland: ydotool a bezici ydotoold se pristupem k /dev/uinput.
  Na Fedore je doporuceno spustit sluzbu prikazem:

    sudo systemctl enable --now ydotool

  Pokud balicek neni nainstalovany:

    sudo rpm-ostree install ydotool

  Po instalaci pres rpm-ostree restartuj pocitac. Vrstveni balicku na
  Bazzite meni systemovy deployment a vyzaduje restart.
- X11: xdotool.

PRVNI SPUSTENI
--------------
1. Spust WoW a nech jej prehravat zvuk.
2. V Fish Listeneru klikni na SPUSTIT RYBAŘENÍ.
3. Do 4 sekund prepni do WoW. Hra musi zustat aktivnim oknem.
4. Zastaveni proved kliknutim na Fish Listener; po navratu do jeho okna
   se bezpecnostni pojistka automaticky zastavi.

OVLADANI KLAVES
---------------
Spoustec automaticky nastavi /tmp/.ydotool_socket, pokud je to aktivni
socket systemove sluzby. Neni proto nutne exportovat YDOTOOL_SOCKET rucne.

OPRAVA PIPEWIRE RAW ZVUKU
-------------------------
Novější PipeWire verze vyžadují při zápisu na stdout explicitní volbu
--raw. Spouštěč ji detekuje podle `pw-record --help`; na starších verzích,
které posílají raw data automaticky pro výstup `-`, zůstává původní režim.
Neplatné NaN/Inf vzorky se navíc bezpečně vyřadí, aby nerozbily RMS/FFT.

DULEZITE ROZDILY OPROTI WINDOWS VERZI
------------------------------------
- Puvodni archiv neobsahoval doprovodny WoW addon, ktery posila udalosti
  zacatku/konce nahozeni. Proto linuxova verze pouziva stejny 35s fallback,
  ktery original pouziva pri chybejicich notifikacich.
- Experimentalni event-model.json je v puvodnim archivu oznacen
  release_eligible=false; pilot mel 0 zachycenych zaberu z 5 dokoncenych
  nahozeni. Neni pouzit.
- Windows verze pouziva WASAPI process-loopback a umi smerovat klavesu do
  konkretniho neaktivniho okna hry. Linuxova verze zachytava konkretni
  PipeWire stream WoW. Na KDE Wayland ydotool posila klavesy globalne do
  prave aktivniho okna; WoW proto musi zustat v popredi. Pri navratu do
  okna Fish Listeneru se posilani klaves bezpecne zastavi.
- Funkcni moduly byly rekonstruovany z analyzy Python bytecode a puvodnich
  referencnich dat. Nejde o spusteni puvodniho EXE ani bitove identicky
  port vsech Windows-specific casti.

NASTAVENI A STATISTIKY
----------------------
~/.config/fish-listener-linux/settings.json
~/.config/fish-listener-linux/stats.json

Pridani ikony do nabidky KDE:
./instalovat_spoustec.sh

NOVE: PROVOZNI LOG A VYPIS DO TERMINALU
-------------------------------------
- V aplikaci je nova zalozka PROVOZNI LOG.
- Log zaznamenava spusteni, nalezeny zvukovy zdroj, zacatek poslechu,
  nahozovani, rozpoznany zaber, zasek, dalsi nahoz a chyby.
- V zalozce PROVOZNI LOG lze zaskrtnout "Vypisovat log take do terminalu".
  Zaznamy se pak zobrazuji soucasne v okne aplikace i ve spoustecim terminalu.
- Log v okne aplikace je dostupny vzdy; terminalovy vypis je standardne vypnuty.
- Predvolba terminaloveho vypisu se uklada do ~/.config/fish-listener-linux/settings.json.

BEH BEZ FOKUSU HRY
------------------
Zvuk WoW lze poslouchat i tehdy, kdyz okno hry neni prave aktivni. Na KDE
Wayland ale ydotool posila klavesy jako globalni vstup do prave aktivniho
okna. Proto musi byt WoW aktivni v okamziku nahozeni nebo zaseknuti. Pokud
prejdes do okna Fish Listeneru, bezpecnostni pojistka rybareni zastavi.
Tohle neni nastaveni aplikace, ale omezeni zpusobu globalniho vstupu na
Waylandu; bezpecne smerovani klaves do neaktivniho okna hry neni podporovano.


KOMPAKTNI VZHLED A OPAKOVANÉ NAHOZENÍ
------------------------------------
- Okno bylo zmenšeno na kompaktní rozměr 400 x 650 px.
- Přehled je rozdělen do kompaktních karet: stav, nahození, záběry, MATCH a zdroj zvuku.
- Přidán vizuální ukazatel MATCH; provozní log a volba výpisu do terminálu zůstávají.
- V přehledu lze nastavit opakované nahození při chybějícím záběru: 30, 35, 40, 45, 60, 75 nebo 90 sekund. Výchozí hodnota je 35 sekund.
- Po uplynutí intervalu bez rozpoznaného záběru aplikace přejde do krátkého čekání a pošle další nahození.
- Po rozpoznaném záběru se zachová původní sekvence: zaseknutí a následné nové nahození.
- Opakované nahození používá stejnou klávesu jako běžné nahození. Pokud je klávesa v uživatelově WoW addonu navázána na makro (např. návnada + Fishing), opakuje se toto makro. Není přidána žádná další samostatná klávesa pro použití itemu.
- Zvukový detektor, referenční databáze a ovladač kláves nebyly změněny.

JAZYKY
------
Rozhraní podporuje češtinu, angličtinu, němčinu, španělštinu a francouzštinu.
Jazyk lze změnit v Nastavení; změna se projeví po restartu aplikace.
