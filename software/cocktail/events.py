"""Thread-safe fan-out of state snapshots to Server-Sent-Event subscribers."""
from __future__ import annotations

import asyncio
import json
import threading
from typing import Any


class Broadcaster:
    def __init__(self) -> None:
        self._subs: set[tuple[asyncio.AbstractEventLoop, asyncio.Queue]] = set()
        self._lock = threading.Lock()

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=50)
        with self._lock:
            self._subs.add((asyncio.get_running_loop(), q))
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        with self._lock:
            self._subs = {s for s in self._subs if s[1] is not q}

    @property
    def count(self) -> int:
        return len(self._subs)

    def publish(self, event: dict[str, Any]) -> None:
        """Callable from any thread."""
        data = json.dumps(event, default=str)
        with self._lock:
            subs = list(self._subs)
        for loop, q in subs:
            def _put(q=q) -> None:
                if q.full():  # slow client: drop oldest, keep newest snapshot
                    try:
                        q.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                q.put_nowait(data)
            try:
                loop.call_soon_threadsafe(_put)
            except RuntimeError:  # loop closed
                self.unsubscribe(q)
