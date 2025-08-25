#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "Profex"
priority = 9

resources = ["cryptography"]

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import os
import subprocess
import sys

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QTextCharFormat, QColor, QFont, QFontMetrics, QIcon, QPainter, QPixmap, QTextCursor, QTextDocument
from PySide6.QtWidgets import QTabWidget, QMenu, QApplication, QDialog, QGridLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,  QPlainTextEdit, QTextEdit, QSizePolicy, QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QCheckBox

from websockets import connect
import session



def install():
    """Встановлює модуль."""

    if getattr(sys, 'frozen', True):
        try:
            __import__("cryptography")
        except ImportError:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', "cryptography"])    

install()

from cryptography.fernet import Fernet

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_app = None

ui = None

key_default = b'8gGD0x1gP0mLA2SOmH4FO8QsQ3A5AXRlB71XZBKnqjA='
key = None

default_port = None

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(app):
    """Ініціалізує модуль Profex."""

    global main_app, ui, slots
    
    main_app = app

    ui = UI()
    ui.create_ui_elements()
    ui.append_ui_elements()
    ui.modify_main_ui()

    modify_config()

    CryptoSFactory.old_factory = session.SFactory
    session.SFactory = CryptoSFactory
    CryptoSession.cipher = Fernet(key)

    session.SessionReviceveredError = ServerError

#---------------------------------------------------------------------------

def modify_config():
    """Модифікує конфігураційний файл."""
    
    default = {
        "Основні": {"port_device_default": 8080, "key": "(Необов'язково)"},
        "Мережа": {"ip": "127.0.0.1", "port": 8080},
        "Каси": {"local": "127.0.0.1"}
    }

    with main_app.config() as cfg:
        cfg.modify(default) 
        cfg.check_dict(default)

        global key, default_port
        key = key_default if cfg["Основні"]["key"] == "(Необов'язково)" else cfg["Основні"]["key"]
        default_port = cfg["Основні"]["port_device_default"]

        ui.list_device.add_devices(get_cashiers_info(cfg))

#---------------------------------------------------------------------------

def get_cashiers_info(cfg):
    """Отримує інформацію про каси з конфігураційного файлу."""

    cashier_info = {}
    default_port = cfg["Основні"]["port_device_default"]
        
    for cashier_name, adress in cfg["Каси"].items():
        try:
            if ":" in adress:
                host, port = adress.split(":")
                port = int(port.strip())
            else:
                host = adress
                port = default_port

            cashier_info[cashier_name] = (host, port)

        except:
            continue
        
    return cashier_info

#---------------------------------------------------------------------------
#   Модифікації основних класів
#---------------------------------------------------------------------------

class CryptoSession(session.Session):
    """Модифікована сесія для шифрування даних."""
  
    cipher = None

    async def send_crypto_data(self, data):
        """Відправляє й шифрує дані по необхідності"""

        if self.websocket and self.open:
            try:
                crypto_data = self.cipher.encrypt(data.encode())
                await self.websocket.send(crypto_data)

            except Exception as e:
                raise Exception(f"Помилка відправки шифрованих даних: {e}")

        else:
            raise Exception("Сесія не активна або вебсокет не підключено.")

    async def recive_crypto_data(self, decrypt=False):
        """Отримує й дешифрує дані по необхідності"""

        if self.websocket and self.open:
            try:
                crypto_data = await self.websocket.recv()
                if decrypt:
                    return self.cipher.decrypt(crypto_data).decode()

                else:
                    return crypto_data

            except Exception as e:
                raise Exception(f"Помилка отримання шифрованих даних: {e}")

        else:
            raise Exception("Сесія не активна або вебсокет не підключено.")

class CryptoSFactory(session.SFactory):
    """Модифікована фабрика сесій для шифрування даних."""

    @staticmethod
    async def connect(ip: str, port: int, path: str, accses: str = "user"):
        try:
            websocket = await connect(f"ws://{ip}:{port}/{accses}/{path}")

        except Exception as e:
            raise ConnectionError(f"Помилка підключення: {e}")
        
        return CryptoSession(websocket) 
           
#---------------------------------------------------------------------------

class UI():
    """Клас для створення та управління елементами інтерфейсу."""

    def create_ui_elements(self):
        self.list_device = ListWidgetDevice()       
        self.text_area = TextAreaDevice()
        
        self.log_list = LogListWidget()
        self.cheque_list = ChequeListWidget()
        self.chequelog_tab = ChekueLogTab(self.log_list, self.cheque_list)
    
    def append_ui_elements(self):
        main_app.add_widget(self.list_device)
        main_app.add_widget(self.text_area, 5)
        main_app.add_widget(self.chequelog_tab)
    
    def modify_main_ui(self):
        main_app.tray_icon.setIcon(main_app.load_icon_from_base64(images_base64.get("tray")))
        self.tray_menu = TrayContextMenu()
        main_app.tray_icon.setContextMenu(self.tray_menu)
        main_app.tray_icon.messageClicked.connect(main_app.tray_icon.show)
        main_app.tray_icon.show()

        main_app.main_window.setWindowTitle(f"{name} - {main_app.main_window.windowTitle()}")
        main_app.main_window.setWindowIcon(main_app.load_icon_from_base64(images_base64.get("tray")))

#---------------------------------------------------------------------------
#                           Елементи інтерфейсу
#---------------------------------------------------------------------------

