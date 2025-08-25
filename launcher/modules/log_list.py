#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "log_list"
priority = 5

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import session as Session
from text_area import Log
from PySide6.QtCore import Qt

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
    """Ініціалізує модуль log_list."""
    
    global main_app, profex_module, slots

    main_app = app
    profex_module = app.modules.get("Profex")

    slots = Slots()
    slots.connect_func()

#---------------------------------------------------------------------------

class Slots:
    """Клас для зберігання слотів модуля."""

    def __init__(self):        
        self.log_list = profex_module.ui.log_list.list
        self.cheque_list = profex_module.ui.cheque_list.list
        self.text_area = profex_module.ui.text_area
        self.rebootes_button = main_app.modules["text_area"].ui.rebootes_button
        self.chequelog_tab = profex_module.ui.chequelog_tab

    def connect_func(self):
        self.log_list.itemDoubleClicked.connect(self.on_log_doublecliced)
        self.cheque_list.itemDoubleClicked.connect(self.on_cheque_doublecliced)
    
    #---------------------------------------------------------------------------
    #                          Слоти налаштування
    #---------------------------------------------------------------------------

    def on_cheque_doublecliced(self, cheque):
        if not cheque:
            return

        self.text_area.movePosition(cheque.inx)

    def on_log_doublecliced(self, log):
        """Обробляє подію подвійного кліку на елементі списку логів."""
        
        def complite(queue: dict[str: any]):
            """Обробляє завершення потоку."""

            log = queue.get("log_content", "")
            self.text_area.insert_text(log.log_text)
            self.rebootes_button.show()
            self.rebootes_button.set_position_list(log.reboot_posishions)

            self.chequelog_tab.insert("Чеки", log.cheque_list)

            main_app.status_hide()

        device = profex_module.ui.list_device.get_current_device()
        if not device:
            return

        main_app.show_status(f"Завантаження {log.text()} для: {device.name} - {device.ip}...")
        self.thread = main_app.executor.create(func=thread_process, 
            done = complite,
            error = main_app.show_status_error,
            device=device,
            path=f"info/log/{log.text()}")  

#---------------------------------------------------------------------------

async def thread_process(thread, device: object, path: str, accses: str = "user") -> None:
    """Асинхронно виконує завдання в потоці"""

    session = await Session.SFactory.connect(device.ip, device.port, path, accses)          
    response = await session.recive()
            
    if "log_content" in response.keys():
        log = Log(response.get("log_content", ""))            
        response["log_content"] = log

    thread.queue.update(response) 