import os
import sys
import time
from annotated_types import T
from cryptography.fernet import Fernet

key = b'8gGD0x1gP0mLA2SOmH4FO8QsQ3A5AXRlB71XZBKnqjA='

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



class ManagerFolders:
    """Клас для управління папками."""

    def __init__(self, modules_foler_name="modules", packages_dir_nam="packages"):
        self.base_dir = self.get_base_dir()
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
        sys.path.insert(0, self.package_dir)



if __name__ == "__main__":
    folders = ManagerFolders()
    folders.append_dirs_on_sys()

    import session as Session
    from config import Config
    
    loop = Session.Loop()
    with Config(folders.base_dir) as cfg:
        info = get_cashiers_info(cfg)
    
    act = input("Яка дія?: ")

    if act.lower() == "exit":
        sys.exit(0)

    elif act.lower() == "update":       
        for name, (ip, port) in info.items():
            try:
                print(f"Каса: {name}, Хост: {ip}, Порт: {port}")

                session = loop.run(Session.SFactory.connect(
                    ip=ip, 
                    port=port, 
                    path="updater/update"))
                loop.run(session.recive())
            except:
                continue
                
            time.sleep(1)

    elif act.lower() == "file":
        file_path = input("Введіть шлях до файлу: ").strip('"')
        if os.path.exists(file_path):
            with open(file_path, 'rb') as file:
                data = file.read()
            print(f"Файл {file_path} прочитано.")

        else:
            raise FileNotFoundError(f"Файл {file_path} не знайдено.")

        cipher = Fernet(key)

        passwds = [input("Пароль1: "),
                input("Пароль2: ")]

        for name, (ip, port) in info.items():
            try:
                print(f"Каса: {name}, Хост: {ip}, Порт: {port}")

                for password in passwds:
                    try:
                        session = loop.run(Session.SFactory.connect(
                            ip=ip, 
                            port=port, 
                            path="control/change_server_file",
                            accses="root"))               

                        succses = False
                
                        loop.run(session.send_bdate(cipher.encrypt(password.encode())))
                        loop.run(session.send_bdate(data))
                        if "success" in loop.run(session.recive()):
                            succses = True

                            break

                    except Exception as e:
                        continue
            
                if not succses:
                    print("Пароль не прийнято. Спробуйте ще раз.")
                    continue

                time.sleep(1)

            except Exception as e:
                print(f"Помилка при відправці файлу на {name}: {e}")
