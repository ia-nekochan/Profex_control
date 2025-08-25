#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import asyncio
import base64
import os
import sys
import tempfile
from typing import Any, Callable

from PySide6.QtCore import QSize, QThread, Signal
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QStatusBar, QSystemTrayIcon, QVBoxLayout, QWidget

#---------------------------------------------------------------------------

class Launcher(QApplication):
    """Головний клас програми, який відповідає за запуск та управління інтерфейсом."""

    def __init__(self, temp_dir, manager_folders): 
        super().__init__(sys.argv)

        self.setApplicationName("Launcher")
        self.setOrganizationName("sdkvduen")
        self.setApplicationVersion("1.0.0")
    
        self.executor = NewExecutor

        self.config = None
        self.modules = None
        self.temp_dir = temp_dir
        self.folers = manager_folders

        self.loadUI()

    def loadUI(self):
        """Завантажує інтерфейс користувача."""
        
        self.main_window = MainWindow()
        self.tray_icon = Tray(self.main_window)
        self.control_panel = ControlPanel()
        self.status_bar = StatusBar()     

    def run(self) -> None:
        """Запускає головне вікно програми."""
        
        self.main_window.show()
        
        self.main_window.setStatusBar(self.status_bar)
        self.main_window.layout.addLayout(self.control_panel)
               
        self.main_window.layout.addLayout(self.main_window.module_layout)
    
    def add_layout(self, layout: object, size: int = 0):
        """Додає розкладку до головного вікна."""

        self.main_window.module_layout.addLayout(layout, size)

    def add_widget(self, widget: object, size: int = 0):
        """Додає віджет до головного вікна."""

        self.main_window.module_layout.addWidget(widget, size)

    def show_massage(self, title: str, text: str):
        """Показує повідомлення користувачу."""

        self.main_window.show_message(title, text)

    def show_error(self, title: str, text: str):
        """Показує повідомлення про помилку."""

        self.main_window.show_message(title, text, True)
    
    def show_status_error(self, text):
        """Показує статусний рядок з помилкою."""

        self.status_bar.show(text, True)

    def show_status(self, text):
        """Показує статусний рядок."""

        self.status_bar.show(text)

    def status_hide(self):
        """Приховує статусний рядок."""

        self.status_bar.hide()
    
    def show_label_up(self, text):
        """Показує текстове повідомлення вгорі панелі керування."""

        self.control_panel.up_text_label.setText(text)
        self.control_panel.up_text_label.show()

    def show_notification(self, title: str, message: str):
        """Показує сповіщення в системному лотку."""

        self.tray_icon.show_notification(title, message, "info")

    def show_error_notification(self, title: str, message: str):
        """Показує сповіщення про помилку в системному лотку."""

        self.tray_icon.show_notification(title, message, "error")

    def show_warn_notification(self, title: str, message: str):
        """Показує попереджувальне сповіщення в системному лотку."""

        self.tray_icon.show_notification(title, message, "warn") 

    @staticmethod
    def create_button(tooltip: str, image: QIcon) -> QPushButton:
        """Створює кнопку по шаблону"""

        button = QPushButton()
        button.setToolTip(tooltip)

        button.icon = image
        button.setIcon(button.icon)
        button.setIconSize(QSize(30, 30))
        button.setFixedSize(QSize(30, 30))   
        button.setStyleSheet("QPushButton { border: none; }")

        return button

    @staticmethod
    def load_icon_from_base64(base64_image: str) -> QIcon:
        """Завантажує іконку з base64 рядка."""

        img_data = base64.b64decode(base64_image)
        pixmap = QPixmap()
        pixmap.loadFromData(img_data)

        return QIcon(pixmap)

#---------------------------------------------------------------------------
#                           Элементи інтерфейсу
#---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    """Головне вікно програми."""

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Launcher")
        self.setGeometry(350, 200, 1100, 700)
        
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        
        self.layout = QVBoxLayout(self.central_widget)
        self.module_layout = QHBoxLayout()               

    def show_message(self, title: str, text: str, error: bool = False):
        """Показує повідомлення користувачу."""

        if error:
            QMessageBox.warning(self, title, text, QMessageBox.Ok)
        else:
            QMessageBox.information(self, title, text, QMessageBox.Ok)
    
    def closeEvent(self, event):
        """Обробляє подію закриття вікна."""

        event.ignore()
        self.hide()

#---------------------------------------------------------------------------

class Tray(QSystemTrayIcon):
    """Клас для системного лотка."""

    def __init__(self, parent: MainWindow):
        super().__init__(parent)
        
        self.setToolTip("Launcher")        
        self.activated.connect(self.on_activated)

    def on_activated(self, reason: QSystemTrayIcon.ActivationReason):
        """Обробляє подію активації системного лотку."""
        
        if reason == QSystemTrayIcon.Trigger:
            if self.parent().isVisible():
                self.parent().hide()

            else:
                self.parent().showNormal()

    def show_notification(self, title: str, message: str, error: str):
        """Показує сповіщення в системному лотку."""
        
        if error == "error":
            notification = QSystemTrayIcon.MessageIcon.Critical

        elif error == "info":
            notification = QSystemTrayIcon.MessageIcon.Information
        
        elif error == "warn":
            notification = QSystemTrayIcon.MessageIcon.Warning 

        self.showMessage(title, message, notification, 5000)       