class Device(QListWidgetItem):
    """Елемент списку пристроїв."""

    def __init__(self, name: str, ip: str, port: int) -> None:
        super().__init__(name)
        
        self.name: str = name
        self.ip: str = ip
        self.port = port        

        self.setFlags(self.flags() | Qt.ItemIsEditable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)

        self.icons: dict[str, QIcon] = {}          

    def parent_adjust_size(self) -> None:
        """Автоматично налаштовує ширину елемента."""
        parent = self.listWidget()
        if parent:
            parent._adjustSize() 

    def remove_icon(self, icon_name: str):
        """Видаляє іконку з елемента."""

        if icon_name in self.icons:
            self.icons.pop(icon_name, None)
            self.update_icons()

    def add_icon(self, icon_name: str, icon: QIcon):
        """Додає іконку до елемента."""

        self.icons[icon_name] = icon
        self.update_icons()

    def update_icons(self, size=QSize(16, 16)):
        """Оновлює іконки елемента. Иконки рисуются в один ряд, центрируются по высоте."""
        icons = list(self.icons.values())
        count = len(icons)
        if count == 0:
            self.setIcon(QIcon())
            self.parent_adjust_size()
            return

        combined_pixmap = QPixmap(size.width() * count, size.height())
        combined_pixmap.fill(Qt.transparent)

        painter = QPainter(combined_pixmap)

        for index, icon in enumerate(icons):
            pixmap = icon.pixmap(size)
            x = index * size.width()
            y = (size.height() - pixmap.height()) // 2
            painter.drawPixmap(x, y, pixmap)

        painter.end()

        self.setIcon(QIcon(combined_pixmap)) 
        self.parent_adjust_size()

    def set_status(self, status):    
        """Встановлює статус пристрою."""
        self.setToolTip(f"IP: {self.ip}\nСтатус: {status}")

    def set_color(self, color: QColor):
        """Встановлює колір фону елемента."""
        self.setBackground(color)    

class DeviceFabric:
    """Фабрика для створення пристроїв."""

    @staticmethod
    def create(name: str, ip: str, port: int):
        return Device(name, ip, port)

#---------------------------------------------------------------------------

class ListWidgetDevice(QListWidget):
    """Список пристроїв для контролю."""

    def __init__(self, max_icons=4):
        super().__init__()
        
        self.setSelectionMode(QListWidget.ExtendedSelection)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDefaultDropAction(Qt.MoveAction)   
        self.setIconSize(QSize(16 * max_icons, 16))
        self.max_icons = max_icons
        
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        
        self.custom_drop_slot = lambda: None
    
    def dropEvent(self, event):
        super().dropEvent(event)
        
        self.custom_drop_slot()

    def add_devices(self, cashier_info: dict[str, tuple[str, int]]):
        """Додає пристрої до списку."""

        self.clear()

        for name, (ip, port) in cashier_info.items():
            device = DeviceFabric.create(name, ip, port)
            self.addItem(device)

        self._adjustSize()

    def get_current_device(self) -> Device: 
        """Повертає поточний обраний пристрій."""

        item = self.currentItem()
        if not item or not item.isSelected():
            main_app.show_error("Помилка вибору", "Не обран пристрій!")
            return None
        
        return item

    def get_device_list(self, default_port):
        """Повертає список пристроїв у форматі {назва: ip:port}."""

        device_list = {}

        for i in range(self.count()):
            item = self.item(i)
            item.name = item.text()

            if item.port == default_port:
                port = ""
            else:
                port = f":{item.port}"

            ip = f"{item.ip}{port}"

            device_list.update({item.name: ip})

        return device_list

    def _adjustSize(self) -> None:
        """Автоматично налаштовує ширину елемента."""

        maxWidth = 0         
        maxOffsets = 0
        icon_size = self.iconSize().width() / self.max_icons

        for i in range(self.count()):            
            item = self.item(i)
            text = item.text()
            icons = len(item.icons.values()) * icon_size

            fm = QFontMetrics(item.font())
            width = fm.horizontalAdvance(text)
            maxWidth = max(maxWidth, width)            
            maxOffsets = max(maxOffsets, icons)

        self.setMaximumWidth(maxWidth + 25 * maxOffsets)
    
    def list(self):
        """Повертає список пристроїв."""
        return [self.item(i) for i in range(self.count())]

#---------------------------------------------------------------------------

