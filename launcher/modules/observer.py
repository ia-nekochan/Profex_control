#---------------------------------------------------------------------------
#   Інформація о модулі
#---------------------------------------------------------------------------

name = "observer"
priority = 7

#---------------------------------------------------------------------------
#   Встановлюємо й ініціалізуємо сторонні бібліотеки
#---------------------------------------------------------------------------

import asyncio
from datetime import datetime, time
import subprocess
from PySide6.QtCore import QThread, Signal, Qt, QObject
from PySide6.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPixmap, QFontMetrics
import session as Session

#---------------------------------------------------------------------------
#   Глобальні змінні
#---------------------------------------------------------------------------

main_app = None
profex_module = None
devices_status_manager = None

#---------------------------------------------------------------------------
#   Ініціалізація модуля
#---------------------------------------------------------------------------

def self_init(app):
    """Ініціалізує модуль observer."""
    
    global main_app, devices_status_manager, profex_module

    main_app = app
    profex_module = app.modules.get("Profex")
    
    devices_status_manager = DevisesStatusManager()
    devices_status_manager.run()
    
#---------------------------------------------------------------------------

class ObserverThread(QThread):
    """Потік для асинхронного моніторингу пристроїв."""
    
    def __init__(self, list_device):
        super().__init__()

        self.list_device = list_device
        self.loop = asyncio.new_event_loop()

    def run(self):
        """Запускає асинхронний цикл."""

        asyncio.set_event_loop(self.loop)

        self.loop.run_until_complete(self._run())
        self.loop.run_forever()

    async def _run(self):
        """Асинхронний цикл для моніторингу пристроїв."""

        for device in self.list_device.list():
            if not hasattr(device, "observer"):
                self.loop.create_task(self._add_device(device))

    async def _add_device(self, device):
        """Асинхронно додає пристрій до моніторингу."""

        observer = Observer(device)
        device.observer = observer
        await observer.run()

    async def _remove_device(self, device):
        """Асинхронно видаляє пристрій з моніторингу."""

        if device.observer:
            device.observer.stop = True
            device.observer = None

    def add_device(self, device):
        asyncio.run_coroutine_threadsafe(self._add_device(device), self.loop)

    def remove_device(self, device):
        asyncio.run_coroutine_threadsafe(self._remove_device(device), self.loop)

#---------------------------------------------------------------------------

class Observer(QObject):
    """Спостерігач за пристроєм."""

    devises = {}
    
    def __init__(self, device):
        super().__init__()

        self.device = device
        self.status = ObserverStatus(device)
        
        self.stop = False
        self.timer_info = self.timer()
        self.timer_cash_register = self.timer()

    async def run(self):
        """Запускає асинхронний моніторинг пристрою."""

        while not self.stop:
            try:
                self.session = await Session.SFactory.connect(self.device.ip, self.device.port, "observer/start")
                await self.setup_settings(await self.session.recive())
                await self.ping()
            except Exception as e:
                self.status.toogle_online(False)
                print(e)

            await asyncio.sleep(5)
    
    async def setup_settings(self, settings):
        """Налаштовує параметри пристрою."""       
        settings = settings.get("settings_info", {})
        self.device.settings = settings
        
    async def ping(self):   
        """Асинхронно пінгує пристрій."""

        self.status.toogle_online(True)
        while not self.stop and self.session.open:
            await self.session.websocket.send(b"ping")
            response = await self.session.websocket.recv()

            if next(self.timer_info):
                if next(self.timer_cash_register) and self.chek_observ_cash_register:
                    self.status.cash_register = await self.ping_ip(self.ip_cash_register)
                elif not self.chek_observ_cash_register:
                    self.status.cash_register = True

                await self.session.websocket.send(b"info")
                self.status.info(await self.session.recive())
                
            await asyncio.sleep(3)

    async def ping_ip(self, ip, count=4, timeout=1000):
        command = ['ping', ip, '-n', str(count), '-w', str(timeout)]
        proc = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        stdout, stderr = await proc.communicate()
        output = stdout.decode("utf-8", errors='ignore')

        return "TTL=" in output

    def timer(self, time=10):
        """Асинхронний таймер для моніторингу пристрою."""

        yield True

        cycle = 0
        while True:
            cycle += 1

            if cycle >= time:
                cycle = 0
                yield True

            else:
                yield False
    
    @property
    def ip_cash_register(self):
        """Повертає IP касового апарату."""
        return self.device.settings.get("Exellio_ip", None)

    @property
    def chek_observ_cash_register(self):
        """Перевіряє, чи потрібно спостерігати за касовим апаратом."""
        return self.device.settings.get("Observ_Exellio", False)

#---------------------------------------------------------------------------

class ObserverStatus():
    """Менеджер статусу пристрою."""

    def __init__(self, device):
        """Менеджер статусу пристрою."""

        self.device = device

        self.online = False        
        self.cash_register = True

        self.mono_errors = 0
        self._prev_mono_errors = 0
        self.rebootes = 0        
      
    def toogle_online(self, status):
        """Перемикає статус онлайн."""

        if self.online != status:
            self.online = status
            devices_status_manager.update_online.emit(self)

    def info(self, info):
        """Оновлює інформацію про пристрій."""

        self.rebootes = info.get("rebootes_now", 0)

        self._prev_mono_errors = self.mono_errors
        self.mono_errors = info.get("mono_errors_len", 0)

        devices_status_manager.update_rebootes.emit(self)
        devices_status_manager.update_errors.emit(self)
    
    @property
    def error(self):
        """Повертає True, якщо є помилки."""
        if self.online:
            return self.mono_errors > 0 or not self.cash_register
        return False

    @property
    def new_mono_error(self):
        """Повертає True, якщо є нові помилки."""
        return self.mono_errors > self._prev_mono_errors

