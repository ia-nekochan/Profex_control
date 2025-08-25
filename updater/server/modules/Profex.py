#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "Profex"
priority = 9

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import os
import hashlib
import os
import subprocess

from session import SFactory, Session, BaseAccsess, Client

#---------------------------------------------------------------------------

import utils

modules_install = {"cryptography": "cryptography"}

for library, name in modules_install.items():
    utils.install_module(library, name)

from cryptography.fernet import Fernet

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_server = None

key_default = b'8gGD0x1gP0mLA2SOmH4FO8QsQ3A5AXRlB71XZBKnqjA='
key = None

old_session_factory = None
old_server_client_factory = None
old_server_accsess_factory = None

base_dir = None
bin_folder = None
main_profex_folder = None

self_init = False

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(server):
    """Ініціалізує модуль Profex."""

    global main_server    
    main_server = server

    modify_config()

    global old_session_factory, old_server_accsess_factory, old_server_client_factory
    old_session_factory = server.factorys["session"]
    server.factorys["session"] = CryptoSFactory

    old_server_accsess_factory = server.factorys["client_accsess"]
    server.factorys["client_accsess"] = CryptoClientAccsessFactory

    old_server_client_factory = server.factorys["client"]
    server.factorys["client"] = CryptoClientFactory

    CryptoSession.cipher = Fernet(key)

    global main_profex_folder, base_dir
    main_profex_folder = os.path.join(bin_folder, "Profex")
    base_dir = server.folders.base_dir

    if not os.path.exists(bin_folder):
        raise FileNotFoundError("Головна папка bin/Profex не знайдена.")

    global self_init
    self_init = True

def self_deinit():
    """Деініціалізує модуль Profex."""

    main_server.factorys["session"] = old_session_factory
    main_server.factorys["client_accsess"] = old_server_accsess_factory
    main_server.factorys["client"] = old_server_client_factory

#---------------------------------------------------------------------------

def modify_config():
    """Модифікує конфігураційний файл модуля Profex."""

    default = {
        "Основні": {"key": "(Необов'язково)"},
        "Profex": {"main_bin_dir": "?"}
    }

    with main_server.config() as cfg:
        cfg.modify(default) 
        cfg.check_dict(default)
        
        global key, bin_folder
        key = key_default if cfg["Основні"]["key"] == "(Необов'язково)" else cfg["Основні"]["key"]
        bin_folder = cfg["Profex"]["main_bin_dir"]

#---------------------------------------------------------------------------
#   Модифікації основних класів
#---------------------------------------------------------------------------

class CryptoSession(Session):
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

class CryptoSFactory(SFactory):
    """Модифікована фабрика сесій для шифрування даних."""

    @staticmethod
    def create(websocket):
        return CryptoSession(websocket) 
           
#---------------------------------------------------------------------------

class CryptoClient(Client):
    async def init_accsess(self):
        """Отримує шлях запиту."""
                      
        self.accsess = main_server.factorys.get("client_accsess").create(self.url_path[1])        
        if self.accsess.passw_need:
            self.accsess.password = await self.session.recive_crypto_data()

        self.accsess.сheck()
    
    async def close_connection(self):
        """Закриває з'єднання."""

        await super().close_connection()
        if os.name != 'nt':
            os.system('sudo -k')

class CryptoClientFactory:
    """Фабрика клієнтів для шифрування даних."""
    @staticmethod
    def create(websocket):
        return CryptoClient(websocket)

#---------------------------------------------------------------------------

class CryptoClientAccsess(BaseAccsess):
    """Модифікований клас доступу для клієнта з шифруванням."""

    nt_hash_pass = b'*\x96\xf9\xa3\xe8\x88\x7f\xe69\x8e\x1b\xebQ\x98\x80Erml\x0e\xc6_=u\x8a\xefX\xcf\xa3\xd2,a\x01\xc1\x05\x06\xc6)\xa1"\x18\x1b\xafg\xc0]\xaa1'

    def __init__(self, accsess):
        self.type = accsess
        self.status = False

        self.accsess_dict = {
            "user": {"passw": False, "func": self._default_accsess},
            "root": {"passw": True, "func": self.root_accsess}
        }

        super()._init_accsess()

    def root_accsess(self):
        """Повертає доступ до кореневого рівня."""

        return self._chek_passw_linux() if os.name != "nt" else self._chek_passw_windows() 

    def console(self, args):
        """Дає доступ користувачеві до командної строки"""

        command = args if os.name == "nt" else ["sudo", "-S"] + args
        communicate = "" if os.name == "nt" else f"{self.get_password()}\n"

        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )

            stdout, stderr = process.communicate(input=communicate, timeout=1)
            returncode = process.returncode

            if returncode != 0:
                return False

            return True

        except subprocess.TimeoutExpired:
            process.kill()
            return False

        except:
            return False

    def _chek_passw_linux(self):
        """Перевіряє пароль для Linux."""

        return self.console(["ls"])

    def _chek_passw_windows(self):
        """Перевіряє пароль для Windows."""
       
        salt = self.nt_hash_pass[:16]
        stored_pwdhash = self.nt_hash_pass[16:]
            
        pwdhash = hashlib.pbkdf2_hmac('sha256', self.get_password().encode(), salt, 100000)
            
        return pwdhash == stored_pwdhash

    def get_password(self):
        """Дешифрує пароль по необхідності."""

        return CryptoSession.cipher.decrypt(self.password).decode()

class CryptoClientAccsessFactory:
    @staticmethod
    def create(accsess):
        return CryptoClientAccsess(accsess)

#---------------------------------------------------------------------------