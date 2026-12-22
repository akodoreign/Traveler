"""Shared engine launch for the test tools. rpgcobo.exe runs once per FOLDER: a second copy started from the same
_tools/rpgcobo-tool exits at once with code 7 and prints nothing; copies in other checkouts run side by side (user
2026-12-22: "feel free to spawn a few windows at a time now"). So a launcher waits until no rpgcobo.exe of its own folder
runs and fewer than MAX_WINDOWS run on the whole PC, launches, and retries when it lost the race. It never kills an engine
it didn't start (the user's game and other agents' runs are rpgcobo.exe too): only its own Popen PID.

    import engine_lock
    proc = engine_lock.launch(args, cwd=TOOL, log=path)       # log: a path (opened "w"), an open file, or None
    ...
    engine_lock.stop(proc)
"""
import ctypes
import os
import subprocess
import time
from ctypes import wintypes

HOME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tools", "rpgcobo-tool")
MAX_WINDOWS = 3                                                 # (the PC went down twice under a heavy load that day)
_k = ctypes.WinDLL("kernel32", use_last_error=True)
_k.OpenProcess.restype = wintypes.HANDLE
_k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
_k.CloseHandle.argtypes = [wintypes.HANDLE]


def engines():
    """The folder of every running rpgcobo.exe ("" when Windows won't tell)."""
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq rpgcobo.exe", "/NH", "/FO", "CSV"], capture_output=True, text=True)
    out = []
    for ln in r.stdout.splitlines():
        if not ln.lower().startswith('"rpgcobo.exe"'):
            continue
        path, h = "", _k.OpenProcess(0x1000, False, int(ln.split('","')[1]))
        if h:
            buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
            if _k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                path = os.path.normcase(os.path.realpath(os.path.dirname(buf.value)))
            _k.CloseHandle(h)
        out.append(path)
    return out


def running(cwd=None):
    """True while this folder's rpgcobo.exe runs, or the PC already has MAX_WINDOWS of them."""
    e = engines()
    return len(e) >= MAX_WINDOWS or "" in e or os.path.normcase(os.path.realpath(cwd or HOME)) in e


def wait_free(poll=0.3, quiet=False, timeout=None, cwd=None):
    """Waits until this folder's engine is free. Returns False if timeout (seconds) ran out first."""
    t0, said = time.time(), False
    while running(cwd):
        if not quiet and not said:
            print("(waiting: another rpgcobo.exe is running)")
            said = True
        if timeout is not None and time.time() - t0 > timeout:
            return False
        time.sleep(poll)
    return True


def launch(args, cwd=None, log=None, tries=5, **kw):
    """Waits for a free engine, then starts args. A copy that exits with code 7 within ~2 s lost the race to
    another instance: wait and retry (up to tries times). Returns the Popen."""
    for t in range(tries):
        wait_free(cwd=cwd)
        if isinstance(log, str):
            out = open(log, "w")
        else:
            out = log
        kw2 = dict(kw)
        if out is not None:
            kw2.setdefault("stdout", out)
            kw2.setdefault("stderr", subprocess.STDOUT)
        proc = subprocess.Popen(args, cwd=cwd, **kw2)
        t0 = time.time()
        while time.time() - t0 < 2.0 and proc.poll() is None:
            time.sleep(0.1)
        if proc.poll() == 7:
            if isinstance(log, str):
                out.close()
            print("(rpgcobo.exe exited with 7: another instance won; retry %d)" % (t + 1))
            time.sleep(1.0)
            continue
        return proc
    raise RuntimeError("rpgcobo.exe would not start (another instance kept running)")


def stop(proc):
    """Ends this launcher's own engine (never any other)."""
    if proc is not None and proc.poll() is None:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/F"], capture_output=True)
