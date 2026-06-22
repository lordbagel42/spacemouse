import sys
import os
import json
import subprocess
import signal
from PySide6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget,
                             QVBoxLayout, QHBoxLayout, QLabel, QSlider,
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QComboBox, QLineEdit, QFileDialog, QMessageBox,
                             QGroupBox, QScrollArea, QInputDialog)
from PySide6.QtCore import Qt, QTimer
import spnav_lib
import config_mgr

class SpnavGui(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SpaceMouse Linux Enterprise GUI")
        self.resize(1000, 800)

        self.ws_process = None

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.actions = {
            "None": "none",
            "Sensitivity Up": "sensitivity-up",
            "Sensitivity Down": "sensitivity-down",
            "Sensitivity Reset": "sensitivity-reset",
            "Disable Rotation": "disable-rotation",
            "Disable Translation": "disable-translation",
            "Dominant Axis": "dominant-axis",
            "Fit": "fit", "Esc": "esc", "Alt": "alt", "Shift": "shift", "Ctrl": "ctrl"
        }

        self.init_status_tab()
        self.init_sensitivity_tab()
        self.init_buttons_tab()
        self.init_lcd_tab()
        self.init_browser_tab()
        self.init_profiles_tab()

        self.spnav_opened = False
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(2000)

        self.load_from_system()

    def init_status_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        group = QGroupBox("Service Management")
        gl = QVBoxLayout()
        self.daemon_status = QLabel("Daemon Status: Checking...")
        gl.addWidget(self.daemon_status)
        btn_start = QPushButton("Start spacenavd")
        btn_start.clicked.connect(self.start_daemon)
        gl.addWidget(btn_start)
        btn_stop = QPushButton("Stop spacenavd")
        btn_stop.clicked.connect(self.stop_daemon)
        gl.addWidget(btn_stop)
        group.setLayout(gl)
        layout.addWidget(group)
        self.dev_info = QLabel("Device: None detected")
        layout.addWidget(self.dev_info)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Status")

    def init_sensitivity_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Global Sensitivity"))
        self.sens_slider = QSlider(Qt.Horizontal)
        self.sens_slider.setRange(1, 400)
        self.sens_slider.setValue(100)
        self.sens_slider.valueChanged.connect(self.on_sens_changed)
        layout.addWidget(self.sens_slider)
        btn_save = QPushButton("Save Global Settings")
        btn_save.clicked.connect(self.save_to_system)
        layout.addWidget(btn_save)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Sensitivity")

    def init_buttons_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        self.button_table = QTableWidget(31, 2)
        self.button_table.setHorizontalHeaderLabels(["Button", "Action"])
        self.button_combos = []
        action_names = list(self.actions.keys())
        for i in range(31):
            name = config_mgr.ENTERPRISE_BUTTONS.get(i, f"Button {i}")
            self.button_table.setItem(i, 0, QTableWidgetItem(name))
            combo = QComboBox()
            combo.addItems(action_names)
            self.button_table.setCellWidget(i, 1, combo)
            self.button_combos.append(combo)
        layout.addWidget(self.button_table)
        btn_apply = QPushButton("Apply Button Mappings")
        btn_apply.clicked.connect(self.apply_button_mappings)
        layout.addWidget(btn_apply)
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Buttons")

    def init_lcd_tab(self):
        tab = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.addWidget(QLabel("SpaceMouse Enterprise LCD Labels (Buttons 1-12)"))
        self.lcd_inputs = []
        for i in range(12):
            h = QHBoxLayout()
            h.addWidget(QLabel(f"Button {i+1}:"))
            le = QLineEdit(); le.setMaxLength(15)
            self.lcd_inputs.append(le)
            h.addWidget(le)
            layout.addLayout(h)
        btn_apply = QPushButton("Apply LCD Labels")
        btn_apply.clicked.connect(self.apply_lcd_labels)
        layout.addWidget(btn_apply)
        layout.addStretch()
        scroll.setWidget(content)
        v = QVBoxLayout(tab); v.addWidget(scroll)
        self.tabs.addTab(tab, "LCD")

    def init_browser_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        group = QGroupBox("Websocket Bridge (for Onshape, etc.)")
        gl = QVBoxLayout()
        self.ws_status = QLabel("Browser Bridge Status: Stopped")
        gl.addWidget(self.ws_status)
        btn_start = QPushButton("Start Browser Bridge")
        btn_start.clicked.connect(self.start_ws)
        gl.addWidget(btn_start)
        btn_stop = QPushButton("Stop Browser Bridge")
        btn_stop.clicked.connect(self.stop_ws)
        gl.addWidget(btn_stop)
        group.setLayout(gl)
        layout.addWidget(group)
        info = QLabel("Starts server on 127.51.68.120:8181. Trust cert at https://127.51.68.120:8181")
        info.setWordWrap(True); layout.addWidget(info)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Browser")

    def init_profiles_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        self.profile_list = QComboBox()
        self.refresh_profiles()
        layout.addWidget(QLabel("Select Profile:"))
        layout.addWidget(self.profile_list)
        h = QHBoxLayout()
        btn_load = QPushButton("Load Profile")
        btn_load.clicked.connect(self.load_profile); h.addWidget(btn_load)
        btn_save = QPushButton("Save Current as Profile")
        btn_save.clicked.connect(self.save_profile); h.addWidget(btn_save)
        layout.addLayout(h)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "Profiles")

    def update_status(self):
        try:
            subprocess.check_output(["pgrep", "spacenavd"])
            self.daemon_status.setText("Daemon Status: Running")
            if not self.spnav_opened:
                if spnav_lib.spnav_open() == 0:
                    self.spnav_opened = True
                    dt = spnav_lib.get_dev_type()
                    self.dev_info.setText(f"Device Type: {dt}")
        except:
            self.daemon_status.setText("Daemon Status: Stopped")
            self.spnav_opened = False
            spnav_lib.spnav_close()
            self.dev_info.setText("Device: None detected")
        if self.ws_process and self.ws_process.poll() is None:
            self.ws_status.setText("Browser Bridge Status: Running")
        else:
            self.ws_status.setText("Browser Bridge Status: Stopped")

    def load_from_system(self):
        cfg = config_mgr.read_spnavrc()
        if 'sensitivity' in cfg:
            try: self.sens_slider.setValue(int(float(cfg['sensitivity']) * 100))
            except: pass
        inv = {v: k for k, v in self.actions.items()}
        for i in range(31):
            key = f"bnact{i}"
            if key in cfg:
                self.button_combos[i].setCurrentText(inv.get(cfg[key], "None"))

    def save_to_system(self):
        cfg = config_mgr.read_spnavrc()
        cfg['sensitivity'] = str(self.sens_slider.value() / 100.0)
        for i, combo in enumerate(self.button_combos):
            act = self.actions.get(combo.currentText(), "none")
            if act != "none": cfg[f"bnact{i}"] = act
            else: cfg.pop(f"bnact{i}", None)
        config_mgr.write_spnavrc(cfg)
        if self.spnav_opened:
            spnav_lib.set_sensitivity(self.sens_slider.value() / 100.0)
            spnav_lib.save_config()

    def on_sens_changed(self, val):
        if self.spnav_opened: spnav_lib.set_sensitivity(val / 100.0)

    def apply_button_mappings(self):
        if not self.spnav_opened:
            QMessageBox.warning(self, "Warning", "spacenavd not running")
            return
        self.save_to_system()
        try: subprocess.run(["pkexec", "pkill", "-HUP", "spacenavd"])
        except: pass

    def apply_lcd_labels(self):
        if not self.spnav_opened:
            QMessageBox.warning(self, "Warning", "spacenavd not running")
            return
        for i, inp in enumerate(self.lcd_inputs):
            spnav_lib.set_lcd_label(i, inp.text())

    def start_daemon(self): subprocess.run(["pkexec", "spacenavd"])
    def stop_daemon(self): subprocess.run(["pkexec", "pkill", "spacenavd"])

    def start_ws(self):
        if self.ws_process: self.stop_ws()
        ws_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../spacenav-ws"))
        self.ws_process = subprocess.Popen(["uv", "run", "spacenav-ws", "serve"], cwd=ws_dir)

    def stop_ws(self):
        if self.ws_process: self.ws_process.terminate(); self.ws_process = None

    def refresh_profiles(self):
        self.profile_list.clear()
        pd = os.path.abspath(os.path.join(os.path.dirname(__file__), "../profiles"))
        if not os.path.exists(pd): os.makedirs(pd)
        for f in os.listdir(pd):
            if f.endswith(".json"): self.profile_list.addItem(f[:-5])

    def save_profile(self):
        name, ok = QInputDialog.getText(self, "Save Profile", "Profile Name:")
        if ok and name:
            data = {"sensitivity": self.sens_slider.value(), "lcd": [w.text() for w in self.lcd_inputs],
                    "buttons": [c.currentText() for c in self.button_combos]}
            pd = os.path.abspath(os.path.join(os.path.dirname(__file__), "../profiles"))
            with open(os.path.join(pd, f"{name}.json"), "w") as f: json.dump(data, f)
            self.refresh_profiles()

    def load_profile(self):
        name = self.profile_list.currentText()
        if not name: return
        pd = os.path.abspath(os.path.join(os.path.dirname(__file__), "../profiles"))
        with open(os.path.join(pd, f"{name}.json"), "r") as f:
            data = json.load(f)
            self.sens_slider.setValue(data.get("sensitivity", 100))
            lcd = data.get("lcd", [])
            for i, text in enumerate(lcd):
                if i < len(self.lcd_inputs): self.lcd_inputs[i].setText(text)
            btns = data.get("buttons", [])
            for i, act in enumerate(btns):
                if i < len(self.button_combos): self.button_combos[i].setCurrentText(act)
            self.apply_lcd_labels()
            self.apply_button_mappings()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = SpnavGui()
    w.show()
    # sys.exit(app.exec())
