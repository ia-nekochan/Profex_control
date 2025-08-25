#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "screenshot"
priority = 4

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import os

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QGraphicsPixmapItem, QGraphicsScene, QGraphicsView, QSizePolicy, QWidget, QPushButton, QVBoxLayout

import base64

from text_area import Log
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
    """Ініціалізує модуль Profex."""
    
    global main_app, profex_module, ui, slots

    main_app = app
    profex_module = app.modules.get("Profex")

    ui = UI()
    ui.create_ui_elements()
    ui.append_ui_elements()

    slots = Slots()
    slots.connect_func()
    slots.modify_device_list_slot()
    slots.modify_button_refresh_slot()

#---------------------------------------------------------------------------

class UI:
    """Клас для створення та управління елементами інтерфейсу."""

    def create_ui_elements(self):
        """Створює елементи інтерфейсу."""

        self.screenshot_area = ScreenshotArea()

    def append_ui_elements(self):
        """Додає елементи інтерфейсу до головного вікна."""

        main_app.add_widget(self.screenshot_area, 1)

#---------------------------------------------------------------------------

class Slots:
    """Клас для зберігання слотів модуля."""

    def __init__(self):
        self.screenshot_area = ui.screenshot_area
        self.list_device = profex_module.ui.list_device
        self.button_refresh = main_app.modules["text_area"].ui.button_refresh

    def connect_func(self):
        """Підключає слоти до відповідних сигналів."""

        self.screenshot_area.button.clicked.connect(self.on_update_screenshot)
    
    def modify_device_list_slot(self):
        """Модифікує слот для обробки вибору пристрою в списку."""

        self.device_list_slot = OnDeviceSelectedWrapper()

        self.list_device.itemClicked.disconnect()
        self.list_device.itemClicked.connect(self.device_list_slot.on_device_selected)
    
    def modify_button_refresh_slot(self):
        """Модифікує кнопку оновлення текстової області."""

        self.button_refresh_slot = TextAreaRefreshWrapper()

        self.button_refresh.clicked.disconnect()
        self.button_refresh.clicked.connect(self.button_refresh_slot.refresh_text_area)

    #---------------------------------------------------------------------------
    #                          Слоти налаштування
    #---------------------------------------------------------------------------

    def on_update_screenshot(self):
        """Обробляє подію натискання кнопки оновлення зображення."""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            self.screenshot_area.set_screenshot(queue.get("screenshot", ""))
            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        main_app.show_status(f"Завантаження зображення екрану для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path=f"info/screenshot")

#---------------------------------------------------------------------------

class OnDeviceSelectedWrapper():
    """Обгортка для обробки вибору пристрою в списку."""

    def __init__(self):
        self.screenshot_area = ui.screenshot_area
        self.text_area = profex_module.ui.text_area
        self.rebootes_button = main_app.modules["text_area"].ui.rebootes_button
        self.chequelog_tab = profex_module.ui.chequelog_tab
    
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

            main_app.status_hide()

        if not device:
            return
        
        main_app.show_status(f"Завантаження інформації для: {device.name} - {device.ip}...")
        main_app.show_label_up(f"Пристрій: {device.name} - ({device.ip})")

        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path="info/info/selected_info/log;log_list;screenshot")

#---------------------------------------------------------------------------

class TextAreaRefreshWrapper():
    """Обгортка для оновлення текстової області."""

    def __init__(self):
        self.screenshot_area = ui.screenshot_area        
        self.old_method_refresh_text_area = main_app.modules["text_area"].slots.refresh_text_area
    
    def refresh_text_area(self):
        slots.on_update_screenshot()
        self.old_method_refresh_text_area()
        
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
#                           Елементи інтерфейсу
#---------------------------------------------------------------------------

class ScreenshotArea(QWidget):
    """Віджет для відображення знімка екрана."""

    def __init__(self):
        super().__init__()

        self.image = None
        self.temp_dir: str = main_app.temp_dir
        self.filepath: str = os.path.join(self.temp_dir, "cntlM_screen.jpeg")

        self.scene = QGraphicsScene()
        self.view = OpenGraphicsView(self.scene, self.open_image)

        self.view.setToolTip("Двічі клацніть для відкриття зображення")                
        self.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.MinimumExpanding)

        self.button = QPushButton("Оновити зображення")
        self.button.setToolTip("Оновити зображення екрану")

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(5)
        
        self.layout.addWidget(self.view)        
        self.layout.addWidget(self.button)       
        
        self.setLayout(self.layout)    

    def set_screenshot(self, image_base64: str):
        """Встановлює знімок екрана з base64 кодування."""

        image_data = base64.b64decode(image_base64)
        self.image = QImage.fromData(image_data)
        view_width = self.view.width()
        view_height = self.view.height()

        scaled_image = self.image.scaled(view_width, view_height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        pixmap = QPixmap.fromImage(scaled_image)
        pixmap_item = QGraphicsPixmapItem(pixmap)

        self.scene.clear()
        self.scene.addItem(pixmap_item)

    def open_image(self): 
        """Відкриває знімок екрана в зовнішньому переглядачі."""

        self.image.save(self.filepath, "JPEG")

        os.startfile(self.filepath)

class OpenGraphicsView(QGraphicsView):
    """Віджет для перегляду знімків екрана з можливістю відкриття зображення."""

    def __init__(self, parent, open_image_callback):
        super().__init__(parent)

        self._open_image_callback = open_image_callback

    def mouseDoubleClickEvent(self, event):
        """Обробляє подію подвійного клацання миші."""

        if self._open_image_callback:
            self._open_image_callback()

        super().mouseDoubleClickEvent(event)