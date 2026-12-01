from __future__ import annotations

import json
import math
import os
from pathlib import Path
import queue
import random
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import numpy as np

from audio import PipeWireCapture, find_wow_audio_node
from detector import DEFAULT_THRESHOLD, Features, TemplateDetector, load_reference
from input_linux import InputController
from sequence import FishingSequence

APP_DIR = Path(__file__).resolve().parent
ASSETS = APP_DIR / "assets"
CONFIG_DIR = Path.home() / ".config" / "fish-listener-linux"
CONFIG_FILE = CONFIG_DIR / "settings.json"
STATS_FILE = CONFIG_DIR / "stats.json"

BG = "#101720"
PANEL = "#182330"
PANEL2 = "#223142"
GOLD = "#f0c36a"
GOLD_DARK = "#8a6a32"
TEXT = "#edf3f8"
MUTED = "#9aaabd"
GREEN = "#58d6a5"
RED = "#f07878"
LINE = "#2b3d50"

DURATIONS = {
    "Bez limitu": None,
    "10 minut": 600,
    "20 minut": 1200,
    "30 minut": 1800,
    "1 hodina": 3600,
    "2 hodiny": 7200,
    "3 hodiny": 10800,
    "5 hodin": 18000,
    "6 hodin": 21600,
    "10 hodin": 36000,
}

LANGUAGE_NAMES = {"cs": "Čeština", "en": "English", "de": "Deutsch", "es": "Español", "fr": "Français"}
LANGUAGE_CODES = {value: key for key, value in LANGUAGE_NAMES.items()}

