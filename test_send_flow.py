#!/usr/bin/env python3
import os
import time
from datetime import datetime

from wxbot.config import Config
from wxbot.sender import send_reply


def main():
    config = Config.from_env()
    message = os.getenv(
        "SEND_TEST_TEXT",
        f"[wxbot发送链路测试] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    )
    focus_delay = float(os.getenv("SEND_TEST_FOCUS_DELAY_SEC", "5"))

    print("[SEND-TEST] 将执行真实发送：点击输入框 -> 粘贴 -> 回车")
    print(f"[SEND-TEST] INPUT_BOX_POS={config.input_box_pos}")
    print(f"[SEND-TEST] message={message}")
    print(f"[SEND-TEST] 请在 {focus_delay:.1f}s 内切换到目标微信聊天窗口")

    steps = int(focus_delay)
    for second in range(steps, 0, -1):
        print(f"[SEND-TEST] 倒计时 {second}s")
        time.sleep(1)

    remain = focus_delay - steps
    if remain > 0:
        time.sleep(remain)

    send_reply(config.input_box_pos, message)
    print("[SEND-TEST] 已执行发送动作")


if __name__ == "__main__":
    main()
