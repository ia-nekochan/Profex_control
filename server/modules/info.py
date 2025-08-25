#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "info"
priority = 8

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
import hashlib
import io
import os
import platform
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

#---------------------------------------------------------------------------

import utils

modules_install = {
    "PIL": "Pillow",
    "psutil": "psutil",
    "mss": "mss"
}

for library, name in modules_install.items():
    utils.install_module(library, name)

import psutil
import mss
from PIL import Image

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_server = None
config = None

profex_module = None

base_dir = None
bin_folder = None
main_profex_folder = None

log_tag = "ARMCore_"
error_tag = "mono"

mono_error_list_in_start = []

self_init = False

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(server):
    """Ініціалізує модуль."""

    global profex_module
    profex_module = server.modules.get("Profex")

    global main_server    
    main_server = server

    global base_dir, bin_folder, main_profex_folder
    base_dir = profex_module.base_dir
    bin_folder = profex_module.bin_folder
    main_profex_folder = profex_module.main_profex_folder    

    set_func_flags()

    global mono_error_list_in_start
    mono_error_list_in_start = mono_error_list().get("mono_error_list", [])

    global self_init
    self_init = True

def set_func_flags():
    """Встановлює прапорці для функцій."""

    system_info.thread = True
    server_version.thread = True
    mono_error_list.thread = True
    mono_errors_len.thread = True
    cashbox_setting_file.thread = True
    calculate_size_base.thread = True
    exellio_serial.thread = True
    profex_version.thread = True
    terminal_connection.thread = True
    screenshot.thread = True
    log.thread = True
    log_list.thread = True
    rebootes_now.thread = True
    selected_info.thread = True
    anydesk_id.thread = True
    os_server.thread = True
    chekc.thread = True
    chekc_music_server.thread = True
    get_help.thread = True
    settings_info.thread = True
        
def self_deinit():
    """Деініціалізує модуль."""

    global self_init
    self_init = False

#---------------------------------------------------------------------------
#   Команди для отримання інформації
#---------------------------------------------------------------------------

def system_info(client=None):
    """Отримує інформацію про систему."""

    package = {
    "Процесор": platform.processor(),
    "Ядер": psutil.cpu_count(logical=False),
    "Потоків": psutil.cpu_count(logical=True),
    "Всього ОЗУ": f"{psutil.virtual_memory().total / (1024 ** 3):.2f} GB",
    "Вільного ОЗУ": f"{psutil.virtual_memory().free / (1024 ** 3):.2f} GB",
    "Зайнятого ОЗУ": f"{psutil.virtual_memory().used / (1024 ** 3):.2f} GB",
    "Всього об'єму диска": f"{psutil.disk_usage('/').total / (1024 ** 3):.2f} GB",
    "Вільного об'єму диска": f"{psutil.disk_usage('/').free / (1024 ** 3):.2f} GB",
    "Заповнено об'єму диску": f"{psutil.disk_usage('/').used / (1024 ** 3):.2f} GB",
    "Система": platform.system(),
    "Версія системи": platform.version()
    } 
        
    return {"system_info": package}

#---------------------------------------------------------------------------

def settings_info(client=None):
    """Читає інфомацію про довільні налаштування"""
    
    with main_server.config() as cfg:
        info = cfg.value.get("Налаштування", {})

    return {"settings_info": info}

#---------------------------------------------------------------------------

def server_version(client=None):
    """Отримує версію сервера."""

    sha256 = hashlib.sha256()
    for root, dirs, files in os.walk(base_dir):
        dirs.sort()
        files.sort()
        for name in files:
            if name == "server.log" or name == "wait.py" or name == "nohup.out" or name == "music_server":
                continue

            if name.endswith(".pyc") or name.endswith(".pyo"):
                continue

            if name == "settings.json":
                continue

            file_path = os.path.join(root, name)

            relative_path = os.path.relpath(file_path, base_dir).replace(os.sep, '/')
            sha256.update(relative_path.encode())

            _hash_file(file_path, sha256)

    return {"server_version": sha256.hexdigest()[:6]}
    
def _hash_file(path, hash_obj):
    """Обновляет hash_obj содержимым файла path."""

    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hash_obj.update(chunk)

#---------------------------------------------------------------------------

def mono_error_list(client=None):
    """Отримує список файлів з помилками Mono."""

    error_list = []

    for file in os.listdir(main_profex_folder):
        if error_tag in file:
            error_list.append(file)
        
    return {"mono_error_list": error_list}

def mono_errors_len(client=None):
    """Отримує кількість файлів з помилками Mono."""

    error_list = mono_error_list().get("mono_error_list", [])
    mono_errors_list = list(set(error_list) - set(mono_error_list_in_start))
    
    return {"mono_errors_len": len(mono_errors_list)}

