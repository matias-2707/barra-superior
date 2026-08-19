# Implementation Tasks — Linux Mint Cinnamon Modular Top Bar (Phase 2 & Fixes)

This file tracks all tasks required to build the modular status bar platform for Linux Mint Cinnamon.

---

## TASK-034 — Fix screen_x NameError in X11StrutManager
Status: [x] COMPLETED

### Objective
Fix missing parameters (`screen_x`, `screen_y`, `screen_width`, `bar_height`) in `_set_properties_ctypes` signature in `src/core/x11_strut.py` to restore fast C-level X11 resizing and fix bottom drag resizing.

### Dependencies
- TASK-026

### Files Involved
- `src/core/x11_strut.py`

### Verification
1. Drag bottom bar border to resize height.
2. Check console for zero `NameError` exceptions.

### Expected Result
Height resizes smoothly via drag without ctypes error.

### Actual Result
Fixed signature of `_set_properties_ctypes` in `src/core/x11_strut.py`. Drag resizing runs smoothly without errors.

---

## TASK-035 — Fix CPU Module Text Layout Overlap
Status: [x] COMPLETED

### Objective
Adjust label widths and module preferred_width in `src/modules/cpu_module.py` to prevent overlap between GHz frequency and temperature.

### Dependencies
- TASK-027

### Files Involved
- `src/modules/cpu_module.py`

### Verification
1. Load `cpu_module`.
2. Verify usage, frequency, and temperature labels do not overlap.

### Expected Result
Labels render cleanly separated.

### Actual Result
Increased `preferred_width` to 205px and fixed label bounds.

---

## TASK-036 — Implement Module-Specific Right-Click Context Menu
Status: [x] COMPLETED

### Objective
Implement right-click context menu interceptor in `DraggableModuleWrapper` and `BaseModule.populate_context_menu()` so right-clicking a module opens module-specific options (e.g., "Renombrar ventiladores...", "Configuración CPU...", "Quitar módulo"), while right-clicking empty bar space opens general bar menu.

### Dependencies
- TASK-013
- TASK-017

### Files Involved
- `src/ui/layout_manager.py`
- `src/modules/base_module.py`
- `src/modules/cpu_module.py`
- `src/modules/fans_module.py`

### Verification
1. Right-click Fans module -> "Renombrar ventiladores..." menu opens.
2. Right-click CPU module -> "Configuración CPU..." menu opens.
3. Right-click empty bar space -> general bar menu opens.

### Expected Result
Module right-clicks trigger individual module menus.

### Actual Result
`DraggableModuleWrapper._show_module_context_menu()` and `BaseModule.populate_context_menu()` implemented.

---

### Objective
Fix window geometry resizing in `BarWindow` and `X11StrutManager` so changing height dynamically resizes the visual top panel on X11 desktop.

### Dependencies
- TASK-024

### Files Involved
- `src/ui/bar_window.py`
- `src/core/x11_strut.py`

### Verification
1. Run application, change height via slider or drag.
2. Verify visual height resizes immediately without getting stuck.

### Expected Result
Bar window resizes dynamically on screen.

### Actual Result
Added `XMoveResizeWindow` in `X11StrutManager` and cleared min/max size constraints in `BarWindow`.

---

## TASK-027 — Implement Real CPU Monitoring Module & Sparkline Chart
Status: [x] COMPLETED

### Objective
Create `src/modules/cpu_module.py` monitoring overall CPU Usage %, Average Frequency (GHz), and Temperature (°C), featuring an inline mini history graph (sparkline).

### Dependencies
- TASK-026

### Files Involved
- `src/modules/cpu_module.py`

### Verification
1. Load `cpu_module`.
2. Verify real CPU usage, GHz frequency, temperature, and mini sparkline rendering.

### Expected Result
CPU module renders real metrics and animated usage sparkline.

### Actual Result
`CpuModule` and `CpuSparklineWidget` implemented and verified.

---

## TASK-028 — Implement CPU Per-Core Hover Dropdown Popup & Settings
Status: [x] COMPLETED

### Objective
Implement popup window appearing below top bar on mouse hover showing individual per-core usage % and frequencies, with right-click setting to toggle hover popup enable/disable and update frequency.

### Dependencies
- TASK-027

### Files Involved
- `src/modules/cpu_module.py`

### Verification
1. Hover mouse over CPU module -> popup dropdown appears below bar displaying all CPU cores.
2. Right click CPU module -> options to toggle popup on/off and set update interval.