#---------------------------------------------------------------------------

class DevisesStatusManager(QObject):
    """Менеджер статусу пристроїв."""

    update_online = Signal(object)
    update_rebootes = Signal(object)
    update_errors = Signal(object)

    colors = {
        "Оффлайн": QBrush(QColor("#FF7F7F")),
        "Онлайн": QBrush(QColor("#90EE90")),
        "Помилка": QBrush(QColor("#FFFF99"))
    }

    def __init__(self):   
        super().__init__()

        self.update_online.connect(self.change_online)
        self.update_rebootes.connect(self.change_rebootes)
        self.update_errors.connect(self.change_errors)

        self.list_device = profex_module.ui.list_device

        for device in self.list_device.list():
            self.set_status(device, "Оффлайн")

    def run(self):
        """Запускає потік моніторингу пристроїв."""
        self.observ_tread = ObserverThread(self.list_device)
        self.observ_tread.start()

    def add_device(self, device):
        self.observ_tread.add_device(device)

    def remove_device(self, device):
        self.observ_tread.remove_device(device)

    def change_online(self, status):
        """Оновлює статус онлайн пристрою."""

        if status.online:
            self.set_status(status.device, "Онлайн")

        else:
            self.set_status(status.device, "Оффлайн")
            if not time_cancel():
                main_app.show_error_notification(
                    "Втрата зв'язку!", 
                    f"Пристрій {status.device.name} - {status.device.ip}...")
    
    def change_rebootes(self, status):
        """Оновлює кількість перезавантажень пристрою."""

        if status.rebootes > 0:
            status.device.add_icon("rebootes", create_number_icon(status.rebootes))
        else:
            status.device.remove_icon("rebootes")

    def change_errors(self, status):
        """Оновлює кількість помилок пристрою."""
        
        if status.new_mono_error:
            if not time_cancel():
                main_app.show_warn_notification(
                   "Знайдено помилку mono!",
                   f"Пристрій {status.device.name} - {status.device.ip}...")
                self.set_status(status.device, "Помилка")
        
            status.device.add_icon("mono_error", main_app.load_icon_from_base64(images_base64["mono_error"]))
        
        elif status.mono_errors == 0:
            status.device.remove_icon("mono_error")

        if not status.cash_register:
            status.device.add_icon("cash_register", main_app.load_icon_from_base64(images_base64["cash_register"]))
            self.set_status(status.device, "Помилка") 
        
        else:
            status.device.remove_icon("cash_register")

        if not status.error:
            self.set_status(status.device, "Онлайн")

    def set_status(self, device, status):
        device.set_color(self.colors[status])
        device.set_status(status)

#---------------------------------------------------------------------------

def create_number_icon(number, size=16, margin=2):
    """Создаёт иконку с максимально крупной цифрой в центре."""

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QColor("red"))

    text = str(number)
    max_font_size = size  
    font_size = max_font_size
    while font_size > 1:
        font = QFont("Arial", font_size)
        font.setBold(True)
        fm = QFontMetrics(font)
        rect = fm.boundingRect(text)
        if rect.width() <= size - 2 * margin and rect.height() <= size - 2 * margin:
            break
        font_size -= 1

    font = QFont("Arial", font_size)
    font.setBold(True)
    painter.setFont(font)

    rect = pixmap.rect().adjusted(margin, margin, -margin, -margin)
    painter.drawText(rect, Qt.AlignCenter, text)
    painter.end()

    return QIcon(pixmap)

#---------------------------------------------------------------------------

def time_cancel():
    now = datetime.now().time()
    return time(19, 0) <= now or now < time(8, 0)

#---------------------------------------------------------------------------

images_base64 = {
    "mono_error": "iVBORw0KGgoAAAANSUhEUgAAAA4AAAAOCAYAAAAfSC3RAAAACXBIWXMAAAsTAAALEwEAmpwYAAAAoElEQVR4nLWNMQ5BQRRFj1b0EgViCxLt38i3DgtgBzZAq1RYAtW3hy82IBIdI08umUxmPlO4ySnm3Xsy8IfMRFa6wAW4Ar0ccQ04sfpVGgN3T3wAk29SC9hL2Aqnm3XJTL2fluL9LlNSG6gbxDPQiYkLb+QiojEPpSFwC0YH4d9sY9tPNsHA2InwbttXikhpnESsM4cqUTZxNLEPjDIZPAEkkFSc77erHgAAAABJRU5ErkJggg==",
    "cash_register": "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAACXBIWXMAAAsTAAALEwEAmpwYAAAAqklEQVR4nMWRwQnCQBBF3zWgVViBh6DYhliFFiAmDRkEq9GbB0MunrSCRAb+IW42i3PKhw+78//8nWXgF3Mg1znXvV9bAjMS2AIt8AAa4CU2qrXyjOIAXIANkAELMVPNtP1Y8wnogCrxQCXPMSZ+HAHvmNg5mQwogBq4ik+g9ASUQUDtDSgmmWDn5ABnrekfmneAe2RVNnY4uvEWC1hL6Bvt78aweRULmAZfsyxqDpUZAKAAAAAASUVORK5CYII="
    }