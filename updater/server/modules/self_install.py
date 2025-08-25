#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "self_install"
priority = 4

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import os
import sys
import subprocess

#---------------------------------------------------------------------------

if os.name == "nt":

    import utils

    modules_install = {
        "win32com.client": "pywin32"
    }

    for library, name in modules_install.items():
        utils.install_module(library, name)

    from win32com.client import Dispatch

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

self_init = False

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(server):
    """Ініціалізує модуль."""

    if os.name == "nt":
        _add_to_startup()
    else:
        _add_xinitrc_start_up()

    global self_init
    self_init = True
   
def self_deinit():
    """Деініціалізує модуль."""

    global self_init
    self_init = False

#---------------------------------------------------------------------------

def _add_to_startup():
    startup_dir = os.path.join(
        os.environ["APPDATA"],
        r"Microsoft\Windows\Start Menu\Programs\Startup"
    )

    shortcut_name = os.path.splitext(os.path.basename(sys.argv[0]))[0] + ".lnk"
    shortcut_path = os.path.join(startup_dir, shortcut_name)

    python_exe = sys.executable
    script_path = os.path.abspath(sys.argv[0])

    if os.path.exists(shortcut_path):
        return

    shell = Dispatch("WScript.Shell")
    shortcut = shell.CreateShortCut(shortcut_path)
    shortcut.Targetpath = python_exe
    shortcut.Arguments = f'"{script_path}"'
    shortcut.WorkingDirectory = os.path.dirname(script_path)
    shortcut.IconLocation = python_exe
    shortcut.save()

    print(f"Автозавантаження створене: {shortcut_path}")    

def _add_xinitrc_start_up():
    home_path = os.path.expanduser("~")
    xinitrc_path = os.path.join(home_path, ".xinitrc")

    python_command = f"python3 {os.path.abspath(sys.argv[0])} &\n"

    with open(xinitrc_path, 'r') as file:
        lines = file.readlines()

    if any(python_command.strip() in line for line in lines):
        return

    for i, line in enumerate(lines):
        if line.strip() == "cd /home/profex/":
            if "server.py" in lines[i+1].strip():
                lines[i+1] = python_command

            else:
                lines.insert(i+1, python_command)

            break

    with open(xinitrc_path, 'w') as file:
        file.writelines(lines)

    print(f"Автозавантаження створене: {python_command}")        