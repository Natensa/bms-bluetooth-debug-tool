# -*- coding: utf-8 -*-
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.checkbox import CheckBox
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.uix.slider import Slider
from kivy.uix.togglebutton import ToggleButton
from kivy.clock import Clock
from kivy.properties import StringProperty, NumericProperty
from kivy.graphics import Color, Rectangle, Arc, Line
from kivy.logger import Logger
from kivy.storage.jsonstore import JsonStore
import json
import os
from datetime import datetime, timedelta

try:
    from plyer import bluetooth, storagepath
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    Logger.warning("plyer not available, bluetooth functions will be mocked")

class MockBluetooth:
    def discover_devices(self, duration=8, lookup_names=True):
        return [('00:1A:7D:DA:71:13', 'BMS_Device', 7), ('00:1B:DC:EF:23:45', 'BMS_Simulator', -5)]
    
    def connect(self, address):
        return True
    
    def disconnect(self):
        return True
    
    def send(self, data):
        return True
    
    def recv(self, num_bytes=1024):
        import random
        response = {
            'status': 'ok',
            'voltage': 3600 + random.randint(-50, 50),
            'current': random.randint(-100, 100),
            'soc': 80 + random.randint(-2, 2),
            'temperature': 25 + random.randint(-3, 3),
            'faults': []
        }
        return json.dumps(response).encode('utf-8')

if not PLYER_AVAILABLE:
    bluetooth = MockBluetooth()
    class storagepath:
        @staticmethod
        def get_documents_dir():
            return os.path.expanduser('~')

class GaugeWidget(BoxLayout):
    value = NumericProperty(0)
    max_value = NumericProperty(100)
    label_text = StringProperty('')
    unit = StringProperty('')
    warning_threshold = NumericProperty(80)
    danger_threshold = NumericProperty(90)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.bind(value=self.update_gauge)
        self.draw_gauge()
    
    def draw_gauge(self):
        with self.canvas.before:
            Color(0.2, 0.2, 0.2, 1)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        
        with self.canvas:
            Color(0.3, 0.3, 0.3, 1)
            self.gauge_arc = Arc(pos=self.pos, size=self.size, start_angle=135, end_angle=405)
            
            Color(0.1, 0.6, 0.2, 1)
            self.value_arc = Arc(pos=self.pos, size=self.size, start_angle=135, end_angle=135)
        
        self.label = Label(text=self.label_text, font_size=12)
        self.value_label = Label(text=f'{self.value}{self.unit}', font_size=14, bold=True)
        self.add_widget(self.label)
        self.add_widget(self.value_label)
    
    def update_gauge(self, instance, value):
        ratio = min(value / self.max_value, 1.0)
        angle = 135 + ratio * 270
        
        self.canvas.clear()
        with self.canvas.before:
            Color(0.2, 0.2, 0.2, 1)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        
        with self.canvas:
            Color(0.3, 0.3, 0.3, 1)
            self.gauge_arc = Arc(pos=self.pos, size=self.size, start_angle=135, end_angle=405)
            
            if ratio > self.danger_threshold / 100:
                Color(0.8, 0.2, 0.2, 1)
            elif ratio > self.warning_threshold / 100:
                Color(0.8, 0.6, 0.2, 1)
            else:
                Color(0.1, 0.6, 0.2, 1)
            
            self.value_arc = Arc(pos=self.pos, size=self.size, start_angle=135, end_angle=angle)
        
        self.value_label.text = f'{value:.1f}{self.unit}'

