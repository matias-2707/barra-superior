import ctypes
import subprocess
from typing import Optional, Tuple
from src.core.logger import get_logger

logger = get_logger()

# Try loading libX11 via ctypes for native atom property configuration
_x11_lib: Optional[ctypes.CDLL] = None
try:
    _x11_lib = ctypes.cdll.LoadLibrary("libX11.so.6")
except OSError:
    logger.warning("libX11.so.6 could not be loaded via ctypes. Falling back to xprop process calls.")


def calculate_top_strut(
    bar_height: int,
    screen_x: int,
    screen_y: int,
    screen_width: int,
    screen_height: int,
) -> Tuple[list, list]:
    """Calculates _NET_WM_STRUT_PARTIAL (12 values) and _NET_WM_STRUT (4 values)

    for a top panel dock.

    Parameters:
    - bar_height: Height of the bar in pixels.
    - screen_x, screen_y: Top-left origin of target monitor in X11 virtual root screen space.
    - screen_width, screen_height: Dimensions of target monitor.
    """
    top_reserve = screen_y + bar_height
    top_start_x = screen_x
    top_end_x = screen_x + screen_width - 1

    # 12 elements: [left, right, top, bottom, left_start_y, left_end_y, right_start_y, right_end_y, top_start_x, top_end_x, bottom_start_x, bottom_end_x]
    strut_partial = [
        0,              # left
        0,              # right
        top_reserve,    # top
        0,              # bottom
        0, 0,           # left_start_y, left_end_y
        0, 0,           # right_start_y, right_end_y
        top_start_x,    # top_start_x
        top_end_x,      # top_end_x
        0, 0            # bottom_start_x, bottom_end_x
    ]

    # Legacy 4-element strut: [left, right, top, bottom]
    strut_legacy = [0, 0, top_reserve, 0]

    return strut_partial, strut_legacy


