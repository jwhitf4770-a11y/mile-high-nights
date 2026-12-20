#!/usr/bin/env python3
"""Build local setup-wizard distribution files; never install or publish anything.

Published versions are immutable. --rebuild-development is exclusively for an
unpublished development package. SPDX-License-Identifier: GPL-3.0-only
"""
import argparse
import hashlib
import html
import io
import json
from pathlib import Path
import stat
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(data, spec):
    node = ET.fromstring(data)
    if (node.tag, node.get('id'), node.get('version')) != ('addon', spec['id'], spec['version']):
        raise ValueError('Unexpected add-on manifest identity: ' + spec['id'])
    return node


def wizard_archive(spec, timestamp):
    source = ROOT / spec['id']
    xml = (source / 'addon.xml').read_bytes()
    node = manifest(xml, spec)
    files = []
    for path in sorted(source.rglob('*')):
        relative = path.relative_to(source)
        if any(part in ('__pycache__', '.pytest_cache', '.git') for part in relative.parts):
            continue
        if path.is_symlink():
            raise ValueError('Source symlinks are not permitted: ' + str(relative))
        if not path.is_file() or path.name.endswith(('.pyc', '.pyo', '.zip', '.sha256')):
            continue
        if relative.as_posix() == 'index.html':
            continue
        files.append((relative.as_posix(), path.read_bytes()))
    names = {name for name, _ in files}
    required = {'addon.xml', 'default.py', 'LICENSE.txt', 'COPYING-GPL-3.0.txt'}
    if not required <= names or not any(n.startswith('tests/') and n.endswith('.py') for n in names):
        raise ValueError('Wizard must include its executable, tests and license files')
    stream = io.BytesIO()
    # Stored entries avoid compression-library differences across CI/Python hosts.
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_STORED) as archive:
        for name, content in files:
            info = zipfile.ZipInfo(spec['id'] + '/' + name, tuple(timestamp))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, content)
    return stream.getvalue(), xml, node


def upstream_archive(spec):
    filename = spec['id'] + '-' + spec['version'] + '.zip'
    local = ROOT / spec['id'] / filename
    if local.exists():
        data = local.read_bytes()
    else:
        url = urllib.parse.urlsplit(spec['url'])
        if url.scheme != 'https' or url.netloc not in spec.get('allowed_hosts', ['raw.githubusercontent.com']):
            raise ValueError('Only the pinned upstream HTTPS host is permitted')
        request = urllib.request.Request(spec['url'], headers={'User-Agent': 'MileHighNights-Release/1.0'})
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 200 or response.geturl() != spec['url']:
                raise ValueError('Unexpected upstream response or redirect')
            data = response.read(spec['bytes'] + 1)
    if len(data) != spec['bytes'] or digest(data) != spec['sha256']:
        raise ValueError('Original upstream repository ZIP size or checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != set(spec['entries']):
            raise ValueError('Unexpected files in upstream repository ZIP')
        xml = archive.read(spec['id'] + '/addon.xml')
    if digest(xml) != spec['manifest_sha256']:
        raise ValueError('Original upstream manifest checksum mismatch')
    node = manifest(xml, spec)
    if node.findtext("extension[@point='xbmc.addon.metadata']/license") != spec['declared_license']:
        raise ValueError('Upstream license declaration changed')
    return data, xml, node


def directory_page(addon_id, filename, extra=()):
    names = [filename, filename + '.sha256', 'addon.xml', *extra]
    rows = '\n'.join('<li><a href="' + html.escape(n, quote=True) + '">' +
                     html.escape(n) + '</a></li>' for n in names)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + html.escape(addon_id) + '</title></head><body>'
            '<p><a href="../">Parent directory</a></p><h1>' + html.escape(addon_id) +
            '</h1><ul>' + rows + '</ul></body></html>\n').encode('utf-8')


