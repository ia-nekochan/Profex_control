#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "info_area"
priority = 3

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

from math import e
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QWidget, QVBoxLayout, QHBoxLayout, QCheckBox, QDialog
import session as Session

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_app = None
profex_module = None

ui = None
slots = None

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(app):
    """Ініціалізує модуль device_list."""
     
    global main_app, profex_module, ui, slots

    main_app = app
    profex_module = app.modules.get("Profex")

    ui = UI()
    ui.create_ui_elements()
    ui.append_ui_elements()

    slots = Slots()
    slots.connect()
    slots.modify_device_list_slots()

#---------------------------------------------------------------------------

class UI():
    def create_ui_elements(self):
        """Створює елементи інтерфейсу для модуля."""

        self.device_info = DeviceInfoLayout()
       
    def append_ui_elements(self):
        """Додає елементи інтерфейсу до головного вікна."""

        screenshot_area = main_app.modules.get("screenshot").ui.screenshot_area
        screenshot_area.layout.addWidget(self.device_info)

class Slots:
    """Клас для зберігання слотів модуля."""

    def __init__(self):
        self.list_device = profex_module.ui.list_device
    
    def connect(self):
        checkbox = ui.device_info.excellio.checkbox
        checkbox.clicked.connect(lambda: self.change_observ_exellio(checkbox))

    def modify_device_list_slots(self):
        """Модифікує слоти для списку пристроїв."""

        self.new_obj = OnDeviceSelectedWrapper()

        self.list_device.itemClicked.disconnect()
        self.list_device.itemClicked.connect(self.new_obj.on_device_selected)
        

    #---------------------------------------------------------------------------
    #                          Слоти налаштування
    #---------------------------------------------------------------------------
      
    def change_observ_exellio(self, checkbox):
        """Слот для кнопки встановлення IP фіскального реєстратора."""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            if queue.get("success"):
                main_app.show_massage("Успіх!", queue.get("success"))

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            checkbox.toggle()
            return
        password = profex_module.ask_password()
        if not password:
            checkbox.toggle()
            return

        if checkbox.isChecked():
            settings = {
                "IP Фіскального реестратора": ""
                }

            dialog = profex_module.MultiInputWindow(settings, "Зміна інформації о переферії")
            if not dialog.exec() == QDialog. Accepted:
                checkbox.toggle()
                return

            exellio_ip = dialog.get_data().get("IP Фіскального реестратора", "").strip()
        
        else:
            exellio_ip = ""

        device.settings["Exellio_ip"] = exellio_ip
        device.settings["Observ_Exellio"] = checkbox.isChecked()

        data = {}
        data["Exellio_ip"] = exellio_ip
        data["Observ_Exellio"] = checkbox.isChecked()

        main_app.show_status(f"Запис налаштуваннь на: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done=complite,
            error=main_app.show_status_error,
            device=device,
            data={"Налаштування": data},
            password=password,
            path="control/write_settings_info",
            accses="root")

    #---------------------------------------------------------------------------

async def thread_process(thread, device: object, path: str, password=None, data = None, accses: str = "user") -> None:
    """Асинхронно виконує завдання в потоці"""

    session = await Session.SFactory.connect(device.ip, device.port, path, accses)  
    if password:
        await session.send_crypto_data(password)
    if data:
        await session.send(data)
    response = await session.recive()

    thread.queue.update(response) 

#---------------------------------------------------------------------------
#                           Елементи інтерфейсу
#---------------------------------------------------------------------------

class DeviceInfoLayout(QWidget):
    def __init__(self):
        super().__init__()
           
        self.setContentsMargins(0, 25, 0, 0)        
        
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(10)

        self.db = DeviceDBInfo()
        self.excellio = DeviceExellioInfo()
        self.profex = DeviceProfexInfo()
        self.terminal = DeviceTerminalInfo()
        self.anydesk = DeviceAnydeskInfo()
        self.server = DeviceServerInfo()

        self.layout.addLayout(self.db)   
        self.layout.addLayout(self.profex) 
        self.layout.addLayout(self.anydesk)
        self.layout.addLayout(self.terminal)              
        self.layout.addLayout(self.excellio)
        self.layout.addLayout(self.server)

#---------------------------------------------------------------------------

class DeviceDBInfo(QHBoxLayout):
    def __init__(self):
        super().__init__()

        self.setContentsMargins(0, 0, 0, 25)

        self.label_size_info = QLabel("Розмір бази данних:")
        self.label_size_info.setAlignment(Qt.AlignCenter)
        self.label_size_info.setWordWrap(True)

        self.addWidget(self.label_size_info)

    def change_db_size(self, size):
        self.label_size_info.setText(f"Розмір бази данних: {size}")

class DeviceServerInfo(QHBoxLayout):
    """Клас для відображення інформації про сервер."""

    def __init__(self):
        super().__init__()
        
        self.setContentsMargins(0, 25, 0, 0)

        self.info_server_vers = QLabel("Версія серверу:")
        self.info_server_vers.setAlignment(Qt.AlignCenter)
        self.info_server_vers.setWordWrap(True)

        self.addWidget(self.info_server_vers)

    def change_server_ver(self, ver):
        """Змінює текст з версією серверу."""

        self.info_server_vers.setText(f"Версія серверу: {ver}")

