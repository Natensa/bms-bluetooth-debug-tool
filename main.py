# -*- coding: utf-8 -*-
import sys
import json
import serial
import serial.tools.list_ports
import os
import time
import base64
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QComboBox, QPushButton, QLineEdit, QTextEdit, QLabel, QMessageBox, 
                             QSplitter, QCheckBox, QDoubleSpinBox, QSpinBox, QStatusBar,
                             QGroupBox, QGridLayout, QFileDialog, QRadioButton, QScrollArea)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt5.QtGui import QPixmap, QImage


try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class AIImageAnalyzer(QThread):
    analysis_complete = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, image_path, api_key, provider='openai'):
        super().__init__()
        self.image_path = image_path
        self.api_key = api_key
        self.provider = provider
    
    def run(self):
        try:
            with open(self.image_path, 'rb') as f:
                image_data = f.read()
            
            if self.provider == 'openai':
                self._analyze_with_openai(image_data)
            elif self.provider == 'huggingface':
                self._analyze_with_huggingface(image_data)
            else:
                self.error_occurred.emit("Unsupported provider")
                
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def _analyze_with_openai(self, image_data):
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """Analyze this UI design image and generate PyQt5/PySide2 code. 
                            
Please identify:
1. All UI elements (buttons, labels, text fields, checkboxes, etc.)
2. Layout structure (horizontal/vertical arrangements)
3. Color scheme and styling
4. Any icons or special elements

Generate complete Python code for a PyQt5 application that matches this design.
Make sure the code is runnable and well-structured."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 4096
        }
        
        response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
        
        result = response.json()
        code = result['choices'][0]['message']['content']
        
        self.analysis_complete.emit(code)
    
    def _analyze_with_huggingface(self, image_data):
        API_URL = "https://api-inference.huggingface.co/models/llava-hf/llava-1.5-7b-hf"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        payload = {
            "inputs": f"""USER: Analyze this UI design image and generate PyQt5/PySide2 code. 
            
Please identify:
1. All UI elements (buttons, labels, text fields, checkboxes, etc.)
2. Layout structure (horizontal/vertical arrangements)
3. Color scheme and styling
4. Any icons or special elements

Generate complete Python code for a PyQt5 application that matches this design.
Make sure the code is runnable and well-structured.

