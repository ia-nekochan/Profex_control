#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "text_area"
priority = 8

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

from concurrent.futures import ThreadPoolExecutor
import re
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QFont, QFontMetrics
from PySide6.QtWidgets import QMenu, QPushButton, QDialog, QVBoxLayout, QLabel, QLineEdit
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
    """Ініціалізує модуль text_area."""
    
    global main_app, profex_module, ui, slots

    main_app = app
    profex_module = app.modules.get("Profex")
    
    ui = UI()
    ui.create_elemets()
    ui.append_ui_elements()

    slots = Slots()
    slots.connect_func()

#---------------------------------------------------------------------------

class UI():
    def __init__(self):
        self.text_area = profex_module.ui.text_area

    def create_elemets(self):
        """Створює елементи інтерфейсу."""

        self.button_refresh = main_app.create_button("Оновити сьогодняшній лог", 
        main_app.load_icon_from_base64(images_base64.get("refresh")))

        self.button_open_text = main_app.create_button("Відкрити у текстовому редакторі", 
        main_app.load_icon_from_base64(images_base64.get("open_text")))

        self.rebootes_button = RebootesTextAreaButtons()    
        self.button_open_settings_device = SettingsDeviceButton()
        
        self.search_button = main_app.create_button("Пошук по тексту",
        main_app.load_icon_from_base64(profex_module.images_base64.get("search")))

    def append_ui_elements(self):
        """Додає елементи інтерфейсу до текстової області."""
      
        self.text_area.add_button(self.button_refresh)
        self.text_area.add_button(self.button_open_text)
        self.text_area.add_button(self.rebootes_button)
        self.text_area.add_button(self.button_open_settings_device)
        self.text_area.add_button(self.search_button)
        
#---------------------------------------------------------------------------