class BMSDataInput(BoxLayout):
    label_text = StringProperty('')
    min_val = NumericProperty(0)
    max_val = NumericProperty(100)
    
    def __init__(self, name, label_text, default_value='0', min_val=0, max_val=100, step=1, **kwargs):
        super().__init__(orientation='horizontal', spacing=5, **kwargs)
        self.name = name
        self.label_text = label_text
        self.min_val = min_val
        self.max_val = max_val
        self.step = step
        
        self.label = Label(text=label_text, size_hint_x=0.35)
        self.add_widget(self.label)
        
        self.input = TextInput(text=default_value, size_hint_x=0.35, input_filter='float')
        self.input.bind(text=self.on_text_change)
        self.add_widget(self.input)
        
        self.btn_minus = Button(text='-', size_hint_x=0.15, on_press=self.decrement)
        self.add_widget(self.btn_minus)
        
        self.btn_plus = Button(text='+', size_hint_x=0.15, on_press=self.increment)
        self.add_widget(self.btn_plus)
        
        self.error_label = Label(text='', size_hint_x=None, width=20, color=(1, 0, 0, 1))
        self.add_widget(self.error_label)
    
    def on_text_change(self, instance, value):
        try:
            val = float(value)
            if val < self.min_val or val > self.max_val:
                self.error_label.text = '!'
                self.input.background_color = (1, 0.8, 0.8, 1)
            else:
                self.error_label.text = ''
                self.input.background_color = (1, 1, 1, 1)
        except ValueError:
            if value:
                self.error_label.text = '!'
                self.input.background_color = (1, 0.8, 0.8, 1)
    
    def increment(self, instance):
        try:
            val = float(self.input.text) + self.step
            val = min(val, self.max_val)
            self.input.text = str(val)
        except ValueError:
            pass
    
    def decrement(self, instance):
        try:
            val = float(self.input.text) - self.step
            val = max(val, self.min_val)
            self.input.text = str(val)
        except ValueError:
            pass
    
    def get_value(self):
        try:
            val = float(self.input.text)
            return max(self.min_val, min(val, self.max_val))
        except ValueError:
            return self.min_val
    
    def set_value(self, value):
        self.input.text = str(max(self.min_val, min(value, self.max_val)))

class ConfigPopup(Popup):
    def __init__(self, app, **kwargs):
        super().__init__(title='预设配置', size_hint=(0.9, 0.8), **kwargs)
        self.app = app
        
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        self.config_list = Spinner(text='选择配置', values=self.app.get_config_list(), size_hint_y=0.1)
        layout.add_widget(self.config_list)
        
        config_grid = GridLayout(cols=2, spacing=10)
        config_grid.add_widget(Label(text='配置名称:'))
        self.config_name = TextInput(hint_text='输入配置名称')
        config_grid.add_widget(self.config_name)
        layout.add_widget(config_grid)
        
        button_layout = BoxLayout(spacing=10)
        self.save_btn = Button(text='保存配置', on_press=self.save_config)
        button_layout.add_widget(self.save_btn)
        
        self.load_btn = Button(text='加载配置', on_press=self.load_config)
        button_layout.add_widget(self.load_btn)
        
        self.delete_btn = Button(text='删除配置', on_press=self.delete_config)
        button_layout.add_widget(self.delete_btn)
        
        layout.add_widget(button_layout)
        self.content = layout
    
    def save_config(self, instance):
        name = self.config_name.text.strip()
        if not name:
            self.app.show_popup('提示', '请输入配置名称')
            return
        
        config = {
            'voltage': self.app.voltage_input.get_value(),
            'current': self.app.current_input.get_value(),
            'soc': self.app.soc_input.get_value(),
            'temperature': self.app.temp_input.get_value(),
            'faults': [i+1 for i, cb in enumerate(self.app.fault_checkboxes) if cb.active]
        }
        
        self.app.save_config(name, config)
        self.config_list.values = self.app.get_config_list()
        self.app.show_popup('成功', '配置已保存')
    
    def load_config(self, instance):
        name = self.config_list.text
        if not name or name == '选择配置':
            self.app.show_popup('提示', '请选择配置')
            return
        
        config = self.app.load_config(name)
        if config:
            self.app.voltage_input.set_value(config['voltage'])
            self.app.current_input.set_value(config['current'])
            self.app.soc_input.set_value(config['soc'])
            self.app.temp_input.set_value(config['temperature'])
            
            for i, cb in enumerate(self.app.fault_checkboxes):
                cb.active = (i+1) in config['faults']
            
            self.dismiss()
            self.app.show_popup('成功', '配置已加载')
    
    def delete_config(self, instance):
        name = self.config_list.text
        if not name or name == '选择配置':
            self.app.show_popup('提示', '请选择配置')
            return
        
        self.app.delete_config(name)
        self.config_list.values = self.app.get_config_list()
        self.config_list.text = '选择配置'
        self.app.show_popup('成功', '配置已删除')

