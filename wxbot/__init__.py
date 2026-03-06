from .config import Config

try:
	from .bot import WeChatMVPBot
except ModuleNotFoundError:
	WeChatMVPBot = None

__all__ = ["Config", "WeChatMVPBot"]
