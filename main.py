import warnings
from cryptography.utils import CryptographyDeprecationWarning
warnings.filterwarnings("ignore", category=CryptographyDeprecationWarning)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
import atexit
import copy
import ctypes
import ctypes.wintypes as wt
from ctypes import wintypes
import hashlib
import importlib.util
import json
import logging
import os
import psutil
import signal
import ssl
import subprocess
import sys
import time
import uuid
import winreg

try:
    import win32api
except ImportError:
    win32api = None
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from threading import Lock, Thread
from typing import Dict, Any, Optional
from urllib.parse import parse_qs, urlsplit

from cryptography import x509
from cryptography.hazmat.primitives import hashes

from mitmproxy import certs, http, options, ctx
from mitmproxy.certs import CertStore
from mitmproxy.tools.dump import DumpMaster
from mitmproxy.tools.web.master import WebMaster

from handlers.cosmetics import fetch_athena_cosmetics

# blurl and playlist not available in this version
blurl = None
playlist = None

from modifications import background, cloudstorage_universal, contentpages, habanero, lightswitch, mcp, motd, storefront, xmpp, account, versioncheck
# Use cloudstorage_universal as cloudstorage
cloudstorage = cloudstorage_universal

debug = "-debug" in sys.argv
main_loop = None
shutdown_event = None

athena_items: Dict[str, Any] = {}
common_core_items: Dict[str, Any] = {}

_mitmproxy_task = None
_mitm_master = None
_shutdown_executed = False
_shutdown_started = False
_fortnite_detected = False

if getattr(sys, 'frozen', False):
    INTERNAL_ASSETS_DIR = Path(sys._MEIPASS)
else:
    INTERNAL_ASSETS_DIR = Path(__file__).parent

# Windows ctypes setup for tray icon
user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32
kernel32 = ctypes.windll.kernel32
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
user32.PostMessageW.restype = wt.BOOL
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
user32.LoadImageW.restype = wt.HANDLE
user32.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]

WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
WM_QUIT = 0x0012
WM_COMMAND = 0x0111
WM_NULL = 0x0000
WM_RBUTTONUP = 0x0205
WM_USER = 0x0400
WM_TRAYICON = WM_USER + 1
NIM_ADD = 0x00000000
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
IDI_APPLICATION = 32512
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040
IDM_EXIT = 1001
MF_STRING = 0x00000000
TPM_RETURNCMD = 0x0100
TPM_RIGHTBUTTON = 0x0002
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, WPARAM, LPARAM)

class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ('cbSize', wt.DWORD),
        ('hWnd', wt.HWND),
        ('uID', wt.UINT),
        ('uFlags', wt.UINT),
        ('uCallbackMessage', wt.UINT),
        ('hIcon', wt.HICON),
        ('szTip', wt.WCHAR * 128),
        ('dwState', wt.DWORD),
        ('dwStateMask', wt.DWORD),
        ('szInfo', wt.WCHAR * 256),
        ('uVersion', wt.UINT),
        ('szInfoTitle', wt.WCHAR * 64),
        ('dwInfoFlags', wt.DWORD),
        ('guidItem', ctypes.c_byte * 16),
        ('hBalloonIcon', wt.HICON),
    ]

class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ('style', wt.UINT),
        ('lpfnWndProc', WNDPROC),
        ('cbClsExtra', ctypes.c_int),
        ('cbWndExtra', ctypes.c_int),
        ('hInstance', wt.HINSTANCE),
        ('hIcon', wt.HICON),
        ('hCursor', wt.HANDLE),
        ('hbrBackground', wt.HANDLE),
        ('lpszMenuName', wt.LPCWSTR),
        ('lpszClassName', wt.LPCWSTR),
    ]

_tray_state = {'hwnd': None, 'on_exit': None, 'atexit_registered': False, 'icon': None}

# Fallback for SetConsoleCtrlHandler using ctypes if win32api is not available
if win32api is None and os.name == 'nt':
    try:
        kernel32 = ctypes.windll.kernel32
        PHANDLER_ROUTINE = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)
        def ctypes_set_console_ctrl_handler(handler):
            kernel32.SetConsoleCtrlHandler.argtypes = [PHANDLER_ROUTINE, ctypes.c_int]
            kernel32.SetConsoleCtrlHandler.restype = ctypes.c_int
            return kernel32.SetConsoleCtrlHandler(PHANDLER_ROUTINE(handler), 1)
    except Exception:
        ctypes_set_console_ctrl_handler = None
