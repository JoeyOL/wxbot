import pyautogui

from .bot import WeChatMVPBot
from .config import Config


def main():
    config = Config.from_env()
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.05
    bot = WeChatMVPBot(config)
    bot.run()


if __name__ == "__main__":
    main()
