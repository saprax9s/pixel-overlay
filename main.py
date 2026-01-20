import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from core.overlay import GameOverlay
from core.sensors import SensorThread

os.chdir(os.path.dirname(os.path.abspath(__file__)))

app = QApplication(sys.argv)
window = GameOverlay()

#refresh rate
timer = QTimer()
timer.timeout.connect(window.update_display)
timer.start(500) 

#thread 1
sensors = SensorThread()
sensors.data_received.connect(window.update_sensors)
sensors.start()

def cleanup():
    sensors.requestInterruption()
    sensors.wait()

app.aboutToQuit.connect(cleanup)

window.show()
sys.exit(app.exec())