else:
    ctypes_set_console_ctrl_handler = None

def is_frozen():
    return getattr(sys, 'frozen', False)

def app_dir():
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

def resource_dir():
    if is_frozen():
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass:
            return Path(meipass)
    return app_dir()

def _dedupe(paths):
    seen = set()
    result = []
    for path in paths:
        resolved = path.resolve() if path.exists() else path.absolute()
        key = str(resolved).lower()
        if key not in seen:
            seen.add(key)
            result.append(path)
    return result

def data_candidates(filename):
    name = Path(filename)
    if name.is_absolute():
        return [name]
    candidates = [app_dir() / name]
    if is_frozen():
        candidates.append(Path.cwd() / name)
        candidates.append(resource_dir() / name)
    else:
        candidates.append(Path.cwd() / name)
    return _dedupe(candidates)

def find_data_file(filename):
    for path in data_candidates(filename):
        if path.is_file():
            return path
    filename_lower = filename.lower()
    for path in data_candidates(filename):
        if path.name.lower() == filename_lower and path.is_file():
            return path
    for candidate in data_candidates(filename):
        parent = candidate.parent
        if parent.is_dir():
            for file in parent.iterdir():
                if file.is_file() and file.name.lower() == filename_lower:
                    return file
    return None

def data_path(filename):
    found = find_data_file(filename)
    if found is not None:
        return found
    return data_candidates(filename)[0]

def write_path(filename):
    name = Path(filename)
    if name.is_absolute():
        return name
    return app_dir() / name

def set_proxy_settings(proxy_server: str, enable_proxy: int):
    reg_path = r'Software\Microsoft\Windows\CurrentVersion\Internet Settings'
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, 'ProxyServer', 0, winreg.REG_SZ, proxy_server)
            winreg.SetValueEx(key, 'ProxyEnable', 0, winreg.REG_DWORD, enable_proxy)
        
        user32.SendMessageTimeoutW(65535, 26, 0, 'Environment', 0, 5000, None)
        wininet = ctypes.windll.wininet
        wininet.InternetSetOptionW(0, 39, None, 0)
        wininet.InternetSetOptionW(0, 37, None, 0)
    except Exception:
        pass

def kill_process_by_name(name: str):
    try:
        for proc in psutil.process_iter(['pid', 'name']):
            if name.lower() in proc.info['name'].lower():
                try:
                    proc.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
    except Exception:
        pass

def kill_processes_on_port(port: int):
    try:
        for proc in psutil.process_iter(['pid', 'name', 'connections']):
            if proc.info.get('pid') == os.getpid():
                continue
            if proc.info['connections']:
                for conn in proc.info['connections']:
                    if conn.laddr and conn.laddr.port == port:
                        try:
                            proc.kill()
                        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                            pass
    except Exception:
        pass

def on_exit():
    set_proxy_settings("", 0)
    processes_to_kill = [
        "FortniteClient-Win64-Shipping_EAC_EOS.exe",
        "FortniteClient-Win64-Shipping.exe",
        "FortniteLauncher.exe",
        "EpicGamesLauncher.exe"
    ]
    for process_name in processes_to_kill:
        kill_process_by_name(process_name)

