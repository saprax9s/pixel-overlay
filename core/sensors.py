import psutil
from PySide6.QtCore import QThread, Signal
import time

class SensorThread(QThread):
    data_received = Signal(dict)

    def run(self):
        while not self.isInterruptionRequested():
            try:
                cpu = psutil.cpu_percent()
                ram = psutil.virtual_memory().percent
                disc = psutil.disk_usage('/').percent

                bat = psutil.sensors_battery()
                if bat is not None:
                    bat_percent = int(bat.percent)
                    bat_str = f"{bat_percent:02}%"
                else:
                    bat_str = "NA"

                stats = {
                    "cpu": f"{int(cpu):02}%",
                    "ram": f"{int(ram):02}%",
                    "gpu": "00%", 
                    "disc": f"{int(disc):02}%",
                    "bat": bat_str
                }

                self.data_received.emit(stats)

            except Exception as e:
                print(f"Sensor Error: {e}")

            time.sleep(1)

