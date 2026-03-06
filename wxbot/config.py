import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple


@dataclass
class Config:
    chat_region: Tuple[int, int, int, int]
    input_box_pos: Tuple[int, int]
    trigger_keywords: List[str]
    scan_interval_sec: float
    archive_interval_sec: float
    context_lines: int
    max_retries: int
    max_consecutive_failures: int
    pause_seconds_on_fail: int
    preview_seconds: float
    auto_send: bool
    ocr_lang: str
    db_path: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    llm_system_prompt: str
    llm_timeout_sec: int
    retention_days: int

    @staticmethod
    def _load_dotenv(path: str = ".env"):
        env_path = Path(path)
        if not env_path.exists():
            return

        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if not key:
                continue
            if (value.startswith('"') and value.endswith('"')) or (
                value.startswith("'") and value.endswith("'")
            ):
                value = value[1:-1]
            os.environ.setdefault(key, value)

    @staticmethod
    def from_env() -> "Config":
        Config._load_dotenv()

        def parse_tuple(name: str, fallback: str) -> Tuple[int, int, int, int]:
            raw = os.getenv(name, fallback)
            parts = [p.strip() for p in raw.split(",")]
            if len(parts) != 4:
                raise ValueError(f"{name} must be x,y,w,h")
            return int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])

        def parse_pos(name: str, fallback: str) -> Tuple[int, int]:
            raw = os.getenv(name, fallback)
            parts = [p.strip() for p in raw.split(",")]
            if len(parts) != 2:
                raise ValueError(f"{name} must be x,y")
            return int(parts[0]), int(parts[1])

        trigger_raw = os.getenv("TRIGGER_KEYWORDS", "@agent")
        trigger_keywords = [k.strip() for k in trigger_raw.split(",") if k.strip()]
        if not trigger_keywords:
            trigger_keywords = ["@agent"]

        return Config(
            chat_region=parse_tuple("CHAT_REGION", "100,100,800,600"),
            input_box_pos=parse_pos("INPUT_BOX_POS", "300,760"),
            trigger_keywords=trigger_keywords,
            scan_interval_sec=float(os.getenv("SCAN_INTERVAL_SEC", "1.5")),
            archive_interval_sec=float(os.getenv("ARCHIVE_INTERVAL_SEC", "120")),
            context_lines=int(os.getenv("CONTEXT_LINES", "12")),
            max_retries=int(os.getenv("MAX_RETRIES", "2")),
            max_consecutive_failures=int(os.getenv("MAX_CONSECUTIVE_FAILURES", "5")),
            pause_seconds_on_fail=int(os.getenv("PAUSE_SECONDS_ON_FAIL", "30")),
            preview_seconds=float(os.getenv("PREVIEW_SECONDS", "0.5")),
            auto_send=os.getenv("AUTO_SEND", "0").strip() == "1",
            ocr_lang=os.getenv("OCR_LANG", "chi_sim+eng"),
            db_path=os.getenv("DB_PATH", "./wxbot.db"),
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1/chat/completions"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            llm_system_prompt=os.getenv(
                "LLM_SYSTEM_PROMPT",
                "你是微信群聊助手。请基于上下文给出简洁、礼貌、可直接发送的中文回复。",
            ),
            llm_timeout_sec=int(os.getenv("LLM_TIMEOUT_SEC", "30")),
            retention_days=int(os.getenv("RETENTION_DAYS", "7")),
        )