class TextAreaDevice(QPlainTextEdit):
    """Текстова область для виводу інформації про пристрій."""
    
    text_chunk_size: int = 1000000

    def __init__(self):
        super().__init__()
        self.temp_dir: str = main_app.temp_dir
        self.filepath: str = os.path.join(self.temp_dir, "cntlM_text.txt")
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setTabChangesFocus(True)
        self.setFont(QFont("Courier", 12))
        self.setPlaceholderText("Оберіть пристрій...")

        self.button_layout = QGridLayout(self)
        self.button_layout.setContentsMargins(0, 20, 20, 0)
        self.button_layout.setSpacing(15)
        self.button_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setLayout(self.button_layout)
        self.button_layout.setColumnStretch(0, 1)

        self._search_dialog = None
        self._search_flags = QTextDocument.FindFlags()
        self._search_text = ""
        self._search_results = []
        self._current_search_index = -1

    def keyPressEvent(self, event):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_F:
            self.show_search_dialog()
            return
        super().keyPressEvent(event)

    def show_search_dialog(self):
        if self._search_dialog is None:
            self._search_dialog = SearchDialog()
            self._search_dialog.find_next_btn.clicked.connect(self.find_next)
            self._search_dialog.find_prev_btn.clicked.connect(self.find_prev)
            self._search_dialog.highlight_all_btn.clicked.connect(self.highlight_all)

        selected_text = self.textCursor().selectedText()
        if selected_text:
            self._search_dialog.text_input.setText(selected_text)
            self._search_dialog.text_input.selectAll()
        else:
            self._search_dialog.text_input.clear()
        self._search_dialog.show()
        self._search_dialog.raise_()
        self._search_dialog.activateWindow()
        self._search_dialog.text_input.setFocus()

    def get_search_flags(self):
        flags = QTextDocument.FindFlags()
        if self._search_dialog.match_case.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        if self._search_dialog.whole_word.isChecked():
            flags |= QTextDocument.FindFlag.FindWholeWords
        return flags

    def find_next(self):
        self._search_text = self._search_dialog.text_input.text()
        if not self._search_text:
            return
        cursor = self.textCursor()
        flags = self.get_search_flags()
        found = self.document().find(self._search_text, cursor, flags)
        if not found.isNull():
            self.setTextCursor(found)
            self.ensureCursorVisible()
            self._current_search_index = self._get_match_index(found)
            self.highlight_all()
        else:
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            found = self.document().find(self._search_text, cursor, flags)
            if not found.isNull():
                self.setTextCursor(found)
                self.ensureCursorVisible()
                self._current_search_index = self._get_match_index(found)
                self.highlight_all()

    def find_prev(self):
        self._search_text = self._search_dialog.text_input.text()
        if not self._search_text:
            return
        cursor = self.textCursor()
        flags = self.get_search_flags() | QTextDocument.FindFlag.FindBackward
        found = self.document().find(self._search_text, cursor, flags)
        if not found.isNull():
            self.setTextCursor(found)
            self.ensureCursorVisible()
            self._current_search_index = self._get_match_index(found)
            self.highlight_all()
        else:
            cursor.movePosition(QTextCursor.MoveOperation.End)
            found = self.document().find(self._search_text, cursor, flags)
            if not found.isNull():
                self.setTextCursor(found)
                self.ensureCursorVisible()
                self._current_search_index = self._get_match_index(found)
                self.highlight_all()

    def highlight_all(self):
        """Подсвечивает все вхождения текста для поиска."""
        self._search_text = self._search_dialog.text_input.text()
        if not self._search_text:
            self.setExtraSelections([])
            return

        flags = self.get_search_flags()
        doc = self.document()
        cursor = QTextCursor(doc)
        selections = []
        self._search_results = []

        while True:
            cursor = doc.find(self._search_text, cursor, flags)
            if cursor.isNull():
                break
            self._search_results.append(QTextCursor(cursor))
            fmt = QTextCharFormat()
            fmt.setBackground(QColor("#ffe066"))
            sel = QTextEdit.ExtraSelection()
            sel.cursor = cursor
            sel.format = fmt
            selections.append(sel)

        if self._search_results:
            curr_idx = self._current_search_index
            if curr_idx < 0 or curr_idx >= len(self._search_results):
                curr_idx = 0
            fmt_active = QTextCharFormat()
            fmt_active.setBackground(QColor("#ffd700"))
            sel_active = QTextEdit.ExtraSelection()
            sel_active.cursor = self._search_results[curr_idx]
            sel_active.format = fmt_active
            selections.append(sel_active)
            self._current_search_index = curr_idx

        self.setExtraSelections(selections)

    def _get_match_index(self, cursor):
        for i, c in enumerate(self._search_results):
            if c.selectionStart() == cursor.selectionStart() and c.selectionEnd() == cursor.selectionEnd():
                return i
        return -1

    def insert_text(self, text: str):
        """Вставляє текст у текстову область з розбиттям на частини."""

        if not text:
            return

        self.clear()

        chunks = [text[i:i + self.text_chunk_size] for i in range(0, len(text), self.text_chunk_size)]
        for chunk in chunks:
            self.insertPlainText(chunk)
            QApplication.processEvents()

        self.moveCursor(QTextCursor.End) 
        self.horizontalScrollBar().setValue(0)

    def open_text_in_file(self):
        """Відкриває текст у зовнішньому редакторі."""

        text = self.toPlainText()
        if not text:
            return

        with open(self.filepath, "w", encoding="utf-8") as file:
            file.write(text)

        os.startfile(self.filepath)
    
    def add_button(self, button: QPushButton):
        """Додає кнопку до текстової області."""

        row = self.button_layout.count() + 1
        self.button_layout.addWidget(button, row, 1)

    def movePosition(self, line_number):
        """Перемещает курсор к указанной строке."""

        block = self.document().findBlockByNumber(line_number - 1)
        if block.isValid():
            cursor = QTextCursor(block)
            self.setTextCursor(cursor)
            self.setFocus()
            self.ensureCursorVisible()

#---------------------------------------------------------------------------

class ChekueLogTab(QTabWidget):
    def __init__(self, log_widget, cheque_widget):
        super().__init__()

        self.addTab(log_widget, "Логи")
        self.addTab(cheque_widget, "Чеки")

        self.setMaximumWidth(150)

        self.currentChanged.connect(self.on_selected_tab)

    def on_selected_tab(self, inx):
        tab = self.widget(inx)
        self.setMaximumWidth(tab.maximumWidth())
        
    def insert(self, area_name, list_obj: list[str]):
        """Додає логи до списку."""
        
        areas_inx = {
            "Логи": 0,
            "Чеки": 1
            }

        if area_name not in areas_inx:
            main_app.show_error("Помилка", f"Невідома область: {area_name}")
            return
      
        tab = self.widget(areas_inx[area_name])

        tab.list.clear()
        if not list_obj:
            return

        for obj in list_obj:
            item = QListWidgetItem(obj)
            if area_name == "Чеки":
                item.inx = list_obj[obj]
            tab.list.addItem(item)
        
        tab._adjustSize()
        self.on_selected_tab(areas_inx[area_name])

#---------------------------------------------------------------------------

class LogListWidget(QWidget):
    """Віджет для виводу логів."""

    def __init__(self):
        super().__init__()

        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.setMaximumWidth(150)
        self.layout.setSpacing(0)

        self.setLayout(self.layout)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Пошук по логам...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.filter_logs)
        self.layout.addWidget(self.search_input)

        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SingleSelection)
        self.list.setAlternatingRowColors(True)
        self.list.setToolTip("Подвійний клік для відкриття логу")
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.layout.addWidget(self.list)

    def filter_logs(self):
        """Фільтрує логи за текстом у полі пошуку."""

        if not self.list.count():
            return

        search_text = self.search_input.text().lower()
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setHidden(search_text not in item.text().lower())

    def _adjustSize(self):
        """Автоматично налаштовує ширину віджету."""

        maxWidth = 0
        fm = QFontMetrics(self.list.font())  

        for i in range(self.list.count()):
            item = self.list.item(i)
            text = item.text()

            width = fm.horizontalAdvance(text)
            maxWidth = max(maxWidth, width) 

        self.setMaximumWidth(maxWidth + 25)

