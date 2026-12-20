#!/usr/bin/env python3
"""Build progress repair packages from an immutable baseline and text source.

The complete skin XML and original licensed assets remain in every ZIP. Existing
published versions are immutable. This script stages files locally; publication
is performed separately by the tested GitHub Actions workflow.
SPDX-License-Identifier: GPL-2.0-only
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import stat
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_STORED

from update_skin_release import update

ROOT = Path(__file__).resolve().parent
SKIPPED_PARTS = {'__pycache__', '.pytest_cache', '.git'}


def safe_relative(value):
    path = PurePosixPath(value)
    if not path.parts or path.is_absolute() or '..' in path.parts or '\\' in value:
        raise ValueError('Unsafe package path: ' + value)
    return path


def source_files(root):
    files = {}
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if SKIPPED_PARTS.intersection(relative.parts):
            continue
        if path.is_symlink():
            raise ValueError('Symlinks are not package source: ' + str(path))
        if not path.is_file() or path.name.endswith(('.pyc', '.pyo', '.zip', '.sha256')):
            continue
        if relative.as_posix() == 'index.html':
            continue
        safe_relative(relative.as_posix())
        files[relative.as_posix()] = path.read_bytes()
    return files


def skin_files(spec):
    baseline = (ROOT / spec['baseline']).read_bytes()
    if sha256(baseline).hexdigest() != spec['baseline_sha256']:
        raise ValueError('Published skin baseline checksum changed')
    files = {}
    with ZipFile(BytesIO(baseline)) as archive:
        if archive.testzip() is not None:
            raise ValueError('Skin baseline ZIP is corrupt')
        seen = set()
        for entry in archive.infolist():
            path = safe_relative(entry.filename)
            if path.parts[0] != spec['id'] or entry.filename in seen:
                raise ValueError('Unexpected or duplicate baseline entry')
            seen.add(entry.filename)
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError('Baseline symlinks are not supported')
            if not entry.is_dir():
                files[PurePosixPath(*path.parts[1:]).as_posix()] = archive.read(entry)
    overrides = source_files(ROOT / spec['overrides'])
    if 'addon.xml' not in overrides or 'xml/Home.xml' not in overrides:
        raise ValueError('Progress skin source overrides are incomplete')
    for name, content in overrides.items():
        if PurePosixPath(name).suffix not in ('.xml', '.py', '.md', '.txt', '.json'):
            raise ValueError('Only reviewed text overrides are permitted: ' + name)
        content.decode('utf-8')
        files[name] = content
    for asset in spec.get('assets', []):
        source = safe_relative(asset['source'])
        target = safe_relative(asset['target'])
        if source.parts[0] != 'skin-assets' or target.parts[:2] != ('media', 'backgrounds'):
            raise ValueError('Unexpected skin asset location')
        path = ROOT / str(source)
        if path.is_symlink() or path.suffix.lower() != '.png' or target.suffix.lower() != '.png':
            raise ValueError('Only pinned PNG background assets are supported')
        content = path.read_bytes()
        if len(content) != asset['bytes'] or sha256(content).hexdigest() != asset['sha256']:
            raise ValueError('Skin background asset does not match the approved image')
        if not content.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('Skin background is not a PNG image')
        files[str(target)] = content
    for name, content in files.items():
        if name.endswith('.xml'):
            ET.fromstring(content)
    return files


def package(spec, files, timestamp):
    node = ET.fromstring(files['addon.xml'])
    if (node.get('id'), node.get('version')) != (spec['id'], spec['version']):
        raise ValueError('Source version does not match release configuration: ' + spec['id'])
    stream = BytesIO()
    with ZipFile(stream, 'w', ZIP_STORED) as archive:
        for name, content in sorted(files.items()):
            info = ZipInfo(spec['id'] + '/' + name, tuple(timestamp))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = ZIP_STORED
            archive.writestr(info, content)
    return stream.getvalue()


def build(stage_dir=None):
    config = json.loads((ROOT / 'progress-release.json').read_text(encoding='utf-8'))
    skin_spec, companion_spec = config['skin'], config['companion']
    skin_source = skin_files(skin_spec)
    skin = package(skin_spec, skin_source, config['archive_timestamp'])
    companion = package(companion_spec, source_files(ROOT / companion_spec['id']),
                        config['archive_timestamp'])
    # Verify dependency compatibility before publishing either package in the feed.
    skin_manifest = ET.fromstring(skin_source['addon.xml'])
    dependency = skin_manifest.find("requires/import[@addon='service.milehighnights']")
    if dependency is None or dependency.get('version') != companion_spec['version']:
        raise ValueError('Skin must require the companion version implementing its new actions')
    data = [(skin_spec, skin), (companion_spec, companion)]

    def write_inputs(folder):
        paths = []
        for spec, content in data:
            target = folder / (spec['id'] + '-' + spec['version'] + '.zip')
            if target.exists() and target.read_bytes() != content:
                raise ValueError('Refusing different bytes at an existing version: ' + str(target))
            target.write_bytes(content)
            paths.append(target)
        return paths

    if stage_dir is not None:
        stage_dir.mkdir(parents=True, exist_ok=True)
        paths = write_inputs(stage_dir)
    else:
        with tempfile.TemporaryDirectory(prefix='mhn-progress-release-') as temporary:
            paths = write_inputs(Path(temporary))
            update(paths[0], paths[1])
    for spec, content in data:
        print(spec['id'] + ' ' + spec['version'] + ' SHA256 ' + sha256(content).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-dir', type=Path,
                        help='Write draft ZIPs here without changing repository metadata')
    build(parser.parse_args().stage_dir)
