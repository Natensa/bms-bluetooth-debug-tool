# -*- coding: utf-8 -*-
"""
Qt Designer AI UI Generator Plugin
This plugin adds AI-powered UI generation capabilities to Qt Designer.
"""
import sys
import os
import json
import base64
from datetime import datetime

try:
    from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                  QLineEdit, QTextEdit, QPushButton, QComboBox,
                                  QMessageBox, QFileDialog, QCheckBox, QProgressBar)
    from PyQt5.QtCore import Qt, QObject, pyqtSignal, pyqtSlot
    from PyQt5.QtGui import QPixmap, QFont
    from PyQt5 import QtDesigner
    HAS_PYQT5 = True
except ImportError:
    HAS_PYQT5 = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class AIUIGenerator(QWidget):
    """AI UI Generator Widget for Qt Designer"""
    
    codeGenerated = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        title_label = QLabel("AI UI Generator")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(title_label)
        
        # Provider Selection
        provider_layout = QHBoxLayout()
        provider_layout.addWidget(QLabel("Provider:"))
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["Local Template", "OpenAI (GPT-4o)", "Hugging Face"])
        self.provider_combo.currentIndexChanged.connect(self.on_provider_changed)
        provider_layout.addWidget(self.provider_combo)
        layout.addLayout(provider_layout)
        
        # API Key
        api_layout = QHBoxLayout()
        api_layout.addWidget(QLabel("API Key:"))
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setPlaceholderText("Enter API Key")
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setEnabled(False)
        api_layout.addWidget(self.api_key_edit)
        layout.addLayout(api_layout)
        
        # Image Upload
        upload_layout = QHBoxLayout()
        self.upload_btn = QPushButton("Upload Design Image")
        self.upload_btn.clicked.connect(self.upload_image)
        self.upload_btn.setEnabled(False)
        upload_layout.addWidget(self.upload_btn)
        layout.addLayout(upload_layout)
        
        # Image Preview
        self.image_preview = QLabel("No image selected")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setStyleSheet("border: 1px solid gray; min-height: 100px;")
        layout.addWidget(self.image_preview)
        
        # Template Selection
        template_layout = QHBoxLayout()
        template_layout.addWidget(QLabel("Template:"))
        self.template_combo = QComboBox()
        self.template_combo.addItems([
            "Select Template",
            "BMS Monitor",
            "Data Logger",
            "Control Panel",
            "Dashboard",
            "Custom Layout"
        ])
        template_layout.addWidget(self.template_combo)
        layout.addLayout(template_layout)
        
        # Requirements Input
        req_layout = QVBoxLayout()
        req_layout.addWidget(QLabel("Requirements:"))
        self.req_edit = QTextEdit()
        self.req_edit.setPlaceholderText("Describe your UI requirements...\n\nExample:\n- Voltage display\n- Current display\n- Send/Receive buttons\n- Fault code checkboxes")
        self.req_edit.setMaximumHeight(100)
        req_layout.addWidget(self.req_edit)
        layout.addLayout(req_layout)
        
        # Generate Button
        self.generate_btn = QPushButton("Generate UI")
        self.generate_btn.clicked.connect(self.generate_ui)
        layout.addWidget(self.generate_btn)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Generated Code Preview
        code_layout = QVBoxLayout()
        code_layout.addWidget(QLabel("Generated Code:"))
        self.code_display = QTextEdit()
        self.code_display.setFont(QFont("Consolas", 9))
        self.code_display.setReadOnly(True)
        self.code_display.setMaximumHeight(150)
        code_layout.addWidget(self.code_display)
        layout.addLayout(code_layout)
        
        # Action Buttons
        action_layout = QHBoxLayout()
        self.preview_btn = QPushButton("Preview")
        self.preview_btn.clicked.connect(self.preview_ui)
        self.preview_btn.setEnabled(False)
        action_layout.addWidget(self.preview_btn)
        
        self.insert_btn = QPushButton("Insert into Form")
        self.insert_btn.clicked.connect(self.insert_into_form)
        self.insert_btn.setEnabled(False)
        action_layout.addWidget(self.insert_btn)
        
        action_layout.addStretch()
        layout.addLayout(action_layout)
        
        self.selected_image_path = None
        
    def on_provider_changed(self):
        provider = self.provider_combo.currentText()
        is_local = provider == "Local Template"
        
        self.api_key_edit.setEnabled(not is_local)
        self.upload_btn.setEnabled(not is_local)
        self.template_combo.setEnabled(is_local)
        
        if is_local:
            self.image_preview.setText("Local Mode - Select Template")
        else:
            self.image_preview.setText("Click Upload to select image")
        
    def upload_image(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Select Design Image", "",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        
        if filepath:
            self.selected_image_path = filepath
            pixmap = QPixmap(filepath)
            pixmap = pixmap.scaled(200, 150, Qt.KeepAspectRatio)
            self.image_preview.setPixmap(pixmap)
            
    def generate_ui(self):
        provider = self.provider_combo.currentText()
        
        if provider == "Local Template":
            self.generate_local_template()
            return
        
        if not HAS_REQUESTS:
            QMessageBox.critical(self, "Error", "Install requests: pip install requests")
            return
        
        if not self.selected_image_path:
            QMessageBox.warning(self, "Warning", "Please upload a design image")
            return
        
        api_key = self.api_key_edit.text().strip()
        if not api_key:
            QMessageBox.warning(self, "Warning", "Please enter your API key")
            return
        
        self.generate_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(50)
        
        self.ai_analyzer = AIImageAnalyzer(
            self.selected_image_path, 
            api_key,
            'openai' if provider == 'OpenAI (GPT-4o)' else 'huggingface',
            self.req_edit.toPlainText()
        )
        self.ai_analyzer.analysis_complete.connect(self.on_code_generated)
        self.ai_analyzer.error_occurred.connect(self.on_error)
        self.ai_analyzer.start()
        
    def generate_local_template(self):
        template = self.template_combo.currentText()
        
        if template == "Select Template":
            QMessageBox.warning(self, "Warning", "Please select a template")
            return
        
        templates = {
            "BMS Monitor": self.gen_bms_monitor,
            "Data Logger": self.gen_data_logger,
            "Control Panel": self.gen_control_panel,
            "Dashboard": self.gen_dashboard,
            "Custom Layout": self.gen_custom_layout
        }
        
        code = templates.get(template, self.gen_bms_monitor)()
        self.display_code(code)
        
    def gen_bms_monitor(self):
        reqs = self.req_edit.toPlainText().strip()
        if reqs:
            return self.gen_custom_layout()
            
        return """# BMS Monitor Template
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
    sys.exit(app.exec_())"""
    
    def gen_data_logger(self):
        return """# Data Logger Template
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QHBoxLayout, QLabel,
                             QTextEdit, QPushButton, QRadioButton)

class DataLogger(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Data Logger")
        self.setGeometry(100, 100, 800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        controls = QHBoxLayout()
        self.auto_save = QRadioButton("Auto Save")
        self.auto_save.setChecked(True)
        controls.addWidget(self.auto_save)
        self.manual = QRadioButton("Manual")
        controls.addWidget(self.manual)
        self.save_btn = QPushButton("Save Log")
        controls.addWidget(self.save_btn)
        layout.addLayout(controls)
        
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        layout.addWidget(self.log_display)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DataLogger()
    window.show()
    sys.exit(app.exec_())"""
    
    def gen_control_panel(self):
        return """# Control Panel Template
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QHBoxLayout, QLabel,
                             QDoubleSpinBox, QPushButton, QCheckBox)

class ControlPanel(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Control Panel")
        self.setGeometry(100, 100, 600, 400)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        inputs = QHBoxLayout()
        for name in ["Voltage", "Current", "SOC"]:
            group = QWidget()
            gl = QVBoxLayout(group)
            gl.addWidget(QLabel(name))
            spin = QDoubleSpinBox()
            gl.addWidget(spin)
            inputs.addWidget(group)
        layout.addLayout(inputs)
        
        faults = QHBoxLayout()
        faults.addWidget(QLabel("Faults:"))
        for i in range(1, 8):
            faults.addWidget(QCheckBox("E%02d" % i))
        layout.addLayout(faults)
        
        self.send_btn = QPushButton("Send All")
        layout.addWidget(self.send_btn)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ControlPanel()
    window.show()
    sys.exit(app.exec_())"""
    
    def gen_dashboard(self):
        return """# Dashboard Template
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QHBoxLayout, QLabel,
                             QProgressBar, QDial)

class Dashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dashboard")
        self.setGeometry(100, 100, 800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        gauges = QHBoxLayout()
        
        voltage = QWidget()
        vl = QVBoxLayout(voltage)
        vl.addWidget(QLabel("Voltage"))
        v_dial = QDial()
        v_dial.setRange(0, 100)
        vl.addWidget(v_dial)
        vl.addWidget(QLabel("48V"))
        gauges.addWidget(voltage)
        
        soc = QWidget()
        sl = QVBoxLayout(soc)
        sl.addWidget(QLabel("SOC"))
        soc_bar = QProgressBar()
        soc_bar.setValue(85)
        sl.addWidget(soc_bar)
        gauges.addWidget(soc)
        
        layout.addLayout(gauges)
        
        self.status = QLabel("Status: Normal")
        self.status.setStyleSheet("color: green")
        layout.addWidget(self.status)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Dashboard()
    window.show()
    sys.exit(app.exec_())"""
    
    def gen_custom_layout(self):
        reqs = self.req_edit.toPlainText().strip()
        if not reqs:
            reqs = "- Label: Voltage\n- Button: Send\n- TextEdit: Output"
        
        lines = reqs.split('\n')
        code_lines = ["# Custom UI Generated by AI"]
        code_lines.append("import sys")
        code_lines.append("from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,")
        code_lines.append("                             QVBoxLayout, QLabel, QPushButton, QTextEdit)")
        code_lines.append("from PyQt5.QtGui import QFont")
        code_lines.append("")
        code_lines.append("class CustomWindow(QMainWindow):")
        code_lines.append("    def __init__(self):")
        code_lines.append("        super().__init__()")
        code_lines.append("        self.setWindowTitle(\"AI Generated UI\")")
        code_lines.append("        self.setGeometry(100, 100, 600, 400)")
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
                
                if elem_type == 'Button':
                    code_lines.append(f"        self.btn = QPushButton(\"{elem_name}\")")
                    code_lines.append("        layout.addWidget(self.btn)")
                elif elem_type == 'Label':
                    code_lines.append(f"        self.label = QLabel(\"{elem_name}:\")")
                    code_lines.append("        layout.addWidget(self.label)")
                elif elem_type == 'TextEdit':
                    code_lines.append(f"        self.text = QTextEdit()")
                    code_lines.append("        layout.addWidget(self.text)")
                elif elem_type == 'Input' or elem_type == 'LineEdit':
                    code_lines.append(f"        self.edit = QLineEdit()")
                    code_lines.append("        layout.addWidget(self.edit)")
        
        code_lines.append("")
        code_lines.append("if __name__ == \"__main__\":")
        code_lines.append("    app = QApplication(sys.argv)")
        code_lines.append("    window = CustomWindow()")
        code_lines.append("    window.show()")
        code_lines.append("    sys.exit(app.exec_())")
        
        return '\n'.join(code_lines)
    
    def display_code(self, code):
        self.code_display.clear()
        self.code_display.append(code)
        self.preview_btn.setEnabled(True)
        self.insert_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.generate_btn.setEnabled(True)
        self.codeGenerated.emit(code)
        
    def on_code_generated(self, code):
        self.display_code(code)
        
    def on_error(self, error):
        QMessageBox.critical(self, "Error", str(error))
        self.progress_bar.setVisible(False)
        self.generate_btn.setEnabled(True)
        
    def preview_ui(self):
        code = self.code_display.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, "Warning", "No code to preview")
            return
        
        temp_file = os.path.join(os.path.dirname(__file__), "_ai_preview.py")
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        import subprocess
        subprocess.Popen([sys.executable, temp_file])
        
    def insert_into_form(self):
        QMessageBox.information(self, "Info", 
            "To insert into Qt Designer:\n1. Copy the generated code\n2. Create a new widget\n3. Paste the code into the implementation file")


