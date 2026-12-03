#!/usr/bin/env python3
"""Build a reproducible source release, excluding samples and analysis output."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parent


def build_release(destination):
    destination = Path(destination).resolve()
    files = list(ROOT.glob('*.py'))
    files.extend(ROOT / name for name in ('README.md', 'VALIDATION.md', 'LICENSE', 'UPSTREAM.json', 'VERSION'))
    for directory in ('src', 'runtime', 'tests', 'tools'):
        files.extend(path for path in (ROOT / directory).rglob('*')
                     if path.suffix in ('.py', '.lua', '.luau') and '__pycache__' not in path.parts)
    entries = {path.relative_to(ROOT).as_posix(): path.read_bytes() for path in sorted(set(files))}
    manifest = {name: hashlib.sha256(raw).hexdigest() for name, raw in entries.items()}
    entries['MANIFEST.sha256.json'] = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(entries.items()):
            info = zipfile.ZipInfo('luraph-deobf/' + name, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None:
            raise ValueError('release archive failed CRC verification')
        for name, digest in manifest.items():
            if hashlib.sha256(archive.read('luraph-deobf/' + name)).hexdigest() != digest:
                raise ValueError('release manifest mismatch: ' + name)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix(destination.suffix + '.sha256').write_text(digest + '  ' + destination.name + '\n')
    return {'archive': str(destination), 'sha256': digest, 'files': len(entries), 'bytes': destination.stat().st_size}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', default=str(ROOT / 'package' / ('luraph-deobf-' + (ROOT / 'VERSION').read_text().strip() + '.zip')))
    args = parser.parse_args()
    try:
        result = build_release(args.output)
    except FileExistsError:
        parser.error('output already exists; choose another output path')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