#---------------------------------------------------------------------------

class ChequeListWidget(QWidget):
    """Віджет для виводу логів."""

    def __init__(self):
        super().__init__()

        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.setMaximumWidth(150)
        self.layout.setSpacing(0)

        self.setLayout(self.layout)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Пошук по чекам...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.filter_cheque)
        self.layout.addWidget(self.search_input)

        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SingleSelection)
        self.list.setAlternatingRowColors(True)
        self.list.setToolTip("Подвійний клік для переходу до чеку")
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.layout.addWidget(self.list)

    def filter_cheque(self):
        """Фільтрує логи за текстом у полі пошуку."""

        if not self.list.count():
            return

        search_text = self.search_input.text().lower()
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setHidden(search_text not in item.text().lower())

    def _adjustSize(self):
        """Автоматично налаштовує ширину віджету."""

        maxWidth = 0
        fm = QFontMetrics(self.list.font())  

        for i in range(self.list.count()):
            item = self.list.item(i)
            text = item.text()

            width = fm.horizontalAdvance(text)
            maxWidth = max(maxWidth, width) 

        self.setMaximumWidth(maxWidth + 25)

#---------------------------------------------------------------------------

def ask_password():
    """Запитує пароль у користувача."""

    asked_window = PasswordInputWindow()

    if not asked_window.exec() == QDialog.Accepted:
        return None

    password = asked_window.get_password()
    if not password:
        main_app.show_error("Помилка вводу", "Пароль не може бути порожнім!")        

    return password    

class PasswordInputWindow(QDialog):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Вхід в систему")
        self.setWindowIcon(main_app.load_icon_from_base64(images_base64.get("key")))
        self.setFixedSize(350, 180)

        self.close_eye_ico = main_app.load_icon_from_base64(images_base64.get("eye_close"))
        self.open_eye_ico = main_app.load_icon_from_base64(images_base64.get("eye_open"))

        self.setup_ui()
        self.center_to_parent(main_app.main_window)

    def setup_ui(self):
        """Налаштовує інтерфейс вікна введення паролю."""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        title = QLabel("Введіть пароль")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("Пароль")
        self.password_input.setFixedHeight(40)
        self.password_input.setClearButtonEnabled(True)

        self.toggle_action = QAction(self.close_eye_ico, "Показати/сховати пароль", self) 
        self.toggle_action.setCheckable(True)
        self.toggle_action.toggled.connect(self.toggle_password_visibility)
        self.password_input.addAction(self.toggle_action, QLineEdit.TrailingPosition)

        layout.addWidget(self.password_input)

        self.login_button = QPushButton("Увійти")
        self.login_button.setFixedHeight(40)
        self.login_button.clicked.connect(self.accept)
        layout.addWidget(self.login_button)

    def center_to_parent(self, parent):
        """Центрує вікно відносно батьківського вікна."""

        parent_geometry = parent.frameGeometry()
        parent_center = parent_geometry.center()
        child_geometry = self.frameGeometry()
        child_geometry.moveCenter(parent_center)
        self.move(child_geometry.topLeft())

    def toggle_password_visibility(self, checked):
        """Перемикає видимість паролю."""

        if checked:
            self.password_input.setEchoMode(QLineEdit.Normal)
            self.toggle_action.setIcon(self.open_eye_ico)
        else:
            self.password_input.setEchoMode(QLineEdit.Password)
            self.toggle_action.setIcon(self.close_eye_ico)

    def get_password(self):
        """Повертає введений пароль."""

        return self.password_input.text()

#---------------------------------------------------------------------------

class ParameterEditWindow(QDialog):
    def __init__(self, parameter_name: str, initial_value: str = ""):
        super().__init__()

        self.setWindowTitle(f"Вводу параметру: {parameter_name}")
        self.setFixedSize(350, 180)

        self.parameter_name = parameter_name

        self.setup_ui(initial_value)
        self.center_to_parent(main_app.main_window)

    def setup_ui(self, initial_value):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        title = QLabel(self.parameter_name)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        self.input_field = QLineEdit()
        self.input_field.setText(initial_value)
        self.input_field.setFixedHeight(40)
        layout.addWidget(self.input_field)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(20)

        self.save_button = QPushButton("Ок")
        self.save_button.clicked.connect(self.accept)
        buttons_layout.addWidget(self.save_button)

        self.cancel_button = QPushButton("Відміна")
        self.cancel_button.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_button)

        layout.addLayout(buttons_layout)

    def center_to_parent(self, parent):
        if parent is None:
            return
        parent_geometry = parent.frameGeometry()
        parent_center = parent_geometry.center()
        child_geometry = self.frameGeometry()
        child_geometry.moveCenter(parent_center)
        self.move(child_geometry.topLeft())

    def get_value(self):
        return self.input_field.text()

#---------------------------------------------------------------------------

class YesNoDialog(QDialog):
    def __init__(self, message="Ви впевнені?", title="Підтвердження"):
        super().__init__()

        self.setWindowTitle(title)
        self.setWindowIcon(main_app.load_icon_from_base64(images_base64.get("question")))
        self.setFixedSize(350, 200)

        self.setup_ui(message)
        self.center_to_parent(main_app.main_window)

    def setup_ui(self, message):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        title = QLabel(message)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(20)

        self.yes_button = QPushButton("Так")
        self.yes_button.setFixedHeight(25)
        self.yes_button.clicked.connect(self.accept)
        button_layout.addWidget(self.yes_button)

        self.no_button = QPushButton("Ні")
        self.no_button.setFixedHeight(25)
        self.no_button.clicked.connect(self.reject)
        button_layout.addWidget(self.no_button)

        layout.addLayout(button_layout)

    def center_to_parent(self, parent):
        parent_geometry = parent.frameGeometry()
        parent_center = parent_geometry.center()
        child_geometry = self.frameGeometry()
        child_geometry.moveCenter(parent_center)
        self.move(child_geometry.topLeft())

