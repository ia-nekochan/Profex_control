#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "buttons"
priority = 2

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import subprocess
import asyncio
import session as Session
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import QLabel, QGridLayout, QHBoxLayout, QPushButton, QDialog, QFileDialog, QVBoxLayout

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
    slots.connect_func()
    slots.modify_device_list_slots()

#---------------------------------------------------------------------------

class UI():
    """Клас для створення елементів інтерфейсу."""

    def __init__(self):
        self.screenshot_area = main_app.modules.get("screenshot").ui.screenshot_area
        self.device_info = main_app.modules.get("info_area").ui.device_info

    def create_ui_elements(self):
        """Створює елементи інтерфейсу для модуля."""

        self.buttons_layout = ButtonsLayout()

        self.button_reboot = main_app.create_button(
            "Перезавантажити пристрій", 
            main_app.load_icon_from_base64(images_base64.get("reboot"))            
        )
        self.repair_db = main_app.create_button(
            "Підміна файлу бази", 
            main_app.load_icon_from_base64(images_base64.get("db_repeir"))            
        )
        self.button_info = main_app.create_button(
            "Інформація о пристрої", 
            main_app.load_icon_from_base64(images_base64.get("info"))            
        )
        self.button_ssh = main_app.create_button(
            "Підключитися по SSH", 
            main_app.load_icon_from_base64(images_base64.get("ssh"))            
        )
        self.button_block = main_app.create_button(
            "Заблокувати пристрій\nОБЕРЕЖНО: Пілся разблокування пристрій автоматично перезавантажиться!", 
            main_app.load_icon_from_base64(images_base64.get("block"))            
        )
        self.button_update = main_app.create_button(
            "Перевірити оновлення додатку", 
            main_app.load_icon_from_base64(images_base64.get("update"))            
        )

        self.button_server_update = main_app.create_button(
            "Перевірити оновлення серверу", 
            main_app.load_icon_from_base64(images_base64.get("server_update"))            
        )

        self.button_music = ButtonMusicServer()

        self.button_ping = main_app.create_button(
            "Відправити ping пристрою", 
            main_app.load_icon_from_base64(images_base64.get("ping"))            
        )

    def append_ui_elements(self):
        """Додає елементи інтерфейсу до головного вікна."""

        self.buttons_layout.add_button(self.button_reboot)              
        self.buttons_layout.add_button(self.button_ssh)
        self.buttons_layout.add_button(self.button_block)
        self.buttons_layout.add_button(self.button_music)
        self.buttons_layout.add_button(self.button_info)
        self.buttons_layout.add_button(self.button_update)
        self.buttons_layout.add_button(self.button_server_update)        
        self.buttons_layout.add_button(self.button_ping)

        self.screenshot_area.layout.insertLayout(2, self.buttons_layout)

        self.device_info.db.insertWidget(0, self.repair_db)

#---------------------------------------------------------------------------