class X11StrutManager:
    """Manages EWMH dock window types and desktop space reservation (_NET_WM_STRUT_PARTIAL)."""

    def __init__(self):
        self.logger = get_logger()

    def set_dock_and_strut(
        self,
        win_id: int,
        bar_height: int,
        screen_x: int,
        screen_y: int,
        screen_width: int,
        screen_height: int,
    ) -> bool:
        """Sets _NET_WM_WINDOW_TYPE to DOCK and reserves top desktop area via _NET_WM_STRUT_PARTIAL.

        Runs as normal user without root privileges.
        """
        if win_id <= 1:
            self.logger.debug("Skipping X11 strut call for invalid/offscreen win_id: %s", win_id)
            return False

        strut_partial, strut_legacy = calculate_top_strut(
            bar_height, screen_x, screen_y, screen_width, screen_height
        )

        success = self._set_properties_ctypes(
            win_id, strut_partial, strut_legacy, screen_x, screen_y, screen_width, bar_height
        )
        if not success:
            success = self._set_properties_xprop(win_id, strut_partial, strut_legacy)

        return success

    def _set_properties_ctypes(
        self,
        win_id: int,
        strut_partial: list,
        strut_legacy: list,
        screen_x: int,
        screen_y: int,
        screen_width: int,
        bar_height: int,
    ) -> bool:
        """Sets X11 window properties using libX11 ctypes binding."""
        if _x11_lib is None:
            return False

        try:
            display = _x11_lib.XOpenDisplay(None)
            if not display:
                self.logger.warning("XOpenDisplay returned NULL pointer")
                return False

            # Define prototypes
            _x11_lib.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
            _x11_lib.XInternAtom.restype = ctypes.c_ulong

            _x11_lib.XChangeProperty.argtypes = [
                ctypes.c_void_p,      # display
                ctypes.c_ulong,       # window (Window ID)
                ctypes.c_ulong,       # property (Atom)
                ctypes.c_ulong,       # type (Atom)
                ctypes.c_int,         # format (32 for CARDINAL / ATOM)
                ctypes.c_int,         # mode (PropModeReplace = 0)
                ctypes.c_void_p,      # data pointer
                ctypes.c_int,         # nelements
            ]
            _x11_lib.XMoveResizeWindow.argtypes = [
                ctypes.c_void_p,      # display
                ctypes.c_ulong,       # window (Window ID)
                ctypes.c_int,         # x
                ctypes.c_int,         # y
                ctypes.c_uint,        # width
                ctypes.c_uint,        # height
            ]
            _x11_lib.XFlush.argtypes = [ctypes.c_void_p]

            # Atoms
            XA_ATOM = 4
            XA_CARDINAL = 6

            net_wm_window_type = _x11_lib.XInternAtom(display, b"_NET_WM_WINDOW_TYPE", 0)
            net_wm_window_type_dock = _x11_lib.XInternAtom(display, b"_NET_WM_WINDOW_TYPE_DOCK", 0)
            net_wm_strut_partial = _x11_lib.XInternAtom(display, b"_NET_WM_STRUT_PARTIAL", 0)
            net_wm_strut = _x11_lib.XInternAtom(display, b"_NET_WM_STRUT", 0)

            # 1. Set _NET_WM_WINDOW_TYPE = _NET_WM_WINDOW_TYPE_DOCK
            dock_atom_c = (ctypes.c_ulong * 1)(net_wm_window_type_dock)
            _x11_lib.XChangeProperty(
                display, win_id, net_wm_window_type, XA_ATOM, 32, 0, dock_atom_c, 1
            )

            # 2. Set _NET_WM_STRUT_PARTIAL (12 cardinals)
            strut_p_c = (ctypes.c_ulong * 12)(*strut_partial)
            _x11_lib.XChangeProperty(
                display, win_id, net_wm_strut_partial, XA_CARDINAL, 32, 0, strut_p_c, 12
            )

            # 3. Set _NET_WM_STRUT (4 cardinals)
            strut_l_c = (ctypes.c_ulong * 4)(*strut_legacy)
            _x11_lib.XChangeProperty(
                display, win_id, net_wm_strut, XA_CARDINAL, 32, 0, strut_l_c, 4
            )

            # 4. Explicitly resize and move X11 window geometry to match bar_height
            _x11_lib.XMoveResizeWindow(display, win_id, screen_x, screen_y, screen_width, bar_height)

            _x11_lib.XFlush(display)
            _x11_lib.XCloseDisplay(display)
            self.logger.info(
                "Successfully applied X11 EWMH strut & geometry (%sx%s at %s,%s) via ctypes on WinId %s",
                screen_width, bar_height, screen_x, screen_y, win_id
            )
            return True
        except Exception as e:
            self.logger.error("Error setting X11 properties via ctypes: %s", e)
            return False

    def _set_properties_xprop(
        self, win_id: int, strut_partial: list, strut_legacy: list
    ) -> bool:
        """Fallback: Sets X11 window properties using xprop process tool."""
        try:
            # Set window type dock
            cmd_type = [
                "xprop",
                "-id",
                str(win_id),
                "-f",
                "_NET_WM_WINDOW_TYPE",
                "32a",
                "-set",
                "_NET_WM_WINDOW_TYPE",
                "_NET_WM_WINDOW_TYPE_DOCK",
            ]
            subprocess.run(cmd_type, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # Set strut partial
            strut_p_str = ", ".join(str(x) for x in strut_partial)
            cmd_partial = [
                "xprop",
                "-id",
                str(win_id),
                "-f",
                "_NET_WM_STRUT_PARTIAL",
                "32c",
                "-set",
                "_NET_WM_STRUT_PARTIAL",
                strut_p_str,
            ]
            subprocess.run(cmd_partial, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # Set legacy strut
            strut_l_str = ", ".join(str(x) for x in strut_legacy)
            cmd_legacy = [
                "xprop",
                "-id",
                str(win_id),
                "-f",
                "_NET_WM_STRUT",
                "32c",
                "-set",
                "_NET_WM_STRUT",
                strut_l_str,
            ]
            subprocess.run(cmd_legacy, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            self.logger.info(
                "Successfully applied X11 EWMH strut properties via xprop on WinId %s", win_id
            )
            return True
        except Exception as e:
            self.logger.error("Error setting X11 properties via xprop: %s", e)
            return False
