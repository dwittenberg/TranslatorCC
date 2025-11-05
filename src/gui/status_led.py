"""LED status indicator widget."""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPalette, QColor


class StatusLED(QWidget):
    """Visual LED indicator for component status."""

    def __init__(self, label: str, show_level: bool = False, parent=None):
        """Initialize LED indicator.

        Args:
            label: Label text for the LED
            show_level: Whether to show a level indicator (for audio)
            parent: Parent widget
        """
        super().__init__(parent)
        self.show_level = show_level
        self._state = "off"  # off, idle, active
        self._blink_state = False

        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)

        # Label
        self.label = QLabel(label)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label)

        # LED indicator
        self.led = QWidget()
        self.led.setFixedSize(20, 20)
        self.led.setStyleSheet(self._get_led_style("off"))
        layout.addWidget(self.led, alignment=Qt.AlignmentFlag.AlignCenter)

        # Level indicator (optional)
        if show_level:
            self.level_bar = QProgressBar()
            self.level_bar.setMinimum(0)
            self.level_bar.setMaximum(100)
            self.level_bar.setValue(0)
            self.level_bar.setTextVisible(False)
            self.level_bar.setMaximumHeight(10)
            self.level_bar.setStyleSheet("""
                QProgressBar {
                    border: 1px solid #ccc;
                    border-radius: 3px;
                    background-color: #f0f0f0;
                }
                QProgressBar::chunk {
                    background-color: #4CAF50;
                }
            """)
            layout.addWidget(self.level_bar)
        else:
            self.level_bar = None

        self.setLayout(layout)

        # Blink timer for activity
        self.blink_timer = QTimer()
        self.blink_timer.timeout.connect(self._blink_off)

    def _get_led_style(self, state: str) -> str:
        """Get CSS style for LED based on state."""
        colors = {
            "off": "#cccccc",      # Gray
            "idle": "#4CAF50",     # Green (dim)
            "active": "#00ff00",   # Bright green
            "blink": "#00ff00"     # Bright green for blink
        }

        color = colors.get(state, "#cccccc")
        # Qt StyleSheets don't support box-shadow, so we use border instead
        border = "border: 3px solid #00ff00;" if state in ["active", "blink"] else "border: 2px solid #333;"

        return f"""
            QWidget {{
                background-color: {color};
                border-radius: 10px;
                {border}
            }}
        """

    def set_state(self, state: str):
        """Set LED state.

        Args:
            state: 'off', 'idle', or 'active'
        """
        self._state = state
        self.led.setStyleSheet(self._get_led_style(state))

    def blink(self):
        """Trigger a brief blink to indicate activity."""
        if self._state == "off":
            return

        self._blink_state = True
        self.led.setStyleSheet(self._get_led_style("blink"))

        # Turn off blink after 100ms
        self.blink_timer.stop()
        self.blink_timer.start(100)

    def _blink_off(self):
        """Turn off blink effect."""
        self.blink_timer.stop()
        self._blink_state = False
        self.led.setStyleSheet(self._get_led_style(self._state))

    def set_level(self, level: float):
        """Set level indicator (0.0 to 1.0).

        Args:
            level: Level value between 0.0 and 1.0
        """
        if self.level_bar:
            value = int(level * 100)
            self.level_bar.setValue(value)

            # Change color based on level
            if value > 90:
                color = "#f44336"  # Red for clipping
            elif value > 70:
                color = "#FFC107"  # Yellow for high
            else:
                color = "#4CAF50"  # Green for normal

            self.level_bar.setStyleSheet(f"""
                QProgressBar {{
                    border: 1px solid #ccc;
                    border-radius: 3px;
                    background-color: #f0f0f0;
                }}
                QProgressBar::chunk {{
                    background-color: {color};
                }}
            """)