class Slots():

    def __init__(self):
        self.list_device = profex_module.ui.list_device

    def connect_func(self):
        """Підключає слоти до кнопок."""

        ui.button_reboot.clicked.connect(self.clicked_reboot)
        ui.repair_db.clicked.connect(self.clicked_repair_db)
        ui.button_info.clicked.connect(self.clicked_info)
        ui.button_ssh.clicked.connect(self.clicked_ssh)
        ui.button_block.clicked.connect(self.clicked_block)
        ui.button_update.clicked.connect(self.clicked_update)
        ui.button_server_update.clicked.connect(self.clicked_server_update)
        ui.button_music.clicked.connect(ui.button_music.slot)
        ui.button_ping.clicked.connect(self.clicked_ping)

    def modify_device_list_slots(self):
        """Модифікує слоти для списку пристроїв."""

        self.new_obj = OnDeviceSelectedWrapper()

        self.list_device.itemClicked.disconnect()
        self.list_device.itemClicked.connect(self.new_obj.on_device_selected)

    #---------------------------------------------------------------------------
    #                          Слоти налаштування
    #---------------------------------------------------------------------------
    
    def clicked_update(self):
        updater = main_app.modules["Оновлення"]
        
        try:
            asyncio.run(updater.update())
        except Exception as e:
            main_app.show_error_notification(f"Помилка оновлення", str(e))
            return
            
        if updater.installed:  
            main_app.show_massage("Оновлення завершено", "Перезапустіть програму для застосування змін.")
            main_app.quit()
            
        else:
            main_app.show_massage("Оновлення завершено", "Всі модулі актуальної версії.")    
    
    #---------------------------------------------------------------------------

    def clicked_ping(self):
        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        subprocess.Popen(["ping", device.ip, "-t"])

    def clicked_restart_music(self):
        """Слот для кнопки перезавантажити музикальний сервер"""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            if queue.get("success"):
                main_app.show_massage("Успіх!", queue.get("success"))

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        password = profex_module.ask_password()
        if not password or not device:
            return

        main_app.show_status(f"Перезавантаження музикального серверу для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done=complite,
            error=main_app.show_status_error,
            device=device,
            password=password,
            path="control/reboot_music",
            accses="root")

    def clicked_install_music(self):
        """Слот для кнопки встановлення музикального сервера."""
            
        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            if queue.get("success"):
                main_app.show_massage("Успіх!", queue.get("success"))

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        password = profex_module.ask_password()
        if not password or not device:
            return

        dialog = profex_module.ParameterEditWindow("Посилання на потік", "")
        if not dialog.exec() == QDialog.Accepted:
            return

        data = dialog.get_value()

        main_app.show_status(f"Встановлення музикального серверу для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done=complite,
            error=main_app.show_status_error,
            device=device,
            data=data.encode(),
            password=password,
            path="control/install_server",
            accses="root")

    #---------------------------------------------------------------------------

    def clicked_server_update(self):
        """Слот для кнопки перевірки оновлення серверу."""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            if queue.get("success"):
                main_app.show_massage("Успіх!", queue.get("success"))

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        main_app.show_status(f"Перевірка оновлення для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done=complite,
            error=main_app.show_status_error,
            device=device,
            path="updater/update")

    #---------------------------------------------------------------------------

    def clicked_reboot(self):
        """Слот для кнопки перезавантаження пристрою."""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            if queue.get("success"):
                main_app.show_massage("Успіх!", queue.get("success"))

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        password = profex_module.ask_password()
        if not password or not device:
            return

        main_app.show_status(f"Авторизація на: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done=complite,
            error=main_app.show_status_error,
            device=device,
            password=password,
            path="control/reboot",
            accses="root")

    #---------------------------------------------------------------------------

    def clicked_repair_db(self):
        """Слот для кнопки підміни файлу бази."""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            if queue.get("success"):
                main_app.show_massage("Успіх!", queue.get("success"))

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        password = profex_module.ask_password()
        if not password or not device:
            return

        dialog = FdbFileDialogWindow()
        if dialog.exec() == QDialog.Accepted:
            file = dialog.get_selected_file()
        else:
            return
        
        with open(file, "rb") as file_db:
            data = file_db.read()

        main_app.show_status(f"Авторизація на: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done=complite,
            data=data,
            error=main_app.show_status_error,
            device=device,
            password=password,
            path="control/db_repier",
            accses="root")  

    #---------------------------------------------------------------------------

    def clicked_info(self):
        """Ініалізує отримання інформації о пристрої"""

        def complite(queue: dict[str: any]):
            lines = []
            for k, v in queue.get("system_info").items():
                lines.append(f"{k}: {v}")

            main_app.show_massage("Інформація о пристрої", "\n".join(lines))
            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        main_app.show_status(f"Завантаження інформації для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path=f"info/system_info")
    
    #---------------------------------------------------------------------------

    def clicked_ssh(self):
        """Слот для кнопки підключення по SSH."""
        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        subprocess.Popen(['cmd', '/k', f'ssh root@{device.ip}'])

    #---------------------------------------------------------------------------

    def clicked_block(self):
        """Слот для кнопки блокування пристрою."""
        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            if queue.get("success"):
                main_app.show_massage("Успіх!", queue.get("success"))

            main_app.status_hide()

        if not profex_module.YesNoDialog("Вы впевнені?\nПісля розблокування\nпристрій автоматично буде\nперезавантажено!").exec():
            return

        device = profex_module.ui.list_device.get_current_device()
        password = profex_module.ask_password()
        if not password or not device:
            return

        main_app.show_status(f"Авторизація на: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done=complite,
            error=main_app.show_status_error,
            device=device,
            password=password,
            path="control/block",
            accses="root")

#---------------------------------------------------------------------------

async def thread_process(thread, device: object, path: str, password=None, data = None, accses: str = "user") -> None:
    """Асинхронно виконує завдання в потоці"""

    session = await Session.SFactory.connect(device.ip, device.port, path, accses)  
    if password:
        await session.send_crypto_data(password)
    if data:
        await session.send_bdate(data)
    response = await session.recive()

    thread.queue.update(response) 

#---------------------------------------------------------------------------
#                           Елементи інтерфейсу
#---------------------------------------------------------------------------

class ButtonsLayout(QGridLayout):
    def __init__(self):
        super().__init__()

        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(10)       
    
    def add_button(self, button: QPushButton):
        """Додає кнопку до макету кнопок."""

        max_columns = 4

        total_buttons = self.count()
        row = total_buttons // max_columns
        column = total_buttons % max_columns

        self.addWidget(button, row, column)  

#---------------------------------------------------------------------------

class FdbFileDialogWindow(QDialog):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Вибір файлу .fdb")
        self.setWindowIcon(main_app.load_icon_from_base64(images_base64.get("folder")))
        self.setFixedSize(400, 180)

        self.selected_file = None

        self.setup_ui()
        self.center_to_parent(main_app.main_window)

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)        

        title = QLabel("Оберіть файл формату .fdb")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        self.file_label = QLabel("Файл не обрано!")
        self.file_label.setAlignment(Qt.AlignCenter)
        self.file_label.setStyleSheet("font-size: 14px; color: gray;")
        layout.addWidget(self.file_label)

        self.select_button = QPushButton("Вибрати файл")
        self.select_button.setFixedHeight(40)
        self.select_button.clicked.connect(self.open_file_dialog)
        layout.addWidget(self.select_button)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(20)

        self.ok_button = QPushButton("ОК")
        self.ok_button.setEnabled(False)
        self.ok_button.clicked.connect(self.accept)
        buttons_layout.addWidget(self.ok_button)

        self.cancel_button = QPushButton("Відміна")
        self.cancel_button.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_button)

        layout.addLayout(buttons_layout)

    def center_to_parent(self, parent):
        parent_geometry = parent.frameGeometry()
        parent_center = parent_geometry.center()
        child_geometry = self.frameGeometry()
        child_geometry.moveCenter(parent_center)
        self.move(child_geometry.topLeft())

    def open_file_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Оберіть файл .fdb",
            "",
            "FDB файли (*.fdb)"
        )
        if file_path:
            self.selected_file = file_path
            self.file_label.setText(file_path)
            self.ok_button.setEnabled(True)

    def get_selected_file(self):
        return self.selected_file

