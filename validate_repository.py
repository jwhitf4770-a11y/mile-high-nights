#!/usr/bin/env python3
"""Validate this local Kodi repository without network requests or installation.

SPDX-License-Identifier: GPL-2.0-only
"""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse, unquote
from zipfile import ZipFile
import json
import re
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parent
RAW = 'https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/'
REQUIRED_IDS = {'repository.milehighnights', 'skin.whitfieldcinema'}
COMPANION_ID = 'service.milehighnights'
WIZARD_ID = 'script.milehighnights.setup'
REPOSITORY_SHA256 = 'ba73b3eac61c41c69dc98e912c8182dc2d24f7d4bb62b6d7f6b2bbcc3c5dc291'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksum(path):
    expected = Path(str(path) + '.sha256').read_text(encoding='ascii')
    actual = sha256(path.read_bytes()).hexdigest()
    require(re.fullmatch(r'[0-9a-f]{64}', expected) is not None,
            f'Checksum must be a plain 64-character digest: {path.name}')
    require(actual == expected, f'Checksum mismatch: {path}')
    return actual


def signature(node):
    return (node.tag, tuple(sorted(node.attrib.items())), (node.text or '').strip(),
            tuple(signature(child) for child in node))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.hrefs.extend(value for key, value in attrs if key == 'href')