class LogViewerPopup(Popup):
    def __init__(self, app, **kwargs):
        super().__init__(title='历史日志', size_hint=(0.95, 0.9), **kwargs)
        self.app = app
        
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        self.log_files = Spinner(text='选择日志文件', values=self.app.get_log_files(), size_hint_y=0.1)
        self.log_files.bind(text=self.load_log)
        layout.add_widget(self.log_files)
        
        self.log_view = ScrollView()
        self.log_content = Label(text='', size_hint_y=None, markup=True)
        self.log_content.bind(texture_size=self.log_content.setter('size'))
        self.log_view.add_widget(self.log_content)
        layout.add_widget(self.log_view)
        
        button_layout = BoxLayout(spacing=10)
        self.refresh_btn = Button(text='刷新列表', on_press=self.refresh_list)
        button_layout.add_widget(self.refresh_btn)
        
        self.export_btn = Button(text='导出日志', on_press=self.export_log)
        button_layout.add_widget(self.export_btn)
        
        self.delete_btn = Button(text='删除日志', on_press=self.delete_log)
        button_layout.add_widget(self.delete_btn)
        
        layout.add_widget(button_layout)
        self.content = layout
    
    def load_log(self, instance, value):
        if not value or value == '选择日志文件':
            self.log_content.text = ''
            return
        
        log_path = os.path.join(self.app.log_dir, value)
        try:
            with open(log_path, 'r', encoding='utf-8') as f:
                content = f.read()
                self.log_content.text = content.replace('\n', '\n\n')
        except Exception as e:
            self.app.show_popup('错误', f'读取日志失败: {str(e)}')
    
    def refresh_list(self, instance):
        self.log_files.values = self.app.get_log_files()
        self.log_files.text = '选择日志文件'
    
    def export_log(self, instance):
        self.app.show_popup('提示', '日志文件已保存在:\n' + self.app.log_dir)
    
    def delete_log(self, instance):
        filename = self.log_files.text
        if not filename or filename == '选择日志文件':
            self.app.show_popup('提示', '请选择日志文件')
            return
        
        try:
            os.remove(os.path.join(self.app.log_dir, filename))
            self.refresh_list(instance)
            self.app.show_popup('成功', '日志已删除')
        except Exception as e:
            self.app.show_popup('错误', f'删除失败: {str(e)}')