#---------------------------------------------------------------------------

class ButtonMusicServer(QPushButton):
    def __init__(self):
        super().__init__()       
        
        self.setIconSize(QSize(30, 30))
        self.setFixedSize(QSize(30, 30))
        self.setStyleSheet("QPushButton { border: none; }")

        self.install_ico = main_app.load_icon_from_base64(images_base64.get("install_music"))
        self.restart_ico = main_app.load_icon_from_base64(images_base64.get("music"))

        self.set_preset_install()

        self.type = "install"

    def slot(self):
        if self.type == "install":
            slots.clicked_install_music()
        
        else:
            slots.clicked_restart_music()

    def set_preset_install(self):
        """Встановлює кнопку для встановлення музикального сервера."""

        self.setIcon(self.install_ico)
        self.setToolTip("Встановити музикальний сервер на пристрій")
        self.setEnabled(True)

        self.type = "install"

    def set_preset_restart(self):
        """Встановлює кнопку для перезавантаження музикального сервера."""

        self.setIcon(self.restart_ico)
        self.setToolTip("Перезавантажити музикальний сервер на пристрої")
        self.setEnabled(True)

        self.type = "restart"

    def set_preset_lock(self):
        self.setToolTip("На Windows функція не пітримується")
        self.setEnabled(False)

#---------------------------------------------------------------------------

class OnDeviceSelectedWrapper():
    def __init__(self):
        """Ініціалізує слоти для нового списку пристроїв."""

        self.screenshot_area = main_app.modules.get("screenshot").ui.screenshot_area
        self.text_area = profex_module.ui.text_area
        self.rebootes_button = main_app.modules["text_area"].ui.rebootes_button
        self.chequelog_tab = profex_module.ui.chequelog_tab
        self.thread_process = main_app.modules.get("screenshot").thread_process
        self.info_area = main_app.modules.get("info_area")
    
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

            self.info_area.ui.device_info.db.change_db_size(queue.get("size_db", "?"))
            self.info_area.ui.device_info.server.change_server_ver(queue.get("server_version", "?"))
            self.info_area.ui.device_info.excellio.change_excellio_ver(queue.get("exellio_serial", "?"))
            self.info_area.ui.device_info.profex.change_profex_ver(queue.get("profex_version", "?"))
            self.info_area.ui.device_info.terminal.change_terminal_conn(queue.get("terminal_connection", "?"))


            anydesk_id = queue.get("anydesk_id")
            if anydesk_id and anydesk_id != "Not installed":
                self.info_area.ui.device_info.anydesk.info_anydesk.show()
                self.info_area.ui.device_info.anydesk.change_anydesk_id(anydesk_id)

            else:
                self.info_area.ui.device_info.anydesk.info_anydesk.hide()

            if queue.get("os") != "posix":
                ui.button_music.set_preset_lock()

            elif queue.get("music_server") == "Знайдено в системі.":                
                ui.button_music.set_preset_restart()

            else:                
                ui.button_music.set_preset_install()

            main_app.status_hide()

        if not device:
            return
        
        if hasattr(device, "settings"):
            main_app.modules.get("info_area").ui.device_info.excellio.checkbox.setChecked(device.settings.get("Observ_Exellio", False))
            self.info_area.ui.device_info.excellio.change_excellio_ip(device.settings.get("Exellio_ip", "?"))

        main_app.show_status(f"Завантаження інформації для: {device.name} - {device.ip}...")
        main_app.show_label_up(f"Пристрій: {device.name} - ({device.ip})")

        self.thread = main_app.executor.create(func=self.thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path="info/selected_info/os_server;log;log_list;calculate_size_base;screenshot;profex_version;exellio_serial;terminal_connection;server_version;anydesk_id;chekc_music_server")