IMAGE:
<image>
ASSISTANT:""",
            "image": base64_image,
            "parameters": {
                "max_new_tokens": 2048,
                "temperature": 0.1
            }
        }
        
        response = requests.post(API_URL, headers=headers, json=payload)
        response.raise_for_status()
        
        result = response.json()
        if isinstance(result, list) and len(result) > 0:
            code = result[0].get('generated_text', '')
        else:
            code = str(result)
        
        self.analysis_complete.emit(code)


class AutoRefreshComboBox(QComboBox):
    def showPopup(self):
        self.clear()
        ports = serial.tools.list_ports.comports()
        for port in ports:
            self.addItem("%s - %s" % (port.device, port.description))
        super().showPopup()


class SerialThread(QThread):
    data_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, port, baud_rate):
        super().__init__()
        self.port = port
        self.baud_rate = baud_rate
        self.ser = None
        self.running = True

    def run(self):
        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                bytesize=serial.EIGHTBITS,
                timeout=0.1,
                xonxoff=False,
                rtscts=False,
                dsrdtr=False
            )
            buffer = ''
            while self.running:
                try:
                    if self.ser.in_waiting > 0:
                        bytes_read = self.ser.read(self.ser.in_waiting)
                        buffer += bytes_read.decode('utf-8', errors='ignore')
                        while '\n' in buffer:
                            line, buffer = buffer.split('\n', 1)
                            line = line.strip()
                            if line:
                                self.data_received.emit(line)
                except Exception as e:
                    pass
                time.sleep(0.01)
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            if self.ser and self.ser.is_open:
                self.ser.close()

    def stop(self):
        self.running = False
        self.wait()

    def send_data(self, data):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write((data + '\n').encode('utf-8'))
                self.ser.flush()
                return True, len(data) + 1
            except Exception as e:
                self.error_occurred.emit(str(e))
                return False, 0
        return False, 0


class DataLogger:
    def __init__(self):
        self.auto_save = False
        self.log_dir = os.path.join(os.path.dirname(__file__), 'logs')
        self.log_file = None
        self.format = 'json'
        self.ensure_log_dir()

    def ensure_log_dir(self):
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

    def log_data(self, direction, data, timestamp=None):
        if timestamp is None:
            timestamp = datetime.now().isoformat()
        
        log_entry = {
            'timestamp': timestamp,
            'direction': direction,
            'data': data
        }
        
        if self.auto_save:
            self.ensure_log_dir()
            filename = "bms_log_%s.%s" % (datetime.now().strftime('%Y%m%d'), self.format)
            filepath = os.path.join(self.log_dir, filename)
            
            if self.format == 'json':
                with open(filepath, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
            else:
                with open(filepath, 'a', encoding='utf-8') as f:
                    f.write("%s,%s,%s\n" % (timestamp, direction, data))
        
        return log_entry


class BMSMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ShenLiZhuo BMS Simulator")
        self.setGeometry(100, 100, 1200, 800)
        
        self.serial_thread = None
        self.data_logger = DataLogger()
        self.all_logs = []
        
        self.auto_send_timers = {
            'voltage': QTimer(),
            'current': QTimer(),
            'soc': QTimer(),
            'temperature': QTimer()
        }
        
        for key in self.auto_send_timers:
            self.auto_send_timers[key].timeout.connect(lambda k=key: self.auto_increment_and_send(k))
        
        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Serial: Disconnected")
        
        self.sent_bytes = 0
        self.received_bytes = 0
        
        config_layout = QHBoxLayout()
        port_label = QLabel("COM Port:")
        self.port_combo = AutoRefreshComboBox()
        
        baud_label = QLabel("Baud Rate:")
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "19200", "38400", "57600", "115200", "230400"])
        self.baud_combo.setCurrentText("115200")
        
        self.connect_btn = QPushButton("Open Serial")
        self.connect_btn.clicked.connect(self.toggle_serial)
        
        config_layout.addWidget(port_label)
        config_layout.addWidget(self.port_combo)
        config_layout.addWidget(baud_label)
        config_layout.addWidget(self.baud_combo)
        config_layout.addWidget(self.connect_btn)
        
        self.auto_save_radio = QRadioButton("Auto Save")
        self.manual_save_radio = QRadioButton("Manual Save")
        self.manual_save_radio.setChecked(True)
        self.save_btn = QPushButton("Save Logs")
        self.save_btn.clicked.connect(self.save_logs)
        self.log_format_combo = QComboBox()
        self.log_format_combo.addItems(["JSON", "CSV"])
        self.log_format_combo.setCurrentText("JSON")
        
        config_layout.addWidget(self.auto_save_radio)
        config_layout.addWidget(self.manual_save_radio)
        config_layout.addWidget(QLabel("Log Format:"))
        config_layout.addWidget(self.log_format_combo)
        config_layout.addWidget(self.save_btn)
        config_layout.addStretch()
        
        main_layout.addLayout(config_layout)
        
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        
        input_group = QGroupBox("Data Input")
        input_layout = QGridLayout(input_group)
        
        self.create_data_input(input_layout, "voltage", "Voltage (10mV)", 0)
        self.create_data_input(input_layout, "current", "Current (10mA)", 1)
        self.create_data_input(input_layout, "soc", "SOC (%)", 2)
        self.create_data_input(input_layout, "temperature", "Temperature (C)", 3)
        
        top_layout.addWidget(input_group)
        
        fault_group = QGroupBox("Fault Codes")
        fault_layout = QHBoxLayout(fault_group)
        self.fault_checkboxes = []
        for i in range(1, 16):
            cb = QCheckBox("E%02d" % i)
            self.fault_checkboxes.append(cb)
            fault_layout.addWidget(cb)
        
        send_layout = QVBoxLayout()
        send_layout.addWidget(fault_group)
        
        self.send_btn1 = QPushButton("Send All Data")
        self.send_btn1.clicked.connect(self.send_all_data)
        self.send_btn1.setEnabled(False)
        send_layout.addWidget(self.send_btn1)
        send_layout.addStretch()
        
        top_layout.addLayout(send_layout)
        
        main_layout.addWidget(top_widget)
        
        bottom_widget = QWidget()
        bottom_layout = QHBoxLayout(bottom_widget)
        
        send_panel = QWidget()
        send_panel_layout = QVBoxLayout(send_panel)
        send_display_label = QLabel("Sent Data:")
        self.send_display = QTextEdit()
        self.send_display.setReadOnly(True)
        send_panel_layout.addWidget(send_display_label)
        send_panel_layout.addWidget(self.send_display)
        
        receive_panel = QWidget()
        receive_panel_layout = QVBoxLayout(receive_panel)
        receive_display_label = QLabel("Received Data:")
        self.receive_display = QTextEdit()
        self.receive_display.setReadOnly(True)
        receive_panel_layout.addWidget(receive_display_label)
        receive_panel_layout.addWidget(self.receive_display)
        
        bottom_layout.addWidget(send_panel)
        bottom_layout.addWidget(receive_panel)
        
        main_layout.addWidget(bottom_widget)
        
        ai_group = QGroupBox("AI UI Generator")
        ai_layout = QVBoxLayout(ai_group)
        
        ai_top_layout = QHBoxLayout()
        
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["OpenAI (GPT-4o)", "Hugging Face (LLaVA)", "Local Template"])
        self.provider_combo.currentIndexChanged.connect(self.on_provider_changed)
        ai_top_layout.addWidget(QLabel("Provider:"))
        ai_top_layout.addWidget(self.provider_combo)
        
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setPlaceholderText("Enter API Key")
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        ai_top_layout.addWidget(QLabel("API Key:"))
        ai_top_layout.addWidget(self.api_key_edit)
        
        self.upload_btn = QPushButton("Upload Image")
        self.upload_btn.clicked.connect(self.upload_image)
        ai_top_layout.addWidget(self.upload_btn)
        
        self.generate_btn = QPushButton("Generate UI Code")
        self.generate_btn.clicked.connect(self.generate_ui_code)
        self.generate_btn.setEnabled(False)
        ai_top_layout.addWidget(self.generate_btn)
        
        ai_layout.addLayout(ai_top_layout)
        
        self.image_preview = QLabel("No image selected")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setStyleSheet("border: 1px solid gray;")
        self.image_preview.setFixedSize(300, 200)
        ai_layout.addWidget(self.image_preview)
        
        self.template_combo = QComboBox()
        self.template_combo.addItems([
            "Select Template",
            "Basic Form (Labels + Inputs)",
            "Button Panel",
            "Serial Monitor",
            "Data Logger",
            "Dashboard (Gauges)",
            "Custom Layout"
        ])
        self.template_combo.setEnabled(False)
        template_layout = QHBoxLayout()
        template_layout.addWidget(QLabel("Template:"))
        template_layout.addWidget(self.template_combo)
        ai_layout.addLayout(template_layout)
        
        self.custom_elements = QTextEdit()
        self.custom_elements.setPlaceholderText("For Custom Layout, describe your UI elements:\nExample:\n- Button: OK\n- Label: Voltage\n- TextEdit: Output\n- CheckBox: Enable")
        self.custom_elements.setEnabled(False)
        ai_layout.addWidget(self.custom_elements)
        
        self.generated_code = QTextEdit()
        self.generated_code.setReadOnly(True)
        self.generated_code.setPlaceholderText("Generated UI code will appear here...")
        ai_layout.addWidget(self.generated_code)
        
        self.save_code_btn = QPushButton("Save Code to File")
        self.save_code_btn.clicked.connect(self.save_generated_code)
        self.save_code_btn.setEnabled(False)
        ai_layout.addWidget(self.save_code_btn)
        
        main_layout.addWidget(ai_group)
        
        self.selected_image_path = None

    def on_provider_changed(self):
        provider = self.provider_combo.currentText()
        is_local = provider == "Local Template"
        
        self.api_key_edit.setEnabled(not is_local)
        self.upload_btn.setEnabled(not is_local)
        self.image_preview.setEnabled(not is_local)
        self.template_combo.setEnabled(is_local)
        self.custom_elements.setEnabled(is_local)
        
        if is_local:
            self.image_preview.setText("Local Mode - No Image Needed")
            self.generate_btn.setEnabled(True)
        else:
            self.image_preview.setText("No image selected")
            self.generate_btn.setEnabled(self.selected_image_path is not None)

    def generate_ui_code(self):
        provider = self.provider_combo.currentText()
        
        if provider == "Local Template":
            self.generate_local_template()
            return
        
        if not self.selected_image_path:
            QMessageBox.warning(self, "Warning", "Please select an image first")
            return
        
        api_key = self.api_key_edit.text().strip()
        if not api_key:
            QMessageBox.warning(self, "Warning", "Please enter your API key")
            return
        
        if not HAS_REQUESTS:
            QMessageBox.critical(self, "Error", "requests library not installed. Please install it with: pip install requests")
            return
        
        provider_type = 'openai' if provider == 'OpenAI (GPT-4o)' else 'huggingface'
        
        self.generate_btn.setEnabled(False)
        self.generated_code.clear()
        self.generated_code.append("Analyzing image... Please wait...")
        
        self.ai_analyzer = AIImageAnalyzer(self.selected_image_path, api_key, provider_type)
        self.ai_analyzer.analysis_complete.connect(self.handle_ai_result)
        self.ai_analyzer.error_occurred.connect(self.handle_ai_error)
        self.ai_analyzer.start()

    def generate_local_template(self):
        template = self.template_combo.currentText()
        
        if template == "Select Template":
            QMessageBox.warning(self, "Warning", "Please select a template")
            return
        
        code = self.generate_template_code(template)
        self.generated_code.clear()
        self.generated_code.append(code)
        self.save_code_btn.setEnabled(True)

    def generate_template_code(self, template):
        templates = {
            "Basic Form (Labels + Inputs)": self._generate_basic_form_code,
            "Button Panel": self._generate_button_panel_code,
            "Serial Monitor": self._generate_serial_monitor_code,
            "Data Logger": self._generate_data_logger_code,
            "Dashboard (Gauges)": self._generate_dashboard_code,
            "Custom Layout": self._generate_custom_layout_code
        }
        
        return templates.get(template, self._generate_basic_form_code)()

    def _generate_basic_form_code(self):
        return """# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, 
                             QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QSpinBox, QDoubleSpinBox)

class BasicFormWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Basic Form")
        self.setGeometry(100, 100, 400, 300)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Voltage Input
        voltage_layout = QHBoxLayout()
        voltage_layout.addWidget(QLabel("Voltage (V):"))
        self.voltage_spin = QDoubleSpinBox()
        self.voltage_spin.setRange(0, 100)
        voltage_layout.addWidget(self.voltage_spin)
        layout.addLayout(voltage_layout)
        
        # Current Input
        current_layout = QHBoxLayout()
        current_layout.addWidget(QLabel("Current (A):"))
        self.current_spin = QDoubleSpinBox()
        self.current_spin.setRange(-50, 50)
        current_layout.addWidget(self.current_spin)
        layout.addLayout(current_layout)
        
        # Temperature Input
        temp_layout = QHBoxLayout()
        temp_layout.addWidget(QLabel("Temperature (C):"))
        self.temp_spin = QDoubleSpinBox()
        self.temp_spin.setRange(-40, 125)
        temp_layout.addWidget(self.temp_spin)
        layout.addLayout(temp_layout)
        
        # Submit Button
        self.submit_btn = QPushButton("Submit")
        self.submit_btn.clicked.connect(self.on_submit)
        layout.addWidget(self.submit_btn)
        
    def on_submit(self):
        print(f"Voltage: {self.voltage_spin.value()}V")
        print(f"Current: {self.current_spin.value()}A")
        print(f"Temperature: {self.temp_spin.value()}C")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BasicFormWindow()
    window.show()
    sys.exit(app.exec_())