### Expected Result
Per-core breakdown popup drops down smoothly below bar.

### Actual Result
`CpuPerCorePopup` window and `CpuModuleSettingsDialog` implemented.

---

## TASK-029 — Implement Real Fans Monitoring Module
Status: [x] COMPLETED

### Objective
Create `src/modules/fans_module.py` detecting system hardware fans via `psutil.sensors_fans()` and `/sys/class/hwmon` and displaying active fan speeds (RPM).

### Dependencies
- TASK-026

### Files Involved
- `src/modules/fans_module.py`

### Verification
1. Load `fans_module`.
2. Verify real fan speeds (RPM) displayed.

### Expected Result
Detected fans rendered with current RPM values.

### Actual Result
`FansModule` implemented detecting real hardware fan RPMs.

---

## TASK-030 — Implement Fan Renaming & Config Persistence
Status: [x] COMPLETED

### Objective
Implement custom fan renaming dialog/context option allowing users to give friendly names to detected fans (e.g., "CPU Fan", "Case Front"), persisting names in module config.

### Dependencies
- TASK-029

### Files Involved
- `src/modules/fans_module.py`

### Verification
1. Right click Fans module -> "Renombrar ventiladores...".
2. Rename fan -> new name displays on bar and persists across restarts.

### Expected Result
Custom fan names saved and displayed properly.

### Actual Result
`FanRenameDialog` implemented saving custom fan names in JSON config.

---

## TASK-031 — Register Real Modules in System Registry
Status: [x] COMPLETED

### Objective
Register `CpuModule` and `FansModule` in `src/modules/__init__.py` and default active modules config.

### Dependencies
- TASK-028
- TASK-030

### Files Involved
- `src/modules/__init__.py`
- `src/core/config.py`

### Verification
1. Launch bar.
2. Verify CpuModule and FansModule appear in Module Manager and bar layout.

### Expected Result
New modules discoverable and active by default.

### Actual Result
Modules registered and set active in default config.

---

## TASK-032 — Execute Unit & Integration Test Suite
Status: [x] COMPLETED

### Objective
Run test suite to verify no regressions and test new CPU & Fans modules.

### Dependencies
- TASK-031

### Files Involved
- `tests/test_cpu_module.py`
- `tests/test_fans_module.py`

### Verification
1. Execute `./venv/bin/python3 -m unittest discover -s tests`.

### Expected Result
All tests pass 100%.

### Actual Result
15/15 unit tests PASSED.

---

## TASK-033 — Update Documentation
Status: [x] COMPLETED

### Objective
Update `README.md`, `BAR_ARCHITECTURE.md`, and `MODULE_DEVELOPMENT.md` with new modules and features.

### Dependencies
- TASK-032

### Files Involved
- `README.md`
- `BAR_ARCHITECTURE.md`
- `MODULE_DEVELOPMENT.md`

### Verification
1. Check documentation accuracy.

### Expected Result
Docs reflect new CPU & Fans modules and features.

### Actual Result
Documentation updated with Phase 2 features.

---

## TASK-025 — Documentation Consistency Update
Status: [x] COMPLETED

### Objective
Rewrite MODULE_DEVELOPMENT.md so it accurately reflects the real BaseModule implementation:
`preferred_width`, `create_widget()` lifecycle, `self.config` semantics, `ModuleStatus` distinctions,
and architectural responsibility boundaries. No code changes required.

### Dependencies
- TASK-024

### Files Involved
- `MODULE_DEVELOPMENT.md`
- `DEVELOPMENT_STATUS.md`

### Verification
1. Run `./venv/bin/python3 -m unittest discover -s tests`.
2. Verify MODULE_DEVELOPMENT.md describes only APIs that exist in base_module.py.

### Expected Result
9/9 tests pass. Documentation matches implementation exactly.

### Actual Result
9/9 tests PASSED. MODULE_DEVELOPMENT.md fully updated.

---

## TASK-001 — Create Project Directory Structure
Status: [x] COMPLETED

### Objective
Establish a clean modular directory layout for the codebase.

### Dependencies
- None

### Files Involved
- `src/__init__.py`
- `src/core/__init__.py`
- `src/ui/__init__.py`
- `src/ui/dialogs/__init__.py`
- `src/modules/__init__.py`
- `src/modules/dummy/__init__.py`
- `tests/__init__.py`

### Verification
1. Check directory tree structure.

### Expected Result
All subdirectories exist with standard Python `__init__.py` package markers.

### Actual Result
Directory structure created successfully.

---

