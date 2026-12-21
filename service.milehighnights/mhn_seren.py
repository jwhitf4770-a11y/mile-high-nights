"""Make Seren cycle through links by itself, once.

Seren can ask you to pick a source, and can ask for a manual file when a link fails
to resolve. The usual experience people want is hands-off: play the best link and
move on to the next one if it fails. This sets Seren's own settings that way the
first time Seren is found, then leaves them alone so later changes you make stick.

SPDX-License-Identifier: GPL-3.0-only
"""
START_DELAY = 60.0  # seconds; lets Kodi finish starting
SEREN_ID = 'plugin.video.seren'
# Seren setting ids -> values. Option lists store the option's index.
SEREN_SETTINGS = (
    ('general.playstyleMovie', '0'),            # 0 = Auto Play (1 = Source Select)
    ('general.playstyleEpisodes', '0'),
    ('general.autotrynext', 'true'),            # try the next link on resolve failure
    ('general.resolvefailurehandling', '0'),    # 0 = Skip source (1 = ask for manual file)
)


def apply_seren_playback(get_addon, monitor, already_done, mark_done, delay=START_DELAY):
    """Returns True when the settings were applied this launch."""
    if monitor.waitForAbort(delay) or already_done():
        return False
    try:
        addon = get_addon(SEREN_ID)
    except RuntimeError:
        return False  # Seren is not installed yet; try again next launch
    for key, value in SEREN_SETTINGS:
        addon.setSetting(key, value)
    mark_done()
    return True
