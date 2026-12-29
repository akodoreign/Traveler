"""One at a time: `with onlyone.lock("engine"):` waits until nobody else on this computer holds that name (freed when the holder ends)."""
from contextlib import contextmanager
import msvcrt
from pathlib import Path
import tempfile
import time


@contextmanager
def lock(name, most=1800):
    path = Path(tempfile.gettempdir()) / f"traveler_{name}.lock"
    f = open(path, "a+b")
    start = time.time()
    while True:
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            break
        except OSError:
            if time.time() - start > most:
                raise TimeoutError(f"{name}: still in use after {most} s")
            time.sleep(1)
    try:
        yield
    finally:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        f.close()
