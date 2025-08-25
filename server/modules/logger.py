#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "logging"
priority = 5

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import os
import sys
from datetime import datetime
import traceback

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

log_file = "server.log"
logger = None

system_stdout = None
system_excepthook = None

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(server):
    """Ініціалізує модуль."""

    global logger
    logger = Logger()

    global system_stdout, system_excepthook
    system_stdout = sys.stdout
    sys.stdout = logger

    system_excepthook = sys.excepthook
    sys.excepthook = log_exception

    server_log.thread = True

    global self_init
    self_init = True
       
def self_deinit():
    """Деініціалізує модуль."""

    sys.stdout = system_stdout
    sys.excepthook = system_excepthook

    global self_init
    self_init = False

#---------------------------------------------------------------------------
#   Команди для отримання інформації
#---------------------------------------------------------------------------

class Logger:
    line_max = 50000         

    def __init__(self):
        print("Ініціалізація модуля логування...")

        self.file_path = os.path.join(os.getcwd(), log_file)

    def write(self, message):
        """Записує повідомлення до лог-файлу."""

        now = datetime.now().strftime("%H:%M:%S|%d-%m")

        if message.strip() == '':
            return

        with open(self.file_path, 'a', encoding='utf-8') as log_file:
            log_file.write(f"{now}: {message}\n")

    def flush(self):
        pass

    def check_file_line(self):
        if not os.path.exists(self.file_path):
            return

        with open(self.file_path, 'r', encoding='utf-8') as log_file:
            for i, _ in enumerate(log_file, 1):
                if i >= self.line_max:
                    self.file_flush()
                    break

    def file_flush(self):
        if os.path.exists(self.file_path):
            os.remove(self.file_path)

#---------------------------------------------------------------------------

def server_log(client=None):
    with open(logger.file_path, 'r', encoding='utf-8') as log_file:
        lines = log_file.readlines()
        if not lines:
            return {"log_server_content": "Лог-файл порожній."}

        last_lines = lines[-logger.line_max:]
        
        return {"log_server_content": "".join(last_lines)}

#---------------------------------------------------------------------------

def log_exception(exc_type, exc_value, exc_traceback):
    with open("error.log", "a", encoding="utf-8") as f:
        traceback.print_exception(exc_type, exc_value, exc_traceback, file=f)



