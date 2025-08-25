#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "control"
priority = 6

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import asyncio
from datetime import datetime
import os
import shutil

#---------------------------------------------------------------------------

from utils import run_command, install_module

modules_install = {"pygame": "pygame"}

for library, name in modules_install.items():
    install_module(library, name)

import pygame

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_server = None

profex_module = None

bin_folder = None
main_profex_folder = None

device_block = False

self_init = False

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(server):
    """Ініціалізує модуль."""

    global main_server, profex_module
    main_server = server
    profex_module = server.modules.get("Profex")
    
    global bin_folder, main_profex_folder
    bin_folder = profex_module.bin_folder
    main_profex_folder = profex_module.main_profex_folder 
    
    _set_flags_func()

    global self_init
    self_init = True
        
def self_deinit():
    """Деініціалізує модуль Profex."""

    global self_init
    self_init = False

def _set_flags_func():    
    reboot.accsess = "root"
    db_repier.accsess = "root"
    block.accsess = "root"
    reboot_music.accsess = "root"
    install_server.accsess = "root"
    change_server_file.accsess = "root"
    write_settings_info.accsess = "root"

#---------------------------------------------------------------------------
#   Команди для отримання логів
#---------------------------------------------------------------------------

async def write_settings_info(client):
    """Записує інфомацію про довільні налаштування"""
    
    info = await client.session.recive()
    if len(info) > 1 and not "Налаштування" in info:
        return {"error": "Невірний формат даних. Очікується словник з інформацією про налаштуваня."}
    
    with main_server.config() as cfg:
        for s_key, s_value in info.items():
            cfg.value[s_key] = s_value

    return {"success": "Налаштування записано."}

async def reboot(client):
    """Перезавантажує сервер."""

    await client.send({"success": "Пристрій буде перезавантажено"})

    await _reboot(client)

    return {}

async def _reboot(client):
    """Виконує перезавантаження сервера."""

    command = ["shutdown", "/r", "/t", "0"] if os.name == "nt" else ["reboot"]

    if os.name == "nt":
        client.accsess.console(["taskkill", "/IM", "ARM.UI.exe", "/F"])
                
    else:
        os.system("killall start")       
    
    await asyncio.sleep(10)
    client.accsess.console(command)

#---------------------------------------------------------------------------

async def db_repier(client):
    """Відновлює базу даних."""

    db_file = "pos_client.fdb"
    bytes_file = await client.session.recive_bdata()  
        
    db_storage_folder = os.path.join(bin_folder, "db")
    db_file_path = os.path.join(db_storage_folder, db_file)

    now = datetime.now().strftime("%y.%d.%m")
    
    old_file_name = f"old_{now}_{db_file}"
    old_file_path = os.path.join(db_storage_folder, old_file_name)
    massage = {"success": "Заміна файлу успішно виконана"}

    try:
        os.rename(db_file_path, old_file_path)

        with open(db_file_path, "wb") as file:
            file.write(bytes_file)

        shutil.copystat(old_file_path, db_file_path)
        if hasattr(os, 'chown'):
            stat_info = os.stat(old_file_path)
            os.chown(db_file_path, stat_info.st_uid, stat_info.st_gid)

    except Exception as e:
        massage = {"error": f"Помилка при відновленні бази даних: {str(e)}"}
    
    await client.send(massage)   
    await _reboot(client)

async def block(client):
    """Блокує пристрій."""

    global device_block
    if device_block is True:
        await client.send({"success": "Пристрій розблоковано"})
        await _reboot(client)

    else:
        device_block = True
        await client.send({"success": "Пристрій заблоковано"})
        _device_block()   
        
def _device_block():
    """Блокує пристрій."""

    path = os.path.join(os.getcwd(), "wait.py")

    with open(path, "w", encoding="utf-8") as f:
        f.write(block_code)

    if os.name == "nt":
        os.system(f'start "" python "{path}"')

    else:
        os.system(f'python3 "{path}" &')
        
#---------------------------------------------------------------------------

async def reboot_music(client):
    """Перезапускає музичний плеєр."""

    try:
        run_command("mpc stop")
        run_command("mpc play")
        run_command("mpc repeat on")

    except Exception as e:
        return {"error": f"Помилка при перезапуску музичного плеєра: {str(e)}"}

#---------------------------------------------------------------------------

async def install_server(client):
    """Встановлює сервер музики."""

    info = main_server.modules.get("info")
    if os.name == "nt":
        return {"error": "Сервер музики не підтримується на Windows."}
    elif info.chekc_music_server() == {"music_server": "Знайдено в системі."}:
        return {"success": "Сервер музики вже встановлено."}        

    try:
        music_url = await client.session.recive_bdata().decode()

        run_command("sudo zypper install mpd")
        run_command("sudo zypper install mpclient")

        with open("/etc/mpd.conf", "r", encoding="utf-8") as file:
            lines = file.readlines()

        for i, line in enumerate(lines):
            if line.startswith("audio_output {"):
                lines[i:i+10] = [settings_audio, "\n"]
                break

        with open("/etc/mpd.conf", "w", encoding="utf-8") as file:
            file.writelines(lines)
 
        run_command("sudo systemctl restart mpd")
        run_command("sudo systemctl enable mpd")
        run_command(f"mpc add {music_url}")
        run_command("mpc repeat on")
        run_command("mpc play")

    except Exception as e:
        return {"error": f"Помилка при встановленні сервера: {str(e)}"}

#---------------------------------------------------------------------------

async def change_server_file(cleint):

    file_data = await cleint.session.recive_bdata()
    path = os.path.join(main_server.folders.base_dir, "server.pyw")
    with open(path, "wb") as file:
        file.write(file_data)

#---------------------------------------------------------------------------

settings_audio = """
audio_output {
        type            "alsa"
        name            "ALSA Device"
        device  "hw:0,0"
##      mixer_control   "Master"        # optional
        mixer_type      "software"      # optional
##      mixer_device    "default"       # optional
##      mixer_control   "PCM"           # optional
##      mixer_index     "0"             # optional
}
            """

block_code = """
import pygame
import sys

pygame.init()

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

WHITE = (255, 255, 255)
RED = (255, 0, 0)

font = pygame.font.SysFont(None, 120)
font_sattel = pygame.font.SysFont(None, 80)

text_original = font.render("Йде технічна робота!!!", True, RED)
text_rect_original = text_original.get_rect(center=screen.get_rect().center)

new_lines = ["", "Каса тимчасово не працює", "Не перезавантажуйте пристрій"]

text_new_lines = [font_sattel.render(line, True, RED) for line in new_lines]

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    screen.fill(WHITE)

    total_text_height = text_original.get_height() + sum(text.get_height() for text in text_new_lines)

    total_rect_height = 0
    screen_center = screen.get_rect().center
    screen_center = (screen_center[0], screen_center[1] - total_text_height // 2)
      
    screen.blit(text_original, (screen_center[0] - text_original.get_width() // 2, screen_center[1] + total_rect_height))
    total_rect_height += text_original.get_height()

    for text_surface in text_new_lines:
        screen.blit(text_surface, (screen_center[0] - text_surface.get_width() // 2, screen_center[1] + total_rect_height))
        total_rect_height += text_surface.get_height()

    pygame.display.flip()
                """