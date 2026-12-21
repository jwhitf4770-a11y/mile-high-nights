"""Answer Kodi's own "install this add-on / its dependencies?" questions with Yes.

The wizard only runs this while it is installing the add-ons it needs, so the
person is not asked the same question for every package. It never touches a
dialog that talks about removing, deleting or overwriting anything.
"""
import threading

YES_BUTTON = 11
REFUSE_WORDS = ("uninstall", "remove", "delete", "overwrite", "reset", "clear")
POLL_SECONDS = 0.4


def should_accept(text):
    lowered = (text or "").lower()
    return not any(word in lowered for word in REFUSE_WORDS)


class AutoConfirm:
    """Context manager that presses Yes on install questions in a thread.

    `is_open()` says whether a Yes/No window is showing, `read_text()` returns
    its heading and text, `press_yes()` answers it and `wait(seconds)` returns
    True when Kodi is closing.
    """

    def __init__(self, is_open, read_text, press_yes, wait):
        self._is_open = is_open
        self._read_text = read_text
        self._press_yes = press_yes
        self._wait = wait
        self._stop = threading.Event()
        self._thread = None
        self.accepted = 0

    def _run(self):
        while not self._stop.is_set():
            if self._wait(POLL_SECONDS):
                return
            if self._is_open():
                if should_accept(self._read_text()):
                    self._press_yes()
                    self.accepted += 1
                    # Let the window close before looking again.
                    if self._wait(1.0):
                        return

    def __enter__(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        if self._thread:
            self._thread.join(2)
        return False