def _run_quiet(cmd: list):
    try:
        if os.name == 'nt':
            subprocess.run(cmd, check=False, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            subprocess.run(cmd, check=False, capture_output=True, text=True)
    except Exception:
        pass

def force_stop_everything_windows():
    global _shutdown_executed
    if _shutdown_executed:
        return

    _shutdown_executed = True

    processes_to_kill = [
        'mitmproxy.exe',
        'mitmdump.exe',
        'FortniteClient-Win64-Shipping.exe',
        'FortniteClient-Win64-Shipping_EAC_EOS.exe',
        'FortniteClient-Win64-Shipping_EAC.exe',
        'EasyAntiCheat.exe',
        'EasyAntiCheat_EOS.exe',
        'BEService.exe',
        'BEClient_x64.exe',
        'EOSBootStrapper.exe',
        'EOSOverlayRenderer-Win64-Shipping.exe',
        'EpicOnlineServicesUserHelper.exe',
        'EpicOnlineServicesHost.exe',
        'EpicGamesLauncher.exe'
    ]

    for process in processes_to_kill:
        _run_quiet(['taskkill', '/f', '/im', process])

    try:
        set_proxy_settings('', 0)
    except Exception:
        pass

    for reg_path in [
        'Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings',
        'Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings\\Connections',
        'Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings\\LAN Proxy'
    ]:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
                for value_name in ['ProxyServer', 'ProxyEnable', 'ProxyOverride', 'AutoConfigURL', 'ProxySettings']:
                    try:
                        winreg.DeleteValue(key, value_name)
                    except FileNotFoundError:
                        pass
        except (OSError, FileNotFoundError):
            continue

    try:
        reg_path = 'Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings'
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, 'ProxyEnable', 0, winreg.REG_DWORD, 0)
    except (OSError, FileNotFoundError):
        pass

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings\\Connections', 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, 'DefaultConnectionSettings', 0, winreg.REG_BINARY, b'\x00')
    except (OSError, FileNotFoundError):
        pass

    _run_quiet(['ipconfig', '/flushdns'])

def _sigint_handler(_signum, _frame):
    global _shutdown_started
    if _shutdown_started:
        return

    _shutdown_started = True
    try:
        if shutdown_event is not None:
            shutdown_event.set()
    except Exception:
        pass
    
    try:
        if main_loop is not None:
            def _cancel_tasks_and_shutdown_master():
                try:
                    if _mitmproxy_task is not None:
                        _mitmproxy_task.cancel()
                except Exception:
                    pass
                master = _mitm_master
                if master is not None:
                    shutdown_fn = getattr(master, 'shutdown', None)
                    if callable(shutdown_fn):
                        shutdown_fn()
            
            main_loop.call_soon_threadsafe(_cancel_tasks_and_shutdown_master)
    except Exception:
        pass
    
    if os.name == 'nt':
        force_stop_everything_windows()

# Tray icon functions
def _load_icon(path):
    if path:
        handle = user32.LoadImageW(None, str(path), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
        if handle:
            _tray_state['icon'] = handle
            return handle
    return user32.LoadIconW(None, IDI_APPLICATION)

def _remove_icon(hwnd):
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd
    shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))

def _show_menu(hwnd):
    menu = user32.CreatePopupMenu()
    user32.AppendMenuW(menu, MF_STRING, IDM_EXIT, 'Exit')
    point = wt.POINT()
    user32.GetCursorPos(ctypes.byref(point))
    user32.SetForegroundWindow(hwnd)
    cmd = user32.TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON, point.x, point.y, 0, hwnd, None)
    user32.DestroyMenu(menu)
    user32.PostMessageW(hwnd, WM_NULL, 0, 0)
    if cmd == IDM_EXIT:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

def _wnd_proc(hwnd, msg, wparam, lparam):
    if msg == WM_TRAYICON and lparam == WM_RBUTTONUP:
        _show_menu(hwnd)
        return 0
    if msg == WM_COMMAND and wparam == IDM_EXIT:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        return 0
    if msg == WM_CLOSE:
        user32.DestroyWindow(hwnd)
        return 0
    if msg == WM_DESTROY:
        _remove_icon(hwnd)
        _tray_state['hwnd'] = None
        user32.PostQuitMessage(0)
        return 0
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

def _tray_loop(tooltip, icon_path):
    hinstance = kernel32.GetModuleHandleW(None)
    class_name = 'ProxyTrayWnd'
    icon = _load_icon(icon_path)
    wndproc = WNDPROC(_wnd_proc)
    wc = WNDCLASSW()
    wc.lpfnWndProc = wndproc
    wc.hInstance = hinstance
    wc.hIcon = icon
    wc.lpszClassName = class_name
    user32.RegisterClassW(ctypes.byref(wc))
    hwnd = user32.CreateWindowExW(0, class_name, tooltip, 0, 0, 0, 0, None, None, hinstance, None)
    if not hwnd:
        return
    _tray_state['hwnd'] = hwnd
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd
    nid.uID = 1
    nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
    nid.uCallbackMessage = WM_TRAYICON
    nid.hIcon = icon
    nid.szTip = tooltip
    shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
    msg = wt.MSG()
    while True:
        result = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if result <= 0:
            break
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessage(ctypes.byref(msg))
    _remove_icon(hwnd)
    _tray_state['hwnd'] = None
    on_exit = _tray_state.get('on_exit')
    if callable(on_exit):
        try:
            on_exit()
        except Exception:
            pass