#---------------------------------------------------------------------------

class ControlPanel(QVBoxLayout):
    """Клас для управління панеллю керування."""

    def __init__(self):
        super().__init__()
        
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(5)      
        
        self.up_layout = QHBoxLayout()
        self.down_layout = QHBoxLayout()        
        
        self.up_text_label = QLabel()
        self.up_layout.addWidget(self.up_text_label)        
        self.up_text_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.up_text_label.hide()

        self.addLayout(self.up_layout)
        self.addLayout(self.down_layout)

#---------------------------------------------------------------------------

class StatusBar(QStatusBar):
    """Клас для статусного рядка."""

    def __init__(self):
        super().__init__()
        
        self.label = QLabel()
        self.label.setContentsMargins(10, -3, 0, 5)
        self.addWidget(self.label)       

    def show(self, text: str, error: bool = False):
        """Показує статусний рядок з текстом."""
        
        self.label.show()
        self.label.setStyleSheet("color: red;" if error else "color: black;")
        self.label.setText(text)              
        
        super().show()

    def hide(self):
        self.label.hide()

#---------------------------------------------------------------------------

class Thread(QThread):
    """Клас для запуску задач в окремому потоці."""

    done = Signal(Any)
    error = Signal(Any)
    status = Signal(Any)

    def __init__(self, func: Callable, **kwargs):
        super().__init__()

        self.func = func
        self.kwargs = kwargs

        self.queue: dict[str, Any] = {}

    def run(self) -> None:
        """Запускає функцію в окремому потоці."""
        
        try:
            asyncio.run(self.func(self, **self.kwargs))
            self.done.emit(self.queue)        

        except Exception as e:
            self.error.emit(str(e))

    def connect_slots(self, slot_status: Callable = None, slot_done: Callable = None, slot_error: Callable = None):
        """Підключає слоти до сигналів."""

        if slot_status:
            self.status.connect(slot_status)
            
        if slot_done:
            self.done.connect(slot_done)
            
        if slot_error:
            self.error.connect(slot_error)

#---------------------------------------------------------------------------

class NewExecutor:
    """Клас для створення та запуску нових потоків."""

    @staticmethod
    def create(func: Callable, 
               done: Callable = None, 
               error: Callable = None, 
               status: Callable = None, 
               **kwargs):
        """Створює новий потік для виконання функції."""

        thread =  Thread(func, **kwargs)
        thread.connect_slots(status, done, error)
        thread.start()

        return thread

#---------------------------------------------------------------------------

class ManagerFolders:
    """Клас для управління папками."""

    def __init__(self, modules_foler_name="modules", resoursce_foler_name="resources", packages_dir_nam="packages"):
        self.base_dir = self.get_base_dir()

        self.module_dir = os.path.join(self.base_dir, modules_foler_name)
        self.resoursce_dir = os.path.join(self.base_dir, resoursce_foler_name)
        self.package_dir = os.path.join(self.base_dir, packages_dir_nam)

    def get_base_dir(self):
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        
        return base_dir
    
    def get_parent_path(self, path, steps_back=1): 
        """Повертає шлях до батьківської теки."""

        result = path
        for _ in range(steps_back):
            result = os.path.dirname(result)
        return result

    def append_dirs_on_sys(self):
        """Додає директорії до sys.path."""

        sys.path.insert(0, self.base_dir)
        sys.path.insert(0, self.module_dir)
        sys.path.insert(0, self.resoursce_dir)
        sys.path.insert(0, self.package_dir)

        for name in os.listdir(self.resoursce_dir):
            full_path = os.path.join(self.resoursce_dir, name)
            if os.path.isdir(full_path):
                sys.path.insert(0, full_path)

#---------------------------------------------------------------------------
#   Налаштовуємо шляхи до ресурсів
#---------------------------------------------------------------------------

manager_folders = ManagerFolders()
manager_folders.append_dirs_on_sys()

#---------------------------------------------------------------------------

from config import Config
import modules as modules 

#---------------------------------------------------------------------------

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp_dir:          

        manager_modules = modules.Manager(manager_folders.base_dir)
        manager_modules.searh_modules()
        
        default = {
            "Оновлення": {"ip": "127.0.0.1", "port": 8080}
            }

        with Config(manager_folders.base_dir) as config:
            config.modify(default)

            app = Launcher(temp_dir, manager_folders)
            
            app.config = lambda: Config(manager_folders.base_dir)
            app.modules = manager_modules
            app.folders = manager_folders            

            updater = modules.Updater(
                manager_folders.module_dir,
                manager_folders.resoursce_dir, 
                manager_folders.package_dir,
                "launcher",
                config["Оновлення"]["ip"],
                config["Оновлення"]["port"]                
            )

        manager_modules.add_module("Оновлення", updater)                        
        manager_modules.load_modules(app, manager_folders.resoursce_dir)        
        for module_name, error in manager_modules.errors.items():
            app.show_error(f"Помилка модуля {module_name}", error)

        app.run()
        sys.exit(app.exec())