class Slots():
    def __init__(self):
        self.text_area = profex_module.ui.text_area
        self.chequelog_tab = profex_module.ui.chequelog_tab

    def connect_func(self):
        """Підключає функції до сигналів."""

        ui.button_refresh.clicked.connect(self.refresh_text_area)
        ui.button_open_text.clicked.connect(self.text_area.open_text_in_file)
        ui.rebootes_button.clicked.connect(lambda: self.rebootes_button_clicked(ui.rebootes_button))
        ui.button_open_settings_device.clicked.connect(ui.button_open_settings_device.show_context_menu)
        ui.search_button.clicked.connect(profex_module.ui.text_area.show_search_dialog)
        ui.button_open_settings_device.server_log.triggered.connect(self.get_log_server)

    #---------------------------------------------------------------------------
    #                          Слоти налаштування
    #---------------------------------------------------------------------------  

    def rebootes_button_clicked(self, rebootes_button):
        """Обробляє натискання кнопки перезавантажень."""

        rebootes = len(rebootes_button.position_list)
        if rebootes == 0:
            return

        if rebootes == rebootes_button.position:

            rebootes_button.position = 0            
            
        self.text_area.movePosition(rebootes_button.position_list[rebootes_button.position])
        rebootes_button.position += 1

    #---------------------------------------------------------------------------

    def get_log_server(self):
        """Отримує лог сервера."""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            self.text_area.insert_text(queue.get("log_server_content"))
            main_app.status_hide()
            ui.rebootes_button.hide()

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        main_app.show_status(f"Завантаження логу сервера для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path="logging/server_log")
    
    #---------------------------------------------------------------------------

    def get_setting_file(self, action):
        """Отримує файл налаштувань пристрою."""

        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            text = queue.get("cashbox_setting_file", "")
            self.text_area.insert_text(text)

            main_app.status_hide()
            ui.rebootes_button.hide()

        context_action = {
            "Лог реплікатора": "log_replicator.txt",
            "equipment": "equipment.xml",
            "config": "config.xml",
            "Лог скрипту": "scripts.log"
        }

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        file = context_action.get(action, None)       

        main_app.show_status(f"Завантаження {file} для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path=f"info/cashbox_setting_file/{file}")

    #---------------------------------------------------------------------------

    def refresh_text_area(self):
        """Оновлює текстову область."""
        
        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            log = queue.get("log_content", "")
            self.text_area.insert_text(log.log_text)
            ui.rebootes_button.show()
            ui.rebootes_button.set_position_list(log.reboot_posishions)

            self.chequelog_tab.insert("Чеки", log.cheque_list)

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        main_app.show_status(f"Оновлення останнього логу для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path=f"info/log/")    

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

class Log:
    """Клас для аналізу логів."""

    def __init__(self, log_text: str):
        self.log_text = log_text

        self.reboot_posishions = []
        self.cheque_list = {}

        self.analyze_log()

    def analyze_log(self):
        """Аналізує лог на наявність перезавантажень."""

        log_lines = self.log_text.splitlines()
        cheque_pattern = re.compile(r'Чек №(\d+).*?Загальна сума: ([\d.,]+)грн')

        def check_line(idx_line):
            """Перевіряє рядок на наявність перезавантаження."""

            idx, line = idx_line
            if "Початок запуску програми" in line:
                self.reboot_posishions.append(idx+1)
            
            if "Сума отримана від клієнта-" in line: 
                match = re.search(cheque_pattern, line)

                if match:
                    cheque_number = match.group(1)
                    cheque_sum = match.group(2)
                    
                    if cheque_number not in self.cheque_list:
                        self.cheque_list[f"№{cheque_number} - {cheque_sum}грн"] = idx + 1

        with ThreadPoolExecutor(20) as executor:
            for res in executor.map(check_line, enumerate(log_lines)):
                pass        

        if len(self.reboot_posishions) > 0:
            start = self.reboot_posishions.pop(0)

        if len(self.cheque_list) > 0:
            original = self.cheque_list
            self.cheque_list = dict(reversed(list(original.items())))         

#---------------------------------------------------------------------------
#                           Елементи інтерфейсу
#---------------------------------------------------------------------------

class RebootesTextAreaButtons(QPushButton):
    """Кнопка для відображення кількості перезавантажень."""

    def __init__(self):
        super().__init__()

        self.rebootes = 0
        
        self.font_size = 20
        self.setFont((QFont("Segoe UI", self.font_size)))
        self.setToolTip("Перезавантажень в логу, натисніть, щоб перейти")
        self.setStyleSheet("QPushButton { border: none; }")

        self.position_list = []
        self.position = 0

        self.setIconSize(QSize(30, 30))
        self.setFixedSize(QSize(30, 30))
        self.setStyleSheet("color: red;")

        self.hide()

    def set_position_list(self, position_list):
        """Встановлює список позицій перезавантажень."""

        rebootes = len(position_list)
        if rebootes == 0:
            self.hide()
            return
        
        self.setText(str(rebootes))

        self.position = 0
        self.position_list = position_list

        self._front_resize()
    
    def _front_resize(self):
        """Змінює розмір шрифту кнопки в залежності від тексту."""

        font = self.font()  
        font.setPointSize(self.font_size)
        self.setFont(font)

        fm = QFontMetrics(font)

        text_width = fm.horizontalAdvance(self.text())
        button_width = self.width()  - 5

        while text_width > button_width and font.pointSize() > 6:
            font.setPointSize(font.pointSize() - 1)
            self.setFont(font)
            fm = QFontMetrics(font)
            text_width = fm.horizontalAdvance(self.text())

#---------------------------------------------------------------------------

class SettingsDeviceButton(QPushButton):
    """Кнопка для відкриття контекстного меню з налаштуваннями приcтрою."""

    def __init__(self):
        super().__init__()

        self.setToolTip("Завантажити налаштування каси")
        self.setIconSize(QSize(30, 30))
        self.setFixedSize(QSize(30, 30))
        self.setIcon(main_app.load_icon_from_base64(images_base64.get("settings")))
        self.setStyleSheet("QPushButton { border: none; }")

        self.context_menu = QMenu(self)
        self.context_menu.setStyleSheet("QMenu { background-color: white; } QMenu::item { padding: 5px; } QMenu::item:selected { background-color: lightgray; }")
        self.append_context_actions()

    def append_context_actions(self):
        """Додає дії до контекстного меню."""

        context_action = ["Лог реплікатора", "equipment", "config", "Лог скрипту"]
        for action in context_action:
            context_action_item = QAction(action, self)
            self._set_trigger_context_menu(context_action_item, action)
            self.context_menu.addAction(context_action_item)

        self.server_log = QAction("Лог сервера", self)
        self.context_menu.addAction(self.server_log)
    
    def _set_trigger_context_menu(self, context_action_item, action):
        context_action_item.triggered.connect(lambda: slots.get_setting_file(action))

    def show_context_menu(self):
        """Показує контекстне меню."""

        pos = self.mapToGlobal(self.rect().bottomLeft())
        self.context_menu.exec(pos)



images_base64 = {
"refresh": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAADKUlEQVR4nO2ayWsUQRSHvyQuo8a4EaNxQ/AgLv+ABxFFg4gHxSVqXE4eFHfwL3C96MEYFPToQVAxBkkOHgVFcYtoVEbFBaOIQSOKUcxIwRNCpl911UxPT0/IB3XJdL16v+56r6peBQYZuIwFVgJHgGbgCfAR+Ap0AR+AR8Al4DBQB4wiIQwDNgJtQA+Q8Wy/gRZgtdiKnRSwX954JqL2DtgRp6AVwJsIBfRvL4HFDn5U5ypgBHC+gAL6tl6gCRhuEdGei4ha4H5MIjJ92k1goiLC/O7FTCDtOPA34AqwG1gCzAJqgAnAbGARcAC4DPzwmGpTA0R4CZnsGA8PgE0y/VypBLZKmg6z/wyY20+Es5CRwN2QAczaUA+UkTvlQAPwOWSsvwF/c+JciOFrwDiiw8RCq2cMhbI8xMDJPL+CRgXQGJWQVEhcnKDwNEUhZK+lY7PM6UJTA3TnI8QsQJ+UTu+B8TGIqA7ITt5CNlg6rUuYiIzN0A2lw50EishohqpkWx3UYW0CRWQ0Y6uUh7ssm7dEclwRcoESo0URsp0S44UiZEGxHQPmK76ZXXkW2qbN7ICLzRRL/GbxS3nYbLeLzWjFN1PwyEKrgiShZDNG8c28/Cy6lIfNMbfYTFN8M9upLLTjrAm0YrNQ8a2DEmOnZTdeUlxUhBylhEhJ/ThIiKk1B+K7aWvPp+LnSIMl9apLQ9JElAEPlfFN4VzFVcRTYBKFZ7PFhzX5ConjSyBjdCo+dIZV7cNEdEthoNBUANctfuwKM+DyRU7HIKTRMv4rlzsU1xg5JW8taspDalrmumGZiyGfrNUaUPLPNybaQsY862rMpXDct5kzzJY8i3blkp20etr/dtun2t8/O80Dnjum421ybnClUvo8drD/2jfdB6XY6XLZ4jLdfgJXgYNy0TNH7NTKpc9SYJ9U8r872kwDM3xEYFknTCzc8oyhKNq9XM9DtsUuJdmqNyYRZ2TMnHBZsesc4ybXlpYxYmGoXHi+jVCAqfbv8byHjIwhwHoJXq0KY2t/ZD2qT1JZtkr+K+KQCDNp9YtcWffIOtEhx9NjcigyfQYZkPwDlq4jP/vD5WAAAAAASUVORK5CYII=",   
"open_text": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAABq0lEQVR4nO2WPUsDQRCGHwtBQREURdRKrCysre0tFGxio/9AFLFSBJuIYGGX2s5OCBpME0Rt/II02omNdiI2fpC4EpjAuCQKgtmbsC8MNze3s9xz7+3tQZQtuX+KPaC1GUAckAXarIOsyPEQaLcMgoIpAB0YBtEwx0AnhkE0zDnQbRlEw1wCPZZBNMw10GsZRMPcAAOWQTTMLTCEYRANcwcMYxhEw9wDIxgG0TCPwCiGQSpal54HEgjSiAfwTaFv3EUQT6EdcNERT6EdcNERT789oXcgXSNOgB3Jn4FPYAvYBk7r9LyGdOTlh00sJfkucCX5NLBRp+cpJMgHkAEWZPyYnF8AOanNAJuS7wtURsYivZXztySskbyMn1S1svyGdwETQJ+AV69XxiK9iVns+RoglViWeguw6F0zBXKk5ipYBllSc61ZBSkDg8A40C/rpWQRJCe1VWBe8qxFkFmpnQEHkk8lHaQo+0VavVZzAlOSz25KorpfpKWnmCQQ16D4s0LfuIsgnkI74KIjnkI74KIjnkI74KIjnkI74KIjnkI74KIjnprGkSgarC91pHVNKviwgAAAAABJRU5ErkJggg==",
"settings": "iVBORw0KGgoAAAANSUhEUgAAADIAAAAyCAYAAAAeP4ixAAAACXBIWXMAAAsTAAALEwEAmpwYAAAC2UlEQVR4nO2av2sUQRTHP8FgUHMngtHCHwg5UCNioqIRS7HRXi099A8wxM4YECGiYv6CWNl5iIWtgoVGLKKthSjmULhYaZFc7pJbGXgLy7ruzszO3e6d+cIXApmbed/deTvffW9hA/8H7gPrgBdiE5iki1CNEOHzA12CItCKEVIH+ukCjMeI8HkoywD3AxPAUMK4soaQSwlzDAE3gH04xgHgqwRRAy7GjH2oIeROzO/PAd9lnMq1kisRpYjkVTnwCBgIjd0BvNEQ8goohH67WS5COL8WgeF2iAjyIzAiefEcWNUQ4XMZeAIcBQ4CCzFjU4nZmyDCZ8Mg+CiqO7CiMW4R2GMjRCdpO82rNkK2Ap9yELwn/AwMYokTDraOCzaB06TEdA6ETOEAyk7MZyjiLbAJRyhltMWWXZwhQZzJ6G6sA0dcCnlhGICyMbeAUWCbcEz2es1wrjlXInbJU0N34acR9iMI9b+KwXy/gC227xPKclwXP/XeUESfxhp9hmJeAw/kkD6VcKG4JzbAdj/XkhaIuGBLKdb7JjH/hbWUialywhS3U665FjVp3OupDo9ZCBlLuWarHUJsfFAhj0IKFkKKeRQympet1cjA2KU1pI2oSW9K8azeocfvduCn5Vp1iXUyye2q9/DLwIxmMcFnxeBAfGYw70vgrpSRDtsW+EwtSkWSOO5OmIj4bWtRXJjGJTnsjstjeVD+nrbYTo/pARvfcm3jRwy3lyuuSM3LCQakEOdlxAWpQqbGbIYiPKEqpabCeQcnvqtcuWArYifwIwcivMCBu9tGyEQOgvdCVD0Tq8aOThF7tUNF7KrE1Ja2wjsZMy6ntW1bYTihCFh10fCJEtOUU7o/otEzr1lMCBtMVU2cinDhTrtWwdbbF+Bsyse1MoD/wslAF8CpiGDjpyzFtjhc0xByRaOlUbZt7HTSlykrnnsUe+WDgZ75hAOpAPbERzUbwBJ/AGHShFfzN0J6AAAAAElFTkSuQmCC"
}