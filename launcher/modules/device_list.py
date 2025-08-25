#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "device_list"
priority = 6

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import session as Session
from text_area import Log
from PySide6.QtWidgets import QMenu, QDialog
from PySide6.QtGui import QAction
from Profex import DeviceFabric

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_app = None
profex_module = None

slots = None

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(app):
    """Ініціалізує модуль device_list."""
    
    global main_app, profex_module, slots

    main_app = app
    profex_module = app.modules.get("Profex")

    slots = Slots()    
    slots.list_device.context_menu = DeviceListContextMenu()
    slots.connect_func()

#---------------------------------------------------------------------------

class Slots:
    """Клас для зберігання слотів модуля."""
    def __init__(self):
        """Ініціалізує слоти модуля."""
        
        self.list_device = profex_module.ui.list_device
        self.text_area = profex_module.ui.text_area
        self.chequelog_tab = profex_module.ui.chequelog_tab

        self.list_device.device_edit = False

        self.rebootes_button = main_app.modules["text_area"].ui.rebootes_button

    def connect_func(self):
        """Підключає функції до слотів."""
        
        self.list_device.itemClicked.connect(self.on_device_selected)
        self.list_device.itemDoubleClicked.connect(self.on_device_doublecliced)
        self.list_device.itemChanged.connect(self.device_change)
        self.list_device.customContextMenuRequested.connect(self.list_device.context_menu.show)
        self.list_device.custom_drop_slot = lambda: self.device_change(True)

    #---------------------------------------------------------------------------
    #                          Слоти налаштування
    #---------------------------------------------------------------------------

    def on_device_selected(self, device):
        """Слот для обробки вибору пристрою в списку."""
        
        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            log = queue.get("log_content", "")
            self.text_area.insert_text(log.log_text)
            self.rebootes_button.show()
            self.rebootes_button.set_position_list(log.reboot_posishions)

            self.chequelog_tab.insert("Логи", queue.get("log_list"))
            self.chequelog_tab.insert("Чеки", log.cheque_list)

            main_app.status_hide()

        if not device:
            return
        
        main_app.show_status(f"Завантаження інформації для: {device.name} - {device.ip}...")
        main_app.show_label_up(f"Пристрій: {device.name} - ({device.ip})")

        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path="info/selected_info/log;log_list")
    
    #---------------------------------------------------------------------------

    def on_device_doublecliced(self):
        self.list_device.device_edit = True

    def device_change(self, ignor=False):
        if not self.list_device.device_edit and not ignor:
            return

        self.list_device.device_edit = False
        self.save_devices()

    def save_devices(self):
        default_port = main_app.modules["Profex"].default_port
        new_cash_config = self.list_device.get_device_list(default_port)       

        with main_app.config() as cfg:
            cfg["Каси"] = new_cash_config

        self.list_device._adjustSize() 
        
    #---------------------------------------------------------------------------

async def thread_process(thread, device: object, path: str, accses: str = "user") -> None:
    """Асинхронно виконує завдання в потоці"""

    session = await Session.SFactory.connect(device.ip, device.port, path, accses)          
    response = await session.recive()
            
    if "log_content" in response.keys():
        log = Log(response.get("log_content", ""))            
        response["log_content"] = log

    thread.queue.update(response) 

#---------------------------------------------------------------------------

class DeviceListContextMenu(QMenu):
    def __init__(self):
        super().__init__()

        self.add_icon = main_app.load_icon_from_base64(images_base64.get("add"))
        self.edit_icon = main_app.load_icon_from_base64(images_base64.get("edit"))
        self.delete_icon = main_app.load_icon_from_base64(images_base64.get("delete"))

    def show(self, position):
        self.clear()

        device = slots.list_device.itemAt(position)

        if device:
            delete_action = QAction("Видалити", slots.list_device)
            delete_action.setIcon(self.delete_icon)
            delete_action.triggered.connect(lambda: self.del_device_context_menu(device))
            self.addAction(delete_action)


            change_ip_action = QAction("Змінити IP", slots.list_device)
            change_ip_action.setIcon(self.edit_icon)
            change_ip_action.triggered.connect(lambda: self.change_ip_device_context_menu(device))
            self.addAction(change_ip_action)

        else:
            add_device_action = QAction("Додати", slots.list_device)
            add_device_action.triggered.connect(self.add_device_context_menu)
            add_device_action.setIcon(self.add_icon)
            self.addAction(add_device_action)
        
        self.exec(slots.list_device.viewport().mapToGlobal(position))

    def del_device_context_menu(self, device):
        device.observe = False

        index = slots.list_device.row(device)
        slots.list_device.takeItem(index)

        slots.save_devices()

        devices_status_manager = main_app.modules["observer"].devices_status_manager
        devices_status_manager.remove_device(device)
   
    def change_ip_device_context_menu(self, device):
        dialog = profex_module.ParameterEditWindow("Новий IP", f"{device.ip}:{device.port}")
        if dialog.exec() == QDialog.Accepted:
            settings_line = dialog.get_value().split(":")  
            
            device.ip = settings_line[0]
            device.port = settings_line[1] if len(settings_line) > 1 else device.port

            device.set_status(device.status)
            
            slots.save_devices()

    def add_device_context_menu(self):
        default_port = main_app.modules["Profex"].default_port

        dialog = profex_module.ParameterEditWindow("Введіть IP", f"127.0.0.1:{default_port}")
        if dialog.exec() == QDialog.Accepted:
            settings_line = dialog.get_value().split(":")

            ip = settings_line[0]
            port = settings_line[1] if len(settings_line) > 1 else default_port

            device = DeviceFabric.create("Новий пристрій", ip, port)
            slots.list_device.addItem(device)

            slots.save_devices()

            devices_status_manager = main_app.modules["observer"].devices_status_manager
            devices_status_manager.add_device(device)



