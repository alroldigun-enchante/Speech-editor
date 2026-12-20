from __future__ import annotations

import heapq
from dataclasses import dataclass


@dataclass
class PrioritizedEvent:
    priority: int
    created_ms: int
    ttl_ms: int
    payload: str

    def is_expired(self, now_ms: int) -> bool:
        return (now_ms - self.created_ms) > self.ttl_ms


class PriorityTTLQueue:
    def __init__(self, heartbeat_timeout_ms: int = 500) -> None:
        self.heartbeat_timeout_ms = heartbeat_timeout_ms
        self._last_heartbeat_ms: int | None = None
        self._heap: list[tuple[int, int, PrioritizedEvent]] = []
        self._seq = 0

    def record_heartbeat(self, now_ms: int) -> None:
        self._last_heartbeat_ms = now_ms

    def is_healthy(self, now_ms: int) -> bool:
        if self._last_heartbeat_ms is None:
            return False
        return (now_ms - self._last_heartbeat_ms) <= self.heartbeat_timeout_ms

    def push(self, event: PrioritizedEvent) -> None:
        heapq.heappush(self._heap, (event.priority, self._seq, event))
        self._seq += 1

    def pop_valid(self, now_ms: int) -> PrioritizedEvent | None:
        while self._heap:
            _, _, event = heapq.heappop(self._heap)
            if not event.is_expired(now_ms):
                return event
        return None


class SpeechEditorGuardBridge:
    """Маршрут сигнала: кнопка окна -> heartbeat -> очередь с TTL."""

    def __init__(self, ttl_ms: int = 200, heartbeat_timeout_ms: int = 500) -> None:
        self.ttl_ms = ttl_ms
        self.window_active = False
        self.queue = PriorityTTLQueue(heartbeat_timeout_ms=heartbeat_timeout_ms)

    def toggle_window(self) -> bool:
        self.window_active = not self.window_active
        return self.window_active

    def ingest_frame(self, now_ms: int) -> None:
        self.queue.record_heartbeat(now_ms)

    def push_cue(self, payload: str, now_ms: int, priority: int = 1) -> bool:
        if not self.window_active:
            return False
        self.queue.push(PrioritizedEvent(priority, now_ms, self.ttl_ms, payload))
        return True

    def poll_cue(self, now_ms: int) -> tuple[bool, PrioritizedEvent | None]:
        healthy = self.queue.is_healthy(now_ms)
        if not healthy or not self.window_active:
            return healthy, None
        return True, self.queue.pop_valid(now_ms)


def main() -> None:
    guard = SpeechEditorGuardBridge(ttl_ms=200, heartbeat_timeout_ms=500)

    # 1. Клик кнопки гарнитуры: открываем окно и подаём кадры (heartbeat)
    print("window:", guard.toggle_window())
    guard.ingest_frame(now_ms=1000)
    print("pushed fresh:", guard.push_cue("темп_ровный", now_ms=1000, priority=2))
    print("pushed urgent:", guard.push_cue("пауза_короче", now_ms=1050, priority=0))

    # 2. На t=1260 первое событие протухло по TTL=200, срочное прошло
    print("poll t=1260:", guard.poll_cue(now_ms=1260))

    # 3. Обрыв потока дольше 500 мс -> healthy=False, cue=None
    guard.push_cue("ещё_подсказка", now_ms=1260, priority=1)
    print("poll t=1800 (gap):", guard.poll_cue(now_ms=1800))

    # 4. Восстановление потока и закрытие окна
    guard.ingest_frame(now_ms=1850)
    print("poll t=1850 (recovered):", guard.poll_cue(now_ms=1850))
    print("window off:", guard.toggle_window())


if __name__ == "__main__":
    main()
