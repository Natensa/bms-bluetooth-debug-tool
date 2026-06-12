# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QDial, QComboBox, QPushButton, QCheckBox, QStatusBar)

class BMSDashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BMS Advanced Dashboard")
        self.setGeometry(100, 100, 1000, 700)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        config_layout = QHBoxLayout()
        config_layout.addWidget(QLabel("Port:"))
        self.port_combo = QComboBox()
        self.port_combo.addItems(["COM1", "COM2", "COM3"])
        config_layout.addWidget(self.port_combo)
        
        self.connect_btn = QPushButton("Connect")
        config_layout.addWidget(self.connect_btn)
        layout.addLayout(config_layout)
        
        gauges_layout = QHBoxLayout()
        gauges_layout.addWidget(self.create_gauge("Voltage", 0, 100, 48))
        gauges_layout.addWidget(self.create_gauge("Current", -50, 50, 0))
        gauges_layout.addWidget(self.create_progress("SOC", 85))
        layout.addLayout(gauges_layout)
        
        fault_layout = QHBoxLayout()
        fault_layout.addWidget(QLabel("Fault Codes:"))
        for i in range(1, 8):
            fault_layout.addWidget(QCheckBox("E%02d" % i))
        layout.addLayout(fault_layout)
        
        self.status_label = QLabel("Status: Normal")
        self.status_label.setStyleSheet("color: green; font-weight: bold")
        layout.addWidget(self.status_label)

    def create_gauge(self, label, min_val, max_val, value):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addWidget(QLabel(label))
        dial = QDial()
        dial.setRange(min_val, max_val)
        dial.setValue(value)
        layout.addWidget(dial)
        layout.addWidget(QLabel(str(value)))
        return widget
        
    def create_progress(self, label, value):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addWidget(QLabel(label))
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(value)
        layout.addWidget(bar)
        layout.addWidget(QLabel(str(value) + "%"))
        return widget

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSDashboard()
    window.show()
    sys.exit(app.exec_())