"""

    def _generate_button_panel_code(self):
        return """# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, 
                             QVBoxLayout, QHBoxLayout, QPushButton)

class ButtonPanelWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Button Panel")
        self.setGeometry(100, 100, 400, 200)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Button Row 1
        row1 = QHBoxLayout()
        self.btn_start = QPushButton("Start")
        self.btn_start.clicked.connect(lambda: print("Start clicked"))
        row1.addWidget(self.btn_start)
        
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.clicked.connect(lambda: print("Stop clicked"))
        row1.addWidget(self.btn_stop)
        layout.addLayout(row1)
        
        # Button Row 2
        row2 = QHBoxLayout()
        self.btn_save = QPushButton("Save")
        self.btn_save.clicked.connect(lambda: print("Save clicked"))
        row2.addWidget(self.btn_save)
        
        self.btn_load = QPushButton("Load")
        self.btn_load.clicked.connect(lambda: print("Load clicked"))
        row2.addWidget(self.btn_load)
        
        self.btn_reset = QPushButton("Reset")
        self.btn_reset.clicked.connect(lambda: print("Reset clicked"))
        row2.addWidget(self.btn_reset)
        layout.addLayout(row2)
        
        # Button Row 3
        row3 = QHBoxLayout()
        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(lambda: print("OK clicked"))
        row3.addWidget(self.btn_ok)
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(lambda: print("Cancel clicked"))
        row3.addWidget(self.btn_cancel)
        layout.addLayout(row3)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ButtonPanelWindow()
    window.show()
    sys.exit(app.exec_())
"""

    def _generate_serial_monitor_code(self):
        return """# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, 
                             QVBoxLayout, QHBoxLayout, QTextEdit, 
                             QLineEdit, QPushButton, QComboBox)

class SerialMonitorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Serial Monitor")
        self.setGeometry(100, 100, 800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Config Panel
        config_layout = QHBoxLayout()
        config_layout.addWidget(QLabel("Port:"))
        self.port_combo = QComboBox()
        self.port_combo.addItems(["COM1", "COM2", "COM3", "COM4"])
        config_layout.addWidget(self.port_combo)
        
        config_layout.addWidget(QLabel("Baud:"))
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "19200", "115200"])
        config_layout.addWidget(self.baud_combo)
        
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.toggle_connect)
        config_layout.addWidget(self.connect_btn)
        layout.addLayout(config_layout)
        
        # Receive Display
        self.receive_display = QTextEdit()
        self.receive_display.setReadOnly(True)
        layout.addWidget(self.receive_display)
        
        # Send Panel
        send_layout = QHBoxLayout()
        self.send_input = QLineEdit()
        self.send_input.returnPressed.connect(self.send_data)
        send_layout.addWidget(self.send_input)
        
        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.send_data)
        send_layout.addWidget(self.send_btn)
        layout.addWidget(send_layout)
        
        self.connected = False
        
    def toggle_connect(self):
        self.connected = not self.connected
        self.connect_btn.setText("Disconnect" if self.connected else "Connect")
        
    def send_data(self):
        data = self.send_input.text()
        if data:
            self.receive_display.append(f"> {data}")
            self.send_input.clear()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SerialMonitorWindow()
    window.show()
    sys.exit(app.exec_())
"""

    def _generate_data_logger_code(self):
        return """# -*- coding: utf-8 -*-
import sys
import csv
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, 
                             QVBoxLayout, QHBoxLayout, QTextEdit, 
                             QPushButton, QRadioButton)

class DataLoggerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Data Logger")
        self.setGeometry(100, 100, 800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Log Display
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        layout.addWidget(self.log_display)
        
        # Control Panel
        control_layout = QHBoxLayout()
        
        self.auto_save_radio = QRadioButton("Auto Save")
        self.auto_save_radio.setChecked(True)
        control_layout.addWidget(self.auto_save_radio)
        
        self.manual_save_radio = QRadioButton("Manual Save")
        control_layout.addWidget(self.manual_save_radio)
        
        self.save_btn = QPushButton("Save Log")
        self.save_btn.clicked.connect(self.save_log)
        control_layout.addWidget(self.save_btn)
        
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.log_display.clear)
        control_layout.addWidget(self.clear_btn)
        layout.addLayout(control_layout)
        
        self.log_entries = []
        
    def add_log(self, direction, data):
        timestamp = datetime.now().isoformat()
        log = f"{timestamp} [{direction}] {data}"
        self.log_display.append(log)
        self.log_entries.append((timestamp, direction, data))
        
        if self.auto_save_radio.isChecked():
            self._auto_save()
            
    def _auto_save(self):
        filename = f"log_{datetime.now().strftime('%Y%m%d')}.csv"
        with open(filename, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(self.log_entries[-1])
            
    def save_log(self):
        filename = f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "direction", "data"])
            writer.writerows(self.log_entries)
        print(f"Log saved to {filename}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DataLoggerWindow()
    window.show()
    sys.exit(app.exec_())
"""

    def _generate_dashboard_code(self):
        return """# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, 
                             QVBoxLayout, QHBoxLayout, QLabel, 
                             QProgressBar, QDial)

class DashboardWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dashboard")
        self.setGeometry(100, 100, 600, 400)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Gauges Row
        gauges_layout = QHBoxLayout()
        
        # Voltage Gauge
        voltage_group = QWidget()
        v_layout = QVBoxLayout(voltage_group)
        v_layout.addWidget(QLabel("Voltage"))
        self.voltage_dial = QDial()
        self.voltage_dial.setRange(0, 100)
        self.voltage_dial.setValue(48)
        v_layout.addWidget(self.voltage_dial)
        self.voltage_label = QLabel("48.0V")
        v_layout.addWidget(self.voltage_label)
        gauges_layout.addWidget(voltage_group)
        
        # Current Gauge
        current_group = QWidget()
        c_layout = QVBoxLayout(current_group)
        c_layout.addWidget(QLabel("Current"))
        self.current_dial = QDial()
        self.current_dial.setRange(-50, 50)
        c_layout.addWidget(self.current_dial)
        self.current_label = QLabel("0.0A")
        c_layout.addWidget(self.current_label)
        gauges_layout.addWidget(current_group)
        
        # SOC Gauge
        soc_group = QWidget()
        s_layout = QVBoxLayout(soc_group)
        s_layout.addWidget(QLabel("SOC"))
        self.soc_bar = QProgressBar()
        self.soc_bar.setRange(0, 100)
        self.soc_bar.setValue(85)
        s_layout.addWidget(self.soc_bar)
        self.soc_label = QLabel("85%")
        s_layout.addWidget(self.soc_label)
        gauges_layout.addWidget(soc_group)
        
        layout.addLayout(gauges_layout)
        
        # Status Labels
        status_layout = QHBoxLayout()
        status_layout.addWidget(QLabel("Status:"))
        self.status_label = QLabel("Normal")
        self.status_label.setStyleSheet("color: green")
        status_layout.addWidget(self.status_label)
        layout.addLayout(status_layout)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DashboardWindow()
    window.show()
    sys.exit(app.exec_())
