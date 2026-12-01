# Fish Listener for Linux (Bazzite Edition)

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20the%20project-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000)](https://buymeacoffee.com/Supaceek)

If you enjoy Fish Listener, you can support its development with a coffee. You can use the button above or scan the QR code below. Thank you for your support!

<p align="center">
  <a href="https://buymeacoffee.com/Supaceek">
    <img src="assets/buymeacoffee-qr.png" alt="Buy Me a Coffee QR code for Supaceek" width="190">
  </a>
</p>


**A compact desktop application for local game-audio capture, audio-event recognition, and an automated fishing sequence on Linux.** It is primarily designed for Bazzite KDE, PipeWire, and Wayland.

> **Disclaimer:** This is an unofficial community project. It is not created, supported, or endorsed by Blizzard Entertainment or the authors of the original Fish Listener. Use it only in accordance with the rules of the game and the server you play on.

## Features

- Automatically discovers the World of Warcraft audio stream through PipeWire.
- Analyses audio locally and compares it with reference templates.
- Runs an automated cast, wait-for-bite, hook, and recast sequence.
- Backup recast when no bite is recognised: **30, 35, 40, 45, 60, 75, or 90 seconds**; the default is 35 seconds.
- Compact interface of approximately **400 × 650 px**, with Overview and Log tabs.
- Activity log in the application, with optional output of the same events to the terminal.
- Cast and bite statistics.
- Five interface languages: Czech, English, German, Spanish, and French.
- Configurable cast/hook key, automatic session timeout, and optional short movement actions to help prevent disconnection.
- Settings and statistics are stored locally in the user's home directory.

## Compatibility

| Environment | Status / Notes |
|---|---|
| Bazzite KDE + Wayland + PipeWire | Primary target environment |
| Linux with PipeWire + KDE Wayland | Should work when dependencies are available; not tested on every distribution |
| X11 | Input through `xdotool`; audio capture still requires PipeWire |
| Windows | This is not a Windows `.exe` and is not intended for Windows |

### Important KDE Wayland limitation

Game audio can be captured while the game window is not active. However, `ydotool` sends keyboard input as global input to the currently focused window. **World of Warcraft must therefore be in the foreground whenever an automatic cast or hook may occur.** The application includes a focus safety check and stops automation when focus moves to the Fish Listener window. This version cannot safely send keyboard input directly to an inactive or hidden game window.

## Requirements

- Bazzite KDE or another Linux distribution with PipeWire and WirePlumber.
- Python 3.
- Tkinter for Python.
- PipeWire tools `pw-record` and `pw-dump`.
- NumPy (the launcher installs it into the local `.venv` virtual environment).
- KDE Wayland: `ydotool` and a running `ydotoold` service with access to `/dev/uinput`.
- X11: `xdotool`.

## Installation on Bazzite KDE

### 1. Extract the project

Extract the project archive to the directory where you want to keep it. For example:

```bash
mkdir -p ~/Applications
unzip FishListener-Linux-Bazzite.zip -d ~/Applications
cd ~/Applications/FishListener-Linux-Bazzite
```

If the ZIP contains a parent directory with a different name, change into the directory containing `spustit.sh` and `app.py`.

### 2. Install system dependencies

On Bazzite, missing Tkinter and ydotool packages can be installed with `rpm-ostree`:

```bash
sudo rpm-ostree install python3-tkinter ydotool
```

Restart the computer after installing system packages:

```bash
systemctl reboot
```

Verify that the required commands are available:

```bash
python3 -c "import tkinter; print('Tkinter OK')"
command -v pw-record
command -v pw-dump
command -v ydotool
command -v ydotoold
```

If `pw-record` or `pw-dump` is missing, install the PipeWire command-line utilities available for your Bazzite version.

### 3. Configure the ydotool service for your user

On some installations, the default ydotool socket permissions may prevent the logged-in user from connecting. The following configuration sets the owner of `/tmp/.ydotool_socket` to the UID/GID of the current user (the commands automatically use the UID/GID of the currently logged-in account):

```bash
sudo mkdir -p /etc/systemd/system/ydotool.service.d

printf '[Service]\nExecStart=\nExecStart=/usr/bin/ydotoold --socket-path=/tmp/.ydotool_socket --socket-own=%s:%s\n' \
  "$(id -u)" "$(id -g)" | sudo tee /etc/systemd/system/ydotool.service.d/override.conf

sudo systemctl daemon-reload
sudo systemctl enable --now ydotool
```

Verify the service and socket access:

```bash
systemctl is-active ydotool
systemctl is-enabled ydotool
YDOTOOL_SOCKET=/tmp/.ydotool_socket ydotool key 0
echo $?
```

The expected output from the first two commands is `active` and `enabled`; the last command should return `0`. `ydotool key 0` is a connection test and does not press a key.

### 4. Launch the application

```bash
chmod +x spustit.sh instalovat_spoustec.sh
./spustit.sh
```

On the first launch, the script creates a local `.venv` and installs NumPy into it. An internet connection is therefore required for the initial setup. Later launches use the prepared local environment.

### 5. Optional: add an icon to the KDE application menu

```bash
./instalovat_spoustec.sh
```

This adds a launcher to the KDE application menu.

## First launch and usage

1. Start World of Warcraft and make sure the game is producing audio.
2. Start Fish Listener.
3. In Settings, check the cast/hook key. The default key is `F`.
4. Choose the backup recast interval used when no bite is recognised.
5. Click **Start Fishing**.
6. Switch to WoW during the countdown and keep the game in the foreground.
7. Stop fishing with the **Stop** button in the application.

### Backup recast and in-game macro

Backup recasting uses **the same key** as a normal cast and hook. If your in-game addon or macro binds a combination to that key (for example, using bait and then Fishing), the same key/macro will be triggered again during a backup recast. The application does not use a separate key for the bait item.

### Activity log

The **LOG** tab displays events from the current session. Enable **Also print log to terminal** to see the same events in the terminal from which the application was launched. The application window displays up to the latest 500 events.

### Languages

Change the language in **Settings → Language**. The available languages are:

- Czech
- English
- German
- Spanish
- French

Restart the application after changing the language so the change is fully applied.

## Settings and statistics storage

The application stores user data outside the project directory:

```text
~/.config/fish-listener-linux/settings.json
~/.config/fish-listener-linux/stats.json
```

This allows the application files to be replaced during an update without normally deleting user settings and statistics. We still recommend backing up this directory before updating.

## Updating

1. Close Fish Listener.
2. Extract the new version into the same project directory and allow files to be overwritten.
3. Keep the hidden `.venv` directory if you do not want to recreate the Python environment.
4. Launch the application again with `./spustit.sh`.

Settings and statistics in `~/.config/fish-listener-linux/` are stored separately from the application files.

## Troubleshooting

### `Permission denied` when running `./spustit.sh`

```bash
chmod +x spustit.sh instalovat_spoustec.sh
./spustit.sh
```

### The application reports that Tkinter is missing

```bash
sudo rpm-ostree install python3-tkinter
systemctl reboot
```

### The application reports a keyboard-control problem

Check that the `ydotool` service is running and that the socket test described above succeeds. If you see `Permission denied`, check the systemd override and the permissions on `/tmp/.ydotool_socket`.

### The WoW audio stream is not detected

- Start WoW and play some audio (for example, sound effects).
- Check that PipeWire and WirePlumber are running.
- Verify that `pw-record` and `pw-dump` are available.
- Make sure the game audio is not muted or routed to an unexpected audio device.

### Automatic key presses are not reaching the game

On KDE Wayland, keep WoW in the foreground. This version does not send keys to an inactive game window.

## Project structure

```text
FishListener-Linux-Bazzite/
├── app.py                 # GUI, settings, log, and session control
├── audio.py               # Audio capture through PipeWire
├── detector.py            # Audio analysis and template matching
├── input_linux.py         # Key input through ydotool / xdotool
├── sequence.py            # Fishing sequence state machine
├── spustit.sh             # Creates .venv, checks dependencies, and launches the app
├── instalovat_spoustec.sh # Adds a launcher to KDE
├── requirements.txt       # Python dependencies
└── assets/
    ├── reference.json     # Audio reference templates
    ├── fish-header.png
    └── fish.ico
```

## Privacy

Audio capture and analysis are performed locally on the computer. This build does not have a user account or its own online synchronisation. However, on first launch NumPy is installed from the Python Package Index into the local `.venv` environment.

## License and origin of included data

**This build does not currently declare an open-source license.** Do not automatically add an MIT, GPL, or other license until you have verified that you have the right to license every part of the repository.

The `assets/reference.json` file and the artwork files `assets/fish-header.png` / `assets/fish.ico` came from the archive supplied by the project maintainer. The rights to redistribute these files have not been verified as part of this README. Before publishing a public repository or public release packages, resolve the licensing status, obtain permission, or replace them with files you created or files distributed under a suitable license.
