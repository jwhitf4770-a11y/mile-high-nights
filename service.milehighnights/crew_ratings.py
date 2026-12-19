"""Use the installed Crew module; never copy its credentials or alter its code.

SPDX-License-Identifier: GPL-3.0-only
"""

import importlib
from pathlib import Path
import sys

from mhn_ratings import Rating, imdb_id


class CrewRatings:
    def __init__(self):
        self.module = None

    @staticmethod
    def _within(path, root):
        try:
            Path(path).resolve().relative_to(root)
            return True
        except (ValueError, TypeError):
            return False

    def _load(self):
        import xbmc
        import xbmcaddon
        import xbmcvfs
        if not (xbmc.getCondVisibility('System.HasAddon(script.module.thecrew)')
                and xbmc.getCondVisibility('System.HasAddon(plugin.video.thecrew)')):
            return None
        addon = xbmcaddon.Addon('script.module.thecrew')
        root = Path(xbmcvfs.translatePath(addon.getAddonInfo('path'))).resolve() / 'lib'
        expected = root / 'resources' / 'lib' / 'modules' / 'trakt.py'
        if not expected.is_file():
            return None
        # The Crew declares xbmc.python.module library="lib". Avoid importing a
        # different add-on's broadly named resources package into this interpreter.
        for name in ('resources', 'resources.lib', 'resources.lib.modules',
                     'resources.lib.modules.trakt'):
            loaded = sys.modules.get(name)
            if loaded is not None:
                paths = list(getattr(loaded, '__path__', []))
                file_path = getattr(loaded, '__file__', None)
                if file_path:
                    paths.append(file_path)
                if not paths or not all(self._within(path, root) for path in paths):
                    return None
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        module = importlib.import_module('resources.lib.modules.trakt')
        if not self._within(getattr(module, '__file__', ''), root):
            return None
        self.module = module
        return module

    def fetch(self, kind, identity):
        if kind not in ('movie', 'show') or not imdb_id(identity):
            return None
        # Loading and HTTP happen only on the service's worker thread. Every
        # failure is a missing rating, never a substituted TMDB/IMDb score.
        try:
            module = self._load()
            if module is None:
                return None
            function = getattr(module, 'get_community_rating_' + kind, None)
            if not callable(function):
                return None
            result = function(identity)
            if not isinstance(result, (tuple, list)) or len(result) != 2:
                return None
            return Rating.parse(result[0], result[1])
        except Exception:
            # Crew owns its own logging and authentication. Do not duplicate its
            # exception details, which could include request headers or settings.
            return None
