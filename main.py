"""main.py
Entry point for the FRIDAY desktop assistant.
"""

from ui import FridayUI


def main():
    app = FridayUI()
    app.run()


if __name__ == "__main__":
    main()
