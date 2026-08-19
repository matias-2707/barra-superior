# Technical Architecture Documentation — Cinnamon Monitor Bar

This document details the actual implementation of the Cinnamon Monitor Bar container, window management, X11 integration, modular layout system, and persistence infrastructure.

---

## 1. Architectural Philosophy & Subsystems

The application enforces a strict separation between the **Bar Container Platform** and **Independent Modules**:

```text
Application Lifecycle (src/core/app.py)
│
├── Core Subsystem
│   ├── ConfigManager (src/core/config.py)
│   ├── X11StrutManager (src/core/x11_strut.py)
│   ├── AutostartManager (src/core/autostart.py)
│   └── Logger (src/core/logger.py)
│
├── UI Subsystem
│   ├── BarWindow (src/ui/bar_window.py)
│   ├── ModuleLayoutManager (src/ui/layout_manager.py)
│   ├── BarContextMenu (src/ui/context_menu.py)
│   └── Dialogs (Settings, Module Manager, About)
│
└── Module System
    ├── BaseModule (src/modules/base_module.py)
    ├── ModuleRegistry (src/modules/module_registry.py)
    └── Active Module Widgets
```

The bar container **never** imports hardware monitoring libraries (e.g. `psutil`, `sysfs`, `lm-sensors`, or network APIs). Its sole responsibility is acting as a container, managing geometry, handling EWMH desktop reservation, rendering transparency, providing context menus, orchestrating drag-and-drop layout, and persisting configuration.

---

## 2. Window Management & X11 EWMH Struts

### Normal Session User Execution
The bar runs as an **unprivileged desktop session user**. Elevated privileges (`root`/`sudo`/`pkexec`) are neither required nor used.

### Window Flags
`BarWindow` is created with PySide6 flags:
```python
self.setWindowFlags(
    Qt.Window
    | Qt.FramelessWindowHint
    | Qt.WindowStaysOnTopHint
    | Qt.Tool
)
self.setAttribute(Qt.WA_TranslucentBackground, True)
```

### EWMH Desktop Reservation Algorithm (`_NET_WM_STRUT_PARTIAL`)
To ensure Linux Mint Cinnamon's window manager (Muffin WM) treats the top bar as a system panel dock and offsets maximized windows below it, `X11StrutManager` sets X11 atoms via `ctypes` (`libX11.so.6`) with `xprop` process fallback:

1. **`_NET_WM_WINDOW_TYPE`**: Set to `_NET_WM_WINDOW_TYPE_DOCK`.
2. **`_NET_WM_STRUT_PARTIAL`**: 12-cardinal array defining exact reserved desktop margins:
   ```text
   [0, 0, top_reserve, 0, 0, 0, 0, 0, top_start_x, top_end_x, 0, 0]
   ```
   Where:
   - `top_reserve = screen_y + bar_height`
   - `top_start_x = screen_x`
   - `top_end_x = screen_x + screen_width - 1`
3. **`_NET_WM_STRUT`**: Legacy 4-cardinal array `[0, 0, top_reserve, 0]` for fallback compatibility.

Struts are re-calculated and re-applied seamlessly whenever bar height or screen geometry changes.

---

## 3. Height Resizing & Lock Mechanism

- **Unlocked State**:
  - Hovering the bottom 6px edge of `BarWindow` switches the mouse cursor to `Qt.SizeVerCursor`.
  - Pressing and dragging mouse down/up adjusts window height dynamically between `min_height` (28px) and `max_height` (100px).
  - Releasing the mouse button saves the new height to `ConfigManager` and updates X11 struts.
- **Locked State**:
  - Border resize mouse handles are disabled. Cursor remains standard `Qt.ArrowCursor`.

---

## 4. Transparency & Visual Rendering

Background transparency is rendered in `BarWindow.paintEvent`:
- Obtains opacity float `transparency` (0.1 to 1.0) from `ConfigManager`.
- Fills window rectangle with RGBA color: `QColor(15, 20, 28, alpha)` where `alpha = int(255 * transparency)`.
- Keeps module cards, status text, icons, and progress bars crisp and fully opaque.

---

## 5. Drag & Drop Module Layout Reordering

`ModuleLayoutManager` wraps active module cards in `DraggableModuleWrapper`:
- When unlocked, clicking and dragging a module past a 10px threshold initiates `QDrag` with MIME type `cinnamon_bar_module:<module_id>`.
- `ModuleLayoutManager` handles `dragEnterEvent`, `dragMoveEvent`, `dragLeaveEvent`, and `dropEvent`.
- Calculates insertion index `_drop_insert_index` dynamically based on mouse X position and paints a cyan visual drop indicator line.
- Upon drop, updates the active module index order list in `ConfigManager`, persisting order immediately.

---

## 6. Fault-Tolerant Error Isolation

Module execution is isolated inside `BaseModule._safe_update_data()`:
```python
try:
    self.update_data()
    if self.status == ModuleStatus.ERROR:
        self.set_status(ModuleStatus.NORMAL)
except Exception as e:
    self.logger.error("Unhandled exception in module '%s': %s", self.name, e, exc_info=True)
    self.set_status(ModuleStatus.ERROR, error_msg=str(e))
```
If a module throws an exception (e.g. sensor read timeout or IO error), the exception is logged, the module status transitions to `ModuleStatus.ERROR`, and an error badge (`✖`) appears on its widget with a detailed tooltip. **The main bar and all other modules continue executing normally.**

---

## 7. Persistence Strategy

`ConfigManager` handles JSON configuration stored at `~/.config/cinnamon-monitor-bar/config.json`:
- Atomic write via temporary file replacement (`config.json.tmp` -> `config.json`).
- Qt signals notify UI components (`BarWindow`, `ModuleLayoutManager`, `BarContextMenu`) of setting changes.
