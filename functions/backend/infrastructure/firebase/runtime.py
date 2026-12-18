"""infrastructure / firebase / runtime: one infrastructure responsibility."""

import asyncio
import threading
from backend.shared.compat import resolve


_loop = None


_loop_lock = threading.Lock()


def run(value):
    global _loop
    with _loop_lock:
        if _loop is None:
            _loop = asyncio.new_event_loop()
            threading.Thread(
                target=_loop.run_forever, name="firebase-async-worker", daemon=True
            ).start()
    return asyncio.run_coroutine_threadsafe(resolve(value), _loop).result()
