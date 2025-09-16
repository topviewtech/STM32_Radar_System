import sys
import math
import serial
from PyQt5.QtWidgets import QApplication, QWidget, QLabel
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont
from PyQt5.QtCore import QTimer, Qt

class RadarWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Radar Scanner with Fade Red and Label")
        self.setGeometry(100, 100, 600, 650)  # Extra space for label

        self.angle = 0
        self.red_sector = None  # Format: {'angle': 123, 'opacity': 255}
        self.latest_angle = 0
        self.latest_distance = 0

        # Label for angle and distance
        self.label = QLabel(self)
        self.label.setGeometry(10, 610, 580, 30)
        self.label.setStyleSheet("color: white; font-size: 16px;")
        self.label.setAlignment(Qt.AlignCenter)

        # Serial (adjust port for your STM32)
        try:
            self.ser = serial.Serial('/dev/tty.usbmodem14103', 115200, timeout=1)
        except:
            self.ser = None
            print("[Warning] Serial not connected. Running in demo mode.")

        # Timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_radar)
        self.timer.start(30)

    def update_radar(self):
        self.angle = (self.angle + 2) % 360

        # Read UART data
        if self.ser and self.ser.in_waiting:
            try:
                line = self.ser.readline().decode().strip()
                if ',' in line:
                    angle_str, dist_str = line.split(',')
                    a = float(angle_str)
                    d = float(dist_str)
                    self.latest_angle = a
                    self.latest_distance = d

                    # Trigger red fill if within range
                    if 10 <= d <= 50:
                        self.red_sector = {'angle': int(a), 'opacity': 255}
            except:
                pass

        # Fade out red
        if self.red_sector:
            self.red_sector['opacity'] -= 5
            if self.red_sector['opacity'] <= 0:
                self.red_sector = None

        # Update label text
        self.label.setText(f"Angle: {self.latest_angle:.1f}°   |   Distance: {self.latest_distance:.1f} cm")

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height() - 50  # reserve 50px for label
        cx, cy = w // 2, h // 2
        radius = min(cx, cy) - 20
        sweep_width = 30

        # Background
        painter.setBrush(QColor(0, 0, 0))
        painter.drawRect(0, 0, self.width(), self.height())

        # Radar grid
        painter.setPen(QPen(Qt.green, 1))
        for r in range(50, radius, 50):
            painter.drawEllipse(cx - r, cy - r, 2 * r, 2 * r)
        for a in range(0, 360, 30):
            x = cx + radius * math.cos(math.radians(a))
            y = cy - radius * math.sin(math.radians(a))
            painter.drawLine(cx, cy, int(x), int(y))

        # Green sweep cone
        painter.setBrush(QColor(0, 255, 0, 40))
        painter.setPen(Qt.NoPen)
        painter.drawPie(cx - radius, cy - radius, 2 * radius, 2 * radius,
                        (90 - self.angle - sweep_width // 2) * 16,
                        sweep_width * 16)

        # Sweep line
        x = cx + radius * math.cos(math.radians(self.angle))
        y = cy - radius * math.sin(math.radians(self.angle))
        painter.setPen(QPen(QColor(0, 255, 0), 2))
        painter.drawLine(cx, cy, int(x), int(y))

        # Red detection sector
        if self.red_sector:
            a = self.red_sector['angle']
            alpha = self.red_sector['opacity']
            painter.setBrush(QColor(255, 0, 0, alpha))
            painter.setPen(Qt.NoPen)
            painter.drawPie(cx - radius, cy - radius, 2 * radius, 2 * radius,
                            (90 - a - sweep_width // 2) * 16,
                            sweep_width * 16)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    radar = RadarWidget()
    radar.show()
    sys.exit(app.exec_())