import json
import urllib.request

from .config import Config


def generate_reply(config: Config, context: str) -> str:
    if not config.llm_api_key:
        return "我看到了 @ 提及，目前未配置 LLM_API_KEY，请先完成配置。"

    payload = {
        "model": config.llm_model,
        "messages": [
            {"role": "system", "content": config.llm_system_prompt},
            {"role": "user", "content": f"聊天上下文：\n{context}\n\n请只输出可直接发送的回复正文。"},
        ],
        "temperature": 0.4,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        config.llm_base_url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.llm_api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=config.llm_timeout_sec) as resp:
        body = resp.read().decode("utf-8")
        result = json.loads(body)
    content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
    return content.strip()