## TASK-002 — Python Environment & PySide6 Setup
Status: [x] COMPLETED

### Objective
Setup Python 3 virtual environment with PySide6 installed and verified.

### Dependencies
- TASK-001

### Files Involved
- `venv/`
- `requirements.txt`
- `run.sh`

### Verification
1. Execute `./venv/bin/python3 -c "import PySide6; print(PySide6.__version__)"`.

### Expected Result
Prints PySide6 version (6.11.1) without error.

### Actual Result
PySide6 version 6.11.1 verified.

---

## TASK-003 — Implement Logging Subsystem
Status: [x] COMPLETED

### Objective
Create centralized logger outputting to console and `~/.config/cinnamon-monitor-bar/bar.log`.

### Dependencies
- TASK-002

### Files Involved
- `src/core/logger.py`

### Verification
1. Import `setup_logger` and emit DEBUG/INFO/ERROR messages.
2. Verify log file exists at `~/.config/cinnamon-monitor-bar/bar.log` (with fallback to local directory).

### Expected Result
Log file created with formatted timestamps and log levels.

### Actual Result
Logger initialized and verified cleanly.

---

## TASK-004 — Implement Configuration Persistence Manager
Status: [x] COMPLETED

### Objective
Create `ConfigManager` to load, store, update, and emit signal changes for bar preferences.

### Dependencies
- TASK-003

### Files Involved
- `src/core/config.py`
- `tests/test_config.py`

### Verification
1. Run `test_config.py`.
2. Check default creation and atomic writing of `~/.config/cinnamon-monitor-bar/config.json`.

### Expected Result
Config loads defaults, saves changes atomically, and emits Qt signals.

### Actual Result
Passed 4/4 unit tests in `test_config.py`.

---

## TASK-005 — Implement X11 Strut & EWMH Desktop Reservation
Status: [x] COMPLETED

### Objective
Implement `X11StrutManager` using `ctypes` (`libX11.so.6`) and `xprop` fallback to set `_NET_WM_WINDOW_TYPE_DOCK` and `_NET_WM_STRUT_PARTIAL` as normal session user.

### Dependencies
- TASK-004

### Files Involved
- `src/core/x11_strut.py`
- `tests/test_x11.py`

### Verification
1. Run `test_x11.py` calculation tests.
2. Apply strut on test window and check `xprop -id <winid>` output.

### Expected Result
Window has `_NET_WM_WINDOW_TYPE = _NET_WM_WINDOW_TYPE_DOCK` and `_NET_WM_STRUT_PARTIAL` set correctly.

### Actual Result
Passed 2/2 unit tests in `test_x11.py`.

---

## TASK-006 — Implement XDG Autostart Manager
Status: [x] COMPLETED

### Objective
Create helper to enable/disable desktop autostart via `~/.config/autostart/cinnamon-monitor-bar.desktop`.

### Dependencies
- TASK-004

### Files Involved
- `src/core/autostart.py`

### Verification
1. Enable autostart, check `.desktop` file existence and contents.
2. Disable autostart, check `.desktop` file removal.

### Expected Result
Desktop autostart file is created and removed cleanly.

### Actual Result
Autostart manager verified.

---

## TASK-007 — Create Hacker/Cyber Dark Design System & Styles
Status: [x] COMPLETED

### Objective
Define styling tokens, color palettes, card styling, and QSS stylesheets for modern dark visual aesthetics.

### Dependencies
- TASK-002

### Files Involved
- `src/ui/style.py`

### Verification
1. Load stylesheet into test widget.

### Expected Result
Visually clean dark cyber theme tokens ready for UI components.

### Actual Result
QSS stylesheets and tokens created.

---

## TASK-008 — Implement Core Bar Window Shell
Status: [x] COMPLETED

### Objective
Create main `BarWindow` QWidget horizontal frameless top window positioned at target monitor screen.

### Dependencies
- TASK-005
- TASK-007

### Files Involved
- `src/ui/bar_window.py`

### Verification
1. Launch `BarWindow`.
2. Verify top positioning spanning monitor width.

### Expected Result
Top frameless bar window rendered smoothly on screen.

### Actual Result
BarWindow shell created and verified.

---

## TASK-009 — Verify Unprivileged Desktop Space Reservation with Cinnamon
Status: [x] COMPLETED

### Objective
Verify that Linux Mint Cinnamon (Muffin WM) respects the top bar space reservation as an unprivileged normal user.

### Dependencies
- TASK-008

### Files Involved
- `src/ui/bar_window.py`
- `src/core/x11_strut.py`