def is_fortnite_agent(func):
    def wrapper(self, flow: http.HTTPFlow):
        user_agent = flow.request.headers.get("User-Agent", "")
        url_lower = flow.request.pretty_url.lower()
        fortnite_indicators = [
            "Fortnite" in user_agent,
            "EpicGamesLauncher" in user_agent,
            "FortniteClient" in user_agent,
            "epicgames" in url_lower,
            "fortnite" in url_lower,
            "epicgames.com" in url_lower,
            "cloudstorage" in url_lower,
            "api.cloudstorage" in url_lower
        ]
        if any(fortnite_indicators):
            return func(self, flow)
        else:
            return
    return wrapper

@is_fortnite_agent
def account_request(self, flow: http.HTTPFlow):
    pass

@is_fortnite_agent
def account_response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url.lower()
    if url.endswith('game.ini') or '/game.ini' in url:
        flow.response = http.Response.make(200, DefaultGame, {"Content-Type": "text/plain"})
    elif url.endswith('engine.ini') or '/engine.ini' in url:
        flow.response = http.Response.make(200, DefaultEngine, {"Content-Type": "text/plain"})

@is_fortnite_agent
def versioncheck_response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method
    if method != "GET":
        return
    if "versioncheck" not in url:
        return
    flow.response = http.Response.make(200, '{"type":"NO_UPDATE","version":"++Fortnite+Release-43.10-CL-60118918","allowedVersions":["*"],"message":"You are up to date.","app":"Fortnite"}', {"Content-Type": "application/json"})

def stop_tray():
    hwnd = _tray_state.get('hwnd')
    if hwnd:
        try:
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        except Exception:
            pass

def start_tray(tooltip="Fortnite Proxy", on_exit=None, icon_path=None):
    if os.name != 'nt':
        return None
    _tray_state['on_exit'] = on_exit
    if not _tray_state['atexit_registered']:
        atexit.register(stop_tray)
        _tray_state['atexit_registered'] = True
    thread = Thread(target=_tray_loop, args=(tooltip, icon_path), daemon=True, name='tray-icon')
    thread.start()
    return thread

class Proxy:
    def __init__(self, athena_items=None, common_core_items=None):
        self.athena_items = athena_items or {}
        self.common_core_items = common_core_items or {}
        self.last_fortnite_request_time = 0
        self.fortnite_detected_count = 0
        self.profileRevision = 1
        self.athena = {}
        self.athena_stats = None
        self.athena_account_id = ''
        self.athena_deployment_id = ''

    def request(self, flow: http.HTTPFlow):
        url = flow.request.pretty_url
        method = flow.request.method

        if any(domain in url for domain in ['epicgames.com', 'fortnite.com', 'eonfn.dev']) and method in ['GET', 'POST', 'PUT', 'PATCH']:
            self.last_fortnite_request_time = time.time()
            self.fortnite_detected_count += 1

        if account is not None:
            try:
                account.request(self, flow)
            except Exception:
                pass

        if playlist is not None:
            playlist.request(self, flow)
        if background is not None:
            background.request(self, flow)

    def response(self, flow: http.HTTPFlow):
        url = flow.request.pretty_url

        if account is not None:
            try:
                account.response(self, flow)
            except Exception:
                pass

        if background is not None:
            background.response(self, flow)
        if cloudstorage is not None:
            cloudstorage.response(self, flow)
        if contentpages is not None:
            contentpages.response(self, flow)
        if habanero is not None:
            habanero.response(self, flow)
        if lightswitch is not None:
            lightswitch.response(self, flow)
        if mcp is not None:
            mcp.response(self, flow)
        if motd is not None:
            motd.response(self, flow)
        if storefront is not None:
            storefront.response(self, flow)
        if versioncheck is not None:
            try:
                versioncheck.response(self, flow)
            except Exception:
                pass
        if xmpp is not None:
            xmpp.response(self, flow)

    def websocket_message(self, flow: http.HTTPFlow):
        xmpp.websocket_message(self, flow)

