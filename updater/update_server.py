
import base64
import os 
import shutil
import sys
import asyncio
import tempfile

import websockets

#---------------------------------------------------------------------------

clients = [
    "launcher",
    "server"
    ]

#---------------------------------------------------------------------------

class ManagerFolders:
    """Клас для управління папками."""

    def __init__(self, package_foler_name="packages"):
        self.base_dir = self.get_base_dir()
        self.package_dir = os.path.join(self.base_dir, package_foler_name)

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
        sys.path.insert(0, self.package_dir)

        for name in os.listdir(self.package_dir):
            full_path = os.path.join(self.package_dir, name)
            if os.path.isdir(full_path):
                sys.path.insert(0, full_path)

#---------------------------------------------------------------------------
#   Налаштовуємо шляхи до ресурсів
#---------------------------------------------------------------------------

folders = ManagerFolders()
folders.append_dirs_on_sys()

#---------------------------------------------------------------------------

from config import Config
from session import SFactory

#---------------------------------------------------------------------------               

class ClientType:

    for name in clients:
        client_folder = os.path.join(folders.base_dir, name)
        if not os.path.isdir(client_folder):
            os.makedirs(client_folder, exist_ok=True)       

    def __init__(self, name):
        self.name = name
        self.folder = os.path.join(folders.base_dir, name)

        self.resources = os.path.join(self.folder, "resources")
        self.modules = os.path.join(self.folder, "modules") 
        
        if not os.path.isdir(self.resources) or not os.listdir(self.resources):
            os.makedirs(self.resources, exist_ok=True)
            raise FileNotFoundError(f"Ресурс для клієнта '{name}' не знайдено в {self.resources}.")

        if not os.path.isdir(self.modules) or not os.listdir(self.modules):
            os.makedirs(self.modules, exist_ok=True)
            raise FileNotFoundError(f"Модуль для клієнта '{name}' не знайдено в {self.modules}.")

    @classmethod
    def get(cls, name):
        """Повертає об'єкт типу клієнта за його назвою."""

        if name in clients:
            return cls(name)

        else:
            raise ValueError(f"Невідомий тип клієнта: {name}")

#---------------------------------------------------------------------------

class UpdateServer:
    def __init__(self, folders, port, ip="0.0.0.0"):
        self.folders = folders
        self.port = port
        self.ip = ip
       
        self.server = Server(self.ip, self.port, self.handler)
    
    def start(self):
        loop = asyncio.new_event_loop()
        loop.run_until_complete(self.server.start())
        loop.run_forever()

    async def handler(self, session, path):
        client = ClientType.get(path.split("/")[1])
        await session.send(self.get_client_folders(client))

    def get_client_folders(self, client):
        package = {}
        package["resources"] = self.load_folder(client.resources)
        package["modules"] = self.load_folder(client.modules)
        package["packages"] = self.load_folder(folders.package_dir)

        return package
    
    def load_folder(self, folder_path):
        with tempfile.TemporaryDirectory() as temp_dir: 
            archive_path = os.path.join(temp_dir, "updates.zip")

            shutil.make_archive(archive_path[:-4], 'zip', folder_path)

            with open(archive_path, 'rb') as file:
                data = file.read()           
            
            return base64.b64encode(data).decode('utf-8')

#---------------------------------------------------------------------------

class Server:
    """Клас для роботи з сервером."""

    def __init__(self, ip, port, hundler):
        self.ip = ip
        self.port = port

        self.websocket = None
        self.hundler = hundler
        
        if sys.version_info[:2] == (3, 8):
            self._handler_connection = self._handler_connection_3_8

        else:
            self._handler_connection = self._handler_connection_3_10x

    async def start(self):
        """Запускає сервер."""

        try:
            self.websocket = await websockets.serve(self._handler_connection, self.ip, self.port)
            print("Запуск серверу")
            print(f"Сервер запущено на {self.ip}:{self.port}")
        
        except Exception as e:
            print(f"Помилка запуску сервера на {self.ip}:{self.port}, повторна спроба...")
            print(f"Помилка: {e}")

            await asyncio.sleep(5)

            await self.start()
        
    async def _handler_connection_3_8(self, websocket, path):
        """Обробляє підключення до сервера."""

        session = SFactory.create(websocket)        
        adress = session.websocket.remote_address

        print(f"Підключення від {adress}|{path} до сервера оновлень.")

        await self.hundler(session, path)
        
        await session.close()
        print(f"Відключення {adress}|{path} від сервера оновлень.")
        
    async def _handler_connection_3_10x(self, websocket):
        """Обробляє підключення до сервера."""

        session = SFactory.create(websocket)        
        adress = session.websocket.remote_address
        path = websocket.request.path

        print(f"Підключення від {adress}|{path} до сервера оновлень.")
                
        await self.hundler(session, path)
        
        await session.close()
        print(f"Відключення {adress}|{path} від сервера оновлень.")            

#---------------------------------------------------------------------------

if __name__ == "__main__":

    default = {
        "Мережа": {"ip": "0.0.0.0", "port": 8080}
    }

    with Config(folders.base_dir) as cfg:
        cfg.modify(default, False)

        server = UpdateServer(folders, port=cfg["Мережа"]["port"], ip=cfg["Мережа"]["ip"])
    
    server.start()
        


    