class DeviceExellioInfo(QVBoxLayout):
    """Клас для відображення інформації про Exellio."""

    def __init__(self):
        super().__init__()
        
        self.info_excellio_vers = QLabel("Серійний номер Exellio:")
        self.info_excellio_vers.setAlignment(Qt.AlignCenter)
        self.info_excellio_vers.setWordWrap(True)

        self.checkbox = QCheckBox("Слідкувати")
        self.ip_lable = QLabel("Exellio IP:")
        self.ip_lable.setAlignment(Qt.AlignCenter)
        self.ip_lable.setWordWrap(True)

        self.addWidget(self.info_excellio_vers)
        self.addWidget(self.checkbox, alignment=Qt.AlignmentFlag.AlignCenter)
        self.addWidget(self.ip_lable)

    def change_excellio_ip(self, ip):
        """Змінює текст з IP Exellio."""
        if ip:
            self.ip_lable.setText(f"Exellio IP: {ip}")
        else:
            self.ip_lable.setText("Exellio IP: ?")

    def change_excellio_ver(self, serial):
        """Змінює текст з серійним номером Exellio."""

        self.info_excellio_vers.setText(f"Серійний номер Exellio: {serial}")

class DeviceTerminalInfo(QHBoxLayout):
    """Клас для відображення інформації про підключення терміналу."""

    def __init__(self):
        super().__init__()
        
        self.info_terminal_conn = QLabel("Підключення терміналу по:")
        self.info_terminal_conn.setAlignment(Qt.AlignCenter)
        self.info_terminal_conn.setWordWrap(True)

        self.addWidget(self.info_terminal_conn)

    def change_terminal_conn(self, conn_info):
        """Змінює текст з інформацією про підключення терміналу."""

        self.info_terminal_conn.setText(f"Підключення терміналу по: {conn_info}")

class DeviceAnydeskInfo(QHBoxLayout):
    """Клас для відображення інформації про підключення терміналу."""

    def __init__(self):
        super().__init__()
        
        self.info_anydesk = QLabel("AnyDesk:")
        self.info_anydesk.setAlignment(Qt.AlignCenter)
        self.info_anydesk.setWordWrap(True)

        self.addWidget(self.info_anydesk)

        self.info_anydesk.hide()

    def change_anydesk_id(self, id):
        """Змінює текст з інформацією про підключення терміналу."""

        self.info_anydesk.setText(f"AnyDesk: {id}")

class DeviceProfexInfo(QHBoxLayout):
    """Клас для відображення інформації про Profex."""

    def __init__(self):
        super().__init__()
        
        self.info_profex_vers = QLabel("Версія Profex:")
        self.info_profex_vers.setAlignment(Qt.AlignCenter)
        self.info_profex_vers.setWordWrap(True)        

        self.addWidget(self.info_profex_vers)

    def change_profex_ver(self, ver):
        """Змінює текст з версією Profex."""

        self.info_profex_vers.setText(f"Версія Profex: {ver}")

#---------------------------------------------------------------------------

class OnDeviceSelectedWrapper():
    def __init__(self):
        """Ініціалізує слоти для нового списку пристроїв."""

        self.screenshot_area = main_app.modules.get("screenshot").ui.screenshot_area
        self.text_area = profex_module.ui.text_area
        self.rebootes_button = main_app.modules["text_area"].ui.rebootes_button
        self.chequelog_tab = profex_module.ui.chequelog_tab
        self.thread_process = main_app.modules.get("screenshot").thread_process
    
    def on_device_selected(self, device):
        """Слот для обробки вибору пристрою в списку."""
        
        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            log = queue.get("log_content", "")
            self.text_area.insert_text(log.log_text)

            self.screenshot_area.set_screenshot(queue.get("screenshot", ""))

            self.rebootes_button.show()
            self.rebootes_button.set_position_list(log.reboot_posishions)

            self.chequelog_tab.insert("Логи", queue.get("log_list"))
            self.chequelog_tab.insert("Чеки", log.cheque_list)

            ui.device_info.db.change_db_size(queue.get("size_db", "?"))
            ui.device_info.server.change_server_ver(queue.get("server_version", "?"))
            ui.device_info.excellio.change_excellio_ver(queue.get("exellio_serial", "?"))
            ui.device_info.profex.change_profex_ver(queue.get("profex_version", "?"))
            ui.device_info.terminal.change_terminal_conn(queue.get("terminal_connection", "?"))

            anydesk_id = queue.get("anydesk_id")
            if anydesk_id and anydesk_id != "Not installed":
                ui.device_info.anydesk.info_anydesk.show()
                ui.device_info.anydesk.change_anydesk_id(anydesk_id)

            else:
                ui.device_info.anydesk.info_anydesk.hide()

            main_app.status_hide()

        if not device:
            return
        
        ui.device_info.excellio.checkbox.setChecked(device.settings.get("Observ_Exellio", False))
        main_app.show_status(f"Завантаження інформації для: {device.name} - {device.ip}...")
        main_app.show_label_up(f"Пристрій: {device.name} - ({device.ip})")

        self.thread = main_app.executor.create(func=self.thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path="info/selected_info/log;log_list;calculate_size_base;screenshot;profex_version;exellio_serial;terminal_connection;server_version;anydesk_id")