def is_certificate_installed() -> bool:
    try:
        ca_cert = CertStore.from_store(
            path=os.path.expanduser("~/.mitmproxy/"),
            basename="mitmproxy",
            key_size=2048
        ).default_ca

        if not ca_cert:
            return False

        mitm_fingerprint = ca_cert.fingerprint()

        for cert_der, _, _ in ssl.enum_certificates("ROOT"):
            cert_obj = x509.load_der_x509_certificate(cert_der)
            if cert_obj.fingerprint(hashes.SHA256()) == mitm_fingerprint:
                return True
        return False
    except Exception:
        return False

async def install_certificate():
    cert_path = os.path.expanduser("~/.mitmproxy/mitmproxy-ca-cert.cer")
    max_attempts = 5
    attempts = 0

    while not is_certificate_installed() and attempts < max_attempts:
        try:
            subprocess.run([
                "certutil.exe",
                "-user",
                "-addstore",
                "Root",
                cert_path
            ], check=True, capture_output=True)
            break
        except subprocess.CalledProcessError:
            attempts += 1
            await asyncio.sleep(1)
        except FileNotFoundError:
            break
        except Exception:
            attempts += 1
            await asyncio.sleep(1)

async def is_fortnite_running() -> bool:
    fortnite_processes = [
        'FortniteClient-Win64-Shipping_EAC_EOS.exe',
        'FortniteClient-Win64-Shipping_EAC.exe',
        'FortniteClient-Win64-Shipping.exe',
        'FortniteLauncher.exe'
    ]
    try:
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] in fortnite_processes:
                return True
        return False
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False

async def run_mitmproxy(proxy: Proxy):
    global _mitm_master
    
    logging.getLogger('mitmproxy').setLevel(logging.CRITICAL)
    logging.getLogger('mitmproxy.websocket').setLevel(logging.CRITICAL)
    logging.getLogger('websockets').setLevel(logging.CRITICAL)
    logging.getLogger('mitmproxy.proxy').setLevel(logging.CRITICAL)
    logging.getLogger('mitmproxy.server').setLevel(logging.CRITICAL)
    
    try:
        opts = options.Options(listen_host='127.0.0.1', listen_port=1942)
        if debug:
            master = WebMaster(opts, with_termlog=True)
            master.options.web_open_browser = True
        else:
            master = DumpMaster(opts, with_termlog=False, with_dumper=False)
        
        _mitm_master = master
        master.addons.add(proxy)
        set_proxy_settings('127.0.0.1:1942', 1)
        await master.run()
        return master
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print(f'Mitmproxy error: {e}')
        raise

