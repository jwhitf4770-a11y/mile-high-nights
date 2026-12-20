# Setup wizard — pinned upstream repositories

The Seren/Sport HD edition of Mile High Nights uses Kodi's add-on manager to
install selected packages and their dependencies. This project redistributes
only the following unmodified repository bootstrap ZIPs. Actual Seren, Sport HD
and dependency add-ons are installed from their maintainers' feeds by Kodi.
Installing a repository does not install everything it lists.

## Selected add-ons

- Seren: `plugin.video.seren`, minimum **3.0.81**, from **Seren Maintained Repository**.
- Seren context menu: `context.seren`, minimum **2.2.0** (the checked catalog contains 3.0.1).
- Sport HD: **`plugin.video.sporthdme`**, minimum **0.1.92**, from **Bugatsinho**. The current catalog ID differs from older `plugin.video.sporthd` references.
- Cumination: **`plugin.video.cumination`**, minimum **1.1.213**, from the **Dobbelina Repository**. It backs the skin's Adult category; adults only.
- Official Trakt service: `script.trakt`, minimum **3.9.0**, from Kodi's official repository.

The source checks were made on 2026-12-20. Version floors describe the contracts
we checked; Kodi controls available updates. End-to-end playback, accounts and
league availability were not tested on a connected Shield.

Seren is the maintained fork credited to Nixgates, bbviking and klass-723. Its
3.0.81 release is at commit `d546acd9ebb323981b5c3170a289db1cc589889c`.
Its maintainer documents the Trakt API and Real-Debrid fixes. It remains Seren;
this build does not substitute Prism. Seren's provider packages are configured
separately in Seren's own Provider tools.

## repository.seren.maintained

- Version: **1.0.0**
- Immutable source: https://github.com/klass-723/klass-723.github.io/tree/afad746bfb4279e71651a55532a4a8847fa0267f/packages/repository.seren.maintained
- Original ZIP: https://raw.githubusercontent.com/klass-723/klass-723.github.io/afad746bfb4279e71651a55532a4a8847fa0267f/packages/repository.seren.maintained/repository.seren.maintained-1.0.0.zip
- Bytes: 573
- SHA-256: `5c27b1c6215282ac8674d6640d855802b4023e2a378760ff240792cdb2219130`
- Manifest SHA-256: `c20df9bb95ab4e7bff8d21eac6105a62b9b565a2f248bf22369553696ed26bfd`
- Bootstrap manifest license field: not declared upstream

The bootstrap is copied byte-for-byte. Its manifest, upstream URLs and any assets
are preserved. No new license claim is added to that upstream manifest.

## repository.bugatsinho

- Version: **2.8**
- Immutable source: https://github.com/bugatsinho/bugatsinho.github.io/tree/b10548439ace7929573e33a9ff3b3217d15acd0a/repo
- Original ZIP: https://raw.githubusercontent.com/bugatsinho/bugatsinho.github.io/b10548439ace7929573e33a9ff3b3217d15acd0a/repo/repository.bugatsinho-2.8.zip
- Bytes: 425444
- SHA-256: `879c916ca78f708fc5328d64d13b0fca5dbe0ca86041b69ddec60ddd9e90dcd4`
- Manifest SHA-256: `6bbc4c8766869b4c53528d2ecd2048a2586b322a8071a6df3f52947707b45f2a`
- Bootstrap manifest license field: not declared upstream

The bootstrap is copied byte-for-byte. Its manifest, upstream URLs and any assets
are preserved. No new license claim is added to that upstream manifest.

## repository.dobbelina

- Version: **1.0.4**
- Immutable source: https://github.com/dobbelina/repository.dobbelina/tree/03c75dba8010dcb80074b76fc45644606d130de0/repository.dobbelina
- Original ZIP: https://raw.githubusercontent.com/dobbelina/repository.dobbelina/03c75dba8010dcb80074b76fc45644606d130de0/repository.dobbelina-1.0.4.zip
- Bytes: 197508
- SHA-256: `713d32a711905a64de538ba2da3e15950170cbb6bc10960e35d6f544db84238c`
- Manifest SHA-256: `3a3eef7410c24edffa65fc5d0997ba68b1496a7ae5132d52819a1bb7d75a2a17`
- Bootstrap manifest license field: not declared upstream

The bootstrap is copied byte-for-byte. Its manifest, upstream URLs and any assets
are preserved. No new license claim is added to that upstream manifest. The
repository also lists Gujal00's feed, which supplies Cumination's ResolveURL
dependencies through Kodi's normal dependency installer.

## Historical Crew releases

The current wizard and skin no longer use Crew. The previous repository bootstrap
and prior Mile High Nights packages remain archived without changing their
bytes. `repository.thecrew` is retired from the current add-on feed. The wizard
does not uninstall Crew, ResolveURL or their existing account data on a device.
The historical Crew bootstrap remains SHA-256
`686e616ecd7d60906fd7975fe9ccaa09360c8cf0c65ba3431e6d81700b0f6ec0`.

## Reproducible build

`build_setup_release.py` builds the wizard with sorted paths and a fixed ZIP
timestamp, checks each `setup-release.json` upstream pin, updates the local feed
and preserves all earlier versioned package bytes. Source, tests and project
licenses are included in the wizard ZIP. The companion/skin have their own
reproducible builder.

The builder executes no upstream add-on code. It checks the exact ZIP size,
SHA-256, entry set, identity, version and original manifest checksum. A local
verified bootstrap permits an offline build; otherwise the pinned immutable
HTTPS source is downloaded with normal TLS verification, a timeout and a size
limit. `--rebuild-development` applies only to an unpublished wizard draft.
