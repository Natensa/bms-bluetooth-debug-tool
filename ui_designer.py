# -*- coding: utf-8 -*-
import sys
import os
import base64
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton, QLineEdit, QTextEdit, QLabel, QMessageBox, QFileDialog, QCheckBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QPixmap, QFont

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
                self._analyze_openai(image_data)
            elif self.provider == 'huggingface':
                self._analyze_huggingface(image_data)
            else:
                self.error_occurred.emit("Unsupported provider")
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def _analyze_openai(self, image_data):
        base64_image = base64.b64encode(image_data).decode('utf-8')
        headers = {"Content-Type": "application/json", "Authorization": "Bearer " + self.api_key}
        payload = {"model": "gpt-4o-mini", "messages": [{"role": "user", "content": [{"type": "text", "text": "Analyze this BMS UI design and generate PyQt5 code with voltage, current, SOC, temperature displays and serial controls."}, {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64_image}}]}], "max_tokens": 4096}
        response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()
        code = result['choices'][0]['message']['content']
        self.analysis_complete.emit(code)
    
    def _analyze_huggingface(self, image_data):
        API_URL = "https://api-inference.huggingface.co/models/llava-hf/llava-1.5-7b-hf"
        headers = {"Authorization": "Bearer " + self.api_key, "Content-Type": "application/json"}
        base64_image = base64.b64encode(image_data).decode('utf-8')
        payload = {"inputs": "USER: Analyze this BMS UI design image and generate PyQt5 code. IMAGE: <image> ASSISTANT:", "image": base64_image, "parameters": {"max_new_tokens": 2048}}
        response = requests.post(API_URL, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()
        code = result[0].get('generated_text', str(result)) if isinstance(result, list) else str(result)
        self.analysis_complete.emit(code)

class BMSUIDesigner(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BMS UI Designer - AI Powered")
        self.setGeometry(100, 100, 1200, 800)
        self.selected_image_path = None
        self.init_ui()
    
    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        
        header_label = QLabel("AI BMS UI Designer")
        header_label.setFont(QFont("Arial", 16, QFont.Bold))
        header_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(header_label)
        
        top_layout = QHBoxLayout()
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["Local Template", "OpenAI (GPT-4o)", "Hugging Face (LLaVA)"])
        self.provider_combo.currentIndexChanged.connect(self.on_provider_changed)
        top_layout.addWidget(QLabel("Provider:"))
        top_layout.addWidget(self.provider_combo)
        
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setPlaceholderText("Enter API Key")
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setEnabled(False)
        top_layout.addWidget(QLabel("API Key:"))
        top_layout.addWidget(self.api_key_edit)
        
        self.upload_btn = QPushButton("Upload Design Image")
        self.upload_btn.clicked.connect(self.upload_image)
        self.upload_btn.setEnabled(False)
        top_layout.addWidget(self.upload_btn)
        
        self.template_combo = QComboBox()
        self.template_combo.addItems(["Select Template", "BMS Basic Monitor", "BMS Advanced Dashboard", "BMS Data Logger", "BMS Full Control Panel", "Custom Layout"])
        self.template_combo.setEnabled(True)
        top_layout.addWidget(QLabel("Template:"))
        top_layout.addWidget(self.template_combo)
        
        self.generate_btn = QPushButton("Generate UI Code")
        self.generate_btn.clicked.connect(self.generate_ui_code)
        top_layout.addWidget(self.generate_btn)
        
        main_layout.addLayout(top_layout)
        
        center_layout = QHBoxLayout()
        
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        self.image_preview = QLabel("No image selected")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setStyleSheet("border: 2px dashed gray; background: #f0f0f0;")
        self.image_preview.setFixedSize(400, 300)
        left_layout.addWidget(self.image_preview)
        
        self.custom_elements = QTextEdit()
        self.custom_elements.setPlaceholderText("Custom Elements:\n- Button: OK\n- Label: Voltage\n- TextEdit: Output")
        self.custom_elements.setFixedHeight(150)
        self.custom_elements.setEnabled(False)
        left_layout.addWidget(self.custom_elements)
        center_layout.addWidget(left_panel)
        
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(QLabel("Generated PyQt5 Code:"))
        
        self.code_display = QTextEdit()
        self.code_display.setFont(QFont("Consolas", 10))
        self.code_display.setReadOnly(True)
        right_layout.addWidget(self.code_display)
        center_layout.addWidget(right_panel)
        
        main_layout.addLayout(center_layout)
        
        bottom_layout = QHBoxLayout()
        self.save_btn = QPushButton("Save Code to File")
        self.save_btn.clicked.connect(self.save_code)
        self.save_btn.setEnabled(False)
        bottom_layout.addWidget(self.save_btn)
        
        self.copy_btn = QPushButton("Copy to Clipboard")
        self.copy_btn.clicked.connect(self.copy_code)
        self.copy_btn.setEnabled(False)
        bottom_layout.addWidget(self.copy_btn)
        
        self.preview_btn = QPushButton("Preview Generated UI")
        self.preview_btn.clicked.connect(self.preview_ui)
        self.preview_btn.setEnabled(False)
        bottom_layout.addWidget(self.preview_btn)
        
        bottom_layout.addStretch()
        main_layout.addLayout(bottom_layout)
    
    def on_provider_changed(self):
        provider = self.provider_combo.currentText()
        is_local = provider == "Local Template"
        self.api_key_edit.setEnabled(not is_local)
        self.upload_btn.setEnabled(not is_local)
        self.template_combo.setEnabled(is_local)
        self.custom_elements.setEnabled(is_local and self.template_combo.currentText() == "Custom Layout")
        self.image_preview.setText("Local Mode - Select Template" if is_local else "Click Upload to select image")
    
    def upload_image(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Select UI Design Image", "", "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)")
        if filepath:
            self.selected_image_path = filepath
            pixmap = QPixmap(filepath)
            pixmap = pixmap.scaled(self.image_preview.size(), Qt.KeepAspectRatio)
            self.image_preview.setPixmap(pixmap)
    
    def generate_ui_code(self):
        provider = self.provider_combo.currentText()
        
        if provider == "Local Template":
            self.generate_local_template()
            return
        
        if not self.selected_image_path:
            QMessageBox.warning(self, "Warning", "Please upload a design image")
            return
        
        api_key = self.api_key_edit.text().strip()
        if not api_key:
            QMessageBox.warning(self, "Warning", "Please enter your API key")
            return
        
        if not HAS_REQUESTS:
            QMessageBox.critical(self, "Error", "Install requests: pip install requests")
            return
        
        provider_type = 'openai' if provider == 'OpenAI (GPT-4o)' else 'huggingface'
        self.generate_btn.setEnabled(False)
        self.code_display.clear()
        self.code_display.append("Analyzing image... Please wait...")
        
        self.analyzer = AIImageAnalyzer(self.selected_image_path, api_key, provider_type)
        self.analyzer.analysis_complete.connect(self.on_code_generated)
        self.analyzer.error_occurred.connect(self.on_analysis_error)
        self.analyzer.start()
    
    def generate_local_template(self):
        template = self.template_combo.currentText()
        if template == "Select Template":
            QMessageBox.warning(self, "Warning", "Please select a template")
            return
        
        templates = {
            "BMS Basic Monitor": self.gen_bms_basic,
            "BMS Advanced Dashboard": self.gen_bms_dashboard,
            "BMS Data Logger": self.gen_bms_logger,
            "BMS Full Control Panel": self.gen_bms_full,
            "Custom Layout": self.gen_custom
        }
        
        code = templates.get(template, self.gen_bms_basic)()
        self.code_display.clear()
        self.code_display.append(code)
        self.save_btn.setEnabled(True)
        self.copy_btn.setEnabled(True)
        self.preview_btn.setEnabled(True)
    
    def gen_bms_basic(self):
        code = """# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QComboBox, QTextEdit, QStatusBar)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

class BMSBasicMonitor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BMS Basic Monitor")
        self.setGeometry(100, 100, 800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Serial: Disconnected")
        
        config_layout = QHBoxLayout()
        config_layout.addWidget(QLabel("COM Port:"))
        self.port_combo = QComboBox()
        self.port_combo.addItems(["COM1", "COM2", "COM3", "COM4"])
        config_layout.addWidget(self.port_combo)
        
        config_layout.addWidget(QLabel("Baud Rate:"))
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "19200", "115200"])
        config_layout.addWidget(self.baud_combo)
        
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.clicked.connect(self.toggle_connect)
        config_layout.addWidget(self.connect_btn)
        layout.addLayout(config_layout)
        
        data_layout = QHBoxLayout()
        data_layout.addWidget(self.create_data_widget("Voltage", "0.0V"))
        data_layout.addWidget(self.create_data_widget("Current", "0.0A"))
        data_layout.addWidget(self.create_data_widget("SOC", "0%"))
        data_layout.addWidget(self.create_data_widget("Temperature", "0C"))
        layout.addLayout(data_layout)
        
        self.receive_display = QTextEdit()
        self.receive_display.setReadOnly(True)
        layout.addWidget(self.receive_display)
        
        send_layout = QHBoxLayout()
        self.send_input = QLineEdit()
        send_layout.addWidget(self.send_input)
        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.send_data)
        send_layout.addWidget(self.send_btn)
        layout.addLayout(send_layout)
        
        self.connected = False
        
    def create_data_widget(self, label, value):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addWidget(QLabel(label))
        value_label = QLabel(value)
        value_label.setFont(QFont("Arial", 24))
        layout.addWidget(value_label)
        return widget
        
    def toggle_connect(self):
        self.connected = not self.connected
        self.connect_btn.setText("Disconnect" if self.connected else "Connect")
        self.status_bar.showMessage("Serial: " + ("Connected" if self.connected else "Disconnected"))
        
    def send_data(self):
        data = self.send_input.text()
        if data:
            self.receive_display.append("> " + data)
            self.send_input.clear()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSBasicMonitor()
    window.show()
    sys.exit(app.exec_())"""
        return code
    
    def gen_bms_dashboard(self):
        code = """# -*- coding: utf-8 -*-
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
    sys.exit(app.exec_())"""
        return code
    
    def gen_bms_logger(self):
        code = """# -*- coding: utf-8 -*-
import sys
import csv
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QPushButton, QRadioButton)

class BMSDataLogger(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BMS Data Logger")
        self.setGeometry(100, 100, 800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        control_layout = QHBoxLayout()
        self.auto_save_radio = QRadioButton("Auto Save")
        self.auto_save_radio.setChecked(True)
        control_layout.addWidget(self.auto_save_radio)
        
        self.manual_radio = QRadioButton("Manual Save")
        control_layout.addWidget(self.manual_radio)
        
        self.save_btn = QPushButton("Save Log")
        self.save_btn.clicked.connect(self.save_log)
        control_layout.addWidget(self.save_btn)
        
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.log_display.clear)
        control_layout.addWidget(self.clear_btn)
        layout.addLayout(control_layout)
        
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        layout.addWidget(self.log_display)
        
        self.log_entries = []
        
    def add_log(self, direction, data):
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        entry = "[%s] %s: %s" % (timestamp, direction, data)
        self.log_display.append(entry)
        self.log_entries.append((timestamp, direction, data))
        
        if self.auto_save_radio.isChecked():
            filename = "bms_log_%s.csv" % datetime.now().strftime('%Y%m%d')
            with open(filename, 'a', newline='') as f:
                csv.writer(f).writerow(self.log_entries[-1])
            
    def save_log(self):
        filename = "bms_log_%s.csv" % datetime.now().strftime('%Y%m%d_%H%M%S')
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Time", "Direction", "Data"])
            writer.writerows(self.log_entries)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSDataLogger()
    window.show()
    sys.exit(app.exec_())"""
        return code
    
    def gen_bms_full(self):
        code = """# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDoubleSpinBox, QPushButton, QComboBox, QTextEdit, QCheckBox)

class BMSFullControl(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BMS Full Control Panel")
        self.setGeometry(100, 100, 1200, 800)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        config_layout = QHBoxLayout()
        config_layout.addWidget(QLabel("COM:"))
        self.port_combo = QComboBox()
        self.port_combo.addItems(["COM1", "COM2", "COM3", "COM4"])
        config_layout.addWidget(self.port_combo)
        
        config_layout.addWidget(QLabel("Baud:"))
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "19200", "115200"])
        config_layout.addWidget(self.baud_combo)
        
        self.connect_btn = QPushButton("Connect")
        config_layout.addWidget(self.connect_btn)
        layout.addLayout(config_layout)
        
        input_layout = QHBoxLayout()
        input_layout.addWidget(self.create_input_widget("Voltage (10mV)", 0, 10000, 3600))
        input_layout.addWidget(self.create_input_widget("Current (10mA)", -5000, 5000, 0))
        input_layout.addWidget(self.create_input_widget("SOC (%)", 0, 100, 85))
        input_layout.addWidget(self.create_input_widget("Temperature (C)", -40, 125, 25))
        layout.addLayout(input_layout)
        
        fault_layout = QHBoxLayout()
        fault_layout.addWidget(QLabel("Fault Codes:"))
        for i in range(1, 16):
            fault_layout.addWidget(QCheckBox("E%02d" % i))
        layout.addLayout(fault_layout)
        
        send_layout = QHBoxLayout()
        self.send_btn = QPushButton("Send All Data")
        send_layout.addWidget(self.send_btn)
        self.auto_send_btn = QPushButton("Auto Send")
        send_layout.addWidget(self.auto_send_btn)
        layout.addLayout(send_layout)
        
        display_layout = QHBoxLayout()
        self.send_display = QTextEdit()
        self.send_display.setReadOnly(True)
        self.send_display.setMaximumHeight(200)
        display_layout.addWidget(self.send_display)
        
        self.receive_display = QTextEdit()
        self.receive_display.setReadOnly(True)
        self.receive_display.setMaximumHeight(200)
        display_layout.addWidget(self.receive_display)
        layout.addLayout(display_layout)
        
    def create_input_widget(self, label, min_val, max_val, default):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addWidget(QLabel(label))
        spin = QDoubleSpinBox()
        spin.setRange(min_val, max_val)
        spin.setValue(default)
        layout.addWidget(spin)
        return widget

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSFullControl()
    window.show()
    sys.exit(app.exec_())"""
        return code
    
    def gen_custom(self):
        elements = self.custom_elements.toPlainText().strip()
        if not elements:
            elements = "- Button: OK\n- Label: Voltage\n- TextEdit: Output"
        
        lines = elements.split('\n')
        code_lines = ["# -*- coding: utf-8 -*-\nimport sys"]
        code_lines.append("from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit, QCheckBox, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox)")
        code_lines.append("\nclass CustomBMSWindow(QMainWindow):")
        code_lines.append("    def __init__(self):")
        code_lines.append("        super().__init__()")
        code_lines.append("        self.setWindowTitle(\"Custom BMS UI\")")
        code_lines.append("        self.setGeometry(100, 100, 800, 600)")
        code_lines.append("        central = QWidget()")
        code_lines.append("        self.setCentralWidget(central)")
        code_lines.append("        layout = QVBoxLayout(central)")
        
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
                    code_lines.append("        self.btn_%s = QPushButton(\"%s\")" % (var_name, elem_name))
                    code_lines.append("        layout.addWidget(self.btn_%s)" % var_name)
                elif elem_type == 'Label':
                    code_lines.append("        self.label_%s = QLabel(\"%s:\")" % (var_name, elem_name))
                    code_lines.append("        layout.addWidget(self.label_%s)" % var_name)
                elif elem_type == 'TextEdit':
                    code_lines.append("        self.text_%s = QTextEdit()" % var_name)
                    code_lines.append("        layout.addWidget(self.text_%s)" % var_name)
                elif elem_type == 'LineEdit':
                    code_lines.append("        self.edit_%s = QLineEdit()" % var_name)
                    code_lines.append("        layout.addWidget(self.edit_%s)" % var_name)
                elif elem_type == 'CheckBox':
                    code_lines.append("        self.check_%s = QCheckBox(\"%s\")" % (var_name, elem_name))
                    code_lines.append("        layout.addWidget(self.check_%s)" % var_name)
        
        code_lines.append("\nif __name__ == \"__main__\":")
        code_lines.append("    app = QApplication(sys.argv)")
        code_lines.append("    window = CustomBMSWindow()")
        code_lines.append("    window.show()")
        code_lines.append("    sys.exit(app.exec_())")
        
        return '\n'.join(code_lines)
    
    def on_code_generated(self, code):
        self.code_display.clear()
        self.code_display.append(code)
        self.generate_btn.setEnabled(True)
        self.save_btn.setEnabled(True)
        self.copy_btn.setEnabled(True)
        self.preview_btn.setEnabled(True)
    
    def on_analysis_error(self, error):
        QMessageBox.critical(self, "Error", error)
        self.code_display.clear()
        self.code_display.append("Error: " + error)
        self.generate_btn.setEnabled(True)
    
    def save_code(self):
        code = self.code_display.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, "Warning", "No code to save")
            return
        
        filepath, _ = QFileDialog.getSaveFileName(self, "Save UI Code", os.path.join(os.path.dirname(__file__), "bms_ui.py"), "Python Files (*.py)")
        if filepath:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(code)
            QMessageBox.information(self, "Success", "Code saved to:\n" + filepath)
    
    def copy_code(self):
        code = self.code_display.toPlainText()
        if code:
            QApplication.clipboard().setText(code)
            QMessageBox.information(self, "Success", "Code copied to clipboard!")
    
    def preview_ui(self):
        code = self.code_display.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, "Warning", "No code to preview")
            return
        
        temp_file = os.path.join(os.path.dirname(__file__), "_temp_ui.py")
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        import subprocess
        subprocess.Popen([sys.executable, temp_file])

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BMSUIDesigner()
    window.show()
    sys.exit(app.exec_())