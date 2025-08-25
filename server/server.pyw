import asyncio
import sys
import os



def get_factory(factory):
    return server.factorys[factory]



class Server:
    """Клас для роботи з сервером."""

    def __init__(self, port, manager, host="0.0.0.0"):
        self.host = host
        self.port = port

        self.websocket = None

        self.modules = manager

        if sys.version_info[:2] <= (3, 8):
            self._handler_connection = self._handler_connection_3_8

        else:
            self._handler_connection = self._handler_connection_3_10x

    async def start(self):
        """Запускає сервер."""
                
        try:
            self.websocket = await websockets.serve(self._handler_connection, self.host, self.port)
            print("Запуск серверу")
            print(f"Сервер запущено на {self.host}:{self.port}")
        
        except Exception as e:
            print(f"Помилка запуску сервера на {self.host}:{self.port}, повторна спроба...")
            print(f"Помилка: {e}")

            await asyncio.sleep(5)

            await self.start()
    
    async def _handler_connection_3_8 (self, websocket, path):
        """Обробляє підключення клієнта."""
        
        session = get_factory("session").create(websocket)
        session.path = path
        hundl_connection = get_factory("hundler_connection").create(session)
        await hundl_connection.handle_connection()

    async def _handler_connection_3_10x(self, websocket):
        """Обробляє підключення клієнта."""
        
        session = get_factory("session").create(websocket)
        session.path = websocket.request.path
        hundl_connection = get_factory("hundler_connection").create(session)
        await hundl_connection.handle_connection()

class Client:
    """Клас для роботи з клієнтом."""

    def __init__(self, session):
        self.session = session

        self.url_path = self.session.path.split("/")
        self.requested_module = self.url_path[2]
        self.module_command = self.url_path[3]

        self.adress = self.session.websocket.remote_address

    async def init_accsess(self):
        """Отримує шлях запиту."""
                      
        self.accsess = get_factory("client_accsess").create(self.url_path[1])        
        if self.accsess.passw_need:
            self.accsess.password = await self.session.recive()

        self.accsess.сheck()
   
    def get_url_path_args(self, index = 0):
        """Повертає аргументи з шляху запиту."""

        if len(self.url_path) > 3 + index + 1:
            return self.url_path[3 + index + 1]
        else:
            raise ValueError(f"Аргумент з індексом {index} не знайдено в шляху запиту: {self.url_path}")
    

    async def send(self, data):
        """Відправляє дані клієнту."""

        await self.session.send(data)

    async def recive(self):
        """Отримує дані від клієнта."""

        return await self.session.recive()

    async def close_connection(self):
        """Закриває підключення клієнта."""

        if self.session.open:
            await self.session.close()


    def show_connect(self):
        """Виводить інформацію про підключення."""

        print(f"Нове підключення: {self.adress} - {self.accsess.type}|{self.module_command}")
    
    def show_disconnect(self):
        """Виводить інформацію про закриття підключення."""

        print(f"Підключення закрито: {self.adress} - {self.accsess.type}|{self.module_command}")

    def show_error(self, e):
        """Виводить помилку обробки підключення."""

        print(f"Помилка в обробці підключення: {self.adress} - {self.accsess.type}|{self.module_command}.")
        print(f"Помилка: {e}")

class ClientFactory:
    @staticmethod
    def create(session):
        return Client(session)



class BaseAccsess:
    """Клас для перевірки доступу клієнта."""

    def __init__(self, accsess):
        self.type = accsess
        self.status = False

        self.accsess_dict = {
            "user": {"passw": False, "func": self._default_accsess}
        }
    
        self._init_accsess()

    def _init_accsess(self):
        """Ініціалізує доступ клієнта."""

        accsess_info = self.accsess_dict.get(self.type, None)
        self.passw_need = accsess_info.get("passw", False)
        self.func_accsess = accsess_info.get("func", self._denide)

    def сheck(self):
        """Перевіряє доступ клієнта."""

        self.status = self.func_accsess()

    def _default_accsess(self):
        """Базовий доступ для користувача."""
        return True

    def _denide(self):
        """Відмовити в доступі."""
        return False

class ClientAccsessFactory:
    @staticmethod
    def create(accsess):
        return BaseAccsess(accsess)



