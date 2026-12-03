from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.collect_samples import SOURCES, collect


class CollectionTests(unittest.TestCase):
    def test_embedded_sample_header_and_version_paths_keep_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'embedded.lua').write_text('print("wrapper")\n-- This file was protected using Luraph Obfuscator v14.9\nreturn 1')
            (root / 'example.lua').write_text('local s = [[-- This file was protected using Luraph Obfuscator v14.9]]')
            (root / 'other.lua').write_text('-- This file was protected using Luraph Obfuscator v14.9.1\nreturn 1')
            folder = root / 'Luraph/V14.9'
            folder.mkdir(parents=True)
            (folder / 'noheader.lua').write_text('return 2')
            files = b'embedded.lua\0example.lua\0other.lua\0Luraph/V14.9/noheader.lua\0'

            def git(command, **kwargs):
                return 'abc123\n' if command[-1] == 'HEAD' else files

            with patch('tools.collect_samples.subprocess.check_output', side_effect=git):
                output = root / 'out'
                result = collect({name: root for name in SOURCES}, output)
                self.assertEqual(len(result['samples']), 6)
                self.assertEqual(result['unique_contents'], 2)
                self.assertFalse(result['execution_performed'])
                self.assertEqual({item['version_basis'] for item in result['samples']},
                                 {'header', 'repository-version-path'})
                # Repeated collection preserves the same content-addressed files.
                self.assertEqual(result, collect({name: root for name in SOURCES}, output))
                sample = output / result['samples'][0]['sample']
                sample.write_text('changed by user')
                with self.assertRaisesRegex(ValueError, 'differs'):
                    collect({name: root for name in SOURCES}, output)
