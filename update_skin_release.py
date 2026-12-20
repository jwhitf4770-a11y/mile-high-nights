#!/usr/bin/env python3
"""Stage a skin ZIP as the current local Kodi repository release.

Usage: python3 update_skin_release.py /path/to/Mile_High_Nights-0.4.0.zip
       --companion /path/to/service.milehighnights-1.0.0.zip
No GitHub writes, network requests, installation or authorization are performed.
The repository 1.0.0 add-on and every earlier skin package remain unchanged.
SPDX-License-Identifier: GPL-2.0-only
"""
import argparse
from copy import deepcopy
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from zipfile import ZipFile
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parent
SKIN_ID = 'skin.whitfieldcinema'
REPO_ID = 'repository.milehighnights'
COMPANION_ID = 'service.milehighnights'
VERSION_PATTERN = r'[0-9]+(?:\.[0-9]+){1,3}(?:[A-Za-z0-9~+.-]*)?'


def digest(data):
    return sha256(data).hexdigest()


def read_package(package_bytes, addon_id, display_name, required):
    with ZipFile(BytesIO(package_bytes)) as archive:
        if archive.testzip() is not None:
            raise ValueError('The input ZIP is corrupt')
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('The input ZIP contains duplicate entries')
        for name in names:
            path = PurePosixPath(name)
            if (path.is_absolute() or '..' in path.parts or '\\' in name
                    or not path.parts or path.parts[0] != addon_id):
                raise ValueError('The input ZIP must contain only its add-on directory')
        manifest = archive.read(addon_id + '/addon.xml')
        addon = E.fromstring(manifest)
        if addon.tag != 'addon' or addon.get('id') != addon_id:
            raise ValueError('Unexpected add-on ID')
        version = addon.get('version', '')
        if re.fullmatch(VERSION_PATTERN, version) is None:
            raise ValueError('The add-on manifest contains an invalid version')
        if addon.get('name') != display_name:
            raise ValueError('Unexpected add-on display name')
        for name in required:
            if addon_id + '/' + name not in names:
                raise ValueError('Source or license file missing: ' + name)
    return addon, manifest, version


def read_skin(package_bytes):
    return read_package(package_bytes, SKIN_ID, 'Mile High Nights', [
        'LICENSE.txt', 'LICENSE-MODIFICATIONS.txt', 'COPYING-GPL-2.0.txt',
        'development/customize_skin.py', 'development/discovery_hubs.py',
        'development/theme_accessibility.py', 'xml/Home.xml'])


def read_companion(package_bytes):
    return read_package(package_bytes, COMPANION_ID, 'Mile High Nights Companion', [
        'LICENSE.txt', 'COPYING-GPL-3.0.txt', 'README.md', 'service.py',
        'default.py', 'mhn_ratings.py', 'seren_actions.py', 'seren_progress.py',
        'progress_ui.py', 'tests/test_companion.py', 'tests/test_progress.py'])


def addon_directory_page(addon_id, current_package):
    folder = ROOT / addon_id
    packages = [current_package] + sorted(
        (p for p in folder.glob(addon_id + '-*.zip') if p != current_package),
        key=lambda p: p.name, reverse=True)
    links = ['addon.xml']
    for package in packages:
        links.extend([package.name, package.name + '.sha256'])
    rows = '\n'.join('<li><a href="' + escape(name, quote=True) + '">' +
                     escape(name) + '</a></li>' for name in links)
    return ('''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ADDON_ID — Mile High Nights</title>
<style>body{margin:0;background:#061425;color:#fff;font:17px/1.6 system-ui,sans-serif}main{max-width:820px;margin:auto;padding:40px 24px}a{color:#fff;overflow-wrap:anywhere;text-underline-offset:4px}a:hover{color:#fb4f14}a:focus-visible{outline:3px solid #fb4f14;outline-offset:4px}ul{padding-left:22px}li{padding:10px 0}h1{font-size:28px;overflow-wrap:anywhere}</style>
</head><body><main><p><a href="../">Parent directory</a></p><h1>ADDON_ID/</h1><ul>
'''.replace('ADDON_ID', escape(addon_id)) + rows + '\n</ul></main></body></html>\n').encode('utf-8')


