# BMS Monitor Template
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QHBoxLayout, QLabel,
                             QDoubleSpinBox, QPushButton, QComboBox,
                             QTextEdit)

class BMSMonitor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BMS Monitor")
        self.setGeometry(100, 100, 800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Config
        config = QHBoxLayout()
        config.addWidget(QLabel("COM:"))
        self.port = QComboBox()
        self.port.addItems(["COM1", "COM2", "COM3"])
        config.addWidget(self.port)
        layout.addLayout(config)
        
        # Data Display
        data_layout = QHBoxLayout()
        for name in ["Voltage", "Current", "SOC", "Temp"]:
            group = QWidget()
            gl = QVBoxLayout(group)
            gl.addWidget(QLabel(name))
            val = QLabel("0")
            val.setFont(QFont("Arial", 18))
            gl.addWidget(val)
            data_layout.addWidget(group)
        layout.addLayout(data_layout)
        
        # Send/Receive
        self.receive = QTextEdit()
        self.receive.setReadOnly(True)
        layout.addWidget(self.receive)
        
        send_layout = QHBoxLayout()
        self.send_input = QLineEdit()
        send_layout.addWidget(self.send_input)
        self.send_btn = QPushButton("Send")
        send_layout.addWidget(self.send_btn)
        layout.addLayout(send_layout)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSMonitor()
    window.show()
    sys.exit(app.exec_())