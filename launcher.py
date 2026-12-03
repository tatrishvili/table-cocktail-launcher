#!/usr/bin/env python3
"""
Lanceur de jeux pour la table cocktail MMI Reims.

- sert le menu (dossier web/) et les jeux web (dossier games/) sur http://localhost:3000
- lance les jeux Windows (.exe) et revient au menu quand ils se ferment
- surveille la table pendant une partie : joystick maintenu = retour au menu,
  aucune action pendant un moment = retour au menu
- ouvre le navigateur (Chrome ou Edge) en plein écran, mode kiosque

Aucune dépendance : seulement Python 3.9+ (bibliothèque standard).

    python launcher.py               serveur + navigateur en kiosque
    python launcher.py --no-browser  serveur seul (pour développer)
    python launcher.py --install     télécharge les jeux manquants (champ "download")
    python launcher.py --update      re-télécharge tous les jeux qui ont un champ "download"
"""

import argparse
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
GAMES = ROOT / "games"
IS_WINDOWS = sys.platform == "win32"

DEFAULT_CONFIG = {
    "port": 3000,
    # Partie en cours : retour au menu après ce nombre de secondes sans action (0 = jamais).
    "idleSeconds": 180,
    # Partie en cours : maintenir le joystick (ou Retour arrière) ce temps-là = retour au menu.
    # Un peu plus long que les 2 s du Table Cocktail Toolkit, qui quitte proprement avant.
    "holdSeconds": 3,
    # Menu : mode démo (attract) après ce nombre de secondes sans action.
    "menuIdleSeconds": 60,
    # "auto" (Chrome puis Edge), "chrome", "edge", ou le chemin complet d'un navigateur.
    "browser": "auto",
    # Remettre le jeu / le menu au premier plan (utile car le serveur n'a pas le focus).
    "focusFix": True,
}

THUMBNAILS = ("thumbnail.png", "thumbnail.jpg", "thumbnail.jpeg", "thumbnail.webp", "thumbnail.svg")


def log(*args):
    print(time.strftime("[%H:%M:%S]"), *args, flush=True)


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    path = ROOT / "config.json"
    if path.exists():
        try:
            cfg.update(json.loads(path.read_text(encoding="utf-8")))
        except Exception as e:  # noqa: BLE001
            log("config.json illisible, valeurs par défaut utilisées :", e)
    return cfg


# --------------------------------------------------------------------------- jeux

def read_info(folder: Path):
    info_path = folder / "info.json"
    if not folder.is_dir() or not info_path.exists():
        return None
    try:
        info = json.loads(info_path.read_text(encoding="utf-8-sig"))
    except Exception as e:  # noqa: BLE001
        log(f"{info_path} illisible :", e)
        return None
    return info


def load_games():
    games = []
    if not GAMES.exists():
        return games
    for folder in sorted(GAMES.iterdir()):
        info = read_info(folder)
        if info is None:
            continue
        gid = folder.name
        kind = info.get("type") or ("exe" if info.get("exe") else "web")
        game = {
            "id": gid,
            "title": info.get("title", gid),
            "description": info.get("description", ""),
            "authors": info.get("authors", ""),
            "players": info.get("players", ""),
            "year": info.get("year", ""),
            "color": info.get("color", ""),
            "order": info.get("order", 100),
            "type": kind,
            "thumbnail": None,
            "installed": False,
            "download": bool(info.get("download")),
        }
        if isinstance(game["authors"], list):
            game["authors"] = ", ".join(game["authors"])
        # Chemins relatifs à la page du menu (web/index.html) : marchent avec ce serveur
        # (menu servi à la racine) comme sur GitHub Pages (menu dans /web/).
        for name in THUMBNAILS:
            if (folder / name).exists():
                game["thumbnail"] = f"../games/{gid}/{name}"
                break
        if kind == "exe":
            exe = info.get("exe")
            game["installed"] = bool(exe) and (folder / exe).is_file()
        else:
            entry = info.get("web", "index.html")
            game["url"] = f"../games/{gid}/{entry}"
            game["installed"] = (folder / entry).is_file()
        games.append(game)
    games.sort(key=lambda g: (g["order"], g["title"].lower()))
    return games


