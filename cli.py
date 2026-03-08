"""cli.py"""
import sys
from ui.menu import show_main_menu


def main():
    try:
        show_main_menu()
    except KeyboardInterrupt:
        print("\n退出")
        sys.exit(0)


if __name__ == "__main__":
    main()
