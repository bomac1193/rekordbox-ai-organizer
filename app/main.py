"""
Main entry point for Rekordbox AI Organizer.
"""
import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    """Launch the application."""
    app = QApplication(sys.argv)

    # Set application metadata
    app.setApplicationName("Rekordbox AI Organizer")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("DJ Tools")

    # Create and show main window
    window = MainWindow()
    window.show()

    # Run event loop
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