#---------------------------------------------------------------------------

class TrayContextMenu(QMenu):
    def __init__(self):
        super().__init__()

        self.exit_action = QAction("Вихід", main_app.tray_icon)
        self.exit_action.triggered.connect(main_app.quit)
        self.exit_action.setIcon(main_app.load_icon_from_base64(images_base64.get("exit")))
        self.addAction(self.exit_action)

#---------------------------------------------------------------------------

class SearchDialog(QDialog):
    def __init__(self):
        super().__init__(main_app.main_window)
        self.setWindowTitle("Пошук")
        self.setFixedSize(400, 130)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)

        self.setWindowIcon(main_app.load_icon_from_base64(images_base64.get("search")))

        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("Що шукати...")

        self.match_case = QCheckBox("Враховувати регістр")
        self.whole_word = QCheckBox("Тільки слово цілком")

        self.find_next_btn = QPushButton("Вперед")
        self.find_prev_btn = QPushButton("Назад")
        self.highlight_all_btn = QPushButton("Пошук")
        self.close_btn = QPushButton("Закрити")

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.find_next_btn)
        btn_layout.addWidget(self.find_prev_btn)
        btn_layout.addWidget(self.highlight_all_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.close_btn)

        options_layout = QHBoxLayout()
        options_layout.addWidget(self.match_case)
        options_layout.addWidget(self.whole_word)
        options_layout.addStretch()

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(QLabel("Текст для пошуку:"))
        main_layout.addWidget(self.text_input)
        main_layout.addLayout(options_layout)
        main_layout.addLayout(btn_layout)

        self.close_btn.clicked.connect(self.reject)

#---------------------------------------------------------------------------

class MultiInputWindow(QDialog):
    def __init__(self, fields, title):
        """
        :param field_names: Словарь названий и значений для полей ввода
        :param title: Заголовок окна
        :param parent: Родительское окно (опционально)
        """
        super().__init__()

        self.setWindowTitle(title)
        self.inputs = {}
        self.fields = fields
        self.setup_ui()        
        self.center_to_parent(main_app.main_window)

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        title_label = QLabel("Введіть дані")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title_label)

        for name, value in self.fields.items():
            row = QHBoxLayout()
            label = QLabel(name)
            if isinstance(value, bool): 
                b_value = "Так" if value else "Ні"
                input_edit = QLineEdit(b_value)    
            else:
                input_edit = QLineEdit(value)
            input_edit.setClearButtonEnabled(True)
            row.addWidget(label)
            row.addWidget(input_edit)
            layout.addLayout(row)
            self.inputs[name] = input_edit

        self.ok_button = QPushButton("Ок")
        self.ok_button.clicked.connect(self.accept)
        layout.addWidget(self.ok_button)

    def center_to_parent(self, parent):
        """Центрує вікно відносно батьківського."""
        parent_geometry = parent.frameGeometry()
        parent_center = parent_geometry.center()
        child_geometry = self.frameGeometry()
        child_geometry.moveCenter(parent_center)
        self.move(child_geometry.topLeft())

    def get_data(self):
        """
        :return: словарь {название_поля: значение}
        """
        return {name: edit.text() for name, edit in self.inputs.items()}

#---------------------------------------------------------------------------

class ServerError(Exception):
    def __init__(self, message):
        super().__init__(f"Помилка серверу: {message}")



