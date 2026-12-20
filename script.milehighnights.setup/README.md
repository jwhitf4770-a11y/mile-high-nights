# Mile High Nights Setup Wizard 1.0.0

This Kodi **21.x** program add-on uses Kodi's installer and native dialogs. Install **Mile High Nights Repository** first, then find this wizard under **Install from repository → Mile High Nights Repository → Program add-ons**. Open it from Program add-ons.

## Start / Repair

The wizard checks and enables the existing Mile High Nights repository, refreshes Kodi's catalog, and installs **missing** add-ons in this order:

1. The Crew Repository 0.3.8 or newer.
2. The Crew 3.2.2 or newer.
3. The Crew Module 3.2.29 and ResolveURL 5.1.215 or newer, normally installed as Crew dependencies; missing dependencies can also be repaired using Kodi's installer.
4. Official Trakt 3.9.0 or newer.
5. Mile High Nights Companion 1.0.0 or newer.
6. Mile High Nights skin 0.4.0 or newer.

These are **minimum compatible versions**, not a claim that the installed versions are the latest. The wizard verifies each installed version and enabled state. It does not run `InstallAddon` on an already installed add-on. When an existing version is too old, it offers Kodi's Available updates window; update there and rerun the wizard. Global and per-add-on update preferences are preserved.

Repository refreshes are asynchronous. The wizard waits up to 60 seconds for each missing add-on to appear in Kodi's catalog, with cancellation available. Native installation confirmation dialogs remain under the user's control. A canceled or failed install stops the sequence and reports the incomplete step. Completed installs remain available for a later repair run.

Trakt can open its first-run authorization independently when installed. If another native modal is visible, setup pauses and the wizard closes without covering it. Finish or close that prompt, reopen the wizard, and run Start / Repair to continue.

## Accounts and skin

- The official Trakt add-on and The Crew authorize separately. Use the same Trakt account in both.
- Real-Debrid authorization opens ResolveURL's native flow.
- Account actions close the wizard so their dialogs remain visible. Reopen the wizard afterward. Account authorization is **not verified** by this wizard.
- The explicit scrobbling option configures the official Trakt add-on and disables The Crew's duplicate scrobbler through the existing Mile High Nights Companion.
- Skin activation uses Kodi's normal **Keep this skin?** prompt. Choose **Yes** before it expires. The wizard never confirms that prompt for you; it checks the actual selected skin after at least 12 seconds. Status on a later run also reports the actual active skin.

The wizard does not read or copy credentials, install files directly, edit Kodi databases, or change unrelated settings. It has no telemetry or background service.

## Validation and limits

Mocked tests cover installation ordering, existing Trakt with missing Crew, disabled add-ons, unsuccessful native installs, older versions, catalog timeout and cancellation, unsupported Kodi, missing repository, skin confirmation delay and rollback, and preservation of update preferences. They do not execute upstream providers or contact account services.

**Runtime validation on Kodi/NVIDIA Shield is pending.** Native installer, repository availability, provider compatibility, account dialogs, and remote navigation still need to be observed on the device.

Run the unit tests from this add-on's directory:

```sh
python3 -m unittest discover -s tests -v
```

License: GPL-3.0-only. See `LICENSE.txt` and `COPYING-GPL-3.0.txt`.
