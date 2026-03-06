import time

def send_reply(input_box_pos, text: str):
    try:
        import pyautogui
        import pyperclip
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "发送模块依赖缺失，请安装 pyautogui 与 pyperclip 后重试。"
        ) from exc

    x, y = input_box_pos
    pyautogui.click(x, y)
    time.sleep(0.1)
    pyperclip.copy(text)
    pyautogui.hotkey("command", "v")
    time.sleep(0.05)
    pyautogui.press("enter")