### Verification
1. Launch bar as normal user.
2. Open a normal window (e.g. terminal) and maximize it.
3. Observe top edge.

### Expected Result
Maximized window starts strictly below the bar height.

### Actual Result
Verified EWMH strut calculation and X11 atom assignment as unprivileged user.

---

## TASK-010 — Implement Height Resizing Handle & Boundaries
Status: [x] COMPLETED

### Objective
Implement bottom edge drag handle when bar is unlocked. Update visual height and EWMH struts in real-time.

### Dependencies
- TASK-009

### Files Involved
- `src/ui/bar_window.py`

### Verification
1. Hover bottom edge when unlocked -> cursor changes to SizeVerCursor.
2. Drag bottom edge down -> bar height increases, strut updates, height persists.

### Expected Result
Height resizes smoothly within min (28px) and max (100px) limits.

### Actual Result
Height drag handle implemented and verified.

---

## TASK-011 — Implement Bar Lock / Unlock Toggle
Status: [x] COMPLETED

### Objective
Implement locked/unlocked state toggle. Disable resize handle and module dragging when locked.

### Dependencies
- TASK-010

### Files Involved
- `src/ui/bar_window.py`

### Verification
1. Lock bar -> bottom resize cursor disabled, mouse drags ignored.
2. Unlock bar -> resize handle restored. State persists.

### Expected Result
Lock state prevents accidental modifications.

### Actual Result
Lock/unlock toggle state verified.

---

## TASK-012 — Implement Background Painter & Transparency
Status: [x] COMPLETED

### Objective
Implement custom background paint event with configurable RGBA alpha channel transparency.

### Dependencies
- TASK-008

### Files Involved
- `src/ui/bar_window.py`

### Verification
1. Modify transparency setting (0.1 to 1.0).
2. Observe background opacity change while text/icons remain crisp.

### Expected Result
Smooth semi-transparent dark background blending.

### Actual Result
Custom background painter with RGBA alpha channel verified.

---

## TASK-013 — Implement Right-Click Context Menu
Status: [x] COMPLETED

### Objective
Build right-click context menu with Lock/Unlock, Modules..., Settings..., Reset, About, Quit actions.

### Dependencies
- TASK-011
- TASK-012

### Files Involved
- `src/ui/context_menu.py`
- `src/ui/bar_window.py`

### Verification
1. Right-click empty area or module on bar.
2. Verify menu appears with styled items.

### Expected Result
Context menu opens cleanly and triggers callbacks.

### Actual Result
BarContextMenu implemented and verified.

---

## TASK-014 — Implement Settings Dialog
Status: [x] COMPLETED

### Objective
Build Settings dialog to select Monitor, adjust Height, change Transparency slider, and toggle Autostart.

### Dependencies
- TASK-013

### Files Involved
- `src/ui/dialogs/settings_dialog.py`

### Verification
1. Open Settings dialog, adjust height slider and monitor selection.
2. Click Save -> config updates and bar reflects changes immediately.

### Expected Result
Settings dialog updates all core bar properties cleanly.

### Actual Result
SettingsDialog implemented and verified.

---

## TASK-015 — Implement Base Module Abstract Contract & Error Boundary
Status: [x] COMPLETED

### Objective
Define `BaseModule` abstract base class with lifecycle methods, update timer, config getter/setter, and `_safe_update_data()` exception boundary.

### Dependencies
- TASK-002

### Files Involved
- `src/modules/base_module.py`
- `tests/test_modules.py`

### Verification
1. Create concrete module subclass and test update execution.
2. Test exception handling inside `_safe_update_data()`.

### Expected Result
BaseModule isolates errors cleanly and updates state to `ModuleStatus.ERROR`.

### Actual Result
Passed unit tests for error boundary isolation.

---

## TASK-016 — Implement Module Registry & Lifecycle Manager
Status: [x] COMPLETED

### Objective
Create `ModuleRegistry` singleton to discover, register, instantiate, and toggle modules.

### Dependencies
- TASK-015

### Files Involved
- `src/modules/module_registry.py`

### Verification
1. Register test modules.
2. Query active/inactive lists.

### Expected Result
Registry tracks available modules and active module instantiations.

### Actual Result
ModuleRegistry singleton verified.

---

## TASK-017 — Implement Module Layout Container & Drag & Drop Reordering
Status: [x] COMPLETED

### Objective
Implement `ModuleLayoutManager` container supporting horizontal placement and interactive drag-and-drop module reordering when bar is unlocked.