async def run_proxy():
    global main_loop, shutdown_event, athena_items, common_core_items, _mitmproxy_task

    shutdown_event = asyncio.Event()
    main_loop = asyncio.get_running_loop()

    try:
        athena, common_core = fetch_athena_cosmetics()
        athena_items.update(athena)
        common_core_items.update(common_core)
        print(f"Loaded {len(athena_items)} Athena items and {len(common_core_items)} core items.")
    except Exception as e:
        print(f"Error fetching cosmetics: {e}")

    proxy = Proxy(
        athena_items=athena_items,
        common_core_items=common_core_items
    )

    fortnite_detected = False
    fortnite_stopped_at = None
    mitmproxy_task = None

    try:
        # Signal handlers are set in main thread, not here
        # if hasattr(signal, 'SIGINT'):
        #     signal.signal(signal.SIGINT, _sigint_handler)
        # if hasattr(signal, 'SIGTERM'):
        #     signal.signal(signal.SIGTERM, _sigint_handler)

        # if win32api is not None and hasattr(win32api, 'SetConsoleCtrlHandler'):
        #     win32api.SetConsoleCtrlHandler(lambda s: (_sigint_handler(s, None), True)[1], True)
        # elif ctypes_set_console_ctrl_handler is not None:
        #     ctypes_set_console_ctrl_handler(lambda s: (_sigint_handler(s, None), True)[1])

        kill_process_by_name("EpicGamesLauncher.exe")

        while not shutdown_event.is_set():
            is_running = await is_fortnite_running()

            if is_running and not fortnite_detected:
                fortnite_detected = True
                fortnite_stopped_at = None
                kill_processes_on_port(1942)
                print("Fortnite detected! Starting proxy...", flush=True)

                try:
                    mitmproxy_task = asyncio.create_task(run_mitmproxy(proxy))
                    _mitmproxy_task = mitmproxy_task
                except Exception as e:
                    print(f'Error starting proxy: {e}')
            elif not is_running and fortnite_detected:
                fortnite_detected = False
                fortnite_stopped_at = time.time()
                set_proxy_settings('', 0)
                
                if mitmproxy_task:
                    mitmproxy_task.cancel()
                    mitmproxy_task = None
                    _mitmproxy_task = None
                
                try:
                    master = _mitm_master
                    if master is not None:
                        shutdown_fn = getattr(master, 'shutdown', None)
                        if callable(shutdown_fn):
                            shutdown_fn()
                except Exception:
                    pass
            elif not is_running and fortnite_stopped_at is not None and time.time() - fortnite_stopped_at >= 60:
                shutdown_event.set()

            await asyncio.sleep(2)

    except asyncio.CancelledError:
        pass
    except Exception:
        pass
    finally:
        shutdown_event.set()

        if mitmproxy_task:
            mitmproxy_task.cancel()
        
        try:
            master = _mitm_master
            if master is not None:
                shutdown_fn = getattr(master, 'shutdown', None)
                if callable(shutdown_fn):
                    shutdown_fn()
        except Exception:
            pass

        tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        for task in tasks:
            task.cancel()

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        if os.name == 'nt':
            force_stop_everything_windows()
        else:
            on_exit()

def start_async_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def install_cert():
        await install_certificate()

    loop.run_until_complete(install_cert())
    loop.run_until_complete(run_proxy())

def check_and_close_fortnite():
    fortnite_processes = [
        'FortniteClient-Win64-Shipping_EAC_EOS.exe',
        'FortniteClient-Win64-Shipping_EAC.exe',
        'FortniteClient-Win64-Shipping.exe',
        'FortniteLauncher.exe'
    ]
    
    found = False
    try:
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] in fortnite_processes:
                found = True
                try:
                    proc.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
    except Exception:
        pass
    
    return found

if __name__ == '__main__':
    print("Starting Fortnite Proxy...", flush=True)

    # Set up signal handlers in main thread
    try:
        if hasattr(signal, 'SIGINT'):
            signal.signal(signal.SIGINT, _sigint_handler)
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, _sigint_handler)

        if win32api is not None and hasattr(win32api, 'SetConsoleCtrlHandler'):
            win32api.SetConsoleCtrlHandler(lambda s: (_sigint_handler(s, None), True)[1], True)
        elif ctypes_set_console_ctrl_handler is not None:
            ctypes_set_console_ctrl_handler(lambda s: (_sigint_handler(s, None), True)[1])
    except Exception as e:
        print(f"Signal handler setup failed: {e}")

    check_and_close_fortnite()
    
    # Start tray icon on Windows
    if os.name == 'nt':
        try:
            tray_icon_path = INTERNAL_ASSETS_DIR / 'Images' / 'icon.ico'
            if getattr(sys, 'frozen', False) and not tray_icon_path.is_file():
                tray_icon_path = Path(sys.executable).resolve().parent / 'Images' / 'icon.ico'
            start_tray(
                tooltip="Fortnite Proxy",
                icon_path=tray_icon_path if tray_icon_path.is_file() else None,
                on_exit=lambda: (force_stop_everything_windows(), os._exit(0))
            )
        except Exception:
            pass
    
    proxy_thread = Thread(target=start_async_loop, daemon=True)
    proxy_thread.start()
    print("Proxy started. Waiting for Fortnite...", flush=True)

    # Keep main thread alive - don't join daemon thread, just wait indefinitely
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        _sigint_handler(None, None)
