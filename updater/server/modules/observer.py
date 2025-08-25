#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "observer"
priority = 7

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import asyncio

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_server = None

profex_module = None
info_module = None

self_init = False

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(server):
    """Ініціалізує модуль."""

    global profex_module
    profex_module = server.modules.get("Profex")

    global info_module
    info_module = server.modules.get("info")
    if not info_module or not info_module.self_init:
        info_module = None

    global self_init
    self_init = True
        
def self_deinit():
    """Деініціалізує модуль Profex."""

    global self_init
    self_init = False

#---------------------------------------------------------------------------
#   Команди для отримання логів
#---------------------------------------------------------------------------

async def start(client):
    """Запускає слідкування за сервером."""

    try:
        await client.session.send(info_module.settings_info())

        while client.session.open:
            response = await client.session.websocket.recv()
            if response == b"info":
                await response_info(client)
                continue
        
            await ping(client)

            await asyncio.sleep(3)

    except Exception as e:
        raise Exception(f"Помилка в модулі observer: {e}")
    
async def ping(client):
    """Відправляє ping клієнту для перевірки з'єднання."""
    
    await client.session.websocket.send(b"pong")

async def response_info(client):
    """Відповідає на запит інформацією."""
    
    if not info_module:
        await client.send({"error_ob": "Модуль info не знайдено"})
        return
    
    def executor_get_info(): 
        package = {}
        package.update(info_module.rebootes_now())
        package.update(info_module.mono_errors_len())

        return package
        
    loop = asyncio.get_event_loop()
    package = await loop.run_in_executor(None, executor_get_info)

    await client.send(package)