class RequestedModule:
    def __init__(self, module_name, command):
        self.name = module_name
        self.command = command

        self.found = False
        self.command_found = False

        self.accsess = None

        self.module = self.search_module()
        self.func = self.search_command()
        
    def search_module(self):
        """Перевіряє наявність модуля."""
        
        try:
            module = manager_modules.get(self.name)
        except:
            return
        
        self.found = True           
        
        return module

    def search_command(self):
        """Перевіряє наявність команди в модулі."""

        if not self.found:
            return False

        if hasattr(self.module, self.command):
            func = getattr(self.module, self.command)
            self.command_found = True
            self.accsess = getattr(func, "accsess", "user")

            return func

        return False

    async def run(self, client):
        """Виконує команду модуля."""
        
        if hasattr(self.func, "thread"):
            return await loop.run_in_executor(None, self.func, client)

        else:
            return await self.func(client)

class RequestedModuleFactory:
    @staticmethod
    def create(module_name, command):
        return RequestedModule(module_name, command)



class HundlerConnection:
    def __init__(self, session):
        self.client = get_factory("client").create(session)
        self.requested_module = get_factory("requested_module").create(self.client.requested_module, self.client.module_command)
    
    async def handle_connection(self):
        """Обробляє підключення клієнта."""
        
        await self.client.init_accsess()    

        try:
            await self.process_request()
        
        except Exception as e:
            self.client.show_error(e)
        
        finally:
            await self.client.close_connection()

        self.client.show_disconnect()

    async def process_request(self):
        """Обробляє запит клієнта."""

        self.client.show_connect() 

        if not self.requested_module.found:
            await self.client.send({"error": f"Модуль {self.client.requested_module} не знайдено."})
            self.client.show_error(f"Модуль {self.client.requested_module} не знайдено.")
            return
    
        if not self.requested_module.command_found:
            await self.client.send({"error": f"Команда {self.client.module_command} не знайдена в модулі {self.client.requested_module}."})
            self.client.show_error(f"Команда {self.client.module_command} не знайдена в модулі {self.client.requested_module}.")
            return

        if not self.client.accsess.status:
            await self.client.send({"error": "Доступ заборонено."})
            self.client.show_error("Доступ заборонено.")
            return

        if self.client.accsess.type != self.requested_module.accsess:
            await self.client.send({"error": f"Доступ до модуля {self.requested_module.name} заборонено."})
            self.client.show_error(f"Доступ до модуля {self.requested_module.name} заборонено для типу {self.client.accsess.type}.")
            return

        response = await self.requested_module.run(self.client)
        if response is None:
            response = {"success": "Команда виконана успішно."}

        await self.client.send(response)       

class HundlerConnectionFactory:
    @staticmethod
    def create(session):
        return HundlerConnection(session)   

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

import utils

modules_install = {"websockets": "websockets"}
for library, name in modules_install.items():
    utils.install_module(library, name)

import websockets

import modules
import session
from config import Config

#---------------------------------------------------------------------------

class ServerUpdater(modules.Updater):
    async def update(self, client):
        await super().update()
        
        print("Оновлення модулів...")

        manager_modules.reload_modules(server)

#---------------------------------------------------------------------------

if __name__ == "__main__":

    default = {
            "Мережа": {"port": 8080},
            "Оновлення": {"ip": "127.0.0.1", "port": 8080}
            }

    with Config(manager_folders.base_dir) as config:
        config.modify(default)

        manager_modules = modules.Manager(manager_folders.base_dir)

        server = Server(
            config["Мережа"]["port"],
            manager_modules
        )

        updater = ServerUpdater(
            manager_folders.module_dir,
            manager_folders.resoursce_dir, 
            manager_folders.package_dir,
            "server",
            config["Оновлення"]["ip"],
            config["Оновлення"]["port"]          
        )
    
    server.config = lambda: Config(manager_folders.base_dir)      
    manager_modules.searh_modules()

    manager_modules.add_module("updater", updater)
    server.updater = updater
    server.folders = manager_folders
    
    server.factorys = {
        "client": ClientFactory,
        "client_accsess": ClientAccsessFactory,
        "requested_module": RequestedModuleFactory,
        "hundler_connection": HundlerConnectionFactory,
        "session": session.SFactory
    }

    manager_modules.load_modules(server, manager_folders.resoursce_dir)
       
    for module_name, error in manager_modules.errors.items():
        print(f"Помилка завантаження модуля {module_name}: {error}")
    
    try:
        loop = asyncio.new_event_loop()
        loop.run_until_complete(server.start())
        loop.run_forever()
    except Exception as e:
        print(e)