#---------------------------------------------------------------------------

def cashbox_setting_file(client=None):
    """Отримує файл налаштувань каси."""
   
    search_folders = [
        os.path.join(bin_folder, "replicator"),
        os.path.join(main_profex_folder, "scripts"),
        main_profex_folder
        ]

    need_file = client.get_url_path_args()

    for folder in search_folders:
        path = os.path.join(folder, need_file)
        if os.path.exists(path):
            with open(path, 'r', encoding="utf-8", errors="ignore") as file:
                data = file.read()

    return {"cashbox_setting_file": data}

#---------------------------------------------------------------------------

def calculate_size_base(client=None):
    """Розраховує розмір бази даних."""

    db_file = 'pos_client.fdb'
    db_storage_folder = os.path.join(bin_folder, "db")
    db_file_path = os.path.join(db_storage_folder, db_file)   

    size_db = round(os.path.getsize(db_file_path) / (1024 ** 2), 2)

    return {"size_db": f"{size_db}mb"} 

#---------------------------------------------------------------------------

def exellio_serial(client=None):
    """Отримує серійний номер Exellio."""

    identyfity = "scripts.log"
    folder = os.path.join(main_profex_folder, "scripts")
    file_path = os.path.join(folder, identyfity)

    if not os.path.exists(file_path):
        serial = f"Файл {file_path} - Не знайдено"

    with open(file_path, 'r') as file:
        lines = file.readlines()

    for line in lines:
        if "Функція перевірки ліцензії, key:" in line:
            serial = line.rsplit(':', 1)[1].strip()
            break

    return {"exellio_serial": serial}

#---------------------------------------------------------------------------

def profex_version(client=None):
    """Отримує версію Profex."""

    last_log_data = _get_last_log(1).get("log_content", "")
    if "Останній лог не знайдено." in last_log_data:
        return {"profex_version": "?"}

    lines = last_log_data.splitlines()
    for line in lines:
        if "Программа запущена. Версия ПО" in line:
            profex_version = re.search(r'Версия ПО (\d+\.\d+\.\d+\.\d+)', line)

            return {"profex_version": profex_version.group(1)} 

#---------------------------------------------------------------------------

def terminal_connection(client=None):
    """Отримує інформацію про підключення терміналу."""

    identyfity = 'equipment.xml'

    with open(os.path.join(main_profex_folder, identyfity), 'rb') as file:
        binary_content = file.read()
        xml_content = binary_content.decode()

        tree = ET.ElementTree(ET.fromstring(xml_content))

    root = tree.getroot()
    data = root.find(".//equipment[type='Ingenico']/port").text

    return {"terminal_connection": data}

#---------------------------------------------------------------------------

def screenshot(client=None):
    """Знімає скріншот екрану."""

    with mss.mss() as sct:
        sct_img = sct.grab(sct.monitors[0])
        img = Image.frombytes("RGBA", sct_img.size, sct_img.bgra, "raw", "BGRA")
        img = img.convert("RGB")

        img_byte_array = io.BytesIO()
        img.save(img_byte_array, format="JPEG", quality=70)

        img_bytes = img_byte_array.getvalue()

        return {"screenshot": base64.b64encode(img_bytes).decode()}

#---------------------------------------------------------------------------

def selected_info(client=None):
    """Отримує інформацію про вибрані функції."""

    selected_info = client.get_url_path_args()

    package = {}
    for info in selected_info.split(";"):
        func = getattr(main_server.modules["info"], info.strip(), None)
        if func and callable(func):
            try:
                package.update(func(client))

            except Exception as e:
                print(f"Помилка виконання selected_info - {info}: {e}")
        
        else:
            continue
    
    return package

#---------------------------------------------------------------------------

def log(client=None):
    """Отримує лог каси"""

    log_storage = os.path.join(main_profex_folder, "log")

    log_name = client.get_url_path_args() + ".log"
    if not log_tag in log_name:
        return _get_last_log()

    log_path = os.path.join(main_profex_folder, log_name)
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8', errors="ignore") as log_file:
            return {"log_content": log_file.read()}
    
    log_path = os.path.join(log_storage, log_name)
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8', errors="ignore") as log_file:
            return {"log_content": log_file.read()}

    for file in os.listdir(log_storage):
        if file.endswith(".zip"):
            zip_path = os.path.join(log_storage, file)

            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_f:
                    for file_z in zip_f.namelist():
                        if log_name in file_z:
                            with zip_f.open(file_z) as log_file:
                                return {"log_content": log_file.read().decode('utf-8')}

            except:
                continue

    return {"log_content": "Лог не знайдено."}