def update(source, companion_source=None):
    # All input checks finish before files in the local repository are changed.
    package_bytes = source.read_bytes()
    addon, manifest, version = read_skin(package_bytes)
    new_hash = digest(package_bytes)
    index = E.parse(ROOT / 'addons.xml').getroot()
    existing = index.findall(f"addon[@id='{SKIN_ID}']")
    if index.tag != 'addons' or len(existing) != 1:
        raise ValueError('Expected one existing skin entry in addons.xml')
    old = existing[0]
    old_version = old.get('version', '')
    if re.fullmatch(VERSION_PATTERN, old_version) is None:
        raise ValueError('Invalid current skin version')
    old_package = ROOT / SKIN_ID / f'{SKIN_ID}-{old_version}.zip'
    old_hash = digest(old_package.read_bytes())
    destination = ROOT / SKIN_ID / f'{SKIN_ID}-{version}.zip'
    if destination.exists() and destination.read_bytes() != package_bytes:
        raise ValueError('This version already has different package bytes; use a new version')
    packages = [(SKIN_ID, addon, manifest, version, package_bytes, destination)]
    if companion_source is not None:
        companion_bytes = companion_source.read_bytes()
        companion, companion_manifest, companion_version = read_companion(companion_bytes)
        companion_destination = ROOT / COMPANION_ID / f'{COMPANION_ID}-{companion_version}.zip'
        if companion_destination.exists() and companion_destination.read_bytes() != companion_bytes:
            raise ValueError('This companion version already has different bytes; use a new version')
        packages.append((COMPANION_ID, companion, companion_manifest, companion_version,
                         companion_bytes, companion_destination))
    dependency = addon.find("requires/import[@addon='service.milehighnights']")
    if dependency is not None and companion_source is None:
        if index.find("addon[@id='service.milehighnights']") is None:
            raise ValueError('This skin requires its companion ZIP; pass --companion')
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    if old_hash not in readme and new_hash not in readme:
        raise ValueError('Could not locate the current skin checksum in README.md')
    readme = readme.replace('**Mile High Nights ' + old_version + '**',
                            '**Mile High Nights ' + version + '**')
    skin_row = f'| `{SKIN_ID}` | `{version}` | `{SKIN_ID}/{destination.name}` |'
    readme = re.sub(r'^\| `skin\.whitfieldcinema` \|.*$', skin_row, readme, flags=re.M)
    readme = readme.replace(old_hash, new_hash)
    readme = readme.replace('The exact original skin ZIP SHA-256 is:',
                            'The current skin ZIP SHA-256 is:')
    display = (ROOT / 'index.html').read_text(encoding='utf-8').replace(
        'Skin ' + old_version, 'Skin ' + version)
    if companion_source is not None:
        row = f'| `{COMPANION_ID}` | `{companion_version}` | `{COMPANION_ID}/{companion_destination.name}` |'
        pattern = r'^\| `service\.milehighnights` \|.*$'
        if re.search(pattern, readme, re.M):
            readme = re.sub(pattern, row, readme, flags=re.M)
        else:
            skin_row = re.search(r'^\| `skin\.whitfieldcinema` \|.*$', readme, re.M)
            if skin_row is None:
                raise ValueError('README package table is missing')
            readme = readme[:skin_row.end()] + '\n' + row + readme[skin_row.end():]
        link = '<li><a href="service.milehighnights/">service.milehighnights/</a></li>'
        if 'href="service.milehighnights/"' not in display:
            anchor = '<li><a href="addons.xml">'
            if anchor not in display:
                raise ValueError('Root directory listing is missing')
            display = display.replace(anchor, link + '\n      ' + anchor, 1)
        footer = r'(Skin ' + re.escape(version) + r' · Repository 1\.0\.0)(?: · Companion [^<]+)?'
        display = re.sub(footer, r'\1 · Companion ' + companion_version, display)

    protected_paths = [ROOT / f'{REPO_ID}-1.0.0.zip',
                       ROOT / f'{REPO_ID}-1.0.0.zip.sha256']
    protected_paths.extend(p for p in (ROOT / REPO_ID).rglob('*') if p.is_file())
    protected_paths.extend((ROOT / SKIN_ID).glob(SKIN_ID + '-*.zip'))
    protected_paths.extend((ROOT / SKIN_ID).glob(SKIN_ID + '-*.zip.sha256'))
    protected_paths.extend((ROOT / COMPANION_ID).glob(COMPANION_ID + '-*.zip'))
    protected_paths.extend((ROOT / COMPANION_ID).glob(COMPANION_ID + '-*.zip.sha256'))
    protected = {path: digest(path.read_bytes()) for path in protected_paths}

    for addon_id, package_addon, package_manifest, package_version, data, package_path in packages:
        previous = index.findall(f"addon[@id='{addon_id}']")
        if len(previous) > 1:
            raise ValueError('Duplicate add-on entry: ' + addon_id)
        if previous:
            position = list(index).index(previous[0])
            index.remove(previous[0])
            index.insert(position, deepcopy(package_addon))
        else:
            index.append(deepcopy(package_addon))
    E.indent(index, space='  ')
    index_bytes = E.tostring(index, encoding='utf-8', xml_declaration=True)
    for addon_id, package_addon, package_manifest, package_version, data, package_path in packages:
        package_path.parent.mkdir(exist_ok=True)
        package_path.write_bytes(data)
        if package_path.read_bytes() != data:
            raise ValueError('Canonical package copy did not preserve the input bytes')
        Path(str(package_path) + '.sha256').write_text(digest(data), encoding='ascii')
        (ROOT / addon_id / 'addon.xml').write_bytes(package_manifest)
        (ROOT / addon_id / 'index.html').write_bytes(addon_directory_page(addon_id, package_path))
    (ROOT / 'addons.xml').write_bytes(index_bytes)
    (ROOT / 'addons.xml.sha256').write_text(digest(index_bytes), encoding='ascii')
    (ROOT / 'README.md').write_text(readme, encoding='utf-8')
    (ROOT / 'index.html').write_text(display, encoding='utf-8')
    for path, previous_hash in protected.items():
        if digest(path.read_bytes()) != previous_hash:
            raise ValueError('A protected repository or historical release file changed: ' + path.name)
    subprocess.run([sys.executable, str(ROOT / 'validate_repository.py')], check=True)
    print(f'Staged {SKIN_ID} {version}; exact input SHA-256: {new_hash}')
    if companion_source is not None:
        print(f'Staged {COMPANION_ID} {companion_version}; exact input SHA-256: {digest(companion_bytes)}')
    print('Repository 1.0.0 and historical skin ZIPs are unchanged. '
          'No publication or Shield runtime verification was performed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skin_zip', type=Path, help='Path to the completed skin ZIP')
    parser.add_argument('--companion', type=Path, help='Optional companion add-on ZIP')
    args = parser.parse_args()
    update(args.skin_zip, args.companion)