# All user-facing application text lives here so the UI and event log stay in sync.
TEXTS = {
    "cs": {
        "tab_overview": "PŘEHLED", "tab_log": "LOG", "subtitle": "AUTOMATICKÉ RYBAŘENÍ",
        "state_system": "STAV SYSTÉMU", "local_listen": "LOKÁLNÍ POSLECH",
        "ready_state": "OFF · PŘIPRAVENO", "ready_detail": "Spusť WoW a potom rybaření. Zvuk hry se vybere automaticky.",
        "casts": "NAHOZENÍ", "session_bites": "ZÁBĚRY V RELACI", "total_bites": "CELKEM ZÁBĚRŮ",
        "detection": "ROZPOZNÁVÁNÍ ZÁBĚRU", "template": "VZOR 92 %", "sound_source": "ZVUKOVÝ ZDROJ",
        "source_auto": 'Zvuk WoW se vybere automaticky',
        "sound_not_found_log": 'Zvuk WoW nebyl nalezen: {error}',
        "start": "▶  SPUSTIT RYBAŘENÍ", "running": "RYBAŘENÍ BĚŽÍ", "stop": "■  ZASTAVIT",
        "retry": "BEZ ZÁBĚRU ZNOVU NAHODIT", "auto_off": "AUTOMATICKÉ VYPNUTÍ",
        "unlimited": "Bez limitu", "minutes10": "10 minut", "minutes20": "20 minut",
        "minutes30": "30 minut", "hour1": "1 hodina", "hours2": "2 hodiny",
        "hours3": "3 hodiny", "hours5": "5 hodin", "hours6": "6 hodin", "hours10": "10 hodin",
        "settings": "⚙ NASTAVENÍ", "key_footer": "Klávesa {key}", "log_title": "PROVOZNÍ LOG",
        "log_subtitle": "AKCE A UDÁLOSTI", "terminal_log": "Vypisovat log také do terminálu",
        "log_description": "Log se zobrazuje zde vždy. Zaškrtnutím se stejné události vypisují i do terminálu.",
        "log_limit": "Zobrazeno maximálně posledních 500 událostí.", "clear_log": "VYMAZAT LOG",
        "settings_title": "Nastavení · Fish Listener", "language": "Jazyk", "language_restart": "Změna jazyka se plně projeví po restartování Fish Listeneru.",
        "fishing_settings": "NASTAVENÍ RYBAŘENÍ", "fishing_key": "Klávesa pro nahození / zaseknutí",
        "macro_hint": "Při opakovaném nahození se použije stejná klávesa jako při běžném nahození. Pokud ji máš v addonu nastavenou jako makro (např. návnada + Fishing), spustí se znovu toto makro.",
        "anti_disconnect": "Krátký pohyb proti odpojení každých 10 minut", "stay_on_top": "Okno vždy navrchu",
        "wayland_warning": "Při rybaření nech WoW v popředí. Linux Wayland nepovoluje bezpečně posílat vstup do skrytého okna hry.",
        "invalid_key_title": "Neplatná klávesa",
        "invalid_key": "Použij podporovanou klávesu: písmeno A-Z, číslici 0-9, SPACE nebo F1-F12.",
        "cancel": "ZRUŠIT", "save": "ULOŽIT", "app_title": "Fish Listener",
        "start_request": 'Požadavek na spuštění rybaření.', "key_unavailable": 'Ovládání kláves není dostupné.',
        "key_error_title": 'Chybí ovládání kláves',
        "key_error": "Pro KDE Wayland nainstaluj ydotool a spusť službu ydotoold.\n\nNa X11 můžeš použít xdotool. Bez této součásti program nemůže posílat klávesy do hry.",
        "audio_missing": 'Zvuk WoW nebyl nalezen', "sound_found": "Nalezen zvukový zdroj hry: {label} (PipeWire ID {node_id}).",
        "stopped": 'Rybaření zastaveno uživatelem nebo bezpečnostní pojistkou.',
        "stop_status": 'OFF · Zastaveno', "stop_detail": 'Automatické nahazování i posílání kláves jsou vypnuté.',
        "countdown": 'Připraveno · 3 sekundy',
        "countdown_detail": 'Přepni se teď do WoW. První nahození proběhne za 4 sekundy. Nech hru v popředí.',
        "switch_wow": 'Poslech spuštěn. Přepni se do WoW; klávesy se posílají do aktivního okna.',
        "db_loaded": 'Databáze zvukových vzorů načtena. Detektor je připraven.',
        "retry_active": "Pojistka aktivní: pokud nebude rozpoznán záběr, nové nahození po {seconds} s.",
        "capture_running": 'Zachytávání zvuku WoW běží.',
        "switch_status": 'Přepni se do WoW', "capture_detail": "Zvuk hry už poslouchám. První nahození začne za 4 sekundy: {label}",
        "action_cast": "NAHOZENÍ", "action_hook": "ZÁSEK", "action_jump": "SKOK proti odpojení",
        "action_forward": "POHYB VPŘED", "action_back": "POHYB VZAD",
        "action_log": "Akce: {action}.", "waiting_bite": 'Naslouchám zvuku hry; čekám na záběr.',
        "listening": 'Naslouchám', "listening_detail": 'Čekám na zvuk záběru. Po rozpoznání automaticky zaseknu.',
        "bite_detected": "ZÁBĚR ROZPOZNÁN · MATCH {score:.1f} %. Připravuji zaseknutí.",
        "bite_status": 'Záběr rozpoznán', "hook_pending": 'Připravuji zaseknutí…',
        "hook_sent": 'Zásek odeslán. Připravuji nové nahození.',
        "retry_log": "Bez rozpoznaného záběru po {seconds:g} s. Opakuji nahození.",
        "recast_status": 'Zaseknuto · nahazuji znovu', "retry_status": 'Bez záběru · opakuji nahození',
        "next_cast_detail": 'Další pokus o nahození proběhne automaticky.',
        "movement_status": 'Pohyb proti odpojení', "movement_detail": 'Krátký pohyb pro udržení aktivity ve hře.',
        "time_limit": 'Dosažen nastavený časový limit rybaření.', "time_done": 'Limit dokončen',
        "time_done_detail": 'Čas automatického rybaření vypršel.', "worker_error": "Chyba při poslechu nebo ovládání: {error}",
        "error_title": "Fish Listener", "time_off": 'OFF · Čas dokončen',
        "time_off_detail": 'Automatické vypnutí proběhlo podle nastaveného limitu.',
        "focus_warning": 'Aplikace má stále fokus; automatika se bezpečně zastavuje.',
        "focus_status": 'OFF · Přepni se do WoW',
        "focus_detail": 'Rybaření se nespustilo, protože Fish Listener měl stále fokus. Klikni Start a do 3 sekund přepni do hry.',
        "recast_change": "Čas pro nové nahození bez rozpoznaného záběru: {seconds} s (nastavení se použije při příštím spuštění).",
        "terminal_on": "Výpis událostí do terminálu zapnut.", "terminal_off": "Výpis událostí do terminálu vypnut.",
        "log_cleared": 'Zobrazený log byl vymazán.',
        "saved_next_cast": 'Naslouchám', "saved_next_cast_detail": "Nastavení se uloží pro další nahození.",
        "startup_log": "Aplikace spuštěna. Připraveno k rybaření.",
        "pipewire_error": "PipeWire přerušil zvukový stream WoW.",
        "missing_reference": "Chybí assets/reference.json. Rozbal kompletní ZIP.",
    },
    "en": {
        "tab_overview": "OVERVIEW", "tab_log": "LOG", "subtitle": "AUTOMATIC FISHING",
        "state_system": "SYSTEM STATUS", "local_listen": "LOCAL LISTENING",
        "ready_state": "OFF · READY", "ready_detail": "Start WoW, then start fishing. Game audio is selected automatically.",
        "casts": "CASTS", "session_bites": "SESSION BITES", "total_bites": "TOTAL BITES",
        "detection": "BITE DETECTION", "template": "TEMPLATE 92 %", "sound_source": "AUDIO SOURCE",
        "source_auto": 'WoW audio is selected automatically',
        "sound_not_found_log": 'WoW audio was not found: {error}',
        "start": "▶  START FISHING", "running": "FISHING RUNNING", "stop": "■  STOP",
        "retry": "RECAST IF NO BITE", "auto_off": "AUTO SHUTDOWN",
        "unlimited": "No limit", "minutes10": "10 minutes", "minutes20": "20 minutes",
        "minutes30": "30 minutes", "hour1": "1 hour", "hours2": "2 hours",
        "hours3": "3 hours", "hours5": "5 hours", "hours6": "6 hours", "hours10": "10 hours",
        "settings": "⚙ SETTINGS", "key_footer": "Key {key}", "log_title": "ACTIVITY LOG",
        "log_subtitle": "ACTIONS AND EVENTS", "terminal_log": "Also print log to terminal",
        "log_description": "The log is always shown here. Enable this option to print the same events in the terminal.",
        "log_limit": "Showing up to the latest 500 events.", "clear_log": "CLEAR LOG",
        "settings_title": "Settings · Fish Listener", "language": "Language", "language_restart": "Restart Fish Listener for the language change to take full effect.",
        "fishing_settings": "FISHING SETTINGS", "fishing_key": "Cast / hook key",
        "macro_hint": "The same key is used for automatic recasts. If your addon uses it for a macro (for example bait + Fishing), that macro will run again.",
        "anti_disconnect": "Small anti-disconnect movement every 10 minutes", "stay_on_top": "Always on top",
        "wayland_warning": "Keep WoW in the foreground while fishing. Linux Wayland cannot safely send input to a hidden game window.",
        "invalid_key_title": "Invalid key",
        "invalid_key": "Use a supported key: letter A-Z, digit 0-9, SPACE or F1-F12.",
        "cancel": "CANCEL", "save": "SAVE", "app_title": "Fish Listener",
        "start_request": "Fishing start requested.", "key_unavailable": "Keyboard control is unavailable.",
        "key_error_title": "Keyboard control unavailable",
        "key_error": "On KDE Wayland, install ydotool and start the ydotoold service.\n\nOn X11, you can use xdotool. Without this component, the app cannot send keys to the game.",
        "audio_missing": "WoW audio source not found", "sound_found": "Found game audio source: {label} (PipeWire ID {node_id}).",
        "stopped": "Fishing stopped by the user or safety guard.",
        "stop_status": "OFF · Stopped", "stop_detail": "Automatic casting and key sending are disabled.",
        "countdown": "Ready · 3 seconds",
        "countdown_detail": "Switch to WoW now. The first cast starts in 4 seconds. Keep the game in the foreground.",
        "switch_wow": "Listening started. Switch to WoW; keys are sent to the active window.",
        "db_loaded": "Audio reference database loaded. Detector is ready.",
        "retry_active": "Retry guard active: if no bite is detected, recast after {seconds} s.",
        "capture_running": "Capturing WoW audio.",
        "switch_status": "Switch to WoW", "capture_detail": "Game audio is being monitored. First cast in 4 seconds: {label}",
        "action_cast": "CAST", "action_hook": "HOOK", "action_jump": "ANTI-DISCONNECT JUMP",
        "action_forward": "MOVE FORWARD", "action_back": "MOVE BACK",
        "action_log": "Action: {action}.", "waiting_bite": "Listening to game audio; waiting for a bite.",
        "listening": "Listening", "listening_detail": "Waiting for the bite sound. Will hook automatically when detected.",
        "bite_detected": "BITE DETECTED · MATCH {score:.1f} %. Preparing hook.",
        "bite_status": "Bite detected", "hook_pending": "Preparing hook…",
        "hook_sent": "Hook sent. Preparing to recast.",
        "retry_log": "No bite detected after {seconds:g} s. Recasting.",
        "recast_status": "Hooked · recasting", "retry_status": "No bite · recasting",
        "next_cast_detail": "The next cast attempt will run automatically.",
        "movement_status": "Anti-disconnect movement", "movement_detail": "Short movement to keep the character active.",
        "time_limit": "The configured fishing time limit has been reached.", "time_done": "Limit reached",
        "time_done_detail": "The automatic fishing time has expired.", "worker_error": "Listening or control error: {error}",
        "error_title": "Fish Listener", "time_off": "OFF · Time complete",
        "time_off_detail": "Automatic shutdown completed at the configured time limit.",
        "focus_warning": "The app still has focus; automation is stopping for safety.",
        "focus_status": "OFF · Switch to WoW",
        "focus_detail": "Fishing did not start because Fish Listener still had focus. Click Start and switch to the game within 3 seconds.",
        "recast_change": "No-bite recast timeout: {seconds} s (applies next time you start).",
        "terminal_on": "Terminal event logging enabled.", "terminal_off": "Terminal event logging disabled.",
        "log_cleared": "Visible log cleared.",
        "saved_next_cast": "Listening", "saved_next_cast_detail": "Settings will be applied to the next cast.",
        "startup_log": "Application started. Ready to fish.",
        "pipewire_error": 'PipeWire interrupted the WoW audio stream.',
        "missing_reference": 'Missing assets/reference.json. Extract the complete ZIP.',
    },
    "de": {
        "tab_overview": "ÜBERSICHT", "tab_log": "PROTOKOLL", "subtitle": "AUTOMATISCHES ANGELN",
        "state_system": "SYSTEMSTATUS", "local_listen": "LOKALES ABHÖREN",
        "ready_state": "AUS · BEREIT", "ready_detail": "Starte WoW und anschließend das Angeln. Der Spielton wird automatisch gewählt.",
        "casts": "WÜRFE", "session_bites": "BISSE IN SITZUNG", "total_bites": "BISSE GESAMT",
        "detection": "BISSERKENNUNG", "template": "VORLAGE 92 %", "sound_source": "AUDIOQUELLE",
        "source_auto": 'WoW-Audio wird automatisch ausgewählt',
        "sound_not_found_log": 'WoW-Audio wurde nicht gefunden: {error}',
        "start": "▶  ANGELN STARTEN", "running": "ANGELN LÄUFT", "stop": "■  STOPP",
        "retry": "OHNE BISS ERNEUT AUSWERFEN", "auto_off": "AUTOMATISCHES ABSCHALTEN",
        "unlimited": "Ohne Limit", "minutes10": "10 Minuten", "minutes20": "20 Minuten",
        "minutes30": "30 Minuten", "hour1": "1 Stunde", "hours2": "2 Stunden",
        "hours3": "3 Stunden", "hours5": "5 Stunden", "hours6": "6 Stunden", "hours10": "10 Stunden",
        "settings": "⚙ EINSTELLUNGEN", "key_footer": "Taste {key}", "log_title": "AKTIVITÄTSPROTOKOLL",
        "log_subtitle": "AKTIONEN UND EREIGNISSE", "terminal_log": "Protokoll auch im Terminal ausgeben",
        "log_description": "Das Protokoll wird immer hier angezeigt. Aktivieren, um dieselben Ereignisse auch im Terminal auszugeben.",
        "log_limit": "Es werden höchstens die letzten 500 Ereignisse angezeigt.", "clear_log": "PROTOKOLL LÖSCHEN",
        "settings_title": "Einstellungen · Fish Listener", "language": "Sprache", "language_restart": "Starte Fish Listener neu, damit die Sprachänderung vollständig übernommen wird.",
        "fishing_settings": "ANGEL-EINSTELLUNGEN", "fishing_key": "Taste für Auswurf / Anhieb",
        "macro_hint": "Für erneutes Auswerfen wird dieselbe Taste wie beim normalen Auswerfen verwendet. Wenn dein Addon damit ein Makro ausführt (z. B. Köder + Fishing), wird dieses Makro erneut gestartet.",
        "anti_disconnect": "Alle 10 Minuten eine kurze Bewegung gegen Trennung", "stay_on_top": "Immer im Vordergrund",
        "wayland_warning": "Lass WoW beim Angeln im Vordergrund. Linux Wayland kann Eingaben nicht sicher an ein verborgenes Spielfenster senden.",
        "invalid_key_title": "Ungültige Taste", "invalid_key": "Verwende eine unterstützte Taste: Buchstabe A-Z, Ziffer 0-9, LEERTASTE oder F1-F12.",
        "cancel": "ABBRECHEN", "save": "SPEICHERN", "app_title": "Fish Listener",
        "start_request": "Start des Angelns angefordert.", "key_unavailable": "Tastatursteuerung ist nicht verfügbar.",
        "key_error_title": "Tastatursteuerung nicht verfügbar",
        "key_error": "Installiere unter KDE Wayland ydotool und starte den Dienst ydotoold.\n\nUnter X11 kannst du xdotool verwenden. Ohne diese Komponente kann die App keine Tasten an das Spiel senden.",
        "audio_missing": "WoW-Audioquelle nicht gefunden", "sound_found": "Spiel-Audioquelle gefunden: {label} (PipeWire-ID {node_id}).",
        "stopped": "Angeln vom Benutzer oder durch die Sicherheitsfunktion gestoppt.",
        "stop_status": "AUS · Gestoppt", "stop_detail": "Automatisches Auswerfen und Senden von Tasten sind deaktiviert.",
        "countdown": "Bereit · 3 Sekunden", "countdown_detail": "Wechsle jetzt zu WoW. Der erste Wurf beginnt in 4 Sekunden. Lass das Spiel im Vordergrund.",
        "switch_wow": "Mithören gestartet. Wechsle zu WoW; Tasten werden an das aktive Fenster gesendet.",
        "db_loaded": "Audio-Referenzdatenbank geladen. Erkennung ist bereit.",
        "retry_active": "Wiederholschutz aktiv: Ohne erkannten Biss wird nach {seconds} s erneut ausgeworfen.",
        "capture_running": "WoW-Audio wird aufgenommen.", "switch_status": "Zu WoW wechseln",
        "capture_detail": "Spielton wird überwacht. Erster Wurf in 4 Sekunden: {label}",
        "action_cast": "AUSWURF", "action_hook": "ANHIEB", "action_jump": "SPRUNG GEGEN TRENNUNG",
        "action_forward": "VORWÄRTS BEWEGEN", "action_back": "RÜCKWÄRTS BEWEGEN",
        "action_log": "Aktion: {action}.", "waiting_bite": "Spielton wird abgehört; warte auf einen Biss.",
        "listening": "Höre zu", "listening_detail": "Warte auf das Bissgeräusch. Bei Erkennung erfolgt automatisch der Anhieb.",
        "bite_detected": "BISS ERKANNT · MATCH {score:.1f} %. Anhieb wird vorbereitet.",
        "bite_status": "Biss erkannt", "hook_pending": "Anhieb wird vorbereitet…",
        "hook_sent": "Anhieb gesendet. Neuer Auswurf wird vorbereitet.",
        "retry_log": "Nach {seconds:g} s kein Biss erkannt. Erneuter Auswurf.",
        "recast_status": "Angehakt · erneuter Auswurf", "retry_status": "Kein Biss · erneuter Auswurf",
        "next_cast_detail": "Der nächste Auswurf wird automatisch versucht.",
        "movement_status": "Bewegung gegen Trennung", "movement_detail": "Kurze Bewegung, um den Charakter aktiv zu halten.",
        "time_limit": "Das eingestellte Angelzeitlimit wurde erreicht.", "time_done": "Limit erreicht",
        "time_done_detail": "Die automatische Angelzeit ist abgelaufen.", "worker_error": "Fehler beim Abhören oder Steuern: {error}",
        "error_title": "Fish Listener", "time_off": "AUS · Zeit beendet",
        "time_off_detail": "Automatische Abschaltung gemäß eingestelltem Zeitlimit.",
        "focus_warning": "Die App hat weiterhin den Fokus; Automatik wird sicher gestoppt.",
        "focus_status": "AUS · Zu WoW wechseln",
        "focus_detail": "Angeln startete nicht, da Fish Listener noch den Fokus hatte. Klicke auf Start und wechsle innerhalb von 3 Sekunden zum Spiel.",
        "recast_change": "Zeit bis zum erneuten Auswurf ohne erkannten Biss: {seconds} s (gilt ab dem nächsten Start).",
        "terminal_on": "Protokollausgabe im Terminal aktiviert.", "terminal_off": "Protokollausgabe im Terminal deaktiviert.",
        "log_cleared": "Sichtbares Protokoll gelöscht.", "saved_next_cast": "Höre zu",
        "saved_next_cast_detail": "Einstellungen werden beim nächsten Auswurf angewendet.", "startup_log": "Anwendung gestartet. Bereit zum Angeln.",
        "pipewire_error": 'PipeWire hat den WoW-Audiostream unterbrochen.',
        "missing_reference": 'assets/reference.json fehlt. Entpacke das vollständige ZIP.',
    },
    "es": {
        "tab_overview": "RESUMEN", "tab_log": "REGISTRO", "subtitle": "PESCA AUTOMÁTICA",
        "state_system": "ESTADO DEL SISTEMA", "local_listen": "ESCUCHA LOCAL",
        "ready_state": "OFF · LISTO", "ready_detail": "Inicia WoW y después la pesca. El audio del juego se selecciona automáticamente.",
        "casts": "LANZAMIENTOS", "session_bites": "PICADAS DE LA SESIÓN", "total_bites": "PICADAS TOTALES",
        "detection": "DETECCIÓN DE PICADAS", "template": "PATRÓN 92 %", "sound_source": "FUENTE DE AUDIO",
        "source_auto": 'El audio de WoW se selecciona automáticamente',
        "sound_not_found_log": 'No se encontró el audio de WoW: {error}',
        "start": "▶  INICIAR PESCA", "running": "PESCA EN CURSO", "stop": "■  DETENER",
        "retry": "RELANZAR SI NO HAY PICADA", "auto_off": "APAGADO AUTOMÁTICO",
        "unlimited": "Sin límite", "minutes10": "10 minutos", "minutes20": "20 minutos",
        "minutes30": "30 minutos", "hour1": "1 hora", "hours2": "2 horas",
        "hours3": "3 horas", "hours5": "5 horas", "hours6": "6 horas", "hours10": "10 horas",
        "settings": "⚙ AJUSTES", "key_footer": "Tecla {key}", "log_title": "REGISTRO DE ACTIVIDAD",
        "log_subtitle": "ACCIONES Y EVENTOS", "terminal_log": "Mostrar también el registro en la terminal",
        "log_description": "El registro siempre se muestra aquí. Activa esta opción para imprimir los mismos eventos en la terminal.",
        "log_limit": "Se muestran como máximo los últimos 500 eventos.", "clear_log": "BORRAR REGISTRO",
        "settings_title": "Ajustes · Fish Listener", "language": "Idioma", "language_restart": "Reinicia Fish Listener para aplicar completamente el cambio de idioma.",
        "fishing_settings": "AJUSTES DE PESCA", "fishing_key": "Tecla para lanzar / clavar",
        "macro_hint": "Los relanzamientos usan la misma tecla que el lanzamiento normal. Si tu addon la usa para una macro (por ejemplo, cebo + Fishing), esa macro volverá a ejecutarse.",
        "anti_disconnect": "Pequeño movimiento para evitar desconexión cada 10 minutos", "stay_on_top": "Siempre visible",
        "wayland_warning": "Mantén WoW en primer plano mientras pescas. Linux Wayland no permite enviar entradas de forma segura a una ventana de juego oculta.",
        "invalid_key_title": "Tecla no válida", "invalid_key": "Usa una tecla compatible: letra A-Z, número 0-9, SPACE o F1-F12.",
        "cancel": "CANCELAR", "save": "GUARDAR", "app_title": "Fish Listener",
        "start_request": "Solicitud de inicio de pesca.", "key_unavailable": "El control del teclado no está disponible.",
        "key_error_title": "Control del teclado no disponible",
        "key_error": "En KDE Wayland, instala ydotool e inicia el servicio ydotoold.\n\nEn X11 puedes usar xdotool. Sin este componente, la aplicación no puede enviar teclas al juego.",
        "audio_missing": "No se encontró el audio de WoW", "sound_found": "Fuente de audio del juego encontrada: {label} (ID de PipeWire {node_id}).",
        "stopped": "Pesca detenida por el usuario o por la protección de seguridad.",
        "stop_status": "OFF · Detenido", "stop_detail": "El lanzamiento automático y el envío de teclas están desactivados.",
        "countdown": "Preparado · 3 segundos", "countdown_detail": "Cambia a WoW ahora. El primer lanzamiento comienza en 4 segundos. Mantén el juego en primer plano.",
        "switch_wow": "Escucha iniciada. Cambia a WoW; las teclas se envían a la ventana activa.",
        "db_loaded": "Base de datos de sonidos cargada. El detector está listo.",
        "retry_active": "Protección activa: si no se detecta una picada, se volverá a lanzar tras {seconds} s.",
        "capture_running": "Capturando el audio de WoW.", "switch_status": "Cambiar a WoW",
        "capture_detail": "Se está escuchando el audio del juego. Primer lanzamiento en 4 segundos: {label}",
        "action_cast": "LANZAMIENTO", "action_hook": "CLAVADA", "action_jump": "SALTO ANTI-DESCONEXIÓN",
        "action_forward": "AVANZAR", "action_back": "RETROCEDER", "action_log": "Acción: {action}.",
        "waiting_bite": "Escuchando el audio del juego; esperando una picada.",
        "listening": "Escuchando", "listening_detail": "Esperando el sonido de picada. Se clavará automáticamente al detectarlo.",
        "bite_detected": "PICADA DETECTADA · MATCH {score:.1f} %. Preparando la clavada.",
        "bite_status": "Picada detectada", "hook_pending": "Preparando la clavada…",
        "hook_sent": "Clavada enviada. Preparando otro lanzamiento.",
        "retry_log": "No se detectó una picada tras {seconds:g} s. Volviendo a lanzar.",
        "recast_status": "Clavada · relanzando", "retry_status": "Sin picada · relanzando",
        "next_cast_detail": "El siguiente intento de lanzamiento se realizará automáticamente.",
        "movement_status": "Movimiento anti-desconexión", "movement_detail": "Movimiento corto para mantener activo al personaje.",
        "time_limit": "Se alcanzó el límite de tiempo de pesca configurado.", "time_done": "Límite alcanzado",
        "time_done_detail": "El tiempo de pesca automática ha terminado.", "worker_error": "Error de escucha o control: {error}",
        "error_title": "Fish Listener", "time_off": "OFF · Tiempo completado",
        "time_off_detail": "El apagado automático se completó según el límite configurado.",
        "focus_warning": "La aplicación todavía tiene el foco; la automatización se detendrá por seguridad.",
        "focus_status": "OFF · Cambia a WoW",
        "focus_detail": "La pesca no comenzó porque Fish Listener todavía tenía el foco. Pulsa Iniciar y cambia al juego en 3 segundos.",
        "recast_change": "Tiempo para relanzar sin picada detectada: {seconds} s (se aplica en el próximo inicio).",
        "terminal_on": "Registro en la terminal activado.", "terminal_off": "Registro en la terminal desactivado.",
        "log_cleared": "Registro visible borrado.", "saved_next_cast": "Escuchando",
        "saved_next_cast_detail": "Los ajustes se aplicarán al siguiente lanzamiento.", "startup_log": "Aplicación iniciada. Lista para pescar.",
        "pipewire_error": 'PipeWire interrumpió la transmisión de audio de WoW.',
        "missing_reference": 'Falta assets/reference.json. Extrae el ZIP completo.',
    },
    "fr": {
        "tab_overview": "APERÇU", "tab_log": "JOURNAL", "subtitle": "PÊCHE AUTOMATIQUE",
        "state_system": "ÉTAT DU SYSTÈME", "local_listen": "ÉCOUTE LOCALE",
        "ready_state": "ARRÊT · PRÊT", "ready_detail": "Lance WoW puis démarre la pêche. Le son du jeu est sélectionné automatiquement.",
        "casts": "LANCERS", "session_bites": "TOUCHES DE LA SESSION", "total_bites": "TOUCHES AU TOTAL",
        "detection": "DÉTECTION DES TOUCHES", "template": "MODÈLE 92 %", "sound_source": "SOURCE AUDIO",
        "source_auto": 'Le son de WoW est sélectionné automatiquement',
        "sound_not_found_log": 'Le son de WoW est introuvable : {error}',
        "start": "▶  DÉMARRER LA PÊCHE", "running": "PÊCHE EN COURS", "stop": "■  ARRÊTER",
        "retry": "RELANCER SANS TOUCHE", "auto_off": "ARRÊT AUTOMATIQUE",
        "unlimited": "Sans limite", "minutes10": "10 minutes", "minutes20": "20 minutes",
        "minutes30": "30 minutes", "hour1": "1 heure", "hours2": "2 heures",
        "hours3": "3 heures", "hours5": "5 heures", "hours6": "6 heures", "hours10": "10 heures",
        "settings": "⚙ PARAMÈTRES", "key_footer": "Touche {key}", "log_title": "JOURNAL D’ACTIVITÉ",
        "log_subtitle": "ACTIONS ET ÉVÉNEMENTS", "terminal_log": "Afficher également le journal dans le terminal",
        "log_description": "Le journal s’affiche toujours ici. Activez cette option pour afficher les mêmes événements dans le terminal.",
        "log_limit": "Les 500 derniers événements au maximum sont affichés.", "clear_log": "EFFACER LE JOURNAL",
        "settings_title": "Paramètres · Fish Listener", "language": "Langue", "language_restart": "Redémarrez Fish Listener pour appliquer complètement le changement de langue.",
        "fishing_settings": "PARAMÈTRES DE PÊCHE", "fishing_key": "Touche pour lancer / ferrer",
        "macro_hint": "Les relances utilisent la même touche que le lancer normal. Si votre addon l’utilise pour une macro (par exemple appât + Fishing), cette macro sera relancée.",
        "anti_disconnect": "Petit déplacement anti-déconnexion toutes les 10 minutes", "stay_on_top": "Toujours au premier plan",
        "wayland_warning": "Gardez WoW au premier plan pendant la pêche. Linux Wayland ne permet pas d’envoyer des entrées en toute sécurité à une fenêtre de jeu masquée.",
        "invalid_key_title": "Touche non valide", "invalid_key": "Utilisez une touche prise en charge : lettre A-Z, chiffre 0-9, SPACE ou F1-F12.",
        "cancel": "ANNULER", "save": "ENREGISTRER", "app_title": "Fish Listener",
        "start_request": "Demande de démarrage de la pêche.", "key_unavailable": "Le contrôle du clavier est indisponible.",
        "key_error_title": "Contrôle du clavier indisponible",
        "key_error": "Sous KDE Wayland, installez ydotool et démarrez le service ydotoold.\n\nSous X11, vous pouvez utiliser xdotool. Sans ce composant, l’application ne peut pas envoyer de touches au jeu.",
        "audio_missing": "Source audio WoW introuvable", "sound_found": "Source audio du jeu trouvée : {label} (ID PipeWire {node_id}).",
        "stopped": "Pêche arrêtée par l’utilisateur ou par la protection de sécurité.",
        "stop_status": "ARRÊT · Arrêté", "stop_detail": "Le lancer automatique et l’envoi de touches sont désactivés.",
        "countdown": "Prêt · 3 secondes", "countdown_detail": "Passez à WoW maintenant. Le premier lancer commence dans 4 secondes. Gardez le jeu au premier plan.",
        "switch_wow": "Écoute démarrée. Passez à WoW ; les touches sont envoyées à la fenêtre active.",
        "db_loaded": "Base de références audio chargée. Le détecteur est prêt.",
        "retry_active": "Protection active : si aucune touche n’est détectée, nouveau lancer après {seconds} s.",
        "capture_running": "Capture du son de WoW en cours.", "switch_status": "Passer à WoW",
        "capture_detail": "Le son du jeu est surveillé. Premier lancer dans 4 secondes : {label}",
        "action_cast": "LANCER", "action_hook": "FERRER", "action_jump": "SAUT ANTI-DÉCONNEXION",
        "action_forward": "AVANCER", "action_back": "RECULER", "action_log": "Action : {action}.",
        "waiting_bite": "Écoute du son du jeu ; en attente d’une touche.",
        "listening": "Écoute", "listening_detail": "En attente du son d’une touche. Ferrage automatique lors de la détection.",
        "bite_detected": "TOUCHE DÉTECTÉE · MATCH {score:.1f} %. Préparation du ferrage.",
        "bite_status": "Touche détectée", "hook_pending": "Préparation du ferrage…",
        "hook_sent": "Ferrage envoyé. Préparation d’un nouveau lancer.",
        "retry_log": "Aucune touche détectée après {seconds:g} s. Nouveau lancer.",
        "recast_status": "Ferré · nouveau lancer", "retry_status": "Aucune touche · nouveau lancer",
        "next_cast_detail": "La prochaine tentative de lancer sera automatique.",
        "movement_status": "Mouvement anti-déconnexion", "movement_detail": "Court déplacement pour garder le personnage actif.",
        "time_limit": "La limite de temps de pêche configurée est atteinte.", "time_done": "Limite atteinte",
        "time_done_detail": "La durée de pêche automatique est terminée.", "worker_error": "Erreur d’écoute ou de contrôle : {error}",
        "error_title": "Fish Listener", "time_off": "ARRÊT · Temps écoulé",
        "time_off_detail": "L’arrêt automatique a été effectué selon la limite configurée.",
        "focus_warning": "L’application a toujours le focus ; l’automatisation s’arrête par sécurité.",
        "focus_status": "ARRÊT · Passez à WoW",
        "focus_detail": "La pêche n’a pas démarré car Fish Listener avait toujours le focus. Cliquez sur Démarrer puis passez au jeu dans les 3 secondes.",
        "recast_change": "Délai avant nouveau lancer sans touche détectée : {seconds} s (appliqué au prochain démarrage).",
        "terminal_on": "Journalisation dans le terminal activée.", "terminal_off": "Journalisation dans le terminal désactivée.",
        "log_cleared": "Journal visible effacé.", "saved_next_cast": "Écoute",
        "saved_next_cast_detail": "Les paramètres seront appliqués au prochain lancer.", "startup_log": "Application démarrée. Prête à pêcher.",
        "pipewire_error": 'PipeWire a interrompu le flux audio de WoW.',
        "missing_reference": 'assets/reference.json est manquant. Extrayez le ZIP complet.',
    },
}