images_base64 = {
    "add": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAAB/UlEQVR4nO2aTUsCQRjHf6e0Q2FQ2i0/TChBkUezzxBF38LsUBRE1z5CJeU3kOicL3Xq5RLVOVOcWHiEkFXXdcbdWfrDHxZWd57fzuzsPM8s/Cu6WgByQAkoA3XgC2iJneOanHN+swkkCIliwDZQATqAGtPOf26Aglxr6poF9oE3H8EP8iuwB8SnBbEGPGkE6PcjkDUJ4HT9sUGAfl9Iz2tVCrifIoQS3wFJXRBp6W4VkJsSw0RakmlUBewnYNkvRDyg4aSGDDNfU/RZCIJXfT7xM8WqkDrjFcLpvobGhnvSdb1Hry/Nfc13UDeIAna99MarBSAvox78bc0NmgJRwNYwkIpFIOVh+UTHIpA2MO8GkjPQmEkQBay7gRxaCHLgBlK2EOTSDaRpIUjdDeTTQpB3N5CWj+BMSXn0d6RBPqMytBoWgtQiPf2WLAQpRnqJkrBs0fgzaNHo6NYikGuGqGARSD4qqe4MI7RnAcjOKIher9RDDNIcp+KY1XwHdbkLrDKmTkMQuOrzET4Uk8KxComrXh7wQVoM0bZCigmVNpgGe3EDWEGTkgENs6psNhnZDO1OCeLc9N57xvBQq/uZYv0qJqX9F40Az/LGDuQLiJhUxctSix03+LasYvOTTK265eQGG1LGvJJ8+uPPRzXO8YOkp0VJiua0R/EvwqFfI80Y7+tuRdkAAAAASUVORK5CYII=",
    "delete": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAACeUlEQVR4nO2az2oUQRDGf6dsPCgRNPFmbhHxpCe9KZIgRPQYkmdQQt4irgdFQbz6COqivkEQzya7ycn8YcXFszGSkoYSlnFme6amZ6Y35IMPFra7pr6pmp6q7oFTnFycBx4AbaADbAE/gUOl+72p/7V17BSRoAWsAB+BP4AUpJvzAVhWW7VjElgD9g3OZ3EPWFXbteAesBNQQJLbwEKVAlzon1coIMk3wJnQImaALzWKEOVnYDqUiFkNtzTEnvpQChd1GZWGuQNcsoqYbCidZESamZboVxE4Lwm+sCyxEinn84pw4etG4LBkcDvvS3MtAmfFw8d5orEXgaPi4a7vwV8xGL0JXAf6hrl9nXvLMHdplJBPBoPOEYerBcX0dY7DDcN1O6P6CUspPuxQXjGWOZLgEXAuTcjDEjn7HbimduaAg5xjr3jGioeLaUKeljCY9y6HiIQM8UmakE5Jo77IhIyEKN+mCekFMJx110NHQpSuoP0Pg0DG08RUIUKAH2lCDgNeIJlKIdNJhvirCSFzdQkZnJTU6o7hw75Zx/KbfCaKvDSlzPLbriASljFSgOtVlii+1SlkZBbThEyNWdH4O6toRDejx6WMf88ILBsM3tbGyNpYubl3QjdWrTFqdSfwYDUCR8XDRz4R/6ISwzapZLBXZMdxIQKHJYXHwF0K4mUEjkuCzzCgpRvHEgk38jzgWbgQ0bHCDCUxG7ANtrALXCYQphtKsw09bKrkMPS4JhGvqz57n6841bYsS6wVLd3a3w0o4Ju+sRv5AmJCi7eO7sUWdf5Iq9ilMktraLje4L5uY77Tfnow9FGN+/1V29N1bYrOBvfiFMSBv49GF6BdKh2TAAAAAElFTkSuQmCC",
    "edit": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAABo0lEQVR4nO3YQUrDQBTG8X/rRty48ABuBEXBGyiooLfQteAJPIfaVtvuBb2BoohrEa9QpRREXCjjRp4ERhhi0jRtzLyBPPggnaQhvz4ySQeqKrXmgS4wAL6AR+AAmCKgWgNeAUnIBVAngNoAPuxF3wDLwCywC7zb8X2U1ybw6fz6PWDB2b9nxx8IBNECrhMwc3YsOk49ogHUgJkEzKr9/EIgiN+KY27tdpuAEEmYKG92alaJaKYgsOMt595YTzroPmWuLjPNDETDQUT4PzWtAHE25OEWIY4cxFZaa31D2kUgfEMKQ/iEZCGO8yB8QQpH+ICcjjjFfqfNThognRE7IYDJgygTkgchWiF5EaIRMg5CtEHGRYgmSBbiJOP7RgNkUoRogBSBEN+QohDiE9ItECG+IOdDEHX7biUhQAbASsY/O9WQnrMg0AeWYp3oTHBuUybkwq5uXMU6M0knxAfkMGGppm/vGQkJsu2cx+2MhAZZBHZsZy6B51Ah8o8xFQRdMRUEXTEVBF0xFQRdMRUEXTEVhMAhNeBJwYVLLHd5IVWhpH4AVgJK/nwRZxwAAAAASUVORK5CYII="
}