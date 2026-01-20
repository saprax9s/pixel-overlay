from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
    QGraphicsDropShadowEffect, QFrame, QLineEdit
)
from PySide6.QtCore import Qt, QPoint, QTime, QElapsedTimer
from PySide6.QtGui import QMovie, QFontDatabase, QColor
from PySide6.QtWidgets import QSizePolicy
import calendar
from datetime import date

class GameOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.modes = ["TIME", "NOTES", "STOPWATCH", "TEMP", "FOCUS", "CALENDAR"]
        self.current_mode_idx = 0
        self.sensor_data = {"cpu": "00%", "gpu": "00%", "disc": "00%"}
        self.notes_text = "• Quick note here"

        self.sw_elapsed = 0
        self.sw_timer = QElapsedTimer()
        self.sw_running = False

        self.focus_duration = 25 * 60 * 1000  #time for focus mode
        self.focus_timer = QElapsedTimer()
        self.focus_running = False

        font_id = QFontDatabase.addApplicationFont("assets/font.ttf")
        families = QFontDatabase.applicationFontFamilies(font_id)
        self.pixel_font_name = families[0] if families else "Press Start 2P"

        # Preload all GIFs once
        self.movies = {
            "TIME": QMovie("assets/cat_pixel.gif"),
            "NOTES": QMovie("assets/notes.gif"),
            "STOPWATCH": QMovie("assets/stopwatch.gif"),
            "TEMP": QMovie("assets/temp.gif"),
            "FOCUS": QMovie("assets/focus.gif"),
            "CALENDAR": QMovie("assets/calendar.gif")
        }
        for m in self.movies.values():
            m.setCacheMode(QMovie.CacheAll)

        self.init_ui()
        self.old_pos = None

    def init_ui(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(250, 425)

        self.container = QFrame(self)
        self.container.setObjectName("MainFrame")
        self.container.setStyleSheet("""
            #MainFrame {
                background-color: rgba(30, 30, 30, 160);
                border: 2px solid rgba(255, 255, 255, 80);
                border-radius: 20px;
            }
        """)

        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setSpacing(5)

        # GIF box 200px x 200 px
        self.cat_box = QFrame()
        self.cat_box.setFixedSize(200, 200)
        self.cat_box.setStyleSheet("background-color: rgba(255,255,255,30); border-radius: 15px; border: 1px solid rgba(255,255,255,50);")
        cat_layout = QVBoxLayout(self.cat_box)
        cat_layout.setContentsMargins(2, 2, 2, 2)

        self.cat_label = QLabel()
        self.cat_label.setFixedSize(196, 196)
        self.cat_label.setScaledContents(True)
        self.cat_label.setMovie(self.movies["TIME"])
        self.movies["TIME"].start()
        cat_layout.addWidget(self.cat_label, alignment=Qt.AlignCenter)


        #CONTROLS

        #display
        self.display_label = QLabel("00:00:00")
        self.display_label.setAlignment(Qt.AlignCenter)
        #self.display_label.setFixedHeight(60)
        self.display_label.setContentsMargins(0, 20, 0, 0)
        self.display_label.setStyleSheet(f"font-family: '{self.pixel_font_name}'; font-size: 18pt; color: white; background: transparent;")
        glow = QGraphicsDropShadowEffect()
        glow.setBlurRadius(15)
        glow.setColor(QColor(255, 255, 255, 180))
        glow.setOffset(0, 0)
        self.display_label.setGraphicsEffect(glow)

        self.display_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.display_label.setMinimumHeight(60)

        #stopwatch
        self.sw_controls = QWidget()
        sw_layout = QHBoxLayout(self.sw_controls)
        sw_layout.setSpacing(3)
        sw_btn_style = "color:white; background:rgba(0,0,0,150); border:1px solid white; font-size:10pt; padding:6px;"
        self.btn_start = QPushButton("START")
        self.btn_stop = QPushButton("STOP")
        self.btn_reset = QPushButton("RESET")
        for b in [self.btn_start, self.btn_stop, self.btn_reset]:
            b.setStyleSheet(sw_btn_style)
        self.btn_start.clicked.connect(self.start_sw)
        self.btn_stop.clicked.connect(self.stop_sw)
        self.btn_reset.clicked.connect(self.reset_sw)
        sw_layout.addWidget(self.btn_start)
        sw_layout.addWidget(self.btn_stop)
        sw_layout.addWidget(self.btn_reset)
        self.sw_controls.hide()

        #notes
        self.notes_controls = QWidget()
        notes_layout = QHBoxLayout(self.notes_controls)
        notes_layout.setSpacing(3)
        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText("Type note...")
        self.notes_input.setStyleSheet(f"font-family:'{self.pixel_font_name}'; font-size:8pt; color:white; background:rgba(0,0,0,120); border:1px solid white;")
        self.notes_input.returnPressed.connect(self.save_note)
        self.notes_save = QPushButton("Save")
        self.notes_save.setStyleSheet("color:white; background:rgba(0,0,0,150); border:1px solid white; font-size:8pt; padding:4px;")
        self.notes_save.clicked.connect(self.save_note)
        notes_layout.addWidget(self.notes_input)
        notes_layout.addWidget(self.notes_save)
        self.notes_controls.hide()

        #focus
        self.focus_controls = QWidget()
        focus_layout = QHBoxLayout(self.focus_controls)
        focus_layout.setSpacing(3)
        focus_btn_style = "color:white; background:rgba(0,0,0,150); border:1px solid white; font-size:10pt; padding:6px;"
        self.focus_start = QPushButton("Start")
        self.focus_reset = QPushButton("Reset")
        for b in [self.focus_start, self.focus_reset]:
            b.setStyleSheet(focus_btn_style)
        self.focus_start.clicked.connect(self.start_focus)
        self.focus_reset.clicked.connect(self.reset_focus)
        focus_layout.addWidget(self.focus_start)
        focus_layout.addWidget(self.focus_reset)
        self.focus_controls.hide()

        #nav
        self.nav_controls = QWidget()
        nav_layout = QHBoxLayout(self.nav_controls)
        nav_layout.setSpacing(3)
        btn_style = "color:white; background:rgba(0,0,0,100); border:1px solid white; font-size:18px; padding:10px;"
        self.btn_prev = QPushButton("<")
        self.btn_next = QPushButton(">")
        for b in [self.btn_prev, self.btn_next]:
            b.setStyleSheet(btn_style)
        self.btn_prev.clicked.connect(self.prev_mode)
        self.btn_next.clicked.connect(self.next_mode)
        nav_layout.addWidget(self.btn_prev)
        nav_layout.addWidget(self.btn_next)

        #order
        self.main_layout.addWidget(self.cat_box)
        self.main_layout.addWidget(self.display_label)
        self.main_layout.addWidget(self.sw_controls)
        self.main_layout.addWidget(self.notes_controls)
        self.main_layout.addWidget(self.focus_controls)
        self.main_layout.addStretch(1) 
        self.main_layout.addWidget(self.nav_controls)

        final_layout = QVBoxLayout(self)
        final_layout.addWidget(self.container)

    #stopwatch helpers
    def start_sw(self):
        if not self.sw_running:
            self.sw_timer.start()
            self.sw_running = True

    def stop_sw(self):
        if self.sw_running:
            self.sw_elapsed += self.sw_timer.elapsed()
            self.sw_running = False

    def reset_sw(self):
        self.sw_running = False
        self.sw_elapsed = 0
        self.display_label.setText("00:00:00")

    #focus helpers
    def start_focus(self):
        if not self.focus_running:
            self.focus_timer.start()
            self.focus_running = True

    def reset_focus(self):
        self.focus_running = False
        self.display_label.setText(
            f"<div style='font-family:{self.pixel_font_name}; font-size:10pt; color:white; text-align:center; margin-top:10px;'>"
            f"Focus mode<br><br>25:00"
            f"</div>"
        )

    def toggle_controls(self):
        mode = self.modes[self.current_mode_idx]
        self.sw_controls.hide()
        self.notes_controls.hide()
        self.focus_controls.hide()

        if mode == "STOPWATCH":
            self.sw_controls.show()
        elif mode == "NOTES":
            self.notes_controls.show()
        elif mode == "FOCUS":
            self.focus_controls.show()

    def update_gif(self):
        mode = self.modes[self.current_mode_idx]
        movie = self.movies.get(mode, self.movies["TIME"])
        self.cat_label.setMovie(movie)
        movie.start()

    #main disp
    
    def update_display(self):
        self.update_gif()
        mode = self.modes[self.current_mode_idx]

        if mode == "TIME":
            self.display_label.setText(QTime.currentTime().toString("hh:mm:ss"))

        elif mode == "NOTES":
            self.display_label.setText(
                f"<div style='font-family:{self.pixel_font_name}; font-size:8pt; color:white; text-align:left;'>"
                f"{self.notes_text}"
                f"</div>"
            )

        elif mode == "STOPWATCH":
            total_ms = self.sw_elapsed
            if self.sw_running:
                total_ms += self.sw_timer.elapsed()
            s = (total_ms // 1000) % 60
            m = (total_ms // 60000) % 60
            h = (total_ms // 3600000)
            self.display_label.setText(f"{h:02}:{m:02}:{s:02}")

        elif mode == "TEMP":
            cpu = self.sensor_data.get("cpu", "00%").zfill(3)
            gpu = self.sensor_data.get("gpu", "00%").zfill(3)
            disc = self.sensor_data.get("disc", "00%").zfill(3)
            bat = self.sensor_data.get("bat", "NA")

            self.display_label.setText(
                f"<div style='font-family:{self.pixel_font_name}; font-size:10pt; color:white; text-align:center; line-height:1.2;'>"
                f"CPU: {cpu}<br>"
                f"GPU: {gpu}<br>"
                f"DSC: {disc}<br>"
                f"BAT: {bat}"
                f"</div>"
            )


        elif mode == "FOCUS":
            if self.focus_running:
                elapsed = self.focus_timer.elapsed()
                remaining = max(0, self.focus_duration - elapsed)
                s = (remaining // 1000) % 60
                m = (remaining // 60000) % 60
                self.display_label.setText(
                    f"<div style='font-family:{self.pixel_font_name}; font-size:10pt; color:white; text-align:center; margin-top:10px;'>"
                    f"Focus mode<br><br>{m:02}:{s:02}"
                    f"</div>"
                )
            else:
                self.reset_focus()

        elif mode == "CALENDAR":
            today = date.today()
            cal = calendar.TextCalendar(calendar.SUNDAY)
            month_str = cal.formatmonth(today.year, today.month)
            self.display_label.setText(
                f"<pre style='font-family:{self.pixel_font_name}; font-size:7pt; color:white; text-align:center; margin:0;'>"
                f"{month_str}"
                f"</pre>"
            )
    def update_sensors(self, data: dict):
        """Receive sensor stats from SensorThread and refresh display."""
        self.sensor_data = data
        self.update_display()

    def save_note(self):
        self.notes_text = self.notes_input.text()
        self.update_display()

    def next_mode(self):
        self.current_mode_idx = (self.current_mode_idx + 1) % len(self.modes)
        self.toggle_controls()
        self.update_display()

    def prev_mode(self):
        self.current_mode_idx = (self.current_mode_idx - 1) % len(self.modes)
        self.toggle_controls()
        self.update_display()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.old_pos:
            delta = QPoint(event.globalPosition().toPoint() - self.old_pos)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()
