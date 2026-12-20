"""Refresh skin feeds and hand explicit sync requests to Seren's own interface.

No watch history, credentials, or provider databases are read or changed here.
SPDX-License-Identifier: GPL-3.0-only
"""

from uuid import uuid4

from seren_actions import SYNC_COMMAND, require_seren


STATUS_PROPERTY = 'MHN.Progress.Status'
RELOAD_PROPERTIES = ('widgetreload', 'widgetreload2',
                     'widgetreload-episodes', 'widgetreload-movies')
SYNC_LAUNCHED_MESSAGE = 'Seren sync requested. Choose TV Shows, Movies, or Both; then refresh the home rows after it finishes.'


def refresh_progress(window, message='Home row refresh requested.', nonce_factory=None):
    nonce = (nonce_factory or (lambda: uuid4().hex))()
    for name in RELOAD_PROPERTIES:
        window.setProperty(name, nonce)
    window.setProperty(STATUS_PROPERTY, message)
    return nonce


def request_sync(window, addon_factory, enabled, execute, notify):
    """Request the native dialog; never mistake an asynchronous launch for success."""
    try:
        require_seren(addon_factory, enabled)
    except Exception as error:
        allowed = {'Enable Seren, then try again.',
                   'Update Seren to 3.0.81 or newer, then try again.'}
        message = str(error) if str(error) in allowed else 'Seren sync could not open.'
        window.setProperty(STATUS_PROPERTY, message)
        notify(message)
        return False
    try:
        execute(SYNC_COMMAND)
    except Exception:
        message = 'Seren sync could not open.'
        window.setProperty(STATUS_PROPERTY, message)
        notify(message)
        return False
    window.setProperty(STATUS_PROPERTY, SYNC_LAUNCHED_MESSAGE)
    # Seren owns the selection/progress dialogs. Do not cover them with another
    # dialog or announce that sync completed before Seren has done the work.
    return True