class BMSApp(App):
    status_text = StringProperty('未连接')
    auto_reconnect_enabled = StringProperty('自动重连: 关')
    
    def build(self):
        self.title = 'BMS蓝牙调试工具'
        self.connected = False
        self.selected_device = None
        self.receive_thread_running = False
        self.auto_reconnect = False
        self.auto_send_enabled = False
        self.auto_send_timer = None
        self.auto_send_interval = 1000
        
        self.log_dir = os.path.join(storagepath.get_documents_dir(), 'BMS_Logs')
        os.makedirs(self.log_dir, exist_ok=True)
        
        self.config_store = JsonStore(os.path.join(self.log_dir, 'configs.json'))
        
        self.all_logs = []
        self.last_reconnect_attempt = None
        
        main_layout = BoxLayout(orientation='vertical', padding=10, spacing=8)
        
        status_bar = BoxLayout(orientation='horizontal', size_hint_y=0.08, spacing=10)
        self.status_label = Label(text=self.status_text, size_hint_x=0.7,
                                color=(1, 1, 1, 1), background_color=(0.2, 0.2, 0.2, 1),
                                halign='center', valign='middle')
        self.status_label.bind(text=self.update_status)
        status_bar.add_widget(self.status_label)
        
        self.auto_reconnect_btn = ToggleButton(text=self.auto_reconnect_enabled, 
                                              size_hint_x=0.3, on_press=self.toggle_auto_reconnect)
        status_bar.add_widget(self.auto_reconnect_btn)
        main_layout.add_widget(status_bar)
        
        bt_layout = BoxLayout(orientation='horizontal', size_hint_y=0.1, spacing=8)
        self.device_spinner = Spinner(text='选择设备', values=(), size_hint_x=0.5)
        bt_layout.add_widget(self.device_spinner)
        
        self.scan_btn = Button(text='扫描', on_press=self.scan_devices, size_hint_x=0.2)
        bt_layout.add_widget(self.scan_btn)
        
        self.connect_btn = Button(text='连接', on_press=self.toggle_bluetooth, size_hint_x=0.3)
        bt_layout.add_widget(self.connect_btn)
        main_layout.add_widget(bt_layout)
        
        gauge_row = BoxLayout(orientation='horizontal', size_hint_y=0.25, spacing=5)
        self.voltage_gauge = GaugeWidget(label_text='电压', unit='mV', max_value=10000, warning_threshold=90)
        gauge_row.add_widget(self.voltage_gauge)
        
        self.current_gauge = GaugeWidget(label_text='电流', unit='mA', max_value=5000, warning_threshold=80)
        gauge_row.add_widget(self.current_gauge)
        
        self.soc_gauge = GaugeWidget(label_text='SOC', unit='%', max_value=100, warning_threshold=20, danger_threshold=10)
        gauge_row.add_widget(self.soc_gauge)
        
        self.temp_gauge = GaugeWidget(label_text='温度', unit='°C', max_value=125, warning_threshold=80, danger_threshold=100)
        gauge_row.add_widget(self.temp_gauge)
        main_layout.add_widget(gauge_row)
        
        input_group = BoxLayout(orientation='vertical', size_hint_y=0.22, spacing=5)
        input_group.add_widget(Label(text='数据输入', font_size=14, bold=True))
        
        input_grid = GridLayout(cols=1, spacing=4)
        self.voltage_input = BMSDataInput('voltage', '电压 (10mV)', '3600', 0, 10000, 10)
        input_grid.add_widget(self.voltage_input)
        
        self.current_input = BMSDataInput('current', '电流 (10mA)', '0', -5000, 5000, 10)
        input_grid.add_widget(self.current_input)
        
        self.soc_input = BMSDataInput('soc', 'SOC (%)', '80', 0, 100, 0.1)
        input_grid.add_widget(self.soc_input)
        
        self.temp_input = BMSDataInput('temperature', '温度 (°C)', '25', -40, 125, 1)
        input_grid.add_widget(self.temp_input)
        
        input_group.add_widget(input_grid)
        main_layout.add_widget(input_group)
        
        fault_group = BoxLayout(orientation='vertical', size_hint_y=0.12, spacing=4)
        fault_group.add_widget(Label(text='故障码选择', font_size=12))
        
        fault_grid = GridLayout(cols=8, spacing=2)
        self.fault_checkboxes = []
        for i in range(1, 17):
            cb = CheckBox(size_hint=(0.125, 1))
            self.fault_checkboxes.append(cb)
            fault_grid.add_widget(cb)
            fault_grid.add_widget(Label(text=f'E{i:02d}', font_size=10))
        
        fault_group.add_widget(fault_grid)
        main_layout.add_widget(fault_group)
        
        control_row = BoxLayout(orientation='horizontal', size_hint_y=0.1, spacing=5)
        
        self.send_btn = Button(text='发送', on_press=self.send_all_data, disabled=True, size_hint_x=0.25)
        control_row.add_widget(self.send_btn)
        
        self.auto_send_btn = ToggleButton(text='自动发送', size_hint_x=0.2)
        self.auto_send_btn.bind(on_press=self.toggle_auto_send)
        control_row.add_widget(self.auto_send_btn)
        
        interval_layout = BoxLayout(size_hint_x=0.25, spacing=3)
        interval_layout.add_widget(Label(text='间隔:'))
        self.interval_slider = Slider(min=500, max=5000, value=1000, size_hint_x=0.7)
        self.interval_label = Label(text='1.0s', size_hint_x=0.3)
        self.interval_slider.bind(value=lambda _, v: setattr(self.interval_label, 'text', f'{v/1000:.1f}s'))
        self.interval_slider.bind(value=self.on_interval_change)
        interval_layout.add_widget(self.interval_slider)
        interval_layout.add_widget(self.interval_label)
        control_row.add_widget(interval_layout)
        
        self.config_btn = Button(text='配置', on_press=self.open_config, size_hint_x=0.15)
        control_row.add_widget(self.config_btn)
        
        self.log_btn = Button(text='日志', on_press=self.open_log_viewer, size_hint_x=0.15)
        control_row.add_widget(self.log_btn)
        
        main_layout.add_widget(control_row)
        
        log_group = BoxLayout(orientation='vertical', size_hint_y=0.23, spacing=4)
        log_group.add_widget(Label(text='通信日志', font_size=12))
        
        log_buttons = BoxLayout(size_hint_y=0.15, spacing=5)
        self.clear_log_btn = Button(text='清空', on_press=self.clear_log, size_hint_x=0.2)
        log_buttons.add_widget(self.clear_log_btn)
        
        self.save_log_btn = Button(text='保存', on_press=self.save_current_log, size_hint_x=0.2)
        log_buttons.add_widget(self.save_log_btn)
        
        log_buttons.add_widget(Label(text='', size_hint_x=0.6))
        log_group.add_widget(log_buttons)
        
        self.log_scroll = ScrollView()
        self.log_text = Label(text='', size_hint_y=None, markup=True)
        self.log_text.bind(texture_size=self.log_text.setter('size'))
        self.log_scroll.add_widget(self.log_text)
        log_group.add_widget(self.log_scroll)
        main_layout.add_widget(log_group)
        
        return main_layout
    
    def update_status(self, instance, value):
        self.status_label.text = value
        if '已连接' in value:
            self.status_label.background_color = (0.1, 0.6, 0.2, 1)
        else:
            self.status_label.background_color = (0.6, 0.2, 0.2, 1)
    
    def toggle_auto_reconnect(self, instance):
        self.auto_reconnect = instance.state == 'down'
        self.auto_reconnect_enabled = '自动重连: 开' if self.auto_reconnect else '自动重连: 关'
        instance.text = self.auto_reconnect_enabled
        if self.auto_reconnect and not self.connected:
            self.attempt_reconnect()
    
    def attempt_reconnect(self):
        if not self.auto_reconnect or not self.selected_device:
            return
        
        now = datetime.now()
        if self.last_reconnect_attempt and (now - self.last_reconnect_attempt).seconds < 5:
            return
        
        self.last_reconnect_attempt = now
        self.add_log('[color=ffff00]尝试自动重连...[/color]')
        
        try:
            result = bluetooth.connect(self.selected_device)
            if result:
                self.connected = True
                self.status_text = f'已连接: {self.selected_device}'
                self.connect_btn.text = '断开'
                self.send_btn.disabled = False
                self.scan_btn.disabled = True
                self.start_receive_loop()
                self.add_log('[color=00ff00]自动重连成功[/color]')
        except Exception as e:
            Logger.warning(f"Auto reconnect failed: {e}")
            Clock.schedule_once(lambda dt: self.attempt_reconnect(), 3)
    
    def scan_devices(self, instance):
        self.scan_btn.disabled = True
        self.scan_btn.text = '扫描中...'
        
        def do_scan():
            try:
                devices = bluetooth.discover_devices(duration=4, lookup_names=True)
                device_list = []
                for addr, name, rssi in devices:
                    device_list.append(f'{name} ({addr})')
                self.device_spinner.values = device_list
                if device_list:
                    self.device_spinner.text = device_list[0]
                else:
                    self.show_popup('提示', '未发现蓝牙设备')
            except Exception as e:
                Logger.error(f"Bluetooth scan error: {e}")
                self.show_popup('错误', f'扫描失败: {str(e)}')
            
            self.scan_btn.disabled = False
            self.scan_btn.text = '扫描'
        
        Clock.schedule_once(lambda dt: do_scan(), 0.1)
    
    def toggle_bluetooth(self, instance):
        if not self.connected:
            if not self.device_spinner.text or self.device_spinner.text == '选择设备':
                self.show_popup('提示', '请先选择蓝牙设备')
                return
            
            device_info = self.device_spinner.text
            self.selected_device = device_info.split('(')[-1][:-1]
            
            self.connect_btn.text = '连接中...'
            self.connect_btn.disabled = True
            
            def do_connect():
                try:
                    result = bluetooth.connect(self.selected_device)
                    if result:
                        self.connected = True
                        self.status_text = f'已连接: {device_info.split("(")[0]}'
                        self.connect_btn.text = '断开'
                        self.send_btn.disabled = False
                        self.scan_btn.disabled = True
                        self.start_receive_loop()
                        self.add_log(f'[color=00ff00]已连接到 {device_info}[/color]')
                    else:
                        self.show_popup('错误', '连接失败')
                except Exception as e:
                    Logger.error(f"Bluetooth connect error: {e}")
                    self.show_popup('错误', f'连接失败: {str(e)}')
                    if self.auto_reconnect:
                        Clock.schedule_once(lambda dt: self.attempt_reconnect(), 2)
                
                self.connect_btn.disabled = False
            
            Clock.schedule_once(lambda dt: do_connect(), 0.1)
        else:
            self.disconnect_bluetooth()
    
    def disconnect_bluetooth(self):
        try:
            self.receive_thread_running = False
            bluetooth.disconnect()
            self.connected = False
            self.status_text = '已断开'
            self.connect_btn.text = '连接'
            self.send_btn.disabled = True
            self.scan_btn.disabled = False
            self.stop_auto_send()
            self.add_log('[color=ff0000]已断开连接[/color]')
            
            if self.auto_reconnect:
                Clock.schedule_once(lambda dt: self.attempt_reconnect(), 2)
        except Exception as e:
            Logger.error(f"Bluetooth disconnect error: {e}")
    
    def start_receive_loop(self):
        self.receive_thread_running = True
        
        def receive_loop(dt):
            if not self.receive_thread_running:
                return
            
            try:
                data = bluetooth.recv(1024)
                if data:
                    try:
                        text = data.decode('utf-8').strip()
                        self.add_log(f'[color=00ff00]← {text}[/color]')
                        self.parse_bms_response(text)
                    except json.JSONDecodeError:
                        self.add_log(f'[color=00ff00]← {text}[/color]')
            except Exception as e:
                if 'not connected' in str(e).lower():
                    self.disconnect_bluetooth()
                else:
                    Logger.warning(f"Receive error: {e}")
            
            Clock.schedule_once(receive_loop, 0.1)
        
        Clock.schedule_once(receive_loop, 0.1)
    
    def parse_bms_response(self, response):
        try:
            data = json.loads(response)
            if 'voltage' in data:
                self.voltage_gauge.value = float(data['voltage'])
            if 'current' in data:
                self.current_gauge.value = abs(float(data['current']))
            if 'soc' in data:
                self.soc_gauge.value = float(data['soc'])
            if 'temperature' in data:
                self.temp_gauge.value = float(data['temperature'])
            if 'faults' in data and data['faults']:
                self.add_log(f'[color=ff0000]检测到故障: {", ".join(data["faults"])}[/color]')
        except Exception as e:
            Logger.warning(f"Parse error: {e}")
    
    def send_all_data(self, instance):
        if not self.connected:
            return
        
        voltage = self.voltage_input.get_value()
        current = self.current_input.get_value()
        soc = self.soc_input.get_value()
        temperature = self.temp_input.get_value()
        
        if voltage < 0 or voltage > 10000:
            self.show_popup('警告', '电压值超出范围 (0-10000)')
            return
        if current < -5000 or current > 5000:
            self.show_popup('警告', '电流值超出范围 (-5000-5000)')
            return
        if soc < 0 or soc > 100:
            self.show_popup('警告', 'SOC值超出范围 (0-100)')
            return
        if temperature < -40 or temperature > 125:
            self.show_popup('警告', '温度值超出范围 (-40-125)')
            return
        
        faults = []
        for i, cb in enumerate(self.fault_checkboxes):
            if cb.active:
                faults.append(f'E{i+1:02d}')
        
        data = {
            'cmd': 'update_all',
            'param': {
                'voltage': voltage,
                'current': current,
                'soc': soc,
                'temperature': temperature,
                'faults': faults
            }
        }
        
        json_data = json.dumps(data)
        self.add_log(f'[color=ffff00]→ {json_data}[/color]')
        
        try:
            bluetooth.send(json_data.encode('utf-8'))
            self.voltage_gauge.value = voltage
            self.current_gauge.value = abs(current)
            self.soc_gauge.value = soc
            self.temp_gauge.value = temperature
        except Exception as e:
            Logger.error(f"Send error: {e}")
            self.show_popup('错误', f'发送失败: {str(e)}')
    
    def toggle_auto_send(self, instance):
        if instance.state == 'down':
            self.auto_send_enabled = True
            self.auto_send_interval = int(self.interval_slider.value)
            self.start_auto_send()
        else:
            self.stop_auto_send()
    
    def on_interval_change(self, instance, value):
        self.auto_send_interval = int(value)
        if self.auto_send_enabled and self.auto_send_timer:
            self.stop_auto_send()
            self.start_auto_send()
    
    def start_auto_send(self):
        self.stop_auto_send()
        self.auto_send_timer = Clock.schedule_interval(lambda dt: self.send_all_data(None), 
                                                      self.auto_send_interval / 1000)
        self.add_log(f'[color=ffff00]自动发送已启动，间隔: {self.auto_send_interval}ms[/color]')
    
    def stop_auto_send(self):
        if self.auto_send_timer:
            self.auto_send_timer.cancel()
            self.auto_send_timer = None
            self.auto_send_enabled = False
            self.auto_send_btn.state = 'normal'
    
    def add_log(self, text):
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = {
            'timestamp': timestamp,
            'text': text
        }
        self.all_logs.append(log_entry)
        
        if self.log_text.text:
            self.log_text.text += f'\n[{timestamp}] {text}'
        else:
            self.log_text.text = f'[{timestamp}] {text}'
        
        Clock.schedule_once(lambda dt: setattr(self.log_scroll, 'scroll_y', 0), 0.1)
    
    def clear_log(self, instance):
        self.log_text.text = ''
        self.all_logs = []
    
    def save_current_log(self, instance):
        if not self.all_logs:
            self.show_popup('提示', '没有日志可保存')
            return
        
        filename = f'bms_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
        filepath = os.path.join(self.log_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                for entry in self.all_logs:
                    f.write(f"[{entry['timestamp']}] {entry['text']}\n")
            
            self.show_popup('成功', f'日志已保存:\n{filepath}')
        except Exception as e:
            self.show_popup('错误', f'保存失败: {str(e)}')
    
    def get_log_files(self):
        try:
            files = [f for f in os.listdir(self.log_dir) if f.startswith('bms_log_') and f.endswith('.txt')]
            return sorted(files, reverse=True)
        except:
            return []
    
    def save_config(self, name, config):
        try:
            self.config_store.put(name, **config)
        except Exception as e:
            Logger.error(f"Save config error: {e}")
    
    def load_config(self, name):
        try:
            return self.config_store.get(name)
        except Exception as e:
            Logger.error(f"Load config error: {e}")
            return None
    
    def delete_config(self, name):
        try:
            self.config_store.delete(name)
        except Exception as e:
            Logger.error(f"Delete config error: {e}")
    
    def get_config_list(self):
        try:
            return list(self.config_store.keys())
        except Exception as e:
            Logger.error(f"Get config list error: {e}")
            return []
    
    def open_config(self, instance):
        ConfigPopup(self).open()
    
    def open_log_viewer(self, instance):
        LogViewerPopup(self).open()
    
    def show_popup(self, title, message):
        popup = Popup(title=title, content=Label(text=message, text_size=(300, None)), size_hint=(0.8, 0.4))
        popup.open()
    
    def on_stop(self):
        self.disconnect_bluetooth()
        self.stop_auto_send()

if __name__ == '__main__':
    BMSApp().run()