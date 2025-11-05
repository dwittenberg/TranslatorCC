#!/usr/bin/env python3
"""
TranslatorCC - Simultaneous Translation System

Main entry point for the application.
"""

import sys
from PyQt6.QtWidgets import QApplication
from src.gui.main_window import MainWindow


def main():
    """Main application entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("TranslatorCC")
    app.setOrganizationName("TranslatorCC")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
