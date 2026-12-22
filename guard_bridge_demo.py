from __future__ import annotations

from se_guard_adapter import SpeechEditorGuardBridge


def main() -> None:
    bridge = SpeechEditorGuardBridge(ttl_ms=220, heartbeat_timeout_ms=500)

    # 1. Клик кнопки гарнитуры: открываем рабочее окно
    print("window_active:", bridge.toggle_window())

    # 2. Поток кадров (heartbeat) и постановка подсказок
    bridge.ingest_frame(now_ms=1000)
    print("push_cue(fresh):", bridge.push_cue("темп_ровный", now_ms=1000, priority=2))
    print("push_cue(urgent):", bridge.push_cue("пауза_короче", now_ms=1050, priority=0))

    # 3. Проверка на t=1260: первое событие протухло по TTL=220, срочное прошло
    print("poll t=1260:", bridge.poll_cue(now_ms=1260))

    # 4. Имитация обрыва heartbeat (> 500 мс)
    bridge.push_cue("ещё_подсказка", now_ms=1260, priority=1)
    print("poll t=1800 (gap):", bridge.poll_cue(now_ms=1800))

    # 5. Восстановление потока и закрытие окна
    bridge.ingest_frame(now_ms=1850)
    print("poll t=1850 (recovered):", bridge.poll_cue(now_ms=1850))
    print("window_active off:", bridge.toggle_window())


if __name__ == "__main__":
    main()