"""

    def _generate_custom_layout_code(self):
        elements = self.custom_elements.toPlainText().strip()
        if not elements:
            elements = "- Button: OK\n- Button: Cancel\n- Label: Status\n- TextEdit: Output"
        
        lines = elements.split('\n')
        code_lines = []
        
        code_lines.append("# -*- coding: utf-8 -*-\nimport sys")
        code_lines.append("from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, ")
        code_lines.append("                             QVBoxLayout, QHBoxLayout, QLabel, ")
        code_lines.append("                             QPushButton, QTextEdit, QCheckBox, ")
        code_lines.append("                             QLineEdit, QSpinBox, QDoubleSpinBox)")
        code_lines.append("")
        code_lines.append("class CustomWindow(QMainWindow):")
        code_lines.append("    def __init__(self):")
        code_lines.append("        super().__init__()")
        code_lines.append("        self.setWindowTitle(\"Custom UI\")")
        code_lines.append("        self.setGeometry(100, 100, 600, 400)")
        code_lines.append("        ")
        code_lines.append("        central = QWidget()")
        code_lines.append("        self.setCentralWidget(central)")
        code_lines.append("        layout = QVBoxLayout(central)")
        code_lines.append("        ")
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith('-'):
                line = line[1:].strip()
            
            parts = line.split(':', 1)
            if len(parts) == 2:
                elem_type = parts[0].strip()
                elem_name = parts[1].strip()
                var_name = elem_name.lower().replace(' ', '_')
                
                if elem_type == 'Button':
                    code_lines.append(f"        self.btn_{var_name} = QPushButton(\"{elem_name}\")")
                    code_lines.append(f"        self.btn_{var_name}.clicked.connect(lambda: print(\"{elem_name} clicked\"))")
                    code_lines.append(f"        layout.addWidget(self.btn_{var_name})")
                elif elem_type == 'Label':
                    code_lines.append(f"        self.label_{var_name} = QLabel(\"{elem_name}:\")")
                    code_lines.append(f"        layout.addWidget(self.label_{var_name})")
                elif elem_type == 'TextEdit':
                    code_lines.append(f"        self.text_{var_name} = QTextEdit()")
                    code_lines.append(f"        self.text_{var_name}.setPlaceholderText(\"{elem_name}\")")
                    code_lines.append(f"        layout.addWidget(self.text_{var_name})")
                elif elem_type == 'LineEdit':
                    code_lines.append(f"        self.edit_{var_name} = QLineEdit()")
                    code_lines.append(f"        self.edit_{var_name}.setPlaceholderText(\"{elem_name}\")")
                    code_lines.append(f"        layout.addWidget(self.edit_{var_name})")
                elif elem_type == 'CheckBox':
                    code_lines.append(f"        self.check_{var_name} = QCheckBox(\"{elem_name}\")")
                    code_lines.append(f"        layout.addWidget(self.check_{var_name})")
                elif elem_type == 'SpinBox':
                    code_lines.append(f"        self.spin_{var_name} = QSpinBox()")
                    code_lines.append(f"        layout.addWidget(self.spin_{var_name})")
                elif elem_type == 'DoubleSpinBox':
                    code_lines.append(f"        self.dspin_{var_name} = QDoubleSpinBox()")
                    code_lines.append(f"        layout.addWidget(self.dspin_{var_name})")
        
        code_lines.append("")
        code_lines.append("if __name__ == \"__main__\":")
        code_lines.append("    app = QApplication(sys.argv)")
        code_lines.append("    window = CustomWindow()")
        code_lines.append("    window.show()")
        code_lines.append("    sys.exit(app.exec_())")
        
        return '\n'.join(code_lines)

    def upload_image(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Select Image", "", 
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)")
        
        if filepath:
            self.selected_image_path = filepath
            pixmap = QPixmap(filepath)
            pixmap = pixmap.scaled(self.image_preview.size(), Qt.KeepAspectRatio)
            self.image_preview.setPixmap(pixmap)
            self.generate_btn.setEnabled(True)

    def generate_ui_code(self):
        if not self.selected_image_path:
            QMessageBox.warning(self, "Warning", "Please select an image first")
            return
        
        api_key = self.api_key_edit.text().strip()
        if not api_key:
            QMessageBox.warning(self, "Warning", "Please enter your API key")
            return
        
        if not HAS_REQUESTS:
            QMessageBox.critical(self, "Error", "requests library not installed. Please install it with: pip install requests")
            return
        
        provider = 'openai' if self.provider_combo.currentText() == 'OpenAI (GPT-4o)' else 'huggingface'
        
        self.generate_btn.setEnabled(False)
        self.generated_code.clear()
        self.generated_code.append("Analyzing image... Please wait...")
        
        self.ai_analyzer = AIImageAnalyzer(self.selected_image_path, api_key, provider)
        self.ai_analyzer.analysis_complete.connect(self.handle_ai_result)
        self.ai_analyzer.error_occurred.connect(self.handle_ai_error)
        self.ai_analyzer.start()

    def handle_ai_result(self, code):
        self.generated_code.clear()
        self.generated_code.append(code)
        self.generate_btn.setEnabled(True)
        self.save_code_btn.setEnabled(True)
        
    def handle_ai_error(self, error_msg):
        QMessageBox.critical(self, "AI Error", error_msg)
        self.generated_code.clear()
        self.generated_code.append(f"Error: {error_msg}")
        self.generate_btn.setEnabled(True)

    def save_generated_code(self):
        code = self.generated_code.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, "Warning", "No code to save")
            return
        
        filepath, _ = QFileDialog.getSaveFileName(self, "Save Code", 
            os.path.join(os.path.dirname(__file__), "generated_ui.py"),
            "Python Files (*.py)")
        
        if filepath:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(code)
            QMessageBox.information(self, "Success", "Code saved to:\n%s" % filepath)

    def create_data_input(self, layout, name, label, row):
        layout.addWidget(QLabel(label), row, 0)
        
        self.__dict__[f"{name}_spin"] = QDoubleSpinBox()
        self.__dict__[f"{name}_spin"].setDecimals(1)
        if name == 'voltage':
            self.__dict__[f"{name}_spin"].setRange(0, 10000)
            self.__dict__[f"{name}_spin"].setValue(3600)
            self.__dict__[f"{name}_spin"].setSingleStep(10)
        elif name == 'current':
            self.__dict__[f"{name}_spin"].setRange(-5000, 5000)
            self.__dict__[f"{name}_spin"].setValue(0)
            self.__dict__[f"{name}_spin"].setSingleStep(10)
        elif name == 'soc':
            self.__dict__[f"{name}_spin"].setRange(0, 100)
            self.__dict__[f"{name}_spin"].setValue(80)
            self.__dict__[f"{name}_spin"].setSingleStep(0.1)
        elif name == 'temperature':
            self.__dict__[f"{name}_spin"].setRange(-40, 125)
            self.__dict__[f"{name}_spin"].setValue(25)
            self.__dict__[f"{name}_spin"].setSingleStep(1)
        
        layout.addWidget(self.__dict__[f"{name}_spin"], row, 1)
        
        self.__dict__[f"{name}_up_btn"] = QPushButton("+")
        self.__dict__[f"{name}_up_btn"].clicked.connect(lambda _, n=name: self.adjust_value(n, 1))
        self.__dict__[f"{name}_down_btn"] = QPushButton("-")
        self.__dict__[f"{name}_down_btn"].clicked.connect(lambda _, n=name: self.adjust_value(n, -1))
        
        layout.addWidget(self.__dict__[f"{name}_down_btn"], row, 2)
        layout.addWidget(self.__dict__[f"{name}_up_btn"], row, 3)
        
        self.__dict__[f"{name}_min"] = QLineEdit()
        self.__dict__[f"{name}_min"].setPlaceholderText("Min")
        self.__dict__[f"{name}_max"] = QLineEdit()
        self.__dict__[f"{name}_max"].setPlaceholderText("Max")
        
        layout.addWidget(self.__dict__[f"{name}_min"], row, 4)
        layout.addWidget(self.__dict__[f"{name}_max"], row, 5)
        
        self.__dict__[f"{name}_auto_btn"] = QPushButton("Auto Send")
        self.__dict__[f"{name}_auto_btn"].clicked.connect(lambda state, n=name: self.toggle_auto_send(n))
        self.__dict__[f"{name}_auto_btn"].setCheckable(True)
        layout.addWidget(self.__dict__[f"{name}_auto_btn"], row, 6)
        
        self.__dict__[f"{name}_spin"].valueChanged.connect(lambda v, n=name: self.delayed_send(n))
        
        self.__dict__[f"{name}_delay_timer"] = QTimer()
        self.__dict__[f"{name}_delay_timer"].setSingleShot(True)
        self.__dict__[f"{name}_delay_timer"].timeout.connect(lambda n=name: self.send_single_data(n))

    def adjust_value(self, name, delta):
        spin = self.__dict__[f"{name}_spin"]
        current = spin.value()
        
        if name == 'voltage':
            step_val = 10  
        elif name == 'current':
            step_val = 10
        elif name == 'soc':
            step_val = 0.1
        elif name == 'temperature':
            step_val = 1
        else:
            step_val = spin.singleStep()
        
        new_val = current + step_val * delta
        new_val = max(spin.minimum(), min(spin.maximum(), new_val))
        spin.setValue(new_val)

    def delayed_send(self, name):
        timer = self.__dict__[f"{name}_delay_timer"]
        timer.start(500)

    def send_single_data(self, name):
        if not self.serial_thread or not self.serial_thread.isRunning():
            return
        
        value = self.__dict__[f"{name}_spin"].value()
        
        data = {
            'cmd': 'update',
            'param': {name: value}
        }
        
        json_data = json.dumps(data)
        self.send_raw_data(json_data)

    def auto_increment_and_send(self, name):
        if not self.serial_thread or not self.serial_thread.isRunning():
            return
        
        spin = self.__dict__[f"{name}_spin"]
        current = spin.value()
        
        try:
            min_val = float(self.__dict__[f"{name}_min"].text()) if self.__dict__[f"{name}_min"].text().strip() else spin.minimum()
        except ValueError:
            min_val = spin.minimum()
        
        try:
            max_val = float(self.__dict__[f"{name}_max"].text()) if self.__dict__[f"{name}_max"].text().strip() else spin.maximum()
        except ValueError:
            max_val = spin.maximum()
        
        if min_val > max_val:
            min_val, max_val = max_val, min_val
        
        if name == 'voltage':
            new_val = current + 10
        elif name == 'current':
            new_val = current + 10
        elif name == 'soc':
            new_val = current + 0.1
        elif name == 'temperature':
            new_val = current + 1
        else:
            new_val = current + spin.singleStep()
        
        if new_val > max_val:
            new_val = min_val
        
        spin.setValue(new_val)
        
        data = {
            'cmd': 'update',
            'param': {name: new_val}
        }
        
        json_data = json.dumps(data)
        self.send_raw_data(json_data)

    def toggle_auto_send(self, name):
        btn = self.__dict__[f"{name}_auto_btn"]
        timer = self.auto_send_timers[name]
        
        if btn.isChecked():
            btn.setText("Stop")
            timer.start(1000)
        else:
            btn.setText("Auto Send")
            timer.stop()

    def send_all_data(self):
        if not self.serial_thread or not self.serial_thread.isRunning():
            QMessageBox.warning(self, "Warning", "Please open serial port first")
            return
        
        faults = []
        for i, cb in enumerate(self.fault_checkboxes):
            if cb.isChecked():
                faults.append("E%02d" % (i+1))
        
        data = {
            'cmd': 'update_all',
            'param': {
                'voltage': self.voltage_spin.value(),
                'current': self.current_spin.value(),
                'soc': self.soc_spin.value(),
                'temperature': self.temperature_spin.value(),
                'faults': faults
            }
        }
        
        json_data = json.dumps(data)
        self.send_raw_data(json_data)

    def send_raw_data(self, data):
        try:
            json.loads(data)
        except json.JSONDecodeError:
            QMessageBox.warning(self, "Warning", "Invalid JSON format")
            return
        
        if self.serial_thread:
            success, bytes_sent = self.serial_thread.send_data(data)
            if success:
                self.send_display.append("> %s" % data)
                self.sent_bytes += bytes_sent
                log_entry = self.data_logger.log_data('send', data)
                self.all_logs.append(log_entry)
                self.update_status()

    def toggle_serial(self):
        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.stop()
            self.connect_btn.setText("Open Serial")
            self.send_btn1.setEnabled(False)
            self.port_combo.setEnabled(True)
            self.baud_combo.setEnabled(True)
            self.status_bar.showMessage("Serial: Closed")
            
            for key in self.auto_send_timers:
                self.auto_send_timers[key].stop()
                btn = self.__dict__[f"{key}_auto_btn"]
                if btn.isChecked():
                    btn.setChecked(False)
                    btn.setText("Auto Send")
        else:
            if not self.port_combo.currentText():
                QMessageBox.warning(self, "Warning", "Please select COM port")
                return
            
            port = self.port_combo.currentText().split(' - ')[0]
            baud_rate = int(self.baud_combo.currentText())
            
            self.serial_thread = SerialThread(port, baud_rate)
            self.serial_thread.data_received.connect(self.handle_received_data)
            self.serial_thread.error_occurred.connect(self.handle_error)
            self.serial_thread.start()
            
            self.connect_btn.setText("Close Serial")
            self.send_btn1.setEnabled(True)
            self.port_combo.setEnabled(False)
            self.baud_combo.setEnabled(False)
            self.status_bar.showMessage("Serial: Connected %s @ %d" % (port, baud_rate))
            
            self.data_logger.auto_save = self.auto_save_radio.isChecked()
            self.data_logger.format = 'json' if self.log_format_combo.currentText() == 'JSON' else 'csv'

    def handle_received_data(self, data):
        try:
            parsed = json.loads(data)
            formatted = json.dumps(parsed, indent=2, ensure_ascii=False)
            self.receive_display.append("< %s" % formatted)
        except json.JSONDecodeError:
            self.receive_display.append("< %s" % data)
        
        self.received_bytes += len(data) + 1
        log_entry = self.data_logger.log_data('receive', data)
        self.all_logs.append(log_entry)
        self.update_status()

    def handle_error(self, error_msg):
        QMessageBox.critical(self, "Error", error_msg)
        self.toggle_serial()

    def update_status(self):
        status = "Serial: %s | " % ('Connected' if self.serial_thread and self.serial_thread.isRunning() else 'Disconnected')
        status += "Baud: %s | " % self.baud_combo.currentText()
        status += "Sent: %d bytes | " % self.sent_bytes
        status += "Received: %d bytes" % self.received_bytes
        self.status_bar.showMessage(status)

    def save_logs(self):
        if not self.all_logs:
            QMessageBox.warning(self, "Warning", "No log data to save")
            return
        
        format_type = 'json' if self.log_format_combo.currentText() == 'JSON' else 'csv'
        ext = 'json' if format_type == 'json' else 'csv'
        
        filepath, _ = QFileDialog.getSaveFileName(self, "Save Logs", 
            os.path.join(self.data_logger.log_dir, "bms_log_%s.%s" % (datetime.now().strftime('%Y%m%d_%H%M%S'), ext)),
            "%s Files (*.%s)" % (format_type.upper(), ext))
        
        if filepath:
            if format_type == 'json':
                with open(filepath, 'w', encoding='utf-8') as f:
                    for entry in self.all_logs:
                        f.write(json.dumps(entry, ensure_ascii=False) + '\n')
            else:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write("timestamp,direction,data\n")
                    for entry in self.all_logs:
                        f.write("%s,%s,%s\n" % (entry['timestamp'], entry['direction'], entry['data']))
            
            QMessageBox.information(self, "Success", "Logs saved to:\n%s" % filepath)

    def closeEvent(self, event):
        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.stop()
        
        for key in self.auto_send_timers:
            self.auto_send_timers[key].stop()
        
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSMainWindow()
    window.show()
    sys.exit(app.exec_())