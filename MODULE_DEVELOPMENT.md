# Developer Guide — Creating Modules for Cinnamon Monitor Bar

This document is the **official specification** for developers creating monitoring or information
modules for the Cinnamon Monitor Bar.

It is written to be used as a standalone reference. An AI assistant or external developer should
be able to read this document and build a fully compatible module **without inspecting any other
file in the project**.

---

## Table of Contents

1. [Architectural Responsibilities](#1-architectural-responsibilities)
2. [BaseModule Class Contract](#2-basemodule-class-contract)
3. [Module Lifecycle](#3-module-lifecycle)
4. [Module Configuration (self.config)](#4-module-configuration-selfconfig)
5. [Status Levels and Their Semantics](#5-status-levels-and-their-semantics)
6. [Width Management (preferred_width)](#6-width-management-preferred_width)
7. [Threading and Non-Blocking Rules](#7-threading-and-non-blocking-rules)
8. [Step-by-Step: Creating a New Module](#8-step-by-step-creating-a-new-module)
9. [Minimal Module Example](#9-minimal-module-example)
10. [Advanced Module Example](#10-advanced-module-example)
11. [What a Module Must Never Do](#11-what-a-module-must-never-do)

---

## 1. Architectural Responsibilities

The bar and its modules have strictly separated responsibilities:

```text
                    BAR
                     │
          ┌──────────┴──────────┐
          │                     │
     Layout Manager        Config Manager
          │                     │
     ┌────┼────┐                │
     │    │    │                │
    CPU  GPU  NET               │
     │    │    │                │
     └────┴────┴────────────────┘
              │
        Each module owns
        its own logic
```

### The bar owns:
- Module placement, geometry, and fixed-width enforcement
- Drag-and-drop layout reordering
- Module lifecycle orchestration (instantiation, timer start, cleanup)
- Persistence of module order, active/inactive state, and module config blobs
- Window management and EWMH desktop space reservation
- Global bar configuration (height, transparency, monitor, lock state)

### Each module owns:
- Data acquisition logic (sensors, APIs, system files, etc.)
- Data processing and threshold evaluation
- Deciding which `ModuleStatus` to emit (`NORMAL`/`WARNING`/`CRITICAL`/`ERROR`)
- Its own `QWidget` visual representation
- Its own update interval
- Its own module-specific configuration keys
- Its own resource cleanup (timers, threads, sockets, file handles)

### The bar does NOT:
- Import `psutil`, `lm-sensors`, GPU libraries, weather APIs, or any hardware-specific library
- Interpret module-specific config keys (e.g. `warning_temperature`, `location`, `units`)
- Decide whether a CPU temperature is critical
- Know anything about what a module's data means

---

## 2. BaseModule Class Contract

All modules **must** inherit from `BaseModule` (from `src.modules.base_module`).

```python
from src.modules.base_module import BaseModule, ModuleStatus
```

### Class-level attributes (declare on the class, not in `__init__`)

| Attribute | Type | Required | Default | Description |
|---|---|---|---|---|
| `module_id` | `str` | ✅ Yes | — | Unique string identifier. Used as the persistence key. Must be unique across all registered modules. |
| `name` | `str` | ✅ Yes | — | Human-readable display name shown in the Module Manager dialog. |
| `description` | `str` | ✅ Yes | — | Short description shown in the Module Manager dialog. |
| `version` | `str` | ✅ Yes | — | Module version string (e.g. `"1.0.0"`). |
| `author` | `str` | No | `"Cinnamon Monitor Bar Team"` | Module author name. |
| `default_interval_ms` | `int` | No | `1000` | Default update tick interval in milliseconds. Can be overridden via `self.config["interval_ms"]`. |
| `preferred_width` | `int` | No | `140` | Preferred module width in pixels. See [Section 6](#6-width-management-preferred_width). |

### Methods you must implement

#### `create_widget(parent=None) -> QWidget`  *(abstract — required)*

Factory method that constructs and returns the module's visual `QWidget`.

- Called once by the bar infrastructure immediately after `init_module()`.
- `parent` is the `ModuleCardContainer` wrapper (a `QFrame`); pass it through to your root widget.
- Do **not** call this yourself; the bar calls it at the right time.
- Do **not** assume any data is available yet — render an initial/empty state.

```python
def create_widget(self, parent=None) -> QWidget:
    container = QWidget(parent)
    layout = QHBoxLayout(container)
    self.label = QLabel("—")
    layout.addWidget(self.label)
    return container
```

#### `update_data() -> None`  *(abstract — required)*

Called periodically by the internal timer (via `_safe_update_data()`).

- Fetch your data here.
- Update your widget's labels, progress bars, icons, etc.
- Call `self.set_status(ModuleStatus.XXX)` to reflect the current state.
- If this method raises an unhandled exception, the bar's error isolation boundary catches it,
  sets `self.status = ModuleStatus.ERROR`, and shows an error badge. The bar continues running.

```python
def update_data(self) -> None:
    value = self._read_some_value()
    self.label.setText(f"{value:.1f}°C")
    if value > self.config.get("critical_temp", 90):
        self.set_status(ModuleStatus.CRITICAL)
    elif value > self.config.get("warning_temp", 75):
        self.set_status(ModuleStatus.WARNING)
    else:
        self.set_status(ModuleStatus.NORMAL)
```

### Methods you may override (optional)

#### `init_module() -> None`

Called once immediately after the module is instantiated, before `create_widget()`.

- Use this to read `self.config`, set thresholds, open device handles, or prepare internal state.
- The QWidget does **not** exist yet at this point. Do not access `self.widget` or `self.label` here.

```python
def init_module(self) -> None:
    self.warn_threshold = self.config.get("warning_temp", 75)
    self.crit_threshold = self.config.get("critical_temp", 90)
```

#### `cleanup() -> None`

Called when the module is deactivated or the application exits.

- Always call `super().cleanup()` first — it stops the timer and deletes the widget.
- Then release your own resources (worker threads, sockets, file handles, etc.).

```python
def cleanup(self) -> None:
    super().cleanup()      # MUST be first
    if self._worker_thread:
        self._worker_thread.stop()
```

### Methods provided by BaseModule (do not override unless necessary)

| Method | Description |
|---|---|
| `get_preferred_width() -> int` | Returns `self.config.get("width", self.preferred_width)`. Config can override the class default. |
| `get_widget(parent) -> QWidget` | Internal: builds the card container, calls `create_widget()`, triggers first update. Do not call directly. |
| `start_timer() -> None` | Starts the QTimer at `update_interval_ms`. Called by the bar after widget creation. |
| `stop_timer() -> None` | Stops the QTimer. Called by `cleanup()`. |
| `set_status(status, error_msg=None) -> None` | Updates `self.status`, updates the visual status badge dot, emits `status_changed` signal. |
| `_safe_update_data() -> None` | Error isolation wrapper around `update_data()`. Catches all exceptions and sets `ERROR` status. |
| `get_config() -> dict` | Returns `self.config`. |
| `set_config(config: dict) -> None` | Updates `self.config` and adjusts the timer interval if `"interval_ms"` is in the dict. |

---

## 3. Module Lifecycle

The bar orchestrates the following sequence. You do not call these steps yourself.

```text
1. Registration
   ModuleRegistry.register(MyModuleClass)
   └─ Registers the class. No instance is created yet.

2. Instantiation
   instance = MyModuleClass(config=cfg)
   └─ __init__ runs. self.config is populated. Timer is created (not started).

3. Initialization Hook
   instance.init_module()
   └─ Read self.config. Set up thresholds. Open device handles.
   └─ WARNING: self.widget does NOT exist yet at this point.

4. Widget Construction
   widget = instance.get_widget(parent)
   └─ Internally calls: self.create_widget(parent)
   └─ Widget is wrapped in ModuleCardContainer (a QFrame with status dot).
   └─ _safe_update_data() is called once immediately to populate initial state.

5. Timer Start
   instance.start_timer()
   └─ QTimer fires every update_interval_ms milliseconds.

6. Periodic Updates (repeated)
   instance._safe_update_data()
   └─ Calls instance.update_data() inside try/except.
   └─ On success: updates widget, calls set_status(NORMAL/WARNING/CRITICAL).
   └─ On exception: sets ERROR status, shows error badge. Bar continues.

7. Deactivation / Cleanup
   instance.cleanup()
   └─ Stops timer. Deletes widget. Releases resources.
```

---

## 4. Module Configuration (`self.config`)

Each module receives a `dict` called `self.config` at instantiation time. This dict is loaded
from the bar's persistent configuration store (`~/.config/cinnamon-monitor-bar/config.json`)
under the key `module_configs["<module_id>"]`.

```json
{
  "module_configs": {
    "my_cpu_module": {
      "warning_temp": 75,
      "critical_temp": 90,
      "show_frequency": true,
      "interval_ms": 500
    },
    "weather_module": {
      "location": "Buenos Aires",
      "units": "metric",
      "interval_ms": 300000
    }
  }
}
```

The bar stores and retrieves this dict transparently. **It does not read, interpret, or validate
any of its keys.** Only the module itself knows what its config keys mean.

### Reserved config keys (interpreted by BaseModule infrastructure)

| Key | Type | Effect |
|---|---|---|
| `"interval_ms"` | `int` | Overrides `default_interval_ms` for the update timer. |
| `"width"` | `int` | Overrides `preferred_width` for geometry enforcement. |

All other keys are ignored by the bar and passed through to your module.

### Reading config in a module

```python
def init_module(self) -> None:
    self.warn_threshold = self.config.get("warning_temp", 75)   # default 75°C
    self.crit_threshold = self.config.get("critical_temp", 90)  # default 90°C
    self.show_freq      = self.config.get("show_frequency", False)
```

### Saving updated config

If your module allows user configuration (e.g. via a right-click settings dialog), save it back:

```python
self.config["warning_temp"] = new_value
```

The bar's `ConfigManager` will persist the entire `self.config` dict when it saves.

---

## 5. Status Levels and Their Semantics

Use `self.set_status(status)` to update the module's visual indicator badge.

```python
from src.modules.base_module import ModuleStatus
```

| Status | Badge | Meaning |
|---|---|---|
| `NORMAL` | `●` (green) | Data is available and all values are within acceptable ranges. |
| `WARNING` | `▲` (yellow) | Data is valid and available, but a configured warning threshold has been exceeded. |
| `CRITICAL` | `⚠` (red) | Data is valid and available, but a configured critical threshold has been exceeded. |
| `ERROR` | `✖` (red) | The module **failed to obtain or process its data**. An unhandled exception occurred, or a required data source is unavailable. |

### Critical distinction: `CRITICAL` vs `ERROR`

```text
CPU temperature = 96°C (data was read successfully, threshold exceeded)
→ set_status(ModuleStatus.CRITICAL)

CPU temperature sensor is unavailable / read() failed
→ raise an exception inside update_data()  (the error boundary sets ERROR automatically)
   OR call set_status(ModuleStatus.ERROR, error_msg="Sensor not found")
```

`CRITICAL` means the data is valid but indicates a serious condition.
`ERROR` means the data collection or processing itself failed.

### How to call set_status

```python
# With optional error message (used in ERROR status for tooltip)
self.set_status(ModuleStatus.ERROR, error_msg="Could not read /sys/class/hwmon/hwmon0/temp1_input")

# Normal and threshold statuses (error_msg is ignored)
self.set_status(ModuleStatus.NORMAL)
self.set_status(ModuleStatus.WARNING)
self.set_status(ModuleStatus.CRITICAL)
```

If `update_data()` raises an unhandled exception, `_safe_update_data()` catches it and calls
`set_status(ModuleStatus.ERROR, error_msg=str(e))` automatically. You do not need to wrap
your entire `update_data()` in try/except — but you may catch specific exceptions yourself
to provide more meaningful error messages.

---

## 6. Width Management (`preferred_width`)

The bar enforces a **stable, fixed width** for each module to prevent dynamic content changes
(e.g. a value changing from `9.9` to `10.0`, or `99%` to `100%`) from shifting the module's
width or displacing adjacent modules.

### How it works

```text
Module class
    declares  preferred_width = 150

BaseModule.get_preferred_width()
    returns  self.config.get("width", self.preferred_width)
    ↓ (config["width"] allows per-instance override without changing the class)

DraggableModuleWrapper (in layout_manager.py)
    calls    instance.get_preferred_width()
    applies  self.setFixedWidth(pref_width)
    ↓
The outer wrapper widget has a fixed pixel width.
The module's inner widget fills that fixed space.
```

### Declaring preferred_width in your module

```python
class MyCpuModule(BaseModule):
    module_id = "my_cpu_module"
    preferred_width = 130   # declare at class level
```

If not declared, the inherited default is `140` pixels.

### Fixing dynamic label widths inside the module

Because the module's outer wrapper has a fixed width, you must also ensure that **individual
labels inside the widget have fixed widths** to prevent the label from reflowing the layout
when content changes:

```python
def create_widget(self, parent=None) -> QWidget:
    container = QWidget(parent)
    layout = QHBoxLayout(container)
    layout.setContentsMargins(4, 0, 4, 0)

    title = QLabel("CPU:")
    title.setStyleSheet("color: #94A3B8; font-weight: bold; font-size: 11px;")
    layout.addWidget(title)

    self.val_label = QLabel("0%")
    self.val_label.setFixedWidth(36)   # <- prevents layout shift
    self.val_label.setStyleSheet("color: #E2E8F0; font-size: 11px;")
    layout.addWidget(self.val_label)

    return container
```

### Per-instance width override via config

A user or future settings dialog may override the width without changing the module class:

```json
{ "module_configs": { "my_cpu_module": { "width": 160 } } }
```

This is handled automatically by `get_preferred_width()`. Do not implement this logic yourself.

### Architectural rule

> A module declares its preferred width. The bar applies and enforces it.
> A module must never call `setFixedWidth` or `setGeometry` on its outer wrapper or on other
> modules. Width management belongs to `ModuleLayoutManager`.

---

## 7. Threading and Non-Blocking Rules

> [!CAUTION]
> `update_data()` is called on the **main Qt GUI thread**. Any blocking operation here
> will freeze the entire bar.

### Safe (non-blocking) operations in `update_data()`

- Reading a file that returns in < 5ms (e.g. `/proc/meminfo`, `/sys/class/hwmon/...`)
- Reading from a local in-memory cache
- Simple arithmetic or string formatting
- Calling `self.set_status()` and updating widget labels

### Unsafe operations — must be offloaded to a background thread

- HTTP requests (weather API, stock prices, etc.)
- `subprocess.run()` calls that may take > 10ms
- Database queries
- Heavy file parsing

### Pattern for background data collection

```python
import threading
from typing import Optional

class WeatherModule(BaseModule):
    module_id = "weather_module"
    preferred_width = 160
    default_interval_ms = 300_000   # 5 minutes — only updates the widget

    def init_module(self) -> None:
        self._cached_temp: Optional[float] = None
        self._fetch_thread: Optional[threading.Thread] = None
        # Kick off first background fetch immediately
        self._start_background_fetch()

    def _start_background_fetch(self) -> None:
        """Starts a one-shot background thread to fetch data without blocking the UI."""
        self._fetch_thread = threading.Thread(target=self._fetch_data, daemon=True)
        self._fetch_thread.start()

    def _fetch_data(self) -> None:
        """Runs in a background thread — NEVER touch Qt widgets here."""
        try:
            # ... HTTP request or slow I/O ...
            self._cached_temp = 22.5   # store result in a thread-safe attribute
        except Exception:
            self._cached_temp = None

    def create_widget(self, parent=None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        self.label = QLabel("—°C")
        self.label.setFixedWidth(60)
        layout.addWidget(self.label)
        return container

    def update_data(self) -> None:
        """Called on the GUI thread — only reads the cache, never does I/O."""
        self._start_background_fetch()   # trigger next fetch
        if self._cached_temp is None:
            self.set_status(ModuleStatus.ERROR, error_msg="No data yet")
            return
        self.label.setText(f"{self._cached_temp:.1f}°C")
        self.set_status(ModuleStatus.NORMAL)

    def cleanup(self) -> None:
        super().cleanup()
        # Thread is daemon=True so it dies with the process,
        # but you can add a stop event if needed.
```

---

## 8. Step-by-Step: Creating a New Module

1. **Create the module file**

   ```text
   src/modules/your_module_name.py
   ```

2. **Inherit from BaseModule and declare class attributes**

   ```python
   from src.modules.base_module import BaseModule, ModuleStatus

   class YourModule(BaseModule):
       module_id = "your_module_name"   # unique key
       name = "Your Module"
       description = "What it does"
       version = "1.0.0"
       author = "Your Name"
       default_interval_ms = 1000
       preferred_width = 150
   ```

3. **Implement `init_module()` (optional but recommended)**

   Read `self.config` here. Set thresholds. Open file handles or device paths.
   Do NOT access `self.widget` — it does not exist yet.

4. **Implement `create_widget()`**

   Return a `QWidget`. Set `setFixedWidth()` on labels that display dynamic values.

5. **Implement `update_data()`**

   Fetch data. Update widget labels. Call `self.set_status()`.
   Keep it fast and non-blocking. See [Section 7](#7-threading-and-non-blocking-rules).

6. **Override `cleanup()` if needed**

   Call `super().cleanup()` first. Then release your own resources.

7. **Register the module**

   In `src/modules/__init__.py`, add:

   ```python
   from src.modules.your_module_name import YourModule
   from src.modules.module_registry import ModuleRegistry

   def register_default_modules() -> None:
       # ... existing registrations ...
       ModuleRegistry.register(YourModule)
   ```

8. **Add the module_id to the default active list (optional)**

   In `src/core/config.py`, add `"your_module_name"` to `DEFAULT_CONFIG["active_modules"]`
   if it should be active by default. Otherwise the user enables it via the Module Manager dialog.

9. **Test the module**

   ```bash
   ./run.sh
   ```

   Right-click the bar → Módulos → enable your module. Verify:
   - Module appears with stable width
   - Values update without displacing adjacent modules
   - Error isolation: temporarily raise an exception in `update_data()` and verify an error
     badge appears while other modules remain unaffected.

---

## 9. Minimal Module Example

A minimal working clock module — the simplest possible implementation:

```python
# src/modules/clock_module.py
import datetime
from typing import Optional

from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.modules.base_module import BaseModule, ModuleStatus
from src.modules.module_registry import ModuleRegistry


class ClockModule(BaseModule):
    module_id = "clock"
    name = "Reloj Digital"
    description = "Muestra la hora local"
    version = "1.0.0"
    default_interval_ms = 1000   # Update every second
    preferred_width = 100

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)

        self.time_label = QLabel("00:00:00")
        self.time_label.setFixedWidth(70)
        self.time_label.setStyleSheet(
            "color: #00F0FF; font-weight: bold; font-size: 12px;"
        )
        layout.addWidget(self.time_label)

        return container

    def update_data(self) -> None:
        now_str = datetime.datetime.now().strftime("%H:%M:%S")
        self.time_label.setText(now_str)
        self.set_status(ModuleStatus.NORMAL)


# Register with the module registry
ModuleRegistry.register(ClockModule)
```

---

## 10. Advanced Module Example

A more complete example demonstrating: thresholds read from config, multiple labels with
fixed widths, and custom `init_module()` logic.

```python
# src/modules/cpu_temp_module.py
import subprocess
from typing import Optional

from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.modules.base_module import BaseModule, ModuleStatus
from src.modules.module_registry import ModuleRegistry


class CpuTempModule(BaseModule):
    module_id = "cpu_temp"
    name = "CPU Temperatura"
    description = "Temperatura del procesador con alertas de umbral"
    version = "1.0.0"
    default_interval_ms = 1000
    preferred_width = 140

    def init_module(self) -> None:
        # Thresholds are read from self.config so the user can customize them
        # without modifying module code.
        self.warn_threshold = self.config.get("warning_temp", 75)
        self.crit_threshold = self.config.get("critical_temp", 90)

    def create_widget(self, parent: Optional[QWidget] = None) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        title = QLabel("CPU:")
        title.setStyleSheet("color: #94A3B8; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        self.temp_label = QLabel("—°C")
        self.temp_label.setFixedWidth(55)  # wide enough for "100.0°C"
        self.temp_label.setStyleSheet("color: #E2E8F0; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.temp_label)

        return container

    def update_data(self) -> None:
        # This is a placeholder — real implementation would read from
        # /sys/class/hwmon/ or use lm-sensors.
        # If the data source is unavailable, raise an exception:
        #   raise IOError("hwmon device not found")
        # The error boundary will catch it and set ERROR status automatically.

        temp = self._read_cpu_temp()   # returns float or raises
        self.temp_label.setText(f"{temp:.1f}°C")

        if temp >= self.crit_threshold:
            self.set_status(ModuleStatus.CRITICAL)
        elif temp >= self.warn_threshold:
            self.set_status(ModuleStatus.WARNING)
        else:
            self.set_status(ModuleStatus.NORMAL)

    def _read_cpu_temp(self) -> float:
        # Example: read from sysfs (real implementation)
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return int(f.read().strip()) / 1000.0

    def cleanup(self) -> None:
        super().cleanup()   # always call super first
        # No extra resources to release in this example


ModuleRegistry.register(CpuTempModule)
```

---

## 11. What a Module Must Never Do

| Action | Reason |
|---|---|
| Call `setFixedWidth()` / `setGeometry()` on `DraggableModuleWrapper` or any parent widget | Width management is the bar's responsibility |
| Import `from src.ui.bar_window import BarWindow` | Modules must not depend on bar internals |
| Modify `config_manager.active_modules` or `config_manager.height` | Global bar state belongs to the bar |
| Call `setFixedWidth()` on any other module's widget | Each module only manages its own widget |
| Perform blocking I/O (HTTP, subprocess, heavy file reads) in `update_data()` | Will freeze the bar UI |
| Access `self.widget` or `self.label` inside `init_module()` | Widget does not exist yet at that point |
| Call `get_widget()` or `start_timer()` manually | These are called by the bar infrastructure |
| Raise an unhandled exception that is not recoverable | The error boundary handles exceptions; modules should handle expected errors gracefully |