def validate():
    setup_config = json.loads((ROOT / 'setup-release.json').read_text(encoding='utf-8'))
    upstream_list = setup_config.get('upstreams')
    if upstream_list is None:
        upstream_list = [setup_config['upstream']]
    upstreams = {spec['id']: spec for spec in upstream_list}
    require(len(upstreams) == len(upstream_list) and upstreams, 'Duplicate or missing upstream pins')
    checksum(ROOT / 'addons.xml')
    index = E.parse(ROOT / 'addons.xml').getroot()
    require(index.tag == 'addons', 'Unexpected index root')
    entries = index.findall('addon')
    indexed = {entry.get('id'): entry for entry in entries}
    require(len(entries) == len(indexed), 'Duplicate add-on IDs')
    require(REQUIRED_IDS <= set(indexed) <= REQUIRED_IDS | {COMPANION_ID, WIZARD_ID} | set(upstreams),
            'Unexpected add-on IDs')
    require((WIZARD_ID in indexed) == set(upstreams).issubset(indexed),
            'Setup wizard and all its upstream repositories must be published together')
    skin_version = indexed['skin.whitfieldcinema'].get('version', '')
    require(re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}(?:[A-Za-z0-9~+.-]*)?', skin_version) is not None,
            'Invalid skin version in index')
    expected_versions = {'repository.milehighnights': '1.0.0', 'skin.whitfieldcinema': skin_version}
    if COMPANION_ID in indexed:
        companion_version = indexed[COMPANION_ID].get('version', '')
        require(re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}(?:[A-Za-z0-9~+.-]*)?', companion_version) is not None,
                'Invalid companion version in index')
        expected_versions[COMPANION_ID] = companion_version
    for addon_id in (WIZARD_ID, *upstreams):
        if addon_id in indexed:
            version = indexed[addon_id].get('version', '')
            require(re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}(?:[A-Za-z0-9~+.-]*)?', version) is not None,
                    'Invalid setup package version: ' + addon_id)
            expected_versions[addon_id] = version
    companion_required = indexed['skin.whitfieldcinema'].find("requires/import[@addon='service.milehighnights']")
    require(companion_required is None or COMPANION_ID in indexed, 'Required companion missing from repository')
    package_hashes = {}
    for addon_id, version in expected_versions.items():
        entry = indexed[addon_id]
        require(entry.get('version') == version, f'Incorrect index version: {addon_id}')
        folder = ROOT / addon_id
        package = folder / f'{addon_id}-{version}.zip'
        package_hashes[addon_id] = checksum(package)
        source = E.parse(folder / 'addon.xml').getroot()
        require(signature(source) == signature(entry), f'Index/source mismatch: {addon_id}')
        with ZipFile(package) as archive:
            require(archive.testzip() is None, f'Corrupt ZIP: {package.name}')
            names = archive.namelist()
            require(len(names) == len(set(names)), f'Duplicate ZIP entries: {package.name}')
            for name in names:
                path = PurePosixPath(name)
                require(not path.is_absolute() and '..' not in path.parts,
                        f'Unsafe archive path: {package.name}')
                require(path.parts and path.parts[0] == addon_id,
                        f'Incorrect ZIP root folder: {package.name}')
            internal = E.fromstring(archive.read(f'{addon_id}/addon.xml'))
            require(signature(internal) == signature(entry), f'ZIP/index mismatch: {addon_id}')
            if addon_id == 'skin.whitfieldcinema':
                require(internal.get('name') == 'Mile High Nights', 'Unexpected skin display name')
                require('Estuary by phil65 and Ichabod Fletchman' in internal.get('provider-name', ''),
                        'Original Estuary attribution is missing')
                for relative in ['LICENSE.txt', 'LICENSE-MODIFICATIONS.txt', 'COPYING-GPL-2.0.txt',
                                 'development/customize_skin.py', 'development/discovery_hubs.py',
                                 'development/theme_accessibility.py', 'xml/Home.xml']:
                    require(f'{addon_id}/{relative}' in names, f'Skin source/license missing: {relative}')
            elif addon_id == COMPANION_ID:
                require(internal.get('name') == 'Mile High Nights Companion', 'Unexpected companion name')
                require(internal.findtext("extension[@point='xbmc.addon.metadata']/license") == 'GPL-3.0-only',
                        'Companion GPL-3.0 license metadata missing')
                for point, library in [('xbmc.service', 'service.py'), ('xbmc.python.script', 'default.py')]:
                    extension = internal.find(f"extension[@point='{point}']")
                    require(extension is not None and extension.get('library') == library,
                            'Companion entry point missing: ' + point)
                for relative in ['LICENSE.txt', 'COPYING-GPL-3.0.txt', 'README.md', 'service.py',
                                 'default.py', 'mhn_ratings.py', 'seren_actions.py',
                                 'seren_progress.py', 'progress_ui.py',
                                 'tests/test_companion.py', 'tests/test_progress.py']:
                    require(f'{addon_id}/{relative}' in names, f'Companion source/license missing: {relative}')
            elif addon_id == WIZARD_ID:
                require(internal.get('name') == 'Mile High Nights Setup Wizard', 'Unexpected wizard name')
                extension = internal.find("extension[@point='xbmc.python.script']")
                require(extension is not None and extension.get('library') == 'default.py',
                        'Wizard script entry point missing')
                require(extension.findtext('provides') == 'executable', 'Wizard must appear in Program add-ons')
                requires = internal.findall('requires/import')
                require(len(requires) == 1 and requires[0].get('addon') == 'xbmc.python',
                        'Wizard must install before provider dependencies are available')
                for relative in ['default.py', 'README.md', 'LICENSE.txt', 'COPYING-GPL-3.0.txt']:
                    require(f'{addon_id}/{relative}' in names, f'Wizard source/license missing: {relative}')
                require(any(name.startswith(addon_id + '/tests/test_') for name in names),
                        'Wizard regression tests missing')
            elif addon_id in upstreams:
                spec = upstreams[addon_id]
                require(version == spec['version'] and package_hashes[addon_id] == spec['sha256']
                        and package.stat().st_size == spec['bytes'],
                        'Upstream repository ZIP must remain byte-for-byte unchanged: ' + addon_id)
                require(sha256(archive.read(f'{addon_id}/addon.xml')).hexdigest() == spec['manifest_sha256'],
                        'Upstream manifest differs from pinned source: ' + addon_id)

    repo = indexed['repository.milehighnights']
    directory = repo.find("extension[@point='xbmc.addon.repository']/dir")
    require(directory is not None, 'Repository directory settings missing')
    require(directory.get('minversion') == '21.0.0' and directory.get('maxversion') == '21.99.99',
            'Incorrect Kodi version range')
    require(directory.findtext('info') == RAW + 'addons.xml', 'Incorrect index URL')
    require(directory.find('info').get('compressed') == 'false', 'Unexpected compression flag')
    require(directory.findtext('checksum') == RAW + 'addons.xml.sha256', 'Incorrect checksum URL')
    require(directory.find('checksum').get('verify') == 'sha256', 'Index must use SHA-256')
    require(directory.findtext('datadir') == RAW and directory.find('datadir').get('zip') == 'true',
            'Incorrect distribution directory')
    require(directory.findtext('hashes') == 'sha256', 'ZIP hashes must use SHA-256')
    bootstrap = ROOT / 'repository.milehighnights-1.0.0.zip'
    require(package_hashes['repository.milehighnights'] == REPOSITORY_SHA256,
            'The original repository 1.0.0 package must remain unchanged')
    require(checksum(bootstrap) == package_hashes['repository.milehighnights'],
            'Bootstrap ZIP differs from the canonical repository package')
    require((ROOT / '.nojekyll').is_file(), 'Missing .nojekyll')
    if WIZARD_ID in indexed:
        wizard_bootstrap = ROOT / f'{WIZARD_ID}-{expected_versions[WIZARD_ID]}.zip'
        require(checksum(wizard_bootstrap) == package_hashes[WIZARD_ID],
                'Wizard direct download differs from its canonical package')

    link_count = 0
    for page in ROOT.rglob('index.html'):
        parser = Links()
        html = page.read_text(encoding='utf-8')
        parser.feed(html)
        require(not re.search(r'<a\s+(?!href=)[^>]*href=', html, flags=re.IGNORECASE),
                f'Kodi directory links must put href first: {page.relative_to(ROOT)}')
        for href in parser.hrefs:
            url = urlparse(href)
            if url.scheme or url.netloc or not url.path:
                continue
            target = (page.parent / unquote(url.path)).resolve()
            require(target.is_relative_to(ROOT.resolve()), f'Link escapes repository: {href}')
            require(target.exists(), f'Broken local link in {page.relative_to(ROOT)}: {href}')
            if url.path.endswith('/'):
                require((target / 'index.html').is_file(), f'Missing directory index: {href}')
            link_count += 1
    print(f'PASS: {len(indexed)} add-ons (skin {skin_version}); index and {len(indexed)+1} current ZIP SHA-256 sidecars; '
          'ZIP integrity and metadata; skin source/licenses; original repository bootstrap; '
          'Kodi 21.x range; repository URLs; '
          f'{link_count} local HTML links.')
    print('Static validation only. Publication, live downloads and Shield runtime are not tested.')
    for addon_id, digest in package_hashes.items():
        print(f'{addon_id}: {digest}')


if __name__ == '__main__':
    validate()