images_base64 = {
    "key": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAACgklEQVR4nOWZu24TQRSGvwqQSEhDQgg0XGTs2KnMAwSJjoKLBCKvEy6ioKEy9zehACUEKA2EUFAEBCFGqZxEmGbQRgfJsmbWezmzOw6/NLJWO3t2vz1zLrOG4jUOLACPgXdAB/gjowO8lXM3ZW5wOg60gB3AJBw7wBPgLAHoILAIbKcAMAMj8tY9sVWKjgIvcwCYgfEamC4aogF8VYQwMtbFdiGaHgKxBTwFLgMV4LCMCnBFzm0NgTnmG+KQLAHbA+wCt4AjCexMyNxdh60l3zGz6LjxN6CZwV5TrrXZvIvHFGvLTmvATA67JxwwPeA0HtRyvLkNoJrTdtOxzB6hrDGgGxOgm0A95z1uW+xuy73VtJAgdeb1zIQjm91Q5Njrj0wBMM8sNh8qcuw1gKYAmKsWe280QX6lrNBZYSqO+FNTL0O7kSUBjFns/NYEydrdpoUZ9w3yJSNI2mVW8b20XP2VNsw1y7UrmiAPcoIkhXnuO/1eUgAxQ2BcBfG6JsgZJRATA2NrUbqyl1HbSH1SBDEWmPO+m8YIYlUZwgzAzDja+CjtngodwvTBrDnO3dGAmAI+eIYwMWNZY6tbNsS6xseHyMDHkiHqGp54bzH+E7hQgJeWfXoiCsaazJn3BNCTwD5QBERNjjUBulInVFKsJkQbOAlcBO4Dr4DPsgWI3vqm7PZa0naoVWxXTPTvIc4B3xNArJbxAToNxI+QISZjIBqjBNFWgihNUzF1YlbmzMpxksAmVE9U98Nyqv5PEKWqPSTF1kOPiX8afKDoT/u5UVlO/doXEMRAbIwSBBkhglQngyeC1Jz8NgQq+OwUp9ooxoRNLxJ6IiqeQWvSURhHxhN/AXPWkgHB6Bz5AAAAAElFTkSuQmCC",
    "eye_open": "iVBORw0KGgoAAAANSUhEUgAAADwAAAA8CAYAAAA6/NlyAAAACXBIWXMAAAsTAAALEwEAmpwYAAADW0lEQVR4nO2Zy0vUURTHPzqmQUpE2QOJVqW9dlFNtSgJa9cD2hVZi1Yp0WtXiQbtetA/oNUisYJa95AWWVA+KHpaUhnWtndiM3HgTIjg3N+9d36Og/cDB4aZ33zPOb/fvfd37rkQCAQCgUAgEChMlgP1wHngHvASGAJ+qcnnF8BdvUauXUaBsR44B7wD0o72FjgLJJmkTAf2Az0eSY5nT4B9QBmTgGJgl+fTjGofgQNAIp9D99kEJDrW+iZ6qJcDF4G/eUg2Y+L7AjAj7mRX6kprE1wKeAycADYC1RqoWI1+d1Lnqm3iz4EVcSW7F/hpmWg7sMTCh9yMDv1vVD8/gN25TLQIOG155/uB1R4+11ouhHKDWjRWLxJAm2WyUkTM9nUMzAE6LX23+qziCeCyQ7LTyB2lDkm3uSSdAC5ZOpIhWEnukdHyxjKWq0CJTTFxxdJBynPOmkhaLmSZJ10URfyMpXDmjsbNNYe4Wkyi9Q6iqYivHqmFG4GHwHc1+dwQsU6ucYxtz3iCG4A/DqJSVJioAnqzaPToNSa6HeL7DawbKzQL+OAgltYKKhtlhmRHJ2160qccY3yvOf6nw1EoraVhNhottA4atGo94mz3mbejzTR/H1lodUUoPX1irReRQU+RCkOQ3yy0vhq0KjxjHRSRT1Mt4cNTaEgfQmvfPg+RTYYgGybJotU7us6XsnDEUUg279koi9jc69HNQjaaHGMcAVaNFWt2FJNOhYkqQ9JRCw/XrmjzeDukO47lm8wtE6U6ZLt0IRN7oN+Znqyw1DHZ29m2i3MdV20pXOLmhkNcQ8ACk/Aay1dJ5ilLWybOlrDt9lByiLxlrdWzHxsHAzE2APotY5FN0BZbRzsdVu7OiPMxKqJ13zIGiXmHT2t2xCFpacD5UumYrMTsxTbLfnSmv5X0nLMDlj4lxu3kiKTD6p3Stox0KqIir57rln7SGlvOz5vmO7RMM9atm/davQHlajX6XZNHUSGt4XnERAlw3GEFj8NkCB+bqOPTaseqLFcm1dNi8sBmx1M/V3uqB/B5pRjYCtyK6cxYXjU31Yf3YVmuWQQc0YVk2CPJYZ0yorWQAmEmUAcc1WMP2SW9Br5or1gWvs/AK/2tVa+t0/8GAoFAIBAIBCgk/gH8z5j04TFfWQAAAABJRU5ErkJggg==",
    "eye_close": "iVBORw0KGgoAAAANSUhEUgAAADwAAAA8CAYAAAA6/NlyAAAACXBIWXMAAAsTAAALEwEAmpwYAAADjElEQVR4nO2bTUhUURTHf6YVpBVRVBBUFKWUfRBETpvS7GNRRDEggaFBy2pR0abIUgiCPpfRpqAgq1W0TYQK22i5qSiyBCvbhH2afThx4wzooPPePXfe8zUzBy6MDPd/z+/e+94959wRhttScshOAL+BWnIENiEt66HLgV9DgBPydw1ZbPERoLN+peN5aPIrnbUWz29vcmN71zgeWQuAXcB54B7QCfQA34F+4D3wDGgBLgD1wBL+M+hlwCngdUofm/YKOAfEiCj0OPnc4QA5WmsH9gATowJ9GngeAGhq6wbqZHLHFDoRcusMe6vXRAD6D3ARKI4q9EPgOLAOmAtMEmfLgPXyXbsC/KkkP5GAHgSuAystNEuBW9LXL/S3IGKDo8AWC+heYIPDeBVAlwW0maAmoABHKwQuiWi/BXQm8ukZQKvlFr8iPqusCGhOEQwbeoIC+qoGugi4OYrgWKx0V9DQlz0Ew4aOWb7IktAFfsSP+RQcALaFmFreVhxbTV6itZYzabvSZ+VM/gR8BR4B+33GyWUK4EFgd7ptM6AQNQCuwcljYI4PaE1y8gNYmyo0XYLzhKKdTOOgLbTXSjcofewGpiVFzIN9VymUkNCQDEHv89CqcvCzOSmy10HEtIUeTtpAt/kIPV18rUdKLi4iJT6A/UJ/9tCY7OhrjxF56yhinCBD0H0e/YszAXzQUWSxBbAX9AOPvvMdfT1gRMZLFUErUmkJnA76jEe/Sgc/n0jI/M9WSzSkETLJu8Y0EdnQa13bs3h5qlijUsxUKrRmG3u3KX08NJJYoRTLNeFbaQjQq5SwLekqnbOAdwpRU5YhYOgbCr/eADO9Bl8DfFGsckWA0NWK9NAwrPA7eLU86DYDdEmyHgR0r6UvxveNtoPvVLy5W6Usk2lom2b67tAOXqeEDmKl/ebnZqGcbLtcb9pu71jI0H1S6M+IxRQx96CUZcpCgH45UmDharMVJdNk65DkvUomoEQSgUWSTzdK5cSm2J9sZlKnEpAVAUfkWdG+VLyeQRtoczaHYqXKqMwv9Gaf0KH/YrBaeevn1UwxcWtUf100TrbhHbm3zYmVTto8yUxMwP7TAdas2n2pWRN16KSZN+cm4LBce5jU7gXwQUI/4+BHKaGaN/Q1ufUwIeEUvC2S0EFbJJ7psC0PTX6ls9fy25sc2d6jHVnl5ND2biAHLC7QOQGbtGH/XvgXXCYFlOoLyaQAAAAASUVORK5CYII=",
    "tray": "iVBORw0KGgoAAAANSUhEUgAAAGQAAABkCAYAAABw4pVUAAAACXBIWXMAAAsTAAALEwEAmpwYAAAGe0lEQVR4nO2dTWxVRRTH/+2r9CPxo7UBAkuJIKSoCXWPkVUl2CUmUDbYysbahBiWBBKCpn4swAXQuoStiqCNCF2oLUXUhFJsQ4q1JV2oJNQIsXXMJKfJy7O8d2feOfeeeW9+yUkaeO/OmTnvzj1zzpm5QCQSiUQikUgkEolEIpEIJ80FEnGkDsB6AC8B2AmgC0AfgKMATgI4B+AigCsAxgBMApgB8AeABwCMozyg787Qtcbo2heprZPU9tuky07SbR3pWlFsBXAAwBkAowDmACx5DKrJSJZI51Hqw5sA2hAYjWSEHxQMqBGSa9THBijH3u63FQyYSUnsNLgXClkF4BMFA2QykgEaAxU000PSVLlc1uDlPQbgawWDYZTIMID6LA1SzdOUKTJ9ZcJrCjpvlMqrWbi21eRNGUeZStslPqCg00a5dKdpkEpe9Bkmsav71MIhRoEcA/DOCnIIwDcK9LOypVqmq6kSOtaSC5q1nj1pGGRAyd1Rin0K9DyNFBhV0NH2BHquVhBZTuU5MpdxJ6cB1CTQ0xptPmNdZ6WNYRM2iwKK22veSfjZ/iL6NVDOYtyx/RsAbgn1KydpkPUCStvBeybPgztf5LPXEyaIWgC8DOBwiSl2AsDr5ASsBXBToH828yhGu4Ax7EAU8lbeZxYAfABgYxl62+++B+A+XdOmcves8Otd63F3lZJtEE5ASRvD8imAf8gQT4OPVgCdJXLl3EbpgCBdTEreLGKMzQB+BPA8soPTKKIZxT4GBW8VMYZlO4AmZM8GJre5V1LJowwK3qCHaAjcZejvEUkFP2a6ja1no52tTH21dV9inGNSckLaP/dgOz2/linmfrvIWQjyBZOShtxOTTQB+Ik8vHy3u1yxhhWDM4I6qbBUs43cbcNcjSLGNWZl7ZrAN4XcCWAQwPdUsDZDfw/S/9nP+PARcx9tLbEYnPGe+7RQc6GOcgxJvJ85SqO63oWtFB0wjGsuMX5jVPRdx7ZbPGvAhui7LnzI2M9fIcifjIo+69BuS5mBv3FHo2xi7OfvEORvJiVHHNqsY6qOHHJ0ta8z9fUvCFKOB7KUlzCyYfGk9DD+Wt9w9Lj6KSFWTpsPIci/HgpdoaDk6rzwvc1VJF0b3GU0yJyH91VDeh+n4gqfH6IIOQ9lLq0Qtxp3qBLvZDTGsuwqcxwOe7QpErur91Dk4ArXcSmNGRQwiN2aVg69Hm2K7B1pYgo9u5TrjwgYxC4e0zaISDrhCSaDZLXuMUzrAh+D2LGrCIPMCBjEVrekbZDHoXjKQkBTVr3mKas+A4MMZFzeaWu8Cjmo5aHu4/a6LAC1ub2t5KIXjsFljzZrNS0Mp2hR1Z6wBDSfRubS1VmHheEO+k47LWq7PPNBYgtDMCRvpikc4XI8RTejQfZ7FHTMl1l98jCE4KIN3LkEF4cY2vzKMbg4FkJwkTP8vjHl8HuzQ3ubQwm/cy7UbJmoC82ed8qXHicsvB9KgoozhbvgUbeboxD6XMIH+H6PcqOgUrjcRQ42VepDI7mvNlD4XV6Rw7f0b7vKKHLoDKnIYVhgQ8sL0EWOCvmCKAPiLJSzxWifUaW7huLqfPaEUijHVUr6eYFHkzSDGOJdcjaEYmtbyKyd3SEUW3NsR7CucwjU0tYJ1dsR+pge5HYzTNY0lZgq1zBNW70hbGkrtr8wDV4E8HPB9oMgt7SltelzOYbV6VH/W4xWKqZeJA8v+E2faWyLzpHbOZlXlG0jxM+VofcmMsRCgduN0LdFSx0csIYeortLBBGv0kNyR8I7p61ESej5PI9vg4AxxA8OkDpaY8LDoxmnFGuxo/T6HQKASyEeraHh8Jn5hKcB1TDU5ao/fEbD8UxLlFJN+3mn9nimMwo6ui+BnscV6HmqWo74G04wN/tUqgd5Mmmbgo4aOujy0CMOwjymQD9TZOGpPlFViTKCFNEwbRnlkupByras9BcFnTZKJfWjxrnjWpUmHcgIDWf4GmWSiqv7KOILXfA/dzzzVx81e1aEV5pcAvAUlLCqyqevUzRbqOMVobNvjWJvKrMHeFIayAe/qmDAjGDQsDvrF4D5sIX2pZ+mTswK5VOMkCySzqPUh540wyFpkaMs2ja63fdSZcYRACeosOwCxarGKHl1h14wfM9jUO/Rd6fpWmN07QvU1glqu5dSxx2k2zqF50IGwZN5r+62f0cikUgkEolEIpFIJBKJgIf/AAKicYBiaw9pAAAAAElFTkSuQmCC",
    "question": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAAC7klEQVR4nO2av2sUQRTHPyC4CWJIQBNB0PwDdlpFBEESBCWxkZg0grUYgpLGWr2LiJJAsLFIYSNYRE8NNmoVxMLKu/wAxdNCIjYiJJ5mZeAtDMfc3t7OzN4a8oUvHOzce/vdffPmzZuFHWxf9AAjwDRQAirAD2BTqH6X5ZoaMwx0kxMEwDiwCPwBwhap/vMcGBNbmaMTmAS+prj5RvwCTAAdWYk4Daw5FFDPVWDIpwD16u95FFDPeXnzTtEHvMtQRCh8C/S6EtEvrztsE1fkHqywX9Jo2GauAQfSiuhoUziFMWGWKkXP5eDmwzrOpEmxtk5/yWKnMt0t4IGs7LZ2B5OK6LRcJ9RqfSOm/DgOvLec/EESIZMWTmrAuYQP65WFnyvNHASWZYcKIR0nJa7n5QHt0a6pLPQzpZ9qs7cybjknVAUc4aphjErlex0llAtxQhYtDKvyPMIhCTPTuClt3HkLf88aiehJWYpHfCMZ5SBwLWbcQ83nCQt/NaDLJGTEwmjatWDY0tZZk5DbGYj4CxzTfBYt7RVNQkoZCJnV/KkM9s3S3oJJyIpnEZ/qYrrgwGbFJOS7RxFqYg5ovgYsE0soXDcJ2fQo5LrmR5UuHx3Z3chSyGtgl+bnkUPbG1mFlgqfI5qPS47tr5uELHsQUqpbcF0/rLJJyFMPQu5o9oc82F8wCZn24OimZv+iB/sFkxDbcsHEx8Ap4YwH+2dMQrod5fas+LtR0ajwIgc3GCakmtMNMebY2RPZf0xJ88Gl7dE4IYF0xV05UzvOCEcd2q0Cu2mCif9AyGUSdhhXcyyk0krH0dXipbYGL4U2vaxQuCWpvCXMOgwFV7xLCgTSOA5zwqUkE7wR9uXoWKEPS/RnsA2O4zJwGEfobVOYLclhk5fD0K2MRNz3ffY+6DnUKmlSbFoE0tqvOhTwWVbstnwBEUhXvBTTtI5jTarYUZvU6hpd0ostStVblj169FGN+v1BtqcF2RTpRww72Fb4B9AyEV20mbQXAAAAAElFTkSuQmCC",
    "search": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAACiklEQVR4nO2ZzWtTURDFf25ixSiIiO22FdutG8FFa2PpX+CytRQLotD/waILrXv3piCIyySk7VYXfrRd+rVx407blaI2FSNXbyAMk7SJM3kv+g4MhMA95x3umzsz90GGDKnEELAArABbwDZQi/EJ2ASKwFVgkBRiEqgAP4D6AWMPKAMTpABngLUOHr5VVIGRpEzMAV8MTDTiMzDbaxO32jzQa+AOMAWMAkdjjMX/7gJv2qxf6pWJ2y0e4AVQ6IDnAvA0KTNziugucA041AVfWHM9ckjeGRwTW+ZEOF7HDbjDybWj5MwwDpCn066RiQYuxnrTrFHBoU7IrQ+vkzVuKDrjlgIVQf68y5zYD4HzpdAqWbYde4I8vAZeKCgdwGkL4gVB/Ap/vBWa8xakK4I0FDtvLAvNBxakW4I0VGdvTAvNDQvSbUF6Fn+MCs2PFqSy6ubxR15ofvcwcgx/HFeq/D/xar23IN1MQbI/syAtCtIwT3jjntC871EQw1DkjXdC87IF6aDSooQm0gtTSpd90oq8rEyDXk2jzMmipcCE0l6Hyc4ai4rOOWuRqhCoGd9JFZTB6iEOGImFqVlox6iln1RG3XAzeQonzCpbX4uTXbeXD4vKToR4AuRwxJIi2uhQL3V4OsnEllEFBpIwU49D0XKszmOxAczH39Ox2Mk60S5K3jszo+SMV5SBw55mhpWLiU7jJ/AYWE/aDPHKpqR0AO3iG/AIOP+b4U8urO6zptILM8Tbjvk4Y2/EIzS0GF+BD/GqJzSAV4ATyvpUmflb5JSWqC5i1fs066WZtcxMAsj9b2bWgSP0AQYOcJr1/Pujx87cpM+QU8z0nQnNTN+aaM4Zt4+lGTLQGr8Apd/exYpm1pEAAAAASUVORK5CYII=",
    "exit": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAABc0lEQVR4nO2aMUoDQRSGv8pWtJTttFUbsbIwHsp4AhPFA4gavIR4ARFSrCewNV4ghJDqycAIy5iJO6tk3gzzw1+ELfJ9vNnNZBmADeAK+ARESSfA0LK1zlABuK+DEBFNkxCnhq11RHlbJzZoEXETG7SIuIkNWkTcxAbNVuQROAGOgJtURW5DwDWLHFqme+AJ2ExVZM8yvdnP4xAZUdS+ZaqA91AZUdQ50OsqI8o6A86WyJjltp2SiFiZXqiMKJY5DZERxZ02OH+9Z0R5m1k5ma5fsADOgR3Wm8o3mb8+82OkWibTVeR7Eq8Klt/4P0ReUhe5yGVpLaxM8je7rKk+iRrYal4UxZ3m8IM482xRfkwixU1j7ZNIaRtfr5LQJjLP5Y9Vv6uENpHdXF4+7FumB+A55ddBdyHgmkUEGAHHwAFwnbKIOC0ioqytExu0iLiJDVpE3GQjMlEA6+tHiMhAAbCvlyEi5nCXkdE0GTMJI9H64NkXh0FqTCEn8V8AAAAASUVORK5CYII="
    }