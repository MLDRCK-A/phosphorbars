# PhosphorBars

A minimalist, retro-inspired floating audio spectrum visualizer for Linux.

![PhosphorBars running on a Dell Trinitron CRT](screenshots/crt-demo.jpg)

I wanted a simple audio visualizer that just works. One that floats on top of any window, independent of whatever software is playing the audio. Something that makes listening to music from any source a little more engaging.

No browser extensions, media-player plugins, or accounts. Just colorful rectangles dancing to music.

## Features

- Transparent, always-on-top overlay with 32 frequency bands and segmented retro colors.
- System playback capture from the default audio output, rather than browser integration.
- Drag to move and independently resize width and height.
- Adjustable sensitivity and frequency compensation, with tuned defaults.

## Requirements

Linux, X11, a compositing window manager (enable compositing in XFCE), Python 3 with compatible dependency wheels, and PulseAudio or PipeWire with pipewire-pulse. Tested by the original author on XFCE/X11. Wayland and other desktops are not verified.

## Install and run from source

On Debian/Ubuntu-based distributions:

```sh
sudo apt install python3 python3-venv libpulse0
```

If Python reports that ensurepip is unavailable, install the matching version-specific venv package (for example, python3.14-venv) and recreate the virtual environment.

Open a terminal in the extracted or cloned repository:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python phosphorbars.py
```

Play audio in any application routed to the monitored output. No separate configuration is required in the tested setup.

## Controls

| Input | Action |
| --- | --- |
| Left-click and drag | Move |
| Mouse wheel | Resize proportionally |
| Shift + wheel | Resize width |
| Ctrl + wheel | Resize height |
| + or = | Increase sensitivity |
| - | Decrease sensitivity |
| ] | Increase treble compensation |
| [ | Decrease treble compensation |
| 0 | Reset tuning |
| Right-click or Esc | Exit |
| Ctrl+C in terminal | Request immediate exit |

Keyboard tuning requires window focus. Settings reset at each launch.

## Optional desktop launcher

From the repository directory, run:

```sh
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/phosphorbars.desktop <<DESKTOP
[Desktop Entry]
Type=Application
Name=PhosphorBars
Comment=Retro audio spectrum visualizer
Exec="$PWD/.venv/bin/python" "$PWD/phosphorbars.py"
Icon=multimedia-volume-control
Terminal=false
Categories=AudioVideo;Audio;
StartupNotify=false
DESKTOP
```

Search for PhosphorBars in your application menu. Recreate the launcher if you move the repository.

## Optional executable build

Python source needs no compilation. To experiment with a bundled executable on Linux:

```sh
.venv/bin/python -m pip install pyinstaller
.venv/bin/python -m PyInstaller --clean --onefile --name phosphorbars --collect-all soundcard phosphorbars.py
./dist/phosphorbars
```

This packaging recipe has not been tested. Build on the intended target Linux distribution; the executable still needs compatible system libraries, an X11 desktop and an audio server. It is not a universal static binary.

## Known limitations

- Captures the selected default output at startup; restart after switching devices.
- Uses a deliberate immediate process exit to avoid a previously observed SoundCard/PulseAudio shutdown crash or hang. Normal Python cleanup is skipped.
- Audio capture runs on the GUI thread; a stalled audio server may make the window unresponsive.
- Frequency compensation is intended for visual enjoyment, not calibrated measurement.
- Transparency depends on the desktop compositor. No click-through mode or forced fullscreen.

## License

## License

PhosphorBars is free and open-source software released under the MIT License.

You are free to use, modify, and redistribute this software, including for commercial purposes, under the terms of the license.

See the [LICENSE](LICENSE) file for details.