def write_index():
    """Écrit games/games.json : la liste des jeux pour le menu en version site web (sans serveur)."""
    games = load_games()
    path = GAMES / "games.json"
    text = json.dumps(games, ensure_ascii=False, indent=2) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
        log(f"games/games.json mis à jour ({len(games)} jeux) : pense à le commit")
    return games


# --------------------------------------------------------------------------- Windows : table et fenêtres

if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    winmm = ctypes.WinDLL("winmm")
    user32 = ctypes.WinDLL("user32")
    kernel32 = ctypes.WinDLL("kernel32")

    class JOYINFOEX(ctypes.Structure):
        _fields_ = [(n, wintypes.DWORD) for n in (
            "dwSize", "dwFlags", "dwXpos", "dwYpos", "dwZpos", "dwRpos", "dwUpos", "dwVpos",
            "dwButtons", "dwButtonNumber", "dwPOV", "dwReserved1", "dwReserved2")]

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    JOY_RETURNALL = 0xFF
    VK_BACK = 0x08
    VK_MENU = 0x12
    KEYEVENTF_KEYUP = 0x2
    SW_RESTORE = 9

    winmm.joyGetPosEx.argtypes = [wintypes.UINT, ctypes.POINTER(JOYINFOEX)]
    winmm.joyGetPosEx.restype = wintypes.UINT
    winmm.joyGetNumDevs.restype = wintypes.UINT
    user32.GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.IsIconic.argtypes = [wintypes.HWND]


class TableReader:
    """Lit la table (joystick USB) directement via Windows, même quand un jeu a le focus."""

    def __init__(self):
        self.ids = []
        self.next_scan = 0.0
        self.last_input_tick = None

    def _scan(self):
        self.ids = []
        info = JOYINFOEX()
        info.dwSize = ctypes.sizeof(JOYINFOEX)
        info.dwFlags = JOY_RETURNALL
        for i in range(min(16, winmm.joyGetNumDevs())):
            if winmm.joyGetPosEx(i, ctypes.byref(info)) == 0:
                self.ids.append(i)

    def read(self):
        """Renvoie (signature de l'état de la table, joystick poussé ?, entrée clavier/souris récente ?)."""
        if not IS_WINDOWS:
            return None, False, False
        now = time.monotonic()
        if now >= self.next_scan:
            self._scan()
            self.next_scan = now + 2.0
        state = []
        pushed = False
        info = JOYINFOEX()
        info.dwSize = ctypes.sizeof(JOYINFOEX)
        info.dwFlags = JOY_RETURNALL
        for i in self.ids:
            if winmm.joyGetPosEx(i, ctypes.byref(info)) != 0:
                continue
            x = info.dwXpos / 65535.0 * 2.0 - 1.0  # AXIS 0, de -1 à 1
            stick = -1 if x <= -0.5 else (1 if x >= 0.5 else 0)
            y = info.dwYpos / 65535.0 * 2.0 - 1.0
            stick_y = -1 if y <= -0.5 else (1 if y >= 0.5 else 0)
            pushed = pushed or stick == -1
            state.append((info.dwButtons, stick, stick_y))
        # Touche de secours du joystick (comme le Table Cocktail Toolkit).
        if user32.GetAsyncKeyState(VK_BACK) & 0x8000:
            pushed = True
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
        other_input = False
        if user32.GetLastInputInfo(ctypes.byref(lii)):
            other_input = self.last_input_tick is not None and lii.dwTime != self.last_input_tick
            self.last_input_tick = lii.dwTime
        return tuple(state), pushed, other_input


def find_windows(pid=None, title_part=None):
    if not IS_WINDOWS:
        return []
    found = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        if pid is not None:
            wpid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
            if wpid.value != pid:
                return True
        if title_part is not None:
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if title_part.lower() not in buf.value.lower():
                return True
        found.append(hwnd)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return found


def bring_to_front(hwnd):
    """Met une fenêtre au premier plan malgré le verrou de Windows (astuce de la touche Alt)."""
    if not IS_WINDOWS or not hwnd:
        return False
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    user32.keybd_event(VK_MENU, 0, 0, 0)
    ok = user32.SetForegroundWindow(hwnd)
    user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
    return bool(ok)


