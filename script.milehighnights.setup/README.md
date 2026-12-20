# Mile High Nights Setup Wizard

This Kodi **21.x** program add-on uses Kodi's installer and native dialogs. Install **Mile High Nights Repository** first, then find this wizard under **Install from repository → Mile High Nights Repository → Program add-ons**. Open it from Program add-ons.

## Start / Repair

The wizard checks and enables the existing Mile High Nights repository, refreshes Kodi's catalog, and installs **missing** add-ons in this order:

1. Seren Maintained Repository 1.0.0 or newer.
2. Seren 3.0.81 or newer.
3. Seren Context Menu 2.2.0 or newer, normally installed as a Seren dependency; a missing dependency can also be repaired using Kodi's installer.
4. Bugatsinho Repository 2.8 or newer.
5. Sport HD 0.1.92 or newer (`plugin.video.sporthdme`).
6. Dobbelina Repository 1.0.4 or newer.
7. Cumination 1.1.213 or newer (`plugin.video.cumination`), for the skin's Adult category.
8. Official Trakt 3.9.0 or newer.
9. Mile High Nights Companion 1.2.0 or newer.
10. Mile High Nights skin 0.5.0 or newer.

The Seren release and maintained repository are identified by the [maintainer's README](https://github.com/klass-723/plugin.video.seren) and [repository download page](https://klass-723.github.io/packages/). Kodi handles Seren's additional declared dependencies through its native installer. Crew and ResolveURL are not requirements of this setup; existing installations and account configurations are left in place.

Sport HD comes from [Bugatsinho's repository](https://bugatsinho.github.io/repo/). Its current catalog uses `plugin.video.sporthdme`; an older `plugin.video.sporthd` installation does not satisfy that requirement. Kodi handles Sport HD's dateutil, six, and requests dependencies. The wizard verifies installation and enabled state, not event availability or playback. The skin opens Sport HD's native menu so the add-on supplies its current event links; NFL, MLB, and UFC are not treated as permanent source URLs.

These are **minimum compatible versions**, not a claim that the installed versions are the latest. The wizard verifies each installed version and enabled state. It does not run `InstallAddon` on an already installed add-on. When an existing version is too old, it offers Kodi's Available updates window; update there and rerun the wizard. Global and per-add-on update preferences are preserved.

Repository refreshes are asynchronous. The wizard waits up to 60 seconds for each missing add-on to appear in Kodi's catalog, with cancellation available. Native installation confirmation dialogs remain under the user's control. A canceled or failed install stops the sequence and reports the incomplete step. Completed installs remain available for a later repair run.

Trakt can open its first-run authorization independently when installed. If another native modal is visible, setup pauses and the wizard closes without covering it. Finish or close that prompt, reopen the wizard, and run Start / Repair to continue.

## Accounts and skin

- The official Trakt add-on and Seren authorize separately. Use the same Trakt account in both.
- **Connect Real-Debrid: Seren** explicitly enables Real-Debrid in Seren, then opens Seren's native authorization through the companion. It does not read or clear account tokens.
- Account actions close the wizard so their dialogs remain visible. Reopen the wizard afterward. Account authorization is **not verified** by this wizard.
- The explicit scrobbling option configures the official Trakt add-on and turns off Seren's duplicate scrobbling through the companion. Other add-on settings are not changed by that action.
- Account actions check their required add-on versions before launching, so an older companion cannot receive an action it does not support.
- Skin activation requests Kodi's normal skin change. If Kodi shows **Keep this skin?**, choose **Yes**. The wizard never confirms that prompt for you. It waits at least 12 seconds and waits for native modals to finish before reporting the configured selection. This setting does not independently prove that the skin rendered successfully.
- A completed selection returns Home and closes the wizard. If the selection does not complete, the wizard offers Kodi's Interface → Skin settings without assuming that a confirmation prompt was missed.

Seren's source/provider setup is separate. This wizard does not install provider packages or verify playback. **Seren Provider tools** opens the native `providerTools` directory; it does not invoke a provider installation action or supply a package URL. **Open add-on settings → Seren** opens Seren's settings. Account authorization alone is not reported as playback readiness.

## Check skin files

If native skin selection returns to Estuary or never shows a confirmation prompt, open **Check skin files**. The report shows the configured skin, installed version/enabled state, manifest identity/version, and the presence of `Home.xml`, `Font.xml`, and `Includes.xml` in the declared resolution folders. It also reports Kodi GUI, Trakt, and companion versions. A complete file set is not proof of successful rendering.

This read-only check does not access account settings or Kodi logs, upload a report, or change the installation. A photo of the on-screen report can show whether files are missing or versions differ without sharing account data.

The wizard does not read or copy credentials, install files directly, edit Kodi databases, or change unrelated settings. It has no telemetry or background service.

## Validation and limits

Mocked tests cover Seren and Sport HD installation ordering, native dependency verification, existing Trakt with missing Seren, preservation of legacy add-ons, both repository refreshes, Sport HD's current package identity, disabled add-ons, unsuccessful native installs, older versions, catalog timeout and cancellation, unsupported Kodi, account-action routes and version guards, Provider tools handoff, skin confirmation delay and fallback, and read-only file diagnostics. They do not execute upstream providers or contact account services.

**Runtime validation on Kodi/NVIDIA Shield is pending.** Native installer, repository availability, provider compatibility, account dialogs, and remote navigation still need to be observed on the device.

Run the unit tests from this add-on's directory:

```sh
python3 -m unittest discover -s tests -v
```

License: GPL-3.0-only. See `LICENSE.txt` and `COPYING-GPL-3.0.txt`.
