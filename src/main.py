import argparse
import sys
from src.core.app import CinnamonBarApp


def main():
    parser = argparse.ArgumentParser(
        description="Cinnamon Monitor Bar — Modular desktop status bar for Linux Mint Cinnamon"
    )
    parser.add_argument(
        "--debug", action="store_true", help="Enable verbose debug logging"
    )
    args = parser.parse_args()

    app = CinnamonBarApp(sys.argv, debug=args.debug)
    app.bar_window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