DURATION_KEYS = ["unlimited", "minutes10", "minutes20", "minutes30", "hour1", "hours2", "hours3", "hours5", "hours6", "hours10"]
DURATION_SECONDS = [None, 600, 1200, 1800, 3600, 7200, 10800, 18000, 21600, 36000]


def read_json(path: Path, default: dict) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else default.copy()
    except (OSError, ValueError, TypeError):
        return default.copy()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def format_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, sec = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{sec:02d}"


class FishListenerApp:
    def tr(self, text_key: str, **kwargs) -> str:
        language = getattr(self, "active_language", "cs")
        dictionary = TEXTS.get(language, TEXTS["cs"])
        text = dictionary.get(text_key, TEXTS["cs"].get(text_key, text_key))
        return text.format(**kwargs) if kwargs else text

    def _duration_labels(self) -> list[str]:
        return [self.tr(key) for key in DURATION_KEYS]

    def _duration_seconds(self, label: str) -> int | None:
        labels = self._duration_labels()
        try:
            return DURATION_SECONDS[labels.index(label)]
        except (ValueError, IndexError):
            return None

    def _selected_duration_label(self, seconds) -> str:
        try:
            index = DURATION_SECONDS.index(seconds)
        except ValueError:
            index = 0
        return self.tr(DURATION_KEYS[index])

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Fish Listener · Bazzite")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.root.geometry("400x650")
        self.root.minsize(400, 650)
        try:
            self.root.iconbitmap(str(ASSETS / "fish.ico"))
        except Exception:
            pass

        self.settings = read_json(CONFIG_FILE, {
            "key": "F", "anti_disconnect": False, "stay_on_top": True,
            "auto_off": "Bez limitu", "terminal_logging": False,
            "recast_timeout": 35, "language": "cs",
        })
        if self.settings.get("language") not in LANGUAGE_NAMES:
            self.settings["language"] = "cs"
        self.active_language = self.settings.get("language", "cs")
        self.stats = read_json(STATS_FILE, {"total_hooks": 0, "total_casts": 0})
        self.input = InputController()
        self.messages: queue.Queue[tuple[str, object]] = queue.Queue()
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.capture: PipeWireCapture | None = None
        self.running = False
        self.started_at = 0.0
        self.deadline = 0.0
        self.session_hooks = 0
        self.session_casts = 0
        self.current_node_name = self.tr("source_auto")
        self.last_score = 0.0
        self.last_negative = 0.0
        self._focus_guard_active = False

        self.status_var = tk.StringVar(value=self.tr("ready_state"))
        self.detail_var = tk.StringVar(value=self.tr("ready_detail"))
        self.node_var = tk.StringVar(value=self.current_node_name)
        self.metrics_var = tk.StringVar(value="MATCH --%")
        self.session_var = tk.StringVar(value="0")
        self.casts_var = tk.StringVar(value="0")
        self.total_var = tk.StringVar(value=str(self.stats.get("total_hooks", 0)))
        saved_duration = self.settings.get("auto_off_seconds", "__legacy__")
        if saved_duration == "__legacy__":
            saved_duration = DURATIONS.get(self.settings.get("auto_off", "Bez limitu"), None)
        self.settings.setdefault("auto_off_seconds", saved_duration)
        self.timer_var = tk.StringVar(value=self._selected_duration_label(saved_duration))
        try:
            recast = max(30, min(90, int(self.settings.get("recast_timeout", 35) or 35)))
        except (TypeError, ValueError):
            recast = 35
        if recast not in (30, 35, 40, 45, 60, 75, 90):
            recast = 35
        self.recast_var = tk.StringVar(value=f"{recast} s")
        self.key_var = tk.StringVar(value=str(self.settings.get("key", "F")))
        self.anti_var = tk.BooleanVar(value=bool(self.settings.get("anti_disconnect", False)))
        self.top_var = tk.BooleanVar(value=bool(self.settings.get("stay_on_top", True)))
        self.terminal_log_var = tk.BooleanVar(value=bool(self.settings.get("terminal_logging", False)))

        self._build_ui()
        self.root.attributes("-topmost", self.top_var.get())
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<FocusIn>", self._on_focus_in)
        self.root.after(100, self._poll_messages)
        self.root.after(500, self._refresh_clock)
        self._log_event(self.tr("startup_log"))

    def _frame(self, parent: tk.Widget, **kwargs) -> tk.Frame:
        return tk.Frame(parent, bg=kwargs.pop("bg", PANEL), highlightbackground=LINE,
                        highlightthickness=1, **kwargs)

    def _label(self, parent: tk.Widget, text: str, **kwargs) -> tk.Label:
        return tk.Label(parent, text=text, bg=kwargs.pop("bg", PANEL), fg=kwargs.pop("fg", TEXT),
                        font=kwargs.pop("font", ("Noto Sans", 10)), **kwargs)

    def _build_ui(self) -> None:
        root = self.root
        style = ttk.Style(root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Fish.TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure("Fish.TNotebook.Tab", background=PANEL2, foreground=MUTED,
                        padding=(13, 7), font=("Noto Sans", 8, "bold"), borderwidth=0)
        style.map("Fish.TNotebook.Tab",
                  background=[("selected", GOLD)],
                  foreground=[("selected", "#14202b")])
        style.configure("Fish.TCombobox", fieldbackground=PANEL2, background=PANEL2,
                        foreground=TEXT, arrowcolor=GOLD, borderwidth=0, padding=4)
        style.map("Fish.TCombobox", fieldbackground=[("readonly", PANEL2)],
                  foreground=[("readonly", TEXT)])

        self.notebook = ttk.Notebook(root, style="Fish.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)
        self.overview_tab = tk.Frame(self.notebook, bg=BG)
        self.log_tab = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.overview_tab, text=self.tr("tab_overview"))
        self.notebook.add(self.log_tab, text=self.tr("tab_log"))

        outer = tk.Frame(self.overview_tab, bg=BG, padx=12, pady=10)
        outer.pack(fill="both", expand=True)
        self._build_log_tab()

        # Compact branded header.
        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 9))
        try:
            image = tk.PhotoImage(file=str(ASSETS / "fish-header.png"))
            self.header_image = image
            tk.Label(header, image=image, bg=BG).pack(side="left", padx=(0, 8))
        except Exception:
            self._label(header, "◉", fg=GOLD, font=("Noto Sans", 22, "bold"), bg=BG).pack(side="left", padx=(0, 8))
        titlebox = tk.Frame(header, bg=BG)
        titlebox.pack(side="left", anchor="center")
        self._label(titlebox, "FISH LISTENER", fg=TEXT, bg=BG,
                    font=("Noto Sans", 14, "bold")).pack(anchor="w")
        self._label(titlebox, self.tr("subtitle"), fg=MUTED, bg=BG,
                    font=("Noto Sans", 7, "bold")).pack(anchor="w", pady=(1, 0))
        self._label(header, "BAZZITE", fg=GOLD, bg=PANEL2,
                    font=("Noto Sans", 7, "bold"), padx=8, pady=4).pack(side="right", anchor="n")

        # Live state card.
        status = self._frame(outer, padx=11, pady=9)
        status.pack(fill="x", pady=(0, 8))
        statusline = tk.Frame(status, bg=PANEL)
        statusline.pack(fill="x")
        self.status_dot = tk.Canvas(statusline, width=11, height=11, bg=PANEL, highlightthickness=0)
        self.status_dot.pack(side="left", padx=(0, 7), pady=1)
        self.status_dot.create_oval(1, 1, 10, 10, fill=MUTED, outline="")
        self._label(statusline, self.tr("state_system"), fg=MUTED,
                    font=("Noto Sans", 7, "bold")).pack(side="left")
        self._label(statusline, self.tr("local_listen"), fg=GOLD,
                    font=("Noto Sans", 7, "bold")).pack(side="right")
        self.status_label = self._label(status, self.tr("ready_state"),
                                        font=("Noto Sans", 12, "bold"))
        self.status_label.pack(anchor="w", pady=(5, 0))
        self.detail_label = self._label(
            status,
            self.tr("ready_detail"),
            fg=MUTED, font=("Noto Sans", 8), wraplength=345, justify="left"
        )
        self.detail_label.pack(anchor="w", pady=(2, 0))

        # Three compact counters.
        metrics = tk.Frame(outer, bg=BG)
        metrics.pack(fill="x", pady=(0, 8))
        metric_specs = [
            (self.tr("casts"), self.casts_var, GOLD),
            (self.tr("session_bites"), self.session_var, GREEN),
            (self.tr("total_bites"), self.total_var, TEXT),
        ]
        self.metric_values = []
        for index, (caption, variable, value_color) in enumerate(metric_specs):
            card = self._frame(metrics, padx=8, pady=7)
            card.pack(side="left", fill="both", expand=True,
                      padx=(0, 4) if index == 0 else ((4, 4) if index == 1 else (4, 0)))
            self._label(card, caption, fg=MUTED,
                        font=("Noto Sans", 6, "bold")).pack(anchor="w")
            value = self._label(card, "0", fg=value_color,
                                font=("Noto Sans", 17, "bold"), textvariable=variable)
            value.pack(anchor="w", pady=(2, 0))
            self.metric_values.append(value)

        # Recognition status with a simple confidence bar.
        info = self._frame(outer, padx=10, pady=8)
        info.pack(fill="x", pady=(0, 8))
        info_head = tk.Frame(info, bg=PANEL)
        info_head.pack(fill="x")
        self._label(info_head, self.tr("detection"), fg=GOLD,
                    font=("Noto Sans", 7, "bold")).pack(side="left")
        self._label(info_head, self.tr("template"), fg=MUTED,
                    font=("Noto Sans", 7, "bold")).pack(side="right")
        self.match_label = self._label(info, "MATCH  -- %", font=("Noto Sans", 13, "bold"))
        self.match_label.pack(anchor="w", pady=(4, 3))
        self.match_bar = tk.Canvas(info, height=7, bg=PANEL2, highlightthickness=0)
        self.match_bar.pack(fill="x")
        self.match_bar.bind("<Configure>", lambda _e: self._draw_match_bar(self.last_score))

        # Source label, intentionally short to keep the window compact.
        source = self._frame(outer, padx=10, pady=7)
        source.pack(fill="x", pady=(0, 8))
        self._label(source, self.tr("sound_source"), fg=GOLD,
                    font=("Noto Sans", 7, "bold")).pack(anchor="w")
        self.node_label = self._label(source, self.current_node_name, fg=TEXT,
                                      font=("Noto Sans", 8), wraplength=345, justify="left")
        self.node_label.pack(anchor="w", pady=(3, 0))

        # Primary controls.
        controls = tk.Frame(outer, bg=BG)
        controls.pack(fill="x", pady=(0, 8))
        self.start_button = tk.Button(
            controls, text=self.tr("start"), command=self.start,
            bg=GOLD, fg="#14202b", activebackground="#ffda8b",
            activeforeground="#14202b", relief="flat", bd=0,
            font=("Noto Sans", 9, "bold"), cursor="hand2", height=2
        )
        self.start_button.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.stop_button = tk.Button(
            controls, text=self.tr("stop"), command=self.stop,
            bg=PANEL2, fg=MUTED, activebackground="#34495d",
            activeforeground=TEXT, relief="flat", bd=0,
            font=("Noto Sans", 9, "bold"), cursor="hand2", height=2,
            state="disabled"
        )
        self.stop_button.pack(side="left", fill="x", expand=True, padx=(4, 0))

        # Automatic retry and session timeout controls.
        timing = self._frame(outer, padx=10, pady=7)
        timing.pack(fill="x", pady=(0, 7))
        retry_row = tk.Frame(timing, bg=PANEL)
        retry_row.pack(fill="x")
        self._label(retry_row, self.tr("retry"), fg=MUTED,
                    font=("Noto Sans", 7, "bold")).pack(side="left")
        self.recast_box = ttk.Combobox(
            retry_row, textvariable=self.recast_var,
            values=["30 s", "35 s", "40 s", "45 s", "60 s", "75 s", "90 s"],
            state="readonly", width=6, style="Fish.TCombobox"
        )
        self.recast_box.pack(side="right")
        self.recast_box.bind("<<ComboboxSelected>>", self._on_recast_change)
        auto_row = tk.Frame(timing, bg=PANEL)
        auto_row.pack(fill="x", pady=(6, 0))
        self._label(auto_row, self.tr("auto_off"), fg=MUTED,
                    font=("Noto Sans", 7, "bold")).pack(side="left")
        self.timer_box = ttk.Combobox(
            auto_row, textvariable=self.timer_var, values=self._duration_labels(),
            state="readonly", width=12, style="Fish.TCombobox"
        )
        self.timer_box.pack(side="right")

        footer = tk.Frame(outer, bg=BG)
        footer.pack(fill="x")
        self.key_footer = self._label(footer, self.tr("key_footer", key=self.settings.get('key', 'F')),
                                     fg=MUTED, bg=BG, font=("Noto Sans", 7))
        self.key_footer.pack(side="left")
        self.settings_button = tk.Button(
            footer, text=self.tr("settings"), command=self.open_settings,
            bg=PANEL2, fg=GOLD, activebackground="#34495d",
            activeforeground=TEXT, relief="flat", bd=0,
            font=("Noto Sans", 7, "bold"), cursor="hand2", padx=9, pady=5
        )
        self.settings_button.pack(side="right")

    def _build_log_tab(self) -> None:
        body = tk.Frame(self.log_tab, bg=BG, padx=10, pady=10)
        body.pack(fill="both", expand=True)

        head = tk.Frame(body, bg=BG)
        head.pack(fill="x", pady=(0, 8))
        self._label(head, self.tr("log_title"), fg=GOLD, bg=BG,
                    font=("Noto Sans", 13, "bold")).pack(side="left")
        self._label(head, self.tr("log_subtitle"), fg=MUTED, bg=BG,
                    font=("Noto Sans", 8, "bold")).pack(side="right", anchor="s")

        options = self._frame(body, padx=10, pady=8)
        options.pack(fill="x", pady=(0, 8))
        tk.Checkbutton(
            options,
            text=self.tr("terminal_log"),
            variable=self.terminal_log_var,
            command=self._on_terminal_logging_toggle,
            bg=PANEL, fg=TEXT, selectcolor=PANEL2,
            activebackground=PANEL, activeforeground=TEXT,
            font=("Noto Sans", 9),
        ).pack(anchor="w")
        self._label(options, self.tr("log_description"),
                    fg=MUTED, font=("Noto Sans", 8), wraplength=390,
                    justify="left").pack(anchor="w", pady=(3, 0))

        log_frame = tk.Frame(body, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        log_frame.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical")
        scrollbar.pack(side="right", fill="y")
        self.log_text = tk.Text(
            log_frame, bg="#100e0b", fg=TEXT, insertbackground=TEXT,
            selectbackground=GOLD_DARK, selectforeground=TEXT,
            relief="flat", bd=0, wrap="word", padx=9, pady=8,
            font=("DejaVu Sans Mono", 8), state="disabled",
            yscrollcommand=scrollbar.set,
        )
        self.log_text.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=self.log_text.yview)
        self.log_text.tag_configure("INFO", foreground=TEXT)
        self.log_text.tag_configure("ACTION", foreground=GOLD)
        self.log_text.tag_configure("SUCCESS", foreground=GREEN)
        self.log_text.tag_configure("WARNING", foreground="#e5b96e")
        self.log_text.tag_configure("ERROR", foreground=RED)

        footer = tk.Frame(body, bg=BG)
        footer.pack(fill="x", pady=(8, 0))
        self._label(footer, self.tr("log_limit"),
                    fg=MUTED, bg=BG, font=("Noto Sans", 8)).pack(side="left")
        tk.Button(footer, text=self.tr("clear_log"), command=self._clear_log,
                  bg=PANEL2, fg=TEXT, activebackground="#493b2c",
                  activeforeground=TEXT, relief="flat", bd=0,
                  font=("Noto Sans", 8, "bold"), padx=10, pady=6).pack(side="right")

    def _log_event(self, message: str, level: str = "INFO") -> None:
        """Queue an event for the GUI log; Tk widgets are updated on the UI thread."""
        self.messages.put(("log", (level, str(message))))

    def _append_log(self, level: str, message: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        line = f"[{timestamp}] [{level}] {message}"
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line + "\n", level if level in ("INFO", "ACTION", "SUCCESS", "WARNING", "ERROR") else "INFO")
        try:
            count = int(self.log_text.index("end-1c").split(".")[0])
            if count > 500:
                self.log_text.delete("1.0", f"{count - 500 + 1}.0")
        except (ValueError, tk.TclError):
            pass
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

        if self.terminal_log_var.get():
            try:
                print(line, flush=True)
            except (OSError, BrokenPipeError):
                pass

    def _on_terminal_logging_toggle(self) -> None:
        self.settings["terminal_logging"] = bool(self.terminal_log_var.get())
        write_json(CONFIG_FILE, self.settings)
        self._log_event(self.tr("terminal_on" if self.terminal_log_var.get() else "terminal_off"), "SUCCESS" if self.terminal_log_var.get() else "INFO")

    def _clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self._log_event(self.tr("log_cleared"))

    def _recast_seconds(self) -> int:
        try:
            return max(30, int(str(self.recast_var.get()).split()[0]))
        except (ValueError, IndexError, AttributeError):
            try:
                return max(30, int(self.settings.get("recast_timeout", 35)))
            except (TypeError, ValueError):
                return 35

    def _on_recast_change(self, _event=None) -> None:
        seconds = self._recast_seconds()
        self.settings["recast_timeout"] = seconds
        write_json(CONFIG_FILE, self.settings)
        if self.running:
            self._log_event(
                self.tr("recast_change", seconds=seconds),
                "INFO",
            )

    def _draw_match_bar(self, score: float) -> None:
        if not hasattr(self, "match_bar"):
            return
        self.match_bar.delete("all")
        width = max(1, self.match_bar.winfo_width())
        height = max(1, self.match_bar.winfo_height())
        self.match_bar.create_rectangle(0, 0, width, height, fill=PANEL2, outline="")
        ratio = max(0.0, min(1.0, float(score)))
        if ratio > 0:
            self.match_bar.create_rectangle(0, 0, width * ratio, height, fill=GOLD, outline="")

    def _refresh_clock(self) -> None:
        if self.running and self.deadline > 0:
            remaining = max(0, self.deadline - time.monotonic())
            self.timer_box.configure(state="disabled")
            self.timer_var.set(format_duration(remaining))
        elif not self.running:
            self.timer_box.configure(state="readonly")
            self.timer_var.set(self._selected_duration_label(self.settings.get("auto_off_seconds", None)))
        self.root.after(500, self._refresh_clock)

    def start(self) -> None:
        if self.running:
            return
        self._log_event(self.tr("start_request"), "ACTION")
        if not self.input.available():
            self._log_event(self.tr("key_unavailable"), "ERROR")
            messagebox.showerror(
                self.tr("key_error_title"),
                self.tr("key_error")
            )
            return
        try:
            node = find_wow_audio_node()
        except Exception as exc:
            self._log_event(self.tr("sound_not_found_log", error=exc), "ERROR"),
            messagebox.showerror(self.tr("audio_missing"), str(exc))
            return

        self.current_node_name = node.label
        self._log_event(self.tr("sound_found", label=node.label, node_id=node.node_id), "SUCCESS")
        self.node_label.configure(text=f"{node.label}  ·  PipeWire ID {node.node_id}")
        self.stop_event.clear()
        self.running = True
        self._focus_guard_active = False
        self.started_at = time.monotonic()
        duration = self._duration_seconds(self.timer_var.get())
        self.deadline = self.started_at + duration if duration else 0.0
        self.session_hooks = 0
        self.session_casts = 0
        self.session_var.set("0")
        self.casts_var.set("0")
        self.start_button.configure(state="disabled", text=self.tr("running"))
        self.stop_button.configure(state="normal", fg=TEXT, text=self.tr("stop"))
        self.recast_box.configure(state="disabled")
        # Do not keep the utility above the game while global keyboard input is active.
        self.root.attributes("-topmost", False)
        self._set_status(self.tr("countdown"), GOLD,
                         self.tr("countdown_detail"))
        self._log_event(self.tr("switch_wow"), "SUCCESS")
        self.worker = threading.Thread(target=self._audio_worker, args=(node,), daemon=True)
        self.worker.start()
        self.root.after(3500, self._arm_focus_guard)
        self.settings["auto_off_seconds"] = duration
        self.settings["recast_timeout"] = self._recast_seconds()
        write_json(CONFIG_FILE, self.settings)

    def stop(self) -> None:
        if not self.running:
            return
        self._log_event(self.tr("stopped"), "WARNING")
        self.stop_event.set()
        self.running = False
        self._focus_guard_active = False
        if self.capture:
            self.capture.close()
            self.capture = None
        self.start_button.configure(state="normal", text=self.tr("start"))
        self.stop_button.configure(state="disabled", fg=MUTED, text=self.tr("stop"))
        self.recast_box.configure(state="readonly")
        self.timer_box.configure(state="readonly")
        self.timer_var.set(self._selected_duration_label(self.settings.get("auto_off_seconds", None)))
        self.root.attributes("-topmost", self.top_var.get())
        self._set_status(self.tr("stop_status"), MUTED, self.tr("stop_detail"))

    def _arm_focus_guard(self) -> None:
        if not self.running:
            return
        self._focus_guard_active = True
        # Never let the first automatic keypress land in our own control panel.
        try:
            app_has_focus = self.root.focus_get() is not None
        except tk.TclError:
            app_has_focus = False
        if app_has_focus:
            self._log_event(self.tr("focus_warning"), "WARNING")
            self.stop()
            self._set_status(self.tr("focus_status"), RED,
                             self.tr("focus_detail"))

    def _on_focus_in(self, _event=None) -> None:
        # ydotool sends keys to the active window on Wayland. Stop immediately
        # if the user returns to this control panel while automation is running.
        if self.running and self._focus_guard_active:
            self.stop()

    def _audio_worker(self, node) -> None:
        capture = PipeWireCapture(node, self.stop_event)
        self.capture = capture
        try:
            document = load_reference(ASSETS / "reference.json")
            detector = TemplateDetector(document, DEFAULT_THRESHOLD)
            self._log_event(self.tr("db_loaded"), "SUCCESS")
            features = Features()
            retry_timeout = max(30, min(90, int(self.settings.get("recast_timeout", 35) or 35)))
            sequence = FishingSequence(
                bool(self.settings.get("anti_disconnect", False)),
                recast_timeout=retry_timeout,
            )
            sequence.start(time.monotonic() + 4.0)
            self._log_event(
                self.tr("retry_active", seconds=retry_timeout),
                "INFO",
            )
            capture.start()
            self._log_event(self.tr("capture_running"), "SUCCESS")
            self.messages.put(("status", (self.tr("switch_status"), GOLD, self.tr("capture_detail", label=node.label))))
            next_ui = 0.0
            last_state = ""
            while not self.stop_event.is_set():
                if self.deadline and time.monotonic() >= self.deadline:
                    self._log_event(self.tr("time_limit"), "WARNING")
                    self.messages.put(("status", (self.tr("time_done"), MUTED, self.tr("time_done_detail"))))
                    self.messages.put(("stop", None))
                    return
                stereo = capture.read_frame()
                if stereo is None:
                    if self.stop_event.is_set():
                        break
                    raise RuntimeError(self.tr("pipewire_error"))
                # Same channel-selection principle as the original: analyze
                # the channel carrying the stronger game signal.
                channel_energy = np.mean(np.abs(stereo), axis=0)
                mono = stereo[:, int(np.argmax(channel_energy))]
                feature, rms = features.frame(mono)
                detection = detector.feed(feature, rms)
                now = time.monotonic()
                actions = sequence.update(now, bite=detection.matched)
                for action in actions:
                    action_names = {
                        "cast": self.tr("action_cast"),
                        "hook": self.tr("action_hook"),
                        "jump": self.tr("action_jump"),
                        "move_forward": self.tr("action_forward"),
                        "move_back": self.tr("action_back"),
                    }
                    self._log_event(self.tr("action_log", action=action_names.get(action, action)), "ACTION")
                    self.input.perform(action, str(self.settings.get("key", "F")))
                    if action == "cast":
                        detector.reset()
                        self.session_casts += 1
                        self.stats["total_casts"] = int(self.stats.get("total_casts", 0)) + 1
                        self.messages.put(("cast", self.session_casts))
                    elif action == "hook":
                        self.session_hooks += 1
                        self.stats["total_hooks"] = int(self.stats.get("total_hooks", 0)) + 1
                        self.messages.put(("hook", self.session_hooks))
                    elif action in ("jump", "move_forward", "move_back"):
                        self.messages.put(("status", (self.tr("movement_status"), GREEN, self.tr("movement_detail"))))
                if now >= next_ui:
                    self.messages.put(("telemetry", (detection.score, detection.negative_score, rms, sequence.stage)))
                    next_ui = now + 0.15
                if sequence.stage != last_state:
                    last_state = sequence.stage
                    if sequence.stage == "listening":
                        self._log_event(self.tr("waiting_bite"))
                        self.messages.put(("status", (self.tr("listening"), GREEN, self.tr("listening_detail"))))
                    elif sequence.stage == "hook_pending":
                        self._log_event(self.tr("bite_detected", score=detection.score * 100), "SUCCESS")
                        self.messages.put(("status", (self.tr("bite_status"), GOLD, self.tr("hook_pending"))))
                    elif sequence.stage == "recast_wait":
                        if sequence.hook_sent:
                            self._log_event(self.tr("hook_sent"), "SUCCESS")
                        else:
                            self._log_event(
                                self.tr("retry_log", seconds=sequence.recast_timeout),
                                "WARNING",
                            )
                        status_text = self.tr("recast_status") if sequence.hook_sent else self.tr("retry_status")
                        self.messages.put(("status", (status_text, GOLD, self.tr("next_cast_detail"))))
        except Exception as exc:
            if not self.stop_event.is_set():
                self._log_event(self.tr("worker_error", error=exc), "ERROR")
                self.messages.put(("error", str(exc)))
        finally:
            capture.close()
            self.messages.put(("worker_done", None))

    def _poll_messages(self) -> None:
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "log":
                    level, message = payload
                    self._append_log(level, message)
                elif kind == "status":
                    text, color, detail = payload
                    self._set_status(text, color, detail)
                elif kind == "telemetry":
                    score, negative, rms, stage = payload
                    self.match_label.configure(text=f"MATCH  {score * 100:.1f} %")
                    self.last_score, self.last_negative = score, negative
                    self._draw_match_bar(score)
                elif kind == "cast":
                    self.casts_var.set(str(self.session_casts))
                    write_json(STATS_FILE, self.stats)
                elif kind == "hook":
                    self.session_var.set(str(self.session_hooks))
                    self.total_var.set(str(self.stats.get("total_hooks", 0)))
                    write_json(STATS_FILE, self.stats)
                elif kind == "error":
                    messagebox.showerror(self.tr("error_title"), str(payload))
                    self.stop()
                elif kind in ("stop", "worker_done"):
                    if self.running:
                        self.stop_event.set()
                        self.running = False
                        if self.capture:
                            self.capture.close()
                            self.capture = None
                        self.start_button.configure(state="normal", text=self.tr("start"))
                        self.stop_button.configure(state="disabled", fg=MUTED, text=self.tr("stop"))
                        self.recast_box.configure(state="readonly")
                        self.timer_box.configure(state="readonly")
                        self.timer_var.set(self._selected_duration_label(self.settings.get("auto_off_seconds", None)))
                        self._focus_guard_active = False
                        self.root.attributes("-topmost", self.top_var.get())
                        if kind == "stop":
                            self._set_status(self.tr("time_off"), MUTED, self.tr("time_off_detail"))
        except queue.Empty:
            pass
        self.root.after(100, self._poll_messages)

    def _set_status(self, text: str, color: str, detail: str) -> None:
        self.status_var.set(text)
        self.status_label.configure(text=text)
        self.detail_var.set(detail)
        self.detail_label.configure(text=detail)
        self.status_dot.delete("all")
        self.status_dot.create_oval(2, 2, 10, 10, fill=color, outline="")

    def open_settings(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self.tr("settings_title"))
        win.configure(bg=BG)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        body = tk.Frame(win, bg=BG, padx=18, pady=16)
        body.pack(fill="both", expand=True)
        self._label(body, self.tr("fishing_settings"), fg=GOLD, bg=BG,
                    font=("Noto Sans", 14, "bold")).pack(anchor="w", pady=(0, 12))

        self._label(body, self.tr("language"), bg=BG,
                    font=("Noto Sans", 9, "bold")).pack(anchor="w")
        language_var = tk.StringVar(value=LANGUAGE_NAMES.get(self.settings.get("language", "cs"), "Čeština"))
        language_box = ttk.Combobox(
            body, textvariable=language_var, values=list(LANGUAGE_NAMES.values()),
            state="readonly", width=18, style="Fish.TCombobox"
        )
        language_box.pack(anchor="w", pady=(5, 12))

        self._label(body, self.tr("fishing_key"), bg=BG,
                    font=("Noto Sans", 9)).pack(anchor="w")
        entry = tk.Entry(body, textvariable=self.key_var, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                         relief="flat", font=("Noto Sans", 11), width=12)
        entry.pack(anchor="w", pady=(5, 10), ipady=5)
        self._label(body, self.tr("macro_hint"), fg=MUTED, bg=BG,
                    font=("Noto Sans", 8), wraplength=340, justify="left").pack(anchor="w", pady=(0, 10))
        tk.Checkbutton(body, text=self.tr("anti_disconnect"), variable=self.anti_var,
                       bg=BG, fg=TEXT, selectcolor=PANEL2, activebackground=BG,
                       activeforeground=TEXT, font=("Noto Sans", 9)).pack(anchor="w", pady=4)
        tk.Checkbutton(body, text=self.tr("stay_on_top"), variable=self.top_var,
                       bg=BG, fg=TEXT, selectcolor=PANEL2, activebackground=BG,
                       activeforeground=TEXT, font=("Noto Sans", 9)).pack(anchor="w", pady=4)
        self._label(body, self.tr("wayland_warning"), fg=MUTED, bg=BG,
                    font=("Noto Sans", 8), wraplength=340, justify="left").pack(anchor="w", pady=(10, 12))

        def save() -> None:
            key = self.key_var.get().strip().upper()
            from input_linux import KEY_CODES
            if key not in KEY_CODES:
                messagebox.showerror(
                    self.tr("invalid_key_title"), self.tr("invalid_key"), parent=win
                )
                return
            new_language = LANGUAGE_CODES.get(language_var.get(), "cs")
            language_changed = new_language != self.settings.get("language", "cs")
            self.settings.update({
                "key": key, "anti_disconnect": self.anti_var.get(),
                "stay_on_top": self.top_var.get(),
                "terminal_logging": self.terminal_log_var.get(),
                "recast_timeout": self._recast_seconds(),
                "auto_off_seconds": self._duration_seconds(self.timer_var.get()),
                "language": new_language,
            })
            write_json(CONFIG_FILE, self.settings)
            self.root.attributes("-topmost", self.top_var.get())
            if hasattr(self, "key_footer") and not language_changed:
                self.key_footer.configure(text=self.tr("key_footer", key=key))
            if self.running:
                self.messages.put(("status", (self.tr("saved_next_cast"), GREEN, self.tr("saved_next_cast_detail"))))
            if language_changed:
                messagebox.showinfo(self.tr("language"), TEXTS[new_language]["language_restart"], parent=win)
            win.destroy()

        buttons = tk.Frame(body, bg=BG)
        buttons.pack(fill="x", pady=(6, 0))
        tk.Button(buttons, text=self.tr("cancel"), command=win.destroy, bg=PANEL2, fg=TEXT,
                  relief="flat", bd=0, padx=14, pady=8).pack(side="right", padx=(6, 0))
        tk.Button(buttons, text=self.tr("save"), command=save, bg=GOLD, fg="#21180f",
                  relief="flat", bd=0, padx=14, pady=8, font=("Noto Sans", 9, "bold")).pack(side="right")

    def close(self) -> None:
        self.stop_event.set()
        if self.capture:
            self.capture.close()
            self.capture = None
        self.running = False
        write_json(CONFIG_FILE, self.settings)
        self.root.destroy()


def main() -> None:
    if not (ASSETS / "reference.json").is_file():
        raise SystemExit(TEXTS.get("cs", {}).get("missing_reference", "Missing assets/reference.json."))
    root = tk.Tk()
    FishListenerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