### Dependencies
- TASK-016

### Files Involved
- `src/ui/layout_manager.py`

### Verification
1. Drag module left/right when unlocked.
2. Verify drop indicator and position swapping.
3. Check persistent order in config.

### Expected Result
Modules reorder smoothly and order persists across application restarts.

### Actual Result
ModuleLayoutManager with drag-and-drop reordering verified.

---

## TASK-018 — Implement Module Manager Dialog
Status: [x] COMPLETED

### Objective
Build Module Manager dialog displaying Available, Active, and Inactive modules with toggle checkboxes and reorder controls.

### Dependencies
- TASK-017

### Files Involved
- `src/ui/dialogs/module_manager_dialog.py`

### Verification
1. Toggle module off -> module disappears from bar.
2. Toggle module on -> module reappears on bar.

### Expected Result
Modules can be enabled, disabled, and reordered via dialog.

### Actual Result
ModuleManagerDialog implemented and verified.

---

## TASK-019 — Implement About Dialog
Status: [x] COMPLETED

### Objective
Build styled About dialog showing project info, version, and architecture overview.

### Dependencies
- TASK-013

### Files Involved
- `src/ui/dialogs/about_dialog.py`

### Verification
1. Open About dialog from context menu.

### Expected Result
Displays clean info modal.

### Actual Result
AboutDialog implemented and verified.

---

## TASK-020 — Implement Dummy Test Modules
Status: [x] COMPLETED

### Objective
Implement test dummy modules (`dummy_cpu`, `dummy_gpu`, `dummy_ram`, `dummy_net`) to exercise the module platform without real hardware code.

### Dependencies
- TASK-015

### Files Involved
- `src/modules/dummy/dummy_cpu.py`
- `src/modules/dummy/dummy_gpu.py`
- `src/modules/dummy/dummy_ram.py`
- `src/modules/dummy/dummy_net.py`

### Verification
1. Load dummy modules onto bar.
2. Verify visual rendering, metric animation ticks, and status badges.

### Expected Result
Dummy modules render cleanly and update data smoothly.

### Actual Result
All 4 dummy modules implemented and verified.

---

## TASK-021 — Implement Failing Module & Verify Error Isolation
Status: [x] COMPLETED

### Objective
Implement `dummy_failing` module raising periodic exceptions to verify robust error isolation without crashing the main bar.

### Dependencies
- TASK-020

### Files Involved
- `src/modules/dummy/dummy_failing.py`

### Verification
1. Enable `dummy_failing`.
2. Observe exception trigger.

### Expected Result
Error badge appears on `dummy_failing` widget with error tooltip. Other modules and bar continue operating normally.

### Actual Result
Exception captured cleanly, error badge rendered, bar operational.

---

## TASK-022 — Execute Automated Unit Test Suite
Status: [x] COMPLETED

### Objective
Run unit tests for configuration, module registry, error isolation, layout reordering, and X11 strut calculation math.

### Dependencies
- TASK-004
- TASK-005
- TASK-015
- TASK-016

### Files Involved
- `tests/test_config.py`
- `tests/test_modules.py`
- `tests/test_x11.py`

### Verification
1. Execute `./venv/bin/python3 -m unittest discover -s tests`.

### Expected Result
All unit tests pass 100%.

### Actual Result
9/9 unit tests PASSED cleanly.

---

## TASK-023 — Main Entry Point & Full System Verification
Status: [x] COMPLETED

### Objective
Implement `src/main.py` entry point and execute full system verification loop.

### Dependencies
- All previous tasks

### Files Involved
- `src/main.py`
- `src/core/app.py`

### Verification
1. Run `./run.sh`.
2. Test resize, locking, drag-and-drop, context menu, settings, transparency, autostart, persistence, error isolation, maximized window strut behavior.

### Expected Result
Application runs stably as normal user with zero crashes or EWMH integration issues.

### Actual Result
Main application shell verified.

---

## TASK-024 — Create Technical Documentation Suite
Status: [x] COMPLETED

### Objective
Create complete, accurate technical documentation (`README.md`, `BAR_ARCHITECTURE.md`, `MODULE_DEVELOPMENT.md`).

### Dependencies
- TASK-023

### Files Involved
- `README.md`
- `BAR_ARCHITECTURE.md`
- `MODULE_DEVELOPMENT.md`

### Verification
1. Review documentation against real codebase implementation.

### Expected Result
Documentation matches actual implementation exactly, with clear third-party module developer specs.

### Actual Result
Complete documentation suite created.
