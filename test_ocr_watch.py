#!/usr/bin/env python3
import os
import time
from datetime import datetime

from wxbot.config import Config
from wxbot.ocr_pipeline import find_trigger_line, screenshot_text


def main():
    config = Config.from_env()
    duration_sec = float(os.getenv("OCR_TEST_DURATION_SEC", "20"))
    interval_sec = float(os.getenv("OCR_TEST_INTERVAL_SEC", str(config.scan_interval_sec)))

    print("[OCR-TEST] 开始监听聊天窗口 OCR")
    print(f"[OCR-TEST] CHAT_REGION={config.chat_region}")
    print(f"[OCR-TEST] OCR_LANG={config.ocr_lang}")
    print(f"[OCR-TEST] TRIGGER_KEYWORDS={config.trigger_keywords}")
    print(f"[OCR-TEST] 持续时长={duration_sec}s, 轮询间隔={interval_sec}s")

    deadline = time.time() + duration_sec
    last_hash = None
    changed_count = 0
    ocr_count = 0

    while time.time() < deadline:
        image_hash, lines = screenshot_text(config.chat_region, config.ocr_lang)
        if image_hash != last_hash:
            last_hash = image_hash
            changed_count += 1
            ocr_count += 1

            trigger = find_trigger_line(lines, config.trigger_keywords)
            preview_lines = lines[-5:] if lines else []

            print(f"\n[OCR-TEST][{datetime.now().strftime('%H:%M:%S')}] 检测到画面变化 #{changed_count}")
            print(f"[OCR-TEST] 识别行数: {len(lines)}")
            if preview_lines:
                print("[OCR-TEST] 最近5行:")
                for item in preview_lines:
                    print(f"  - {item}")
            else:
                print("[OCR-TEST] 未识别到文本")

            if trigger:
                print(f"[OCR-TEST] 命中触发词: {trigger}")
            else:
                print("[OCR-TEST] 未命中触发词")

        time.sleep(interval_sec)

    print("\n[OCR-TEST] 监听结束")
    print(f"[OCR-TEST] 画面变化次数: {changed_count}")
    print(f"[OCR-TEST] OCR执行次数: {ocr_count}")


if __name__ == "__main__":
    main()
