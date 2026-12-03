"""Tests for the GitHub release publisher; no network access is performed."""
import hashlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import publish_release as publish


def write_archive(directory, content=b'archive', checksum=None):
    archive = Path(directory) / 'luraph-deobf-test.zip'
    archive.write_bytes(content)
    digest = checksum or hashlib.sha256(content).hexdigest()
    archive.with_suffix('.zip.sha256').write_text('%s  %s\n' % (digest, archive.name))
    return archive


class ChecksumTests(unittest.TestCase):
    def test_matching_checksum_is_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory)
            self.assertEqual(publish.verify_archive(archive), hashlib.sha256(b'archive').hexdigest())

    def test_mismatched_checksum_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory, checksum='0' * 64)
            with self.assertRaisesRegex(SystemExit, 'checksum mismatch'):
                publish.verify_archive(archive)

    def test_missing_archive_or_checksum_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(SystemExit, 'archive not found'):
                publish.verify_archive(Path(directory) / 'absent.zip')
            archive = Path(directory) / 'present.zip'
            archive.write_bytes(b'x')
            with self.assertRaisesRegex(SystemExit, 'checksum file not found'):
                publish.verify_archive(archive)

    def test_wrong_filename_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory)
            archive.with_suffix('.zip.sha256').write_text(
                hashlib.sha256(b'archive').hexdigest() + '  another.zip\n')
            with self.assertRaisesRegex(SystemExit, 'filename does not match'):
                publish.verify_archive(archive)


class DryRunTests(unittest.TestCase):
    def test_dry_run_validates_without_token_or_network(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory)
            argv = ['--repo', 'owner/repo', '--asset', str(archive), '--dry-run']
            with mock.patch.dict(os.environ, {}, clear=True), \
                    mock.patch.object(publish, 'find_release') as find, \
                    mock.patch.object(publish, 'create_release') as create:
                self.assertEqual(publish.main(argv), 0)
                find.assert_not_called()
                create.assert_not_called()

    def test_dry_run_accepts_a_custom_token_variable(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory)
            with mock.patch.dict(os.environ, {'GH_PAT': 'secret'}, clear=True):
                self.assertEqual(publish.main(['--repo', 'owner/repo', '--asset', str(archive),
                                               '--token-env', 'GH_PAT', '--dry-run']), 0)


class PublishFlowTests(unittest.TestCase):
    def run_main(self, release, args=(), previous_asset=None):
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory)
            if previous_asset is not None:
                release['assets'] = [previous_asset]
            argv = ['--repo', 'owner/repo', '--asset', str(archive), *args]
            created = {'upload_url': 'https://uploads.github.com/repos/owner/repo/releases/1/assets{?name,label}',
                       'html_url': 'https://example/release', 'assets': []}
            patches = [
                mock.patch.dict(os.environ, {'GITHUB_TOKEN': 'secret'}, clear=True),
                mock.patch.object(publish, 'find_release', return_value=release),
                mock.patch.object(publish, 'create_release', return_value=created),
                mock.patch.object(publish, 'upload_asset', return_value={
                    'name': archive.name, 'size': 7, 'browser_download_url': 'https://example/asset'}),
                mock.patch.object(publish, 'delete_asset'),
            ]
            active = [patch.start() for patch in patches]
            try:
                self.assertEqual(publish.main(argv), 0)
            finally:
                for patch in reversed(patches):
                    patch.stop()
            return active

    def test_creates_release_then_uploads(self):
        patches = self.run_main(None)
        patches[2].assert_called_once()
        patches[3].assert_called_once()

    def test_existing_different_asset_is_not_deleted_by_default(self):
        release = {'upload_url': 'https://uploads.github.com/repos/owner/repo/releases/1/assets{?name,label}',
                   'html_url': 'https://example/release'}
        previous = {'id': 7, 'name': 'luraph-deobf-test.zip', 'digest': 'sha256:' + '0' * 64}
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory)
            with mock.patch.dict(os.environ, {'GITHUB_TOKEN': 'secret'}, clear=True), \
                    mock.patch.object(publish, 'find_release', return_value={**release, 'assets': [previous]}), \
                    mock.patch.object(publish, 'delete_asset') as delete, \
                    mock.patch.object(publish, 'upload_asset') as upload:
                with self.assertRaisesRegex(SystemExit, 'different asset'):
                    publish.main(['--repo', 'owner/repo', '--asset', str(archive)])
                delete.assert_not_called()
                upload.assert_not_called()

    def test_existing_asset_is_replaced_only_with_explicit_flag(self):
        release = {'upload_url': 'https://uploads.github.com/repos/owner/repo/releases/1/assets{?name,label}',
                   'html_url': 'https://example/release'}
        previous = {'id': 7, 'name': 'luraph-deobf-test.zip', 'digest': 'sha256:' + '0' * 64}
        patches = self.run_main(release, ['--replace-existing'], previous)
        patches[4].assert_called_once_with('owner/repo', previous, 'secret')
        patches[3].assert_called_once()

    def test_same_asset_digest_is_idempotent(self):
        release = {'upload_url': 'https://uploads.github.com/repos/owner/repo/releases/1/assets{?name,label}',
                   'html_url': 'https://example/release'}
        with tempfile.TemporaryDirectory() as directory:
            archive = write_archive(directory)
            sha = hashlib.sha256(archive.read_bytes()).hexdigest()
            previous = {'id': 7, 'name': archive.name, 'digest': 'sha256:' + sha,
                        'browser_download_url': 'https://example/current'}
            with mock.patch.dict(os.environ, {'GITHUB_TOKEN': 'secret'}, clear=True), \
                    mock.patch.object(publish, 'find_release', return_value={**release, 'assets': [previous]}), \
                    mock.patch.object(publish, 'upload_asset') as upload:
                self.assertEqual(publish.main(['--repo', 'owner/repo', '--asset', str(archive)]), 0)
                upload.assert_not_called()


