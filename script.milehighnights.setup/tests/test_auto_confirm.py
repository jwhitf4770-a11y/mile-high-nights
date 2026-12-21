import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from resources.lib import auto_confirm  # noqa: E402
from resources.lib.auto_confirm import AutoConfirm, should_accept  # noqa: E402


class Dialog:
    def __init__(self, text):
        self.open = True
        self.text = text
        self.presses = 0

    def press(self):
        self.presses += 1
        self.open = False


def run(dialog, seconds=0.6):
    def wait(delay):
        time.sleep(min(delay, 0.02))
        return False
    auto = AutoConfirm(lambda: dialog.open, lambda: dialog.text, dialog.press, wait)
    with auto:
        time.sleep(seconds)
    return auto


class AutoConfirmTests(unittest.TestCase):
    def test_install_questions_are_accepted(self):
        for text in ("Install add-on Seren?", "Install the following dependencies? script.module.x", ""):
            with self.subTest(text=text):
                dialog = Dialog(text)
                run(dialog)
                self.assertEqual(dialog.presses, 1)

    def test_destructive_questions_are_left_alone(self):
        for text in ("Uninstall add-on?", "Remove this repository?", "Overwrite existing file?", "Delete settings"):
            with self.subTest(text=text):
                dialog = Dialog(text)
                run(dialog)
                self.assertEqual(dialog.presses, 0)
                self.assertFalse(should_accept(text))

    def test_nothing_pressed_when_no_dialog_is_open(self):
        dialog = Dialog("Install add-on?")
        dialog.open = False
        run(dialog)
        self.assertEqual(dialog.presses, 0)

    def test_thread_stops_on_exit(self):
        dialog = Dialog("Install add-on?")
        auto = run(dialog)
        self.assertFalse(auto._thread.is_alive())

    def test_yes_button_id(self):
        self.assertEqual(auto_confirm.YES_BUTTON, 11)


if __name__ == "__main__":
    unittest.main()
