# Cinnamon Monitor Bar — Modular Status Bar for Linux Mint Cinnamon

**Cinnamon Monitor Bar** is a high-performance, modular desktop status bar application designed specifically for **Linux Mint Cinnamon (X11)** using **Python 3** and **PySide6 (Qt 6)**.

The bar sits at the top of the monitor, reserves desktop workspace space using X11 EWMH standard window manager properties (`_NET_WM_WINDOW_TYPE_DOCK` and `_NET_WM_STRUT_PARTIAL`), and hosts autonomous visual monitoring modules.

---

## 🔒 Safety & Unprivileged Execution

> [!IMPORTANT]
> The application runs **strictly as a normal desktop session user**. It does **not** require or use `root`, `sudo`, or `pkexec` privilege elevation. All window dock behaviors and desktop space reservations interact directly with Linux Mint Cinnamon (Muffin WM) via standard X11/EWMH protocol atoms.

---

## 🚀 Key Features (Phase 1 Infrastructure)

- **EWMH Workspace Space Reservation**: Cinnamon automatically adjusts maximized application windows so they sit cleanly below the top status bar.
- **Top Dock Window**: Spans the full horizontal width of the selected monitor.
- **Dynamic Height Resizing**: Drag the bottom border when unlocked to adjust height in real-time (min: 28px, max: 100px).
- **Lock / Unlock Mode**: Lock state disables border drag resizing and module reordering to prevent accidental modifications.
- **Configurable Transparency**: Adjustable background opacity (10% to 100%) with crisp foreground text/icon legibility.
- **Drag & Drop Module Reordering**: Reorder active status modules interactively by dragging them left or right.
- **Contextual Right-Click Menu**: Instant access to Lock/Unlock, Module Manager, Settings, Transparency presets, Reset, About, and Quit.
- **Fault-Tolerant Error Isolation**: Unhandled exceptions in individual modules are captured by an internal error boundary (`_safe_update_data`), displaying an error badge without crashing the main bar or other modules.
- **JSON Configuration Persistence**: Saves settings, height, transparency, monitor target, lock state, and module order atomically to `~/.config/cinnamon-monitor-bar/config.json`.
- **XDG Session Autostart**: Option to auto-launch on desktop login via `~/.config/autostart/cinnamon-monitor-bar.desktop`.

---

## 📦 Project Directory Structure

```text
Barra Superior/
├── venv/                      # Python 3 virtual environment
├── .deps/                     # Local unprivileged dependency libraries (libxcb-cursor)
├── src/
│   ├── main.py                # Application CLI entry point
│   ├── core/
│   │   ├── app.py             # Qt application lifecycle controller
│   │   ├── config.py          # Persistent JSON configuration manager
│   │   ├── logger.py          # Centralized file (~/.config/cinnamon-monitor-bar/bar.log) & console logging
│   │   ├── x11_strut.py       # X11 EWMH dock & strut desktop reservation manager
│   │   └── autostart.py       # XDG session autostart manager
│   ├── ui/
│   │   ├── style.py           # Dark 'Hacker/Cyber' design tokens & QSS stylesheets
│   │   ├── bar_window.py      # Main frameless top dock QWidget shell & resize handle
│   │   ├── layout_manager.py  # Module layout container with drag & drop reordering
│   │   ├── context_menu.py    # Right-click context menu
│   │   └── dialogs/
│   │       ├── settings_dialog.py        # Settings dialog (Monitor, Height, Transparency, Autostart)
│   │       ├── module_manager_dialog.py  # Module toggle & reorder dialog
│   │       └── about_dialog.py           # Application info dialog
│   └── modules/
│       ├── base_module.py     # Abstract BaseModule contract & error boundary
│       ├── module_registry.py # Singleton registry tracking available/active modules
│       └── dummy/             # Phase 1 test/dummy modules
│           ├── dummy_cpu.py
│           ├── dummy_gpu.py
│           ├── dummy_ram.py
│           ├── dummy_net.py
│           └── dummy_failing.py # Test module for verifying error isolation
├── tests/                     # Automated unit test suite
│   ├── test_config.py
│   ├── test_modules.py
│   └── test_x11.py
├── IMPLEMENTATION_TASKS.md    # Granular task tracking document
├── DEVELOPMENT_STATUS.md      # Live development & verification status log
├── BAR_ARCHITECTURE.md        # Technical architecture documentation
├── MODULE_DEVELOPMENT.md      # Developer guide for creating custom modules
├── requirements.txt
└── run.sh                     # Application launcher script
```

---

## 🛠️ Requirements & Installation

### Prerequisites
- **OS**: Linux Mint (Cinnamon desktop session on X11)
- **Python**: Python 3.10+
- **X11 Utilities**: `xprop` (usually pre-installed)

### Execution

Launch the application using the included wrapper script:

```bash
./run.sh
```

To run with verbose debug logging enabled:

```bash
./run.sh --debug
```

### Running Unit Tests

Execute the automated test suite:

```bash
./venv/bin/python3 -m unittest discover -s tests
```

---

## 📄 Documentation Links

- [BAR_ARCHITECTURE.md](BAR_ARCHITECTURE.md): Full technical deep-dive into window management, X11 struts, drag & drop, and persistence.
- [MODULE_DEVELOPMENT.md](MODULE_DEVELOPMENT.md): Developer specification and step-by-step guide for creating custom monitoring modules.