class AIImageAnalyzer(QObject):
    analysis_complete = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, image_path, api_key, provider, requirements=""):
        super().__init__()
        self.image_path = image_path
        self.api_key = api_key
        self.provider = provider
        self.requirements = requirements
        
    def start(self):
        try:
            with open(self.image_path, 'rb') as f:
                image_data = f.read()
            
            if self.provider == 'openai':
                self._analyze_openai(image_data)
            else:
                self._analyze_huggingface(image_data)
                
        except Exception as e:
            self.error_occurred.emit(str(e))
            
    def _analyze_openai(self, image_data):
        base64_image = base64.b64encode(image_data).decode('utf-8')
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + self.api_key
        }
        
        prompt = "Analyze this UI design image and generate PyQt5 code."
        if self.requirements:
            prompt += "\nRequirements:\n" + self.requirements
        
        payload = {
            "model": "gpt-4o-mini",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64_image}}
                ]
            }],
            "max_tokens": 4096
        }
        
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        result = response.json()
        code = result['choices'][0]['message']['content']
        self.analysis_complete.emit(code)
        
    def _analyze_huggingface(self, image_data):
        base64_image = base64.b64encode(image_data).decode('utf-8')
        headers = {
            "Authorization": "Bearer " + self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": f"USER: Analyze this UI design and generate PyQt5 code. {self.requirements} IMAGE: <image> ASSISTANT:",
            "image": base64_image,
            "parameters": {"max_new_tokens": 2048}
        }
        
        response = requests.post(
            "https://api-inference.huggingface.co/models/llava-hf/llava-1.5-7b-hf",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        result = response.json()
        code = result[0].get('generated_text', str(result)) if isinstance(result, list) else str(result)
        self.analysis_complete.emit(code)


# Qt Designer Plugin Interface
class AIUIPlugin(QtDesigner.QDesignerCustomWidgetInterface):
    def __init__(self):
        super().__init__()
        self.initialized = False
        
    def initialize(self, formEditor):
        if self.initialized:
            return
        self.initialized = True
        
    def isInitialized(self):
        return self.initialized
    
    def createWidget(self, parent):
        return AIUIGenerator(parent)
    
    def name(self):
        return "AIUIGenerator"
    
    def group(self):
        return "AI Tools"
    
    def icon(self):
        return QPixmap()
    
    def toolTip(self):
        return "AI-powered UI Generator"
    
    def whatsThis(self):
        return "Generate UI code using AI based on images and requirements"
    
    def isContainer(self):
        return False
    
    def domXml(self):
        return '<widget class="AIUIGenerator" name="aiUIGenerator">\n</widget>'
    
    def includeFile(self):
        return "ai_ui_plugin"


# Registration Function
def registerPlugins(formEditor):
    plugin = AIUIPlugin()
    formEditor.registerCustomWidget(plugin)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AIUIGenerator()
    window.setWindowTitle("AI UI Generator - Standalone Mode")
    window.resize(400, 600)
    window.show()
    sys.exit(app.exec_())