MENU_TITLE = "Table Cocktail"  # <title> de web/index.html


def focus_menu():
    for hwnd in find_windows(title_part=MENU_TITLE):
        bring_to_front(hwnd)
        return


# --------------------------------------------------------------------------- partie en cours

class Runner:
    def __init__(self, cfg):
        self.cfg = cfg
        self.lock = threading.Lock()
        self.game = None        # dict du jeu en cours
        self.process = None     # subprocess.Popen pour un .exe
        self.started = 0.0
        self.last_activity = time.monotonic()
        self.last_stop = None   # {"id", "reason", "at"}
        self.focus_until = 0.0
        self.table = TableReader()
        threading.Thread(target=self._watch, daemon=True).start()

    # -- API

    def status(self):
        with self.lock:
            return {
                "running": self.game["id"] if self.game else None,
                "type": self.game["type"] if self.game else None,
                "since": self.started if self.game else None,
                "lastStop": self.last_stop,
                "watchdog": IS_WINDOWS,
            }

    def launch(self, gid):
        games = {g["id"]: g for g in load_games()}
        game = games.get(gid)
        if game is None:
            return {"ok": False, "error": "Jeu inconnu."}
        if not game["installed"]:
            return {"ok": False, "error": "Ce jeu n'est pas installé (installer-jeux.bat)."}
        with self.lock:
            if self.game:
                return {"ok": False, "error": f"{self.game['title']} est déjà lancé."}
            if game["type"] == "exe":
                folder = GAMES / gid
                info = read_info(folder) or {}
                exe = (folder / info["exe"]).resolve()
                args = info.get("args", [])
                if isinstance(args, str):
                    args = args.split()
                try:
                    self.process = subprocess.Popen([str(exe), *args], cwd=str(exe.parent))
                except OSError as e:
                    return {"ok": False, "error": f"Impossible de lancer le jeu : {e}"}
                self.focus_until = time.monotonic() + 20
            self.game = game
            self.started = time.time()
            self.last_activity = time.monotonic()
            log(f"lancement : {game['title']} ({game['type']})")
            return {"ok": True, "type": game["type"], "url": game.get("url")}

    def stop(self, reason="menu"):
        with self.lock:
            self._stop_locked(reason)

    def _stop_locked(self, reason):
        if not self.game:
            return
        proc = self.process
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
        log(f"fin : {self.game['title']} ({reason})")
        self.last_stop = {"id": self.game["id"], "reason": reason, "at": time.time()}
        was_exe = self.process is not None
        self.game = None
        self.process = None
        if was_exe and self.cfg.get("focusFix", True):
            threading.Timer(0.5, focus_menu).start()

    # -- surveillance

    def _watch(self):
        prev_state = None
        held = 0.0
        last_push = -1.0
        last = time.monotonic()
        while True:
            time.sleep(0.05)
            now = time.monotonic()
            dt, last = now - last, now
            try:
                state, pushed, other_input = self.table.read()
            except Exception as e:  # noqa: BLE001
                log("lecture de la table impossible :", e)
                state, pushed, other_input = None, False, False
            with self.lock:
                if state != prev_state or other_input:
                    self.last_activity = now
                prev_state = state
                if not self.game:
                    held = 0.0
                    continue
                # Le .exe s'est fermé tout seul (ex. : joystick maintenu dans un jeu avec le toolkit).
                if self.process and self.process.poll() is not None:
                    self._stop_locked("quit")
                    continue
                # Maintien du joystick : retour forcé au menu (une coupure < 0,3 s est tolérée).
                if pushed:
                    last_push = now
                held = held + dt if now - last_push < 0.3 else 0.0
                if held >= float(self.cfg.get("holdSeconds", 3)):
                    held = 0.0
                    self._stop_locked("hold")
                    continue
                # Inactivité.
                idle = float(self.cfg.get("idleSeconds", 0))
                if IS_WINDOWS and idle > 0 and now - self.last_activity >= idle:
                    self._stop_locked("idle")
                    continue
                # Premier plan pour le jeu qui vient d'être lancé (le serveur n'a pas le focus).
                if self.process and now < self.focus_until and self.cfg.get("focusFix", True):
                    wins = find_windows(pid=self.process.pid)
                    if wins:
                        if user32.GetForegroundWindow() == wins[0]:
                            self.focus_until = 0.0
                        else:
                            bring_to_front(wins[0])


# --------------------------------------------------------------------------- serveur HTTP

mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("font/ttf", ".ttf")
mimetypes.add_type("video/mp4", ".mp4")


def make_handler(runner: Runner, cfg):
    class Handler(SimpleHTTPRequestHandler):
        server_version = "TableCocktailLauncher"

        def log_message(self, fmt, *args):  # silencieux, sauf erreurs
            if args and str(args[1] if len(args) > 1 else "").startswith(("4", "5")):
                log(self.address_string(), fmt % args)

        def translate_path(self, path):
            path = unquote(urlparse(path).path)
            parts = [p for p in path.replace("\\", "/").split("/") if p not in ("", ".", "..")]
            if parts and parts[0] == "games":
                base, parts = GAMES, parts[1:]
            elif parts and parts[0] == "web":   # même chemins que sur GitHub Pages
                base, parts = WEB, parts[1:]
            else:
                base = WEB
            return str(base.joinpath(*parts)) if parts else str(base)

        def guess_type(self, path):
            # Builds Unity WebGL compressés : le type est celui du fichier sans .gz/.br.
            for ext in (".gz", ".br"):
                if path.endswith(ext):
                    return super().guess_type(path[: -len(ext)])
            return super().guess_type(path)

        def end_headers(self):
            p = urlparse(self.path).path
            if p.endswith(".gz"):
                self.send_header("Content-Encoding", "gzip")
            elif p.endswith(".br"):
                self.send_header("Content-Encoding", "br")
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def _json(self, data, code=200):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not n:
                return {}
            try:
                return json.loads(self.rfile.read(n).decode("utf-8"))
            except ValueError:
                return {}

        def do_GET(self):
            p = urlparse(self.path).path
            if p == "/api/games":
                return self._json(load_games())
            if p == "/api/status":
                return self._json(runner.status())
            if p == "/api/config":
                data = {k: cfg[k] for k in ("idleSeconds", "holdSeconds", "menuIdleSeconds")}
                data["hasAttractVideo"] = (WEB / "attract.mp4").is_file()
                return self._json(data)
            return super().do_GET()

        def do_POST(self):
            p = urlparse(self.path).path
            if p == "/api/launch":
                result = runner.launch(str(self._body().get("id", "")))
                return self._json(result, 200 if result["ok"] else 400)
            if p in ("/api/quit", "/api/stop"):
                runner.stop(str(self._body().get("reason", "game")))
                return self._json({"ok": True})
            self.send_error(404)

    return Handler


# --------------------------------------------------------------------------- navigateur