images_base64 = {
    "reboot":"iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAACXBIWXMAAAsTAAALEwEAmpwYAAAF50lEQVR4nO2bW2yURRTHf2tv1kKhgBE0UVHRFzVBSxFNNIqJQgT1ycQHE2/4ZJSKlwe1RVGiD2JTRJuiDyZeWoJo1Rej8UJixPjiLVHoijHYUrTlooi00jWTnE02s/PtnPn2+7bV7D+Zl905czk75/afWaiiiiqqSAc1QBvwANALfAb8BIwB40DOasflO9PnU5FplzHMWP8J1AGrgW3AIccm4zYzVr+MbeaYdpgLrAcOJLjpqGbm6ATmMA1wCrAB+KMCG7fbEeAJoHGqNn8DsDdw0fuBN4D7gOuA84EWoF5ai3xmvrsfeFNkSo1pfMbKSm68AegO2PSo9DfOLA4ywFJgs4zlmmMS6BIlpooFwFfKjf8KrAWaEpy/SSLDUMScXwLzSQkLgT2KjU/IrzEzZd/TKaHTZRLGjBLFecCwYvO7gcVUDpdE/CjDsubEjn1Wsfm3gWYqDzPngGM92STMoUFp871TnK3VAlsjfILZQ2x0KzdvPPVUIxOhBOOPYsf5nOLYT6c8vdZhDpNx8oRG8aalNr8nps2fBFwFPA18BOwD/pKFmmLoa+B1YA1wWozxTfT50Vrrz6HheINn8+MxvL05KXcoFGuHVJMNLgqc61KRLRzL1CoqzJE8u9TCnglc0HLgu4CNuxS+OTC3eM4a44ik2l6sV2R4IcdpjePXiNu+lYRMg5mO3KXDJ1SnKGlNeqv1yj0RYxib3w7cBlwIzJNwdRZwpZjg9xGyvwGtyjU8aMke8PEJN3o2Pxrw6z8aYdMvSXKlwc3ADxGn8AyF/AxxrIWyq0oJbPMooDtg4ZOW7O/A1YTjZODViCTHfOfDFkuur5SXPuRRwBKl1m3b259Abr7RsZ6HFXKXWTJjUbnLUs/mR5QZX4cldwxYRvnISEgsHPug0HE+OZtUcfqQdo8CDJPjw2xHCH2M5NDscNLmZPjQZ8kYtqkIvR4FGBrLh3ssmaGECRGDex1z+NLxtZaMiU5F2OlRgOHpfHjPkjGkZdIwafqf1jw+um2l1f8TV6e9HgWcq1jcQY2tJYAd1jzrPP0XWf1NOl6EKMIx33w8/OlW/6Mplsm2v3rZ03+eI5kqgotfK2z1CnrKrhbTwi3WXO97+jdY/f9OQwGXW/13kR6uteb6OAkFjJZpAout/oOkh1utud5JwgT2ehTgy+QWpOQDjOLP8RQ5hgor2wnuTCAMjsVInTV3AGNyM5zHW4E5iioM9iaQCL1ryZiyNgkMS3G1UU7EMWsek8aXnQi1exRg8nAf7rZkhqU4KhefF4z5izXHPoWp9WtS4bYEiiFXLeBlYRR4rcS6nvLIZhz1g+EMi1DjyORygUcNKX7skHMF5SGKpJ1Q3P4s05bDrqNiN0NM+tAUwQeEMruFuLPEmrZ76PkXQ0x5dUKU2E3ACYesYYfj4BrFpezFEcRoECVWpyBFjbOMywmekFN2dqACFnrWlJPIcJcl95DDj3kfWXV6JhpSevaMEKBRrLCp6G4HLgJOVVx5TRTcEZg64wMJZ49IbdBmjdPsYIIeT+pi5Fn0MCHnH8UvuFzB7Z0ZcBf5vDX+Ye3FCEJklFrsuFR/Whg2+JsyFRCCJY7LmI5Q1iXrWbApdmYFjFkjRz6bsgJmO+YYVFLoRfmzze3bbUDsMwQZyQueBD6UzO5oQgqoddByZg/Xxx2wS2G7W6fRA4lXHOvbVM6g9XIDo1FC6ElIErURm9+VxNvB+cpHUgOBPiEpzHIc+7zdx3lgUdYzucEUmeAob59N+5lcYTa2O+ChZJpP5poq/VCy0Bw0PiEnWdi6hPiAPGYIHTYSMecXSR77UgxrlyJE5pspRl6QTC5OtMhISbvFUdgUhrpNlXgsbecJIQ+eclJo9QlFtQK4QG5388/l58pnK6To6lcUZ4PlxPly0Si26Ksd0miHJb2dsj9MFKJFFlOJv8yMSFWnLmwqiTohHPoU9FpIGxMmZ9V0/dNUVPHTKuVwj3DxWWGGXOHruHyXlauuHpFtnWbPcauoogr+P/gXvkixCnvoiroAAAAASUVORK5CYII=",
    "info": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAACL0lEQVR4nO2ay04bMRSGv10m3QCVKGm7gqcpAiq65fIOIKDhGYBNpUqgLvsIqRBQ3qBq1WXTcNmVBYKuQQQZWTqLaORMMp7juUT80i9Fk+j4fPGxx/YMPGt09RJYBPaAQ6AN/AfuxfbzH/luV347QUkUAavAKfAImJTuAifAisTKXXVgE7jySL6fbawNiZ2L5oFLRYC4L4C5kAC26z8FBIj7K/BCG+I18DtHCCP+CTS0IGaku01BPpccMukV0CkQwvSMG++eqRdUTqaPf/lO0V8yNmxvgh+BN+KmXMsSc99nis36D9rE42oqxJ1NU1Iag9vOdHE1lAZ/NAzIllJN23KK661S7PVBEJHissNVWttKsf8N6pVVpYaMDOym8mA3PV5OAjlVbCi0j5P2E90SJGiGtM113AXyoQTJmZR+7wLZK0FiJqV3XCCHig30kzZIy9VIp4IgbVcjtwEaCg1y7QK5ryDI3UiD3I5KaXUqCNIOPf3mBdLK64YYGmTHBbJYQZAFF8hEgEVjSJAHYIw++l4hkCMStFIhkKUkkJpsI8sOcjXMAcRGBUDWyOk4aJCyxD5Lc+I4V2KQd6TUgWIpaPkzHork+YQpiX/IZOSlSeBvCSDOgSkyakYCFQkxjZIa8nyiiHKaQlm1Ah6G1gmo2cClduYzxfoqkqN9zeWMjbVW1BsQNVloHntuAbqyil3OMrVqa1zOYu2u7Zu8QHPT81LNjVxryW8WkvYTz6LiegLEbQpuaAx++AAAAABJRU5ErkJggg==",
    "ssh": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAABTUlEQVR4nO2YO0oEURBFD4JiomLiAkzEVBAENdRcNDYydxmOi9BcMDBxA7oHI8FIQzUxU0oeFDIUg686sWqkDhQ0c7v73cNMfxgoimIoc8A58AJIsnkGRtqxyyhBYenMmUck4zchZlrHLjIl0yW6oJRIkRyZkukSXVBKxBBdUErEEF1QSsQQXVBKxDDkZFfAJrAArAKnzmzSWkPX7+I90YXuvwwcaOkNR5ZOZB2YAR7HPntzZOlEloBZ4H1glk7kWPffBp4GZOlEXvV331gErp1Zr4T8tUibD+BEj2vXxK0zSyciOu0vJMyd6bds0lopRL6AeR1Plkrkc2z7QY9dc2TpRHaAPX3gtdtt41KzXWAfOJyQpRM5Alb0FWQLuHFm6UQkeLpEF5QSMUQXlBIxRBeUEjFEF5QSMUQXlBIx/BuR+wQlpTN3HpGiKPjhGyt2CXtKSF6CAAAAAElFTkSuQmCC",
    "db_repeir": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAAEZklEQVR4nOWaXYhVVRTHf1ajSSilmISBjdVDfuWYX0HqU2WQEkWWjCW+WG+WHzOYBjE++KC9qS9qEGUpQhBR9gWVaIoZpKWORpMlQpZeJb8d5ciS/x62hzP37HPvnXuO+IcFd+7ZZ+3133vt9bHvQDY0ABOAV4HlwMfATqAd+AsoAZ2Skr5r1xgb2wa8Ih2mq64YDbwFfA2cBaIaien6ClgCjOop4/sBrwM/1dDwNNmtOW3uqnEHMA/4p44E4nICaAV6V0riYeDXHAnExWx5KCuJKcDJAhgfJeyO2RaEB4HTBTC6OzkFNIYQ+agAxqbJhyFEThXA0DQp3VJENhbA0DT5IITIsJvgsD9AICYr1EUFk/+AJ0JJDPbC8N4CGB9JfpFNvo1l0QEM90oUq3eO50jguGwwWwwjgD9DiLhKdKH3cj/VXLvqSMBK/Xle0Wi2LALO6XkQESf7gJnAbd5zW5EWYCtwpoaGm64vgMWeR6C5Z8oWf3wqkiY5JOPvj421VRoHNAPvKHT/CBzQ9lu8vywp6bsDGrNR7zRLh9t9hyGa81A3NlVExMlV4AdgGfB4wuTVwHRNApYC32uuqIykIkvXdwHYA2yQ/85SeLQWYBBwj1yjlz4PUiluY17WOVwvHRcyumEqPssxQoXKp6E9eZbVqbecB0YSiBk1vliolZwFpoeSMH82jFFyjAoiHcCjMRvLYgvQV5+t4Z+fc2l/RmHa2dQntLGKFEWavO8GAm/UufayBPim5nYYC/ys50FETK4Aq4GhsedNyiPfeOVCLcR0fQu8HVtEZMMa2eTGpyI+Qaf6+KcSEqC53kRde7ZpnGXt/d1k9iPK7Ds1tk3XrRMT7q1uB57UuM4EuzIT8eVfYB0wO6FcqQWGqGRZF1BxpyKLuxzVfe27KrVnqMxoVCY3cbhbfzdqB2zsa8Aq4EvpyhKGk9CiovM6tuYYoULlEvA+8GwsFF/VObqOxzQwuklkt6oRktzuxQKVKQdVkJqxA4D+impt3rWulS3PJRExjAf+zpGARbr5Ka2CdY+bvPE3EHnPC4V3Ka7/nwOJpwnHmtj7XX62I9Zu3quIsL9ORGwnyqElpfHqIuJWxULjfQkuZ7XPd/LNnjgTaZ3n4liWL0vEyUW529TYJYQr4CxvzIn9GHpQWTypZ/9NkeYTYAUwVzpcQ2cHuyaIysgxYC3wUsJOVQv365gr1atGlobqiBLoSmXp6craQ5XFLZs79PayvfXuj+hqtlmh1EUdC7HVYI92PPeevRoiA6TjfBF69mpcq0k6/ihCz95V9FWAVumwJNmFvHr29gov/hqAw9Jh92s3oK9Y1rtntxY3Kxbp3Y5y/1xQ757dIti0DCSe8brIF0Jf6qme3QLMNuBz/W2GLUhxswbthCNhDV5FCO3ZI30uyY+369pppTL7eFUJqFFalfBLwBh5xkAtZqt3JhwJ6/MLB4ucthhpO2lnItid8sKdwPPAZtVv5sqW7H5XiLUb/cSDfQ1fiR8hqP3H9gAAAABJRU5ErkJggg==",
    "folder": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAAAv0lEQVR4nO2ZsQ3CQBAEJ7JEN5RCV0AFFISogZSAdw3ODiE5QDoCGxC//9qRJt/R2dGDMWYpA3AERiAWeAN2CHJYGPDqBGwRo3wQ8vQKbBAivvBEJyHxZ8v8Kwyth8TsvpeQsZeQ6DrEqHER+Exiped3Id38I9GoidqDHOKLoGWi9iCH+CJomag9yCG+CFomag9yiC+Clonagxzii6BlovYgh/giaJnoJqQIjIqV3n/1PC359DbMMaX1x1BjDIkHAd+imq4v8gsAAAAASUVORK5CYII=",           
    "block": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAACqklEQVR4nO2aXUsUURjHf1eN0gsGZV0UeRl1W34CMSJDL00/gyR+C3OLogi67RO0+f4Jsug6V1sL3LopCxSsTPHEgWdh2GZnd84zZ2ZW/MMfBuaZ/3P+c17mvAwc4+jiLDACzADzQAX4CewJ7fWq3LMxw0APBUEAjAPLwAFgEtI+swiMiVbm6AamgK8OhW/GL8Ak0JWVidtANUUDjfwI3PJpwFb9E48GGvlSaj5VXADeZ2jCCN8BvWmZ6JPqNjlxXcqgwnkZRk3OrAIXXU105dScTEwzcxqinyuS7gIl4CZwUtgPPAR+KXSfugyxrsk+AVdjtK8BnxX6g+2a6FZ8J3ZDJq4DZWBHWBYT9Xu/FZ0/aMfIlOJtlUIF3Y64vx0y80iR534rE4Fy2nFDdMoxMa8kpl+Rp9aqVsYV4panRGcnJsbWisVpZa57cUaWleJ1pBVnYmiXA03XEwcdZGQfOBNlZEQpnAeHooyUClAwk5APoozMKdrqJdxhn11wzD0bJbjuKKYxUcdlx9yVKLEfjmJpwSX3tyihvQ408icrI3dkU6EmE9FMjGx5MFILxW16MPI9SmjNg5GNUNyGByOraQ6/cRgIxQ14MPI6SmjGgxEc4kwCTkcJDXsy8hZ448nIUJRQj+OkMS0kzfu32aTRYqmDjMzFiY110BRlNE4wkA9YEsEFKYjGxGLCnJvAiVbCk44dL0tOtPOGgoJskxrtdhByPmEKyMM2Pqz/4VkBCm4a+BgHBLJxbArClXY6eDOcK0h/qcphkwp9imVwGlwDrpASenNqZity2OTlMPQwIxMvfJ+9D3puahWXIdYVgWzth5eyWtppx0Ref0AEsis+L3uxSQu/L7PYUc3Qmjbs2uCubGPOynp6K/RTjb3+IMvTaVkU2aOFYxxJ/AOq5WXmKzq7uQAAAABJRU5ErkJggg==",
    "server_update": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAAArElEQVR4nO2TSQrCQAAE++RJX+Xy/yfEl7QEJIeGHNRIT0IV9HFCFZORAP6Kd76FtgghIkRDbqEtQogI0ZBbaIsQoqOGwKh4Z1ulLWZCgk8/NEm6Sjrpe+azN0nPZsgcsRX3Zsh5w5BLM2T+JQ5xI9Nb4Nc38mi/EZe3SlvMhARtMRMStMVMSNAWMyFBW8yEBG0xExK0xUxI0BYzIUFbzIQEbTETErTFTAhoLF7vry8QAAVZQwAAAABJRU5ErkJggg==",
    "music":"iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAABlUlEQVR4nO3ZTysFURjH8a+ruZrs0H03ioWUjY2lLCwsLZQlK3UXVq5Ssif5z8IbYElZESFZUViIojg69UxNmplkztQ8p/nV2ZzndE+fZs7Mc++FKlVUpQ2YAu6BF2AJCFGWOrADmF+jiTLEbgLCjisUIfZTEHZ8oQSxl4GIhhcIgycIgycIg8KDbTRA6v9EGF8QhhIhDnIgSgHpAA5zIgqHhEALeE7YeETWzDtAFA5ZzNi4IWtuNECeMja27bjNt2NIJzAHjLls780fNnaBiH9ef2zuDujTCqkB48C5zH8CgxohUdqBZak9At1aIcg5PJL6rGaIzZDUT7VDGlJ/8wXy6sutdaL9sB9LfUbz43cl9vjt0vhCnAAuZP4DGMiDKEOLcgv0orRpDKVpHJXvOk7Syti4R9ZcF3jYnSUEFlKuzLCsaWqAFPUbVikhNkHK3wXqIC4wlA2z7QMkDwZfMJQZs+UDJGr81nyARJhVHyDRbbaZgXhHUQJgIwVyhrIEwHoCZBKFqQHTwCXwIE2nPUdVqqAsPxvZ7dH2OlTCAAAAAElFTkSuQmCC",
    "install_music": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAABxElEQVR4nO2au0oDQRRAT+ujiQlYCBYiIlhoYafB1s7KTtBEEOzUH5AUfpI/4LKFlYWNhYVgIQgWKoiKemVhhEV2N5nNPNZ1DoQsgUzmzJ3nnUAgELBFDETUgAg4o2bEBqPTwGPlTUWnBVzgmKzKN4FDYKJEeZPAJSBUgCNVkURGhyngSn1XqjAukkgcaEZkGrhOSQiO6TcuBpkAZoCbXxJCxegnOgfcZkjIsD+cbkHd5yKyJoAF4C5HQky2oO6zzgSwCNwXSIjmyxnpCWAZeDAoIXjAhoS4lmgDTxYkxKXEGvBsSUJcSawDLxYlxIXEBvA2ROXGgHmgA5wCnz5ENoF3w6284lpkC/gw1F3OgRO1C2i7FNkt6AJlRMTHGNkzJCE+RZaALwszkfiIyH5JmVfgGJgFRtWG0qtIQrdE99ouKE98iZSZtfJOk+O+RXTXkZ2cMjpVENFZ2ZMx0lNrxYh676nPKyFSm71WrXa/P6wCj3UQqcUJsZnKojg5s8eW0kHOsyiRpXRQVhrVal7LNP0iZi3TaLqig0SsErnfyND9iPdsfBb/+n7E+41VlOpapi5DWz7uEG1dVTdwTPjDQCDA3+Ebs6qCK4IBVoEAAAAASUVORK5CYII=",
    "ping": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAACY0lEQVR4nO2Zz2oUQRCHv9wiRvMKYvTgQ0STrHh0UQRfwVz2pLDog+iK4DOo8RLBJILgC+jGSw4KiaDrn4mbi+BIQS0MTc9M947b3QvzQcHs0N1bv5mu3qpaaGlpmQeuAo+BIXCsJtcDoMMccAHYA/Ia29WxSbIGjBxE5GoydpXEuAz89hCRq31P6c3Inj+xOPlM39JpNbl+bhm3Q6Ii/gJ3K+bct4jZIEERPYe5W8a8h0RivYGIyUMozv1ABC4BPxuIEM4Y838RmAXgbUMRwlljDXkwQblmCdT+FOt0jDXeE5inhgPb+pZ8eRk72D8aDlyfYo17lrcqh0dQxoUvfwcs6v0bwBHwFbhVMb+nMVUU8ZoIjAsilvXebeBPwTER4ypiBKwQgf0aEWJfHEWcaNoShc0aEfL5pqOIDglQJkLuT5DTrD/PIuQA6AKvLKdTEBEbWooOtU441pjY9BCxrDGUxxBxvqI8rQtsVxGjWQd2VXn6v0TszPqILavsfEUIdzQVl3I309xJ0o6Z/2KXidjWtGPRQ0RylV3fSADnUkTPGNd1iAnZTlFY8yhPPzsEdvAaAu0djTwqu0OH00mCOjh7HiImW+sTcKDXwinjiM1iNJRzw6r6TmV0jTWCb62BpQPoy4Ild3pCYPYNB6ZJFfopdAczwwHpw/pgqyfeEIHMcGKpoYgfwEUiMJxya9lEjGOWpwPDmRcNRETvmueGPajpOyUnYsKuRcyWOrekTeWOpQOYlAjhnPabck8bp9IoKLLq+WflN+AKibJSss1ySxtTavnkWQceab6UhS5PW1paaMw/bajY23D20soAAAAASUVORK5CYII=",
    "update": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAAC/ElEQVR4nO2aW4hNURjHf2TOwYQZl9yepBEKLyjXMmUYymVcyi3x5MGDmgeJ8sCD5JJLKDVvygOJcpnIm0uNJB7cxqU4hQfMGAljjlZ9U9tn7Tn7zFlrzt6n+dXq7Dprr/3997p96/s29FK6DAfqgMPAdeAF8Bn4DfyS6+fANeAQsByojNj2CuAT8BFY5sP4NLAJuCkGZ/Ms7cANYKO0FUYmcM97HNIfqAc+dMP4sGKMrZe2NbquE2qBtw4F6NIMLPUpxLypszmMeCjjfxUwBRgK9JNirqcCq4EjwKMcbZ0GBrgWMhpoCnngF+AgUNWNdieJqNaQth8Ao1wJGSfdrRv7KQKGUDimt47J6qaf89qFkJHAK0tDj2WYuGY68CzCPMp7TtiG00WgHH8MAq66FHLG0kAD0Nex4UuAN3mubJFZHNITrkUgG1y+S3TkIaXnxRNgIH5450vIDsvqNA1/1IasTNlChKQtbofZ4BLHeiWiBagggdxSQsyGlzgqLDvrBBJInRJhnLpEcqAUJrmhUQlZQ0J5qYT4cAp7hBYlZBjxZJ54GveBBbYKf5SQFPGkOWDjXVuFVuWW9CF+pNTLNtvFfxwNVDhPPBmshHy1VTLe7Upgiyd33RVPA0Juk2AWAneAy8DkYhvTSz5MBHYDW4mnY1sVpWK5RMw7J9NO4sM2sakD2BOlN4LLW5vEtorNCOBbwC6TXuiSMhXCN+UkxWefssns7jnZrm4yrssMiss5ZZMJkEQKQOhY7wmKy4aAL9iUIyn0D9XKidxM8ZkL1HQnaD5bds9dMfaEY02lHLMvSVzYG9Wypvvwc+aoqON3R/kXa5q4XR5ifo/LGu+CdZbDXdZXuHav5UFtEsgrZB6VSQova8kAeBtWnT2iy/4u7jNnnbHATGC+HJC6Omd0SCrO6yJTE5JTvBLiuzXI0TlY954l6zVLPjxolBfWI6Rld80Ezs7mTeeKXgbLImJEStzqMSH/rw0R8QMYT8I4JTmXjMSTL8jHBL2UNH8BR3ytEk4rkMsAAAAASUVORK5CYII="
    }