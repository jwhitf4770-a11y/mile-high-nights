"""Cancelable UI for an explicit progress sync; never runs on service startup.

SPDX-License-Identifier: GPL-3.0-only
"""

from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread

from crew_progress import CrewProgress, ProgressLock, STATUS_PROPERTY, SyncResult, refresh_progress


def run_sync_progress():
    import xbmc
    import xbmcaddon
    import xbmcgui
    import xbmcvfs

    window = xbmcgui.Window(10000)
    notify = lambda message: xbmcgui.Dialog().notification('Mile High Nights', message, time=7000)
    addon = xbmcaddon.Addon('service.milehighnights')
    profile = Path(xbmcvfs.translatePath(addon.getAddonInfo('profile')))
    lock = ProgressLock(profile / 'progress-sync.lock')
    try:
        acquired = lock.acquire()
    except Exception:
        message = 'Progress sync could not start. Check Kodi storage access.'
        window.setProperty(STATUS_PROPERTY, message)
        notify(message)
        return False
    if not acquired:
        notify('A progress sync is already running.')
        return False

    cancelled, done, updates = Event(), Event(), Queue()
    results = []
    monitor = xbmc.Monitor()
    dialog = xbmcgui.DialogProgress()
    dialog_open = False

    def work():
        try:
            job = CrewProgress(cancelled=cancelled.is_set,
                               progress=lambda percent, message: updates.put((percent, message)))
            results.append(job.run())
        except Exception:
            results.append(SyncResult(False, 'Progress sync could not be completed.'))
        finally:
            done.set()

    worker = Thread(target=work, name='MileHighNightsProgress', daemon=True)
    try:
        window.setProperty(STATUS_PROPERTY, 'Syncing progress through The Crew...')
        dialog.create('Mile High Nights', 'Reading Trakt progress through The Crew...')
        dialog_open = True
        worker.start()
        while not done.is_set():
            if monitor.abortRequested() or (dialog_open and dialog.iscanceled()):
                cancelled.set()
                if dialog_open:
                    dialog.close()
                    dialog_open = False
                    window.setProperty(STATUS_PROPERTY, 'Cancelling progress sync...')
            while True:
                try:
                    percent, message = updates.get_nowait()
                except Empty:
                    break
                if dialog_open:
                    dialog.update(percent, message)
                    window.setProperty(STATUS_PROPERTY, message)
            # Cancellation closes the modal immediately. Keep the mutex until
            # Crew's current HTTP call returns; no further requests then start.
            done.wait(0.1)
        result = results[0]
        if result.changed and not monitor.abortRequested():
            refresh_progress(window, result.message)
        else:
            window.setProperty(STATUS_PROPERTY, result.message)
        if not monitor.abortRequested():
            notify(result.message)
        return result.ok
    finally:
        cancelled.set()
        if dialog_open:
            dialog.close()
        # Never release the mutex while this action's worker can still write.
        if worker.is_alive():
            worker.join()
        lock.release()
