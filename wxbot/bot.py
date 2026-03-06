import signal
import threading
import time

from .config import Config
from .llm_client import generate_reply
from .ocr_pipeline import find_trigger_line, hash_text, screenshot_text
from .sender import send_reply
from .store import MessageStore


class WeChatMVPBot:
    def __init__(self, config: Config):
        self.config = config
        self.store = MessageStore(config.db_path)
        self.stop_event = threading.Event()
        self.last_image_hash = ""
        self.consecutive_failures = 0

    def run(self):
        print("[BOOT] wxbot MVP started")
        print(f"[BOOT] chat_region={self.config.chat_region}, input_box_pos={self.config.input_box_pos}")
        print(f"[BOOT] trigger_keywords={self.config.trigger_keywords}, auto_send={self.config.auto_send}")

        self._bind_signals()

        scanner = threading.Thread(target=self.scan_loop, daemon=True)
        archiver = threading.Thread(target=self.archive_loop, daemon=True)
        scanner.start()
        archiver.start()

        try:
            while not self.stop_event.is_set():
                time.sleep(0.2)
        finally:
            self.stop_event.set()
            scanner.join(timeout=3)
            archiver.join(timeout=3)
            print("[EXIT] stopped")

    def _bind_signals(self):
        def handler(signum, frame):
            self.stop_event.set()

        signal.signal(signal.SIGINT, handler)
        signal.signal(signal.SIGTERM, handler)

    def scan_loop(self):
        while not self.stop_event.is_set():
            try:
                self._scan_once_with_retry()
                self.consecutive_failures = 0
            except Exception as exc:
                self.consecutive_failures += 1
                print(f"[SCAN][ERROR] {type(exc).__name__}: {exc}")
                if self.consecutive_failures >= self.config.max_consecutive_failures:
                    print(f"[SCAN] paused for {self.config.pause_seconds_on_fail}s due to failures")
                    time.sleep(self.config.pause_seconds_on_fail)
                    self.consecutive_failures = 0
            time.sleep(self.config.scan_interval_sec)

    def archive_loop(self):
        while not self.stop_event.is_set():
            try:
                removed = self.store.cleanup(self.config.retention_days)
                if removed:
                    print(f"[ARCHIVE] cleaned {removed} rows")
            except Exception as exc:
                print(f"[ARCHIVE][ERROR] {type(exc).__name__}: {exc}")
            time.sleep(self.config.archive_interval_sec)

    def _scan_once_with_retry(self):
        last_error = None
        for _ in range(self.config.max_retries + 1):
            try:
                self.scan_once()
                return
            except Exception as exc:
                last_error = exc
                time.sleep(0.25)
        if last_error:
            raise last_error

    def scan_once(self):
        image_hash, lines = screenshot_text(self.config.chat_region, self.config.ocr_lang)
        if image_hash == self.last_image_hash:
            return
        self.last_image_hash = image_hash

        if not lines:
            return

        trigger_line = find_trigger_line(lines, self.config.trigger_keywords)
        if not trigger_line:
            return

        context = "\n".join(lines[-self.config.context_lines :])
        fingerprint = hash_text(context)
        if self.store.exists(fingerprint):
            return

        self.store.insert_pending(fingerprint, context, trigger_line)
        print(f"[TRIGGER] {trigger_line}")

        reply = generate_reply(self.config, context)
        if not reply:
            self.store.mark_failed(fingerprint, "empty_reply")
            return

        if self.config.preview_seconds > 0:
            print(f"[PREVIEW] {reply}")
            time.sleep(self.config.preview_seconds)

        if self.config.auto_send:
            send_reply(self.config.input_box_pos, reply)
            print("[SEND] replied")
        else:
            print("[DRYRUN] reply generated but AUTO_SEND=0")

        self.store.mark_replied(fingerprint, reply)