class ApiTests(unittest.TestCase):
    def test_find_release_distinguishes_not_found_from_api_errors(self):
        with mock.patch.object(publish, 'request', return_value=(404, {'message': 'Not Found'})):
            self.assertIsNone(publish.find_release('owner/repo', 'v1', 'secret'))
        with mock.patch.object(publish, 'request', return_value=(403, {'message': 'Forbidden'})):
            with self.assertRaisesRegex(SystemExit, r'find release failed \(403\)'):
                publish.find_release('owner/repo', 'v1', 'secret')

    def test_invalid_repository_name_is_rejected_before_token_lookup(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit) as result:
                publish.main(['--repo', '../owner/repo', '--dry-run'])
        self.assertEqual(result.exception.code, 2)

    def test_release_tag_is_url_encoded(self):
        with mock.patch.object(publish, 'request', return_value=(404, {'message': 'Not Found'})) as request:
            self.assertIsNone(publish.find_release('owner/repo', 'release candidate/1', 'secret'))
        self.assertTrue(request.call_args.args[1].endswith('/release%20candidate%2F1'))

    def test_asset_filename_is_url_encoded(self):
        with tempfile.TemporaryDirectory() as directory:
            asset = Path(directory) / 'archive candidate.zip'
            asset.write_bytes(b'zip')
            with mock.patch.object(publish, 'request', return_value=(201, {'name': asset.name})) as request:
                publish.upload_asset({'upload_url': 'https://uploads.github.com/assets{?name,label}'}, asset, 'secret')
        url = request.call_args.args[1]
        self.assertEqual(parse_qs(urlsplit(url).query), {'name': ['archive candidate.zip']})


class RequestTests(unittest.TestCase):
    def test_http_error_message_is_reported(self):
        error = urllib.error.HTTPError(
            'https://api.github.com', 422, 'invalid', {},
            io.BytesIO(b'{"message": "already_exists"}'))
        opener = mock.MagicMock()
        opener.open.side_effect = error
        with mock.patch.object(publish.urllib.request, 'build_opener', return_value=opener):
            status, body = publish.request('POST', 'https://api.github.com', 'secret', payload={})
        self.assertEqual(status, 422)
        self.assertEqual(body, {'message': 'already_exists'})

    def test_empty_success_body_is_handled(self):
        response = mock.MagicMock()
        response.status = 204
        response.read.return_value = b''
        response.__enter__.return_value = response
        opener = mock.MagicMock()
        opener.open.return_value = response
        with mock.patch.object(publish.urllib.request, 'build_opener', return_value=opener):
            status, body = publish.request('DELETE', 'https://api.github.com', 'secret')
        self.assertEqual((status, body), (204, {}))

    def test_auth_header_is_never_sent_to_non_github_host(self):
        with mock.patch.object(publish.urllib.request, 'build_opener') as build:
            with self.assertRaisesRegex(SystemExit, 'non-GitHub HTTPS host'):
                publish.request('GET', 'https://attacker.example/collect', 'secret')
            build.assert_not_called()

    def test_redirect_handler_rejects_cross_host_redirect(self):
        handler = publish.GitHubRedirectHandler()
        request = publish.urllib.request.Request('https://api.github.com/repos/owner/repo')
        with self.assertRaisesRegex(urllib.error.HTTPError, 'cross-host') as raised:
            handler.redirect_request(request, io.BytesIO(), 302, 'Found', {},
                                     'https://attacker.example/collect')
        raised.exception.close()


if __name__ == '__main__':
    unittest.main()
