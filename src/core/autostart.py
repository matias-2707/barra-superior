import sys
from pathlib import Path
from typing import Optional
from src.core.logger import get_logger

AUTOSTART_DIR = Path.home() / ".config" / "autostart"
AUTOSTART_FILE = AUTOSTART_DIR / "cinnamon-monitor-bar.desktop"


def get_desktop_entry_content(exec_path: str) -> str:
    return f"""[Desktop Entry]
Type=Application
Name=Cinnamon Monitor Bar
Comment=Modular status monitoring top bar for Linux Mint Cinnamon
Exec={exec_path}
Icon=utilities-system-monitor
Categories=System;Utility;
Terminal=false
StartupNotify=false
X-GNOME-Autostart-enabled=true
X-Cinnamon-Autostart-enabled=true
"""


class AutostartManager:
    """Manages session autostart configuration via XDG .desktop entries."""

    def __init__(self, run_script_path: Optional[str] = None):
        self.logger = get_logger()
        if run_script_path is None:
            project_root = Path(__file__).resolve().parent.parent.parent
            run_script_path = str(project_root / "run.sh")
        self.exec_path = run_script_path

    def is_autostart_enabled(self) -> bool:
        """Checks if autostart desktop entry file exists."""
        return AUTOSTART_FILE.exists()

    def set_autostart(self, enable: bool) -> bool:
        """Creates or removes the XDG autostart file."""
        try:
            if enable:
                AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
                content = get_desktop_entry_content(self.exec_path)
                with open(AUTOSTART_FILE, "w", encoding="utf-8") as f:
                    f.write(content)
                self.logger.info("Autostart enabled: created %s", AUTOSTART_FILE)
            else:
                if AUTOSTART_FILE.exists():
                    AUTOSTART_FILE.unlink()
                    self.logger.info("Autostart disabled: removed %s", AUTOSTART_FILE)
            return True
        except Exception as e:
            self.logger.error("Error changing autostart configuration: %s", e)
            return False
