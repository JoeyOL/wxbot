#!/usr/bin/env python3
import os
import time
from datetime import datetime

from wxbot.config import Config
from wxbot.ocr_pipeline import find_trigger_line, hash_text, screenshot_text
from wxbot.store import MessageStore


def main():
    config = Config.from_env()
    duration_sec = float(os.getenv("OCR_CACHE_TEST_DURATION_SEC", "20"))
    interval_sec = float(os.getenv("OCR_CACHE_TEST_INTERVAL_SEC", str(config.scan_interval_sec)))
    cache_all_changes = os.getenv("OCR_CACHE_TEST_CACHE_ALL", "1") == "1"
    print_limit = int(os.getenv("OCR_CACHE_TEST_PRINT_LIMIT", "20"))

    store = MessageStore(config.db_path)

    print("[OCR-CACHE-TEST] 开始测试 OCR + 消息缓存")
    print(f"[OCR-CACHE-TEST] DB_PATH={config.db_path}")
    print(f"[OCR-CACHE-TEST] CHAT_REGION={config.chat_region}")
    print(f"[OCR-CACHE-TEST] OCR_LANG={config.ocr_lang}")
    print(f"[OCR-CACHE-TEST] TRIGGER_KEYWORDS={config.trigger_keywords}")
    print(f"[OCR-CACHE-TEST] duration={duration_sec}s interval={interval_sec}s cache_all={cache_all_changes}")

    deadline = time.time() + duration_sec
    last_image_hash = None
    changed_count = 0
    cached_count = 0

    while time.time() < deadline:
        image_hash, lines = screenshot_text(config.chat_region, config.ocr_lang)
        if image_hash != last_image_hash:
            last_image_hash = image_hash
            changed_count += 1
            context = "\n".join(lines[-config.context_lines :])
            trigger_line = find_trigger_line(lines, config.trigger_keywords)

            should_cache = bool(context) and (cache_all_changes or bool(trigger_line))
            if should_cache:
                fingerprint = hash_text(context)
                if not store.exists(fingerprint):
                    store.insert_pending(
                        fingerprint=fingerprint,
                        context=context,
                        trigger_line=trigger_line or "[NO_TRIGGER]",
                    )
                    cached_count += 1
                    print(
                        f"[OCR-CACHE-TEST][{datetime.now().strftime('%H:%M:%S')}] 已缓存 #{cached_count} "
                        f"lines={len(lines)} trigger={trigger_line or '[NO_TRIGGER]'}"
                    )
        time.sleep(interval_sec)

    print("\n[OCR-CACHE-TEST] 测试结束")
    print(f"[OCR-CACHE-TEST] 画面变化次数: {changed_count}")
    print(f"[OCR-CACHE-TEST] 本次新增缓存: {cached_count}")

    rows = store.conn.execute(
        """
        SELECT id, trigger_line, status, created_at, context
        FROM messages
        ORDER BY id DESC
        LIMIT ?
        """,
        (print_limit,),
    ).fetchall()

    print(f"\n[OCR-CACHE-TEST] 最近 {len(rows)} 条缓存消息（按 id 倒序）")
    if not rows:
        print("[OCR-CACHE-TEST] 暂无缓存消息")
        return

    for row in rows:
        context_preview = (row["context"] or "").replace("\n", " | ")
        if len(context_preview) > 180:
            context_preview = context_preview[:180] + "..."
        print(
            f"- id={row['id']} status={row['status']} trigger={row['trigger_line']} "
            f"created_at={row['created_at']}\n  context={context_preview}"
        )


if __name__ == "__main__":
    main()