def build(rebuild_development=False):
    config = json.loads((ROOT / 'setup-release.json').read_text(encoding='utf-8'))
    for name, expected in config['protected_packages'].items():
        if digest((ROOT / name).read_bytes()) != expected:
            raise ValueError('Published package differs from its recorded release: ' + name)
    wizard = config['wizard']
    upstreams = config.get('upstreams')
    if upstreams is None:
        upstreams = [config['upstream']]
    if not upstreams or len({spec['id'] for spec in upstreams}) != len(upstreams):
        raise ValueError('Expected unique pinned upstream repositories')
    generated_ids = {wizard['id'], *(spec['id'] for spec in upstreams)}
    protected = {p: digest(p.read_bytes()) for p in ROOT.rglob('*') if p.is_file()
                 and p.name.endswith(('.zip', '.zip.sha256'))
                 and not any(p.name.startswith(a + '-') for a in generated_ids)}
    index = ET.fromstring((ROOT / 'addons.xml').read_bytes())
    ids = [e.get('id') for e in index]
    if index.tag != 'addons' or len(ids) != len(set(ids)):
        raise ValueError('Invalid or duplicate add-on entries in repository feed')
    for addon_id in ('repository.milehighnights', 'skin.whitfieldcinema',
                     'service.milehighnights'):
        node = index.find("addon[@id='" + addon_id + "']")
        if node is None or not node.get('version'):
            raise ValueError('Expected existing feed entry: ' + addon_id)
        if addon_id == 'repository.milehighnights' and node.get('version') != '1.0.0':
            raise ValueError('The original repository bootstrap must stay at 1.0.0')
        package = ROOT / addon_id / (addon_id + '-' + node.get('version') + '.zip')
        if not package.is_file():
            raise ValueError('Existing feed entry has no package: ' + addon_id)
    for addon_id in config.get('retired_feed_addons', []):
        if addon_id in generated_ids or addon_id in ('repository.milehighnights', 'skin.whitfieldcinema', 'service.milehighnights'):
            raise ValueError('A current package cannot be retired from the feed')
        for node in index.findall("addon[@id='" + addon_id + "']"):
            index.remove(node)
    packages = [(wizard, wizard_archive(wizard, config['archive_timestamp']))]
    packages.extend((spec, upstream_archive(spec)) for spec in upstreams)
    writes = {}
    for spec, (data, xml, node) in packages:
        addon_id = spec['id']
        filename = addon_id + '-' + spec['version'] + '.zip'
        destination = ROOT / addon_id / filename
        destinations = [destination, ROOT / filename] if spec is wizard else [destination]
        for path in destinations:
            if path.exists() and path.read_bytes() != data:
                if spec is not wizard or not rebuild_development:
                    raise ValueError('Version already has different bytes; bump version: ' + path.name)
            writes[path] = data
            writes[Path(str(path) + '.sha256')] = digest(data).encode('ascii')
        is_upstream = spec is not wizard
        if is_upstream:
            writes[ROOT / addon_id / 'addon.xml'] = xml
        extras = ('UPSTREAM.txt',) if is_upstream else ()
        if is_upstream and spec.get('license_file'):
            license_path = ROOT / spec['license_file']
            if license_path.is_symlink() or not license_path.is_file() or not license_path.resolve().is_relative_to(ROOT.resolve()):
                raise ValueError('Pinned upstream license file is unavailable')
            license_name = license_path.name
            extras += (license_name,)
            writes[ROOT / addon_id / license_name] = license_path.read_bytes()
        writes[ROOT / addon_id / 'index.html'] = directory_page(addon_id, filename, extras)
        previous = index.find("addon[@id='" + addon_id + "']")
        if previous is None:
            index.append(node)
        else:
            position = list(index).index(previous)
            index.remove(previous)
            index.insert(position, node)
    for upstream in upstreams:
        provenance = ROOT / upstream.get('provenance_file', 'UPSTREAM_SETUP.md')
        if provenance.is_symlink() or not provenance.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError('Upstream provenance path escapes the repository')
        writes[ROOT / upstream['id'] / 'UPSTREAM.txt'] = provenance.read_bytes()
    ET.indent(index, space='  ')
    feed = ET.tostring(index, encoding='utf-8', xml_declaration=True) + b'\n'
    writes[ROOT / 'addons.xml'] = feed
    writes[ROOT / 'addons.xml.sha256'] = digest(feed).encode('ascii')
    for path, data in writes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
    for path, expected in protected.items():
        if digest(path.read_bytes()) != expected:
            raise ValueError('A protected existing package changed: ' + str(path))
    print(json.dumps({'wizard': wizard, 'wizard_sha256': digest(packages[0][1][0]),
                      'upstream_sha256': {spec['id']: digest(values[0]) for spec, values in packages[1:]},
                      'feed_sha256': digest(feed), 'published': False}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild-development', action='store_true',
                        help='Allow replacing an UNPUBLISHED wizard package at the same version')
    build(parser.parse_args().rebuild_development)
