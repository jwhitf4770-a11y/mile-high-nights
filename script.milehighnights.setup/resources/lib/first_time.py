"""Guided first-time setup for a brand-new user. No credentials are read or stored.

Account steps (Trakt, Real-Debrid) open the add-ons' own authorization screens, which
exit this wizard. Progress is kept in a small JSON file so the next launch resumes.

SPDX-License-Identifier: GPL-3.0-only
"""
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    key: str
    title: str
    intro: str
    confirm: str


STEPS = (
    Step("install", "Install the add-ons",
         "Kodi will ask before installing each missing add-on. Choose Yes or OK on every Kodi prompt.",
         "Did every add-on install?"),
    Step("trakt", "Connect Trakt (official add-on)",
         "Trakt remembers what you watch. You need a free account at trakt.tv. "
         "The next screen shows a website address and a code. On your phone or computer, open that "
         "address, sign in to Trakt and enter the code.",
         "Did Trakt say it is connected?"),
    Step("trakt_seren", "Connect Trakt in Seren",
         "Seren builds your lists and progress rows from Trakt. Use the same Trakt account. "
         "The next screen shows a website address and a code, the same way.",
         "Did Seren say Trakt is connected?"),
    Step("realdebrid", "Connect Real-Debrid",
         "Real-Debrid is a paid service that provides the streams. You need an active account at real-debrid.com. "
         "The next screen shows an address and a code. Open the address on your phone or computer and enter the code.",
         "Did Real-Debrid say it is authorized?"),
    Step("providers", "Install Seren providers",
         "Seren needs a provider package to find streams. This installs the maintained a4kScrapers package "
         "from its GitHub page, and it works with Real-Debrid. Kodi will show a short prompt to confirm: choose Install, then OK.",
         "Did Seren say the providers were installed?"),
    Step("scrobbling", "Choose one Trakt scrobbler",
         "This sets the official Trakt add-on to record what you watch and turns off Seren's duplicate, "
         "so nothing is counted twice. It is applied for you.",
         ""),
    Step("skin", "Switch to Mile High Nights",
         "Kodi will load the skin and ask whether to keep it. Choose Yes.",
         "Is Mile High Nights now your skin?"),
)
BY_KEY = {step.key: step for step in STEPS}

# Steps the user may skip, for example if they only want Trakt for now.
SKIPPABLE = {"trakt", "trakt_seren", "realdebrid", "providers", "scrobbling"}
AUTOMATIC = {"install", "scrobbling", "skin"}


class FirstTimeState:
    """done / skipped / pending step keys, persisted by an injected store."""

    def __init__(self, store):
        self.store = store
        data = store.load()
        self.done = [k for k in data.get("done", []) if k in BY_KEY]
        self.skipped = [k for k in data.get("skipped", []) if k in BY_KEY]
        pending = data.get("pending")
        self.pending = pending if pending in BY_KEY else None
        self.declined = bool(data.get("declined", False))

    def save(self):
        self.store.save({"done": self.done, "skipped": self.skipped, "pending": self.pending,
                         "declined": self.declined})

    def complete(self, key):
        if key not in self.done:
            self.done.append(key)
        if key in self.skipped:
            self.skipped.remove(key)
        if self.pending == key:
            self.pending = None
        self.save()

    def skip(self, key):
        if key in SKIPPABLE and key not in self.skipped and key not in self.done:
            self.skipped.append(key)
        if self.pending == key:
            self.pending = None
        self.save()

    def clear_pending(self):
        self.pending = None
        self.save()

    def start_pending(self, key):
        self.pending = key
        self.save()

    def next_step(self):
        for step in STEPS:
            if step.key not in self.done and step.key not in self.skipped:
                return step
        return None

    def number(self, step):
        return STEPS.index(step) + 1

    def decline(self):
        self.declined = True
        self.save()

    def untouched(self):
        return not (self.done or self.skipped or self.pending)

    def reset(self):
        self.done, self.skipped, self.pending, self.declined = [], [], None, False
        self.save()


class JsonFileStore:
    """Tiny JSON file; unreadable or missing files simply mean a fresh start."""

    def __init__(self, path, opener=open):
        self.path = path
        self.opener = opener

    def load(self):
        try:
            with self.opener(self.path, "r") as handle:
                data = json.load(handle)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self, data):
        try:
            with self.opener(self.path, "w") as handle:
                json.dump(data, handle)
        except OSError:
            pass