def find_browser(choice):
    if choice not in ("auto", "chrome", "edge"):
        return choice if Path(choice).exists() else None
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    local = os.environ.get("LOCALAPPDATA", "")
    chrome = [Path(pf, r"Google\Chrome\Application\chrome.exe"),
              Path(pf86, r"Google\Chrome\Application\chrome.exe"),
              Path(local, r"Google\Chrome\Application\chrome.exe")]
    edge = [Path(pf86, r"Microsoft\Edge\Application\msedge.exe"),
            Path(pf, r"Microsoft\Edge\Application\msedge.exe")]
    order = {"auto": chrome + edge, "chrome": chrome, "edge": edge}[choice]
    for p in order:
        if p.exists():
            return str(p)
    for name in ("chrome", "msedge", "chromium", "google-chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


def open_browser(url, cfg):
    exe = find_browser(cfg.get("browser", "auto"))
    if not exe:
        log("Chrome / Edge introuvable : ouvre", url, "à la main.")
        return
    profile = ROOT / ".browser-profile"
    args = [exe, "--kiosk", url, f"--user-data-dir={profile}", "--no-first-run",
            "--no-default-browser-check", "--disable-session-crashed-bubble",
            "--autoplay-policy=no-user-gesture-required", "--overscroll-history-navigation=0",
            "--disable-pinch", "--disable-features=Translate"]
    if "msedge" in exe.lower():
        args.append("--edge-kiosk-type=fullscreen")
    log("navigateur :", exe)
    subprocess.Popen(args)


# --------------------------------------------------------------------------- installation des jeux

def install_games(force=False):
    any_job = False
    for folder in sorted(GAMES.iterdir()) if GAMES.exists() else []:
        info = read_info(folder)
        if not info or not info.get("download"):
            continue
        target = folder / info.get("installDir", "build")
        entry = info.get("exe") or info.get("web", "index.html")
        if (folder / entry).exists() and not force:
            log(f"{folder.name} : déjà installé")
            continue
        any_job = True
        url = info["download"]
        log(f"{folder.name} : téléchargement de {url}")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                zpath = Path(tmp, "game.zip")
                with urllib.request.urlopen(url) as resp, open(zpath, "wb") as out:
                    total = int(resp.headers.get("Content-Length") or 0)
                    done = 0
                    while chunk := resp.read(1 << 20):
                        out.write(chunk)
                        done += len(chunk)
                        if total:
                            print(f"\r   {done * 100 // total:3d} %  ({done >> 20} / {total >> 20} Mo)", end="", flush=True)
                print()
                extract_dir = Path(tmp, "x")
                with zipfile.ZipFile(zpath) as z:
                    for member in z.infolist():
                        name = member.filename.replace("\\", "/")
                        dest = extract_dir.joinpath(*[p for p in name.split("/") if p not in ("", ".", "..")])
                        if name.endswith("/"):
                            dest.mkdir(parents=True, exist_ok=True)
                            continue
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        with z.open(member) as src, open(dest, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                # Un seul dossier à la racine du zip : on prend son contenu.
                items = list(extract_dir.iterdir())
                src_root = items[0] if len(items) == 1 and items[0].is_dir() else extract_dir
                if target.exists():
                    shutil.rmtree(target)
                shutil.move(str(src_root), str(target))
            ok = (folder / entry).exists()
            log(f"{folder.name} : {'installé' if ok else 'ATTENTION, ' + entry + ' introuvable après installation'}")
        except Exception as e:  # noqa: BLE001
            log(f"{folder.name} : échec du téléchargement : {e}")
    if not any_job:
        log("rien à installer.")


# --------------------------------------------------------------------------- main

def main():
    parser = argparse.ArgumentParser(description="Lanceur de jeux de la table cocktail MMI")
    parser.add_argument("--no-browser", action="store_true", help="ne pas ouvrir le navigateur")
    parser.add_argument("--port", type=int, help="port du serveur (3000 par défaut)")
    parser.add_argument("--install", action="store_true", help="télécharger les jeux manquants puis quitter")
    parser.add_argument("--update", action="store_true", help="re-télécharger tous les jeux puis quitter")
    parser.add_argument("--index", action="store_true", help="écrire games/games.json (menu en site web) puis quitter")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    if args.install or args.update:
        install_games(force=args.update)
        return
    if args.index:
        write_index()
        return
    write_index()

    cfg = load_config()
    if args.port:
        cfg["port"] = args.port
    class Server(ThreadingHTTPServer):
        # Sous Windows, SO_REUSEADDR laisserait deux lanceurs écouter le même port.
        allow_reuse_address = not IS_WINDOWS
        daemon_threads = True

    try:
        server = Server(("127.0.0.1", int(cfg["port"])), make_handler(None, cfg))
    except OSError:
        log(f"le port {cfg['port']} est déjà utilisé : le lanceur tourne sans doute déjà.")
        sys.exit(1)
    runner = Runner(cfg)
    server.RequestHandlerClass = make_handler(runner, cfg)
    url = f"http://localhost:{cfg['port']}/"
    log(f"menu sur {url}  ({len(load_games())} jeux)  -  Ctrl+C pour arrêter")
    if not IS_WINDOWS:
        log("hors Windows : pas de retour automatique (joystick maintenu / inactivité) pendant les jeux .exe")
    if not args.no_browser:
        open_browser(url, cfg)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        runner.stop("arrêt du lanceur")


if __name__ == "__main__":
    main()
