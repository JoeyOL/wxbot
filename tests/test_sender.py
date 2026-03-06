import unittest
from unittest.mock import MagicMock, patch

from wxbot.sender import send_reply


class SenderTests(unittest.TestCase):
    @patch("wxbot.sender.time.sleep")
    @patch("builtins.__import__")
    def test_send_reply_calls_expected_actions(self, mock_import, mock_sleep):
        pyautogui_mock = MagicMock()
        pyperclip_mock = MagicMock()

        real_import = __import__

        def import_side_effect(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "pyautogui":
                return pyautogui_mock
            if name == "pyperclip":
                return pyperclip_mock
            return real_import(name, globals, locals, fromlist, level)

        mock_import.side_effect = import_side_effect

        send_reply((300, 760), "hello")

        pyautogui_mock.click.assert_called_once_with(300, 760)
        pyperclip_mock.copy.assert_called_once_with("hello")
        pyautogui_mock.hotkey.assert_called_once_with("command", "v")
        pyautogui_mock.press.assert_called_once_with("enter")
        self.assertEqual(mock_sleep.call_count, 2)

    @patch("builtins.__import__")
    def test_send_reply_raise_runtime_error_when_dependency_missing(self, mock_import):
        real_import = __import__

        def import_side_effect(name, globals=None, locals=None, fromlist=(), level=0):
            if name in ("pyautogui", "pyperclip"):
                raise ModuleNotFoundError(name)
            return real_import(name, globals, locals, fromlist, level)

        mock_import.side_effect = import_side_effect

        with self.assertRaises(RuntimeError):
            send_reply((1, 2), "x")


if __name__ == "__main__":
    unittest.main()
