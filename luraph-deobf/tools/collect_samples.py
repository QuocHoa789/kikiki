#!/usr/bin/env python3
"""Collect versioned Luraph 14.9 samples from local Git checkouts.

The repositories are read only. Copies are content-addressed and a manifest
records each repository commit, original path and SHA-256. No sample executes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from source_scan import tokens


SOURCES = {
    'sixzens': ('SixZensED/luau-obfuscator-samples', 'sixzens-samples'),
    'zain20m': ('Zain20m/Samples', 'zain20m-samples'),
    'xyraniz': ('Xyraniz/Obfuscator-Samples', 'upstream-xyraniz'),
}
HEADER = re.compile(rb'--\s*This file was protected using Luraph Obfuscator v?14\.9(?![\d.])', re.I)
VERSION_PATH = re.compile(r'(?:^|[/ _-])v?14\.9(?=$|[/ _-])', re.I)


def collect(checkouts, destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    manifest = {'version': '14.9', 'repositories': {}, 'samples': [],
                'unique_contents': 0, 'execution_performed': False}
    hashes = set()
    for name, (repository, _) in SOURCES.items():
        root = Path(checkouts[name]).resolve()
        commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
        listed = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z'])
        count = 0
        for relative in sorted(path.decode('utf-8') for path in listed.split(b'\0') if path):
            path = root / relative
            if path.is_symlink() or path.suffix.lower() not in ('.lua', '.luau', '.txt'):
                continue
            raw = path.read_bytes()
            # sample 2 of Zain20m is concatenated: its header is not at byte 0.
            matches = list(HEADER.finditer(raw))
            basis = 'header' if matches else 'repository-version-path'
            if matches:
                # A quoted example must not create a version match.
                literals = [(start, end) for kind, _, start, end in tokens(raw.decode('latin-1'))
                            if kind in ('string', 'longstring')]
                if not any(not any(start <= match.start() < end for start, end in literals)
                           for match in matches):
                    continue
            elif not VERSION_PATH.search(relative):
                continue
            digest = hashlib.sha256(raw).hexdigest()
            target = destination / name / (digest + '.lua')
            target.parent.mkdir(exist_ok=True)
            if target.exists() and target.read_bytes() != raw:
                raise ValueError('existing sample differs from its SHA-256 filename: ' + str(target))
            if not target.exists():
                target.write_bytes(raw)
            manifest['samples'].append({'repository': repository, 'commit': commit,
                                        'original_path': relative, 'sha256': digest,
                                        'bytes': len(raw), 'version_basis': basis,
                                        'sample': target.relative_to(destination).as_posix()})
            hashes.add(digest)
            count += 1
        manifest['repositories'][name] = {'url': 'https://github.com/' + repository,
                                          'commit': commit, 'samples': count}
    manifest['unique_contents'] = len(hashes)
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination')
    for name, (_, default) in SOURCES.items():
        parser.add_argument('--' + name, default=str(ROOT / default))
    args = parser.parse_args()
    manifest = collect({name: getattr(args, name) for name in SOURCES}, args.destination)
    print(json.dumps({'repositories': manifest['repositories'],
                      'samples': len(manifest['samples']),
                      'unique_contents': manifest['unique_contents']}, indent=2))


if __name__ == '__main__':
    main()