def _get_last_log(_range=3):
    """Отримує останній лог каси за вказаний діапазон днів."""

    today = date.today()

    for _ in range(_range):
        log_name = f'{log_tag}{today.strftime("%d.%m.%Y")}.log'
        log_path = os.path.join(main_profex_folder, log_name)
        if os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8', errors="ignore") as log_file:
                return {"log_content": log_file.read()}

        today -= timedelta(days=1)

    return {"log_content": "Останній лог не знайдено."}

def rebootes_now(client=None):
    """Отримує кількість перезавантажень."""

    rebootes = 0
    last_log = _get_last_log(1).get("log_content", "")
    lines = last_log.splitlines()

    if "Останній лог не знайдено." in last_log:
        return {"rebootes_now": 0}

    def check_line(line):
        if "Початок запуску програми" in line:
            return 1
        return 0

    rebootes = -1
    with ThreadPoolExecutor(20) as executor:
        for res in executor.map(check_line, lines):
            rebootes += res
    
    return {"rebootes_now": rebootes if rebootes >= 0 else 0}

#---------------------------------------------------------------------------

def log_list(client=None):   
    """Отримує список логів каси."""

    logs = []
    exceptions = []

    log_storage = os.path.join(main_profex_folder, "log")
    all_files = os.listdir(log_storage) + os.listdir(main_profex_folder)
    for file in all_files:
        if log_tag in file and file.endswith(".log"):
            logs.append(file[:-4])
        
        if file.endswith(".zip"):
            zip_path = os.path.join(log_storage, file)
            
            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_f:
                    for zip_file in zip_f.namelist():
                        if log_tag in zip_file and zip_file.endswith(".log"):
                            logs.append(zip_file[:-4].strip('../log/'))

            except Exception as e:
                exceptions.append(f"Помилка при обробці {zip_path}: {str(e)}")
    
    return {"log_list": _sort_by_date(logs), "exceptions": exceptions}

def _sort_by_date(names):
    """Сортування назв файлів за датою."""

    def extract_date(name):
        try:
            date_str = name.split('_')[1]
            return datetime.strptime(date_str, '%d.%m.%Y')
        except (IndexError, ValueError):                
            return datetime.min 

    return sorted(names, key=extract_date, reverse=True)

#---------------------------------------------------------------------------

def anydesk_id(client=None):
    """Отримує ID AnyDesk."""

    file_anydesk = "system.conf"

    if os.name == 'nt':
        appdata_path = os.getenv('APPDATA')
        anydesk_path = os.path.join(appdata_path, 'AnyDesk', file_anydesk)
    
    else:
        anydesk_path = os.path.join('etc', 'anydesk', file_anydesk)

    if not os.path.exists(anydesk_path):
        return {"anydesk_id": "Not installed"}

    with open(anydesk_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    for line in lines:
        if "ad.anynet.id=" in line:
            anydesk_id = line.split('=')[1].strip()

            return {"anydesk_id": anydesk_id}

#---------------------------------------------------------------------------

def os_server(client=None):
    """Отримує інформацію про операційну систему."""

    return {"os": os.name}

#---------------------------------------------------------------------------

def chekc(client):
    """Перевіряє, чи працює сервер."""

    return {"info": "Сервер працює."}

#---------------------------------------------------------------------------

def chekc_music_server(client=None):
    if shutil.which("mpc") is not None:
        return {"music_server": "Знайдено в системі."}

    else:
        return {"music_server": "Не знайдено в системі."}


def get_help(client=None):
    """Отримує довідку про модуль."""

    help_info = {
        "name": name,
        "priority": priority,
        "description": "Модуль для отримання інформації про систему, сервер та Profex.",
        "functions": {
            "system_info": "Отримати інформацію про систему.",
            "server_version": "Отримати версію сервера.",
            "server_config": "Отримати інформацію про конфігурацію сервера.",
            "mono_error_list": "Отримати список файлів з помилками Mono.",
            "mono_errors_len": "Отримати кількість файлів з помилками Mono.",
            "cashbox_setting_file": "Отримати файл налаштувань каси.",
            "calculate_size_base": "Розраховує розмір бази даних.",
            "exellio_serial": "Отримати серійний номер Exellio.",
            "profex_version": "Отримати версію Profex.",
            "terminal_connection": "Отримати інформацію про підключення терміналу.",
            "screenshot": "Знімає скріншот екрану.",
            "log": "Отримати лог каси.",
            "log_list": "Отримати список логів каси.",
            "rebootes_now": "Отримати кількість перезавантажень.",
            "anydesk_id": "Отримати ID AnyDesk.",
            "os_server": "Отримати інформацію про операційну систему.",
            "chekc": "Перевірити, чи працює сервер.",
            "chekc_music_server": "Перевірити наявність, музичного серверу.",
            "selected_info": "Обрати одразу декілька команд, відокремлюя їх ;.",
            "read_periphery_info": "Отримати інформацію про пристрій."
        }
    }

    return {"help": help_info}