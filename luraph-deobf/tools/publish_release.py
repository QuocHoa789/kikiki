#!/usr/bin/env python3
"""Publish a release archive to GitHub using a token from the environment.

The token is never read from the command line. For interactive use, read it
silently into the environment and unset it after publishing. Prefer a
fine-grained token limited to the target repository with Contents: write.

Examples:
  python3 tools/publish_release.py --repo owner/kikiki --dry-run
  read -rsp 'GitHub token: ' GITHUB_TOKEN; echo; export GITHUB_TOKEN
  python3 tools/publish_release.py --repo owner/kikiki; unset GITHUB_TOKEN
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.error
from urllib.parse import quote, urlsplit
import urllib.request
import re

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
GITHUB_HOSTS = {"api.github.com", "uploads.github.com"}


class GitHubRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Never forward the Authorization header to another host or plain HTTP."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urlsplit(req.full_url), urlsplit(newurl)
        if old.scheme != "https" or new.scheme != "https" or old.hostname != new.hostname:
            raise urllib.error.HTTPError(newurl, code, "refusing cross-host or insecure redirect", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_archive(asset):
    """Refuse to publish an archive whose checksum file does not match."""
    asset = Path(asset)
    if not asset.is_file():
        raise SystemExit(f"archive not found: {asset}")
    checksum = asset.with_suffix(asset.suffix + ".sha256")
    if not checksum.is_file():
        raise SystemExit(f"checksum file not found: {checksum}")
    fields = checksum.read_text().split()
    actual = digest(asset)
    if (len(fields) < 1 or not re.fullmatch(r"[0-9a-fA-F]{64}", fields[0])
            or fields[0].lower() != actual):
        raise SystemExit(f"checksum mismatch for {asset.name}: {actual}")
    if len(fields) > 1 and fields[-1].lstrip("*") != asset.name:
        raise SystemExit(f"checksum filename does not match archive: {fields[-1]}")
    return actual


def request(method, url, token, payload=None, raw=None, content_type="application/json"):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in GITHUB_HOSTS:
        raise SystemExit("refusing request to non-GitHub HTTPS host")
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "luraph-deobf-release",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = content_type
    elif raw is not None:
        data = raw
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        opener = urllib.request.build_opener(GitHubRedirectHandler())
        with opener.open(req, timeout=60) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        exc.close()
        try:
            detail = json.loads(body).get("message", body)
        except json.JSONDecodeError:
            detail = body
        return exc.code, {"message": detail}


def find_release(repo, tag, token):
    status, body = request("GET", f"{API}/repos/{repo}/releases/tags/{quote(tag, safe='')}", token)
    if status == 200:
        return body
    if status == 404:
        return None
    raise SystemExit(f"find release failed ({status}): {body.get('message')}")


def create_release(repo, tag, name, notes, token):
    status, body = request("POST", f"{API}/repos/{repo}/releases", token, {
        "tag_name": tag, "name": name, "body": notes, "draft": False, "prerelease": False})
    if status not in (200, 201):
        raise SystemExit(f"create release failed ({status}): {body.get('message')}")
    return body


def existing_asset(release, name):
    for asset in release.get("assets", []):
        if asset.get("name") == name:
            return asset
    return None


def delete_asset(repo, asset, token):
    status, body = request("DELETE", f"{API}/repos/{repo}/releases/assets/{asset['id']}", token)
    if status not in (204, 200):
        raise SystemExit(f"delete asset failed ({status}): {body.get('message')}")


def upload_asset(release, asset_path, token):
    asset_path = Path(asset_path)
    upload_url = release["upload_url"].split("{")[0]
    url = f"{upload_url}?name={quote(asset_path.name, safe='')}"
    status, body = request("POST", url, token, raw=asset_path.read_bytes(),
                           content_type="application/octet-stream")
    if status not in (200, 201):
        raise SystemExit(f"upload failed ({status}): {body.get('message')}")
    return body


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="owner/repository on GitHub")
    parser.add_argument("--tag", default=None, help="release tag; defaults to VERSION")
    parser.add_argument("--asset", default=None, help="archive to upload; defaults to the current package")
    parser.add_argument("--token-env", default="GITHUB_TOKEN", help="environment variable holding the token")
    parser.add_argument("--notes", default=None, help="release description")
    parser.add_argument("--dry-run", action="store_true", help="verify inputs without contacting GitHub")
    parser.add_argument("--replace-existing", action="store_true",
                        help="delete an existing same-named release asset before uploading")
    args = parser.parse_args(argv)

    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
        parser.error("--repo must be in owner/repository form")

    version = (ROOT / "VERSION").read_text().strip()
    tag = args.tag or "v" + version
    asset = Path(args.asset) if args.asset else ROOT / "package" / f"luraph-deobf-{version}.zip"
    sha = verify_archive(asset)
    notes = args.notes or (
        f"Luraph 14.9 deobfuscator {version}. Archive SHA-256: {sha}. "
        "See VALIDATION.md for verified limits; complete source recovery is not claimed.")

    if args.dry_run:
        print(json.dumps({"repo": args.repo, "tag": tag, "asset": str(asset), "sha256": sha,
                          "verified": True, "uploaded": False}, indent=2))
        return 0

    token = os.environ.get(args.token_env)
    if not token:
        raise SystemExit(f"missing {args.token_env}; set it in the environment without placing the token in command history or arguments")
    release = find_release(args.repo, tag, token)
    if release is None:
        release = create_release(args.repo, tag, f"Luraph 14.9 {version}", notes, token)
    previous = existing_asset(release, asset.name)
    if previous:
        if previous.get("digest") == "sha256:" + sha:
            print(json.dumps({"repo": args.repo, "tag": tag, "release": release.get("html_url"),
                              "asset": previous.get("browser_download_url", previous["name"]),
                              "sha256": sha, "size": previous.get("size"), "already_uploaded": True}, indent=2))
            return 0
        if not args.replace_existing:
            raise SystemExit("release already has a different asset with this name; inspect the release or rerun with --replace-existing")
        print(f"[*] replacing existing asset {asset.name}")
        delete_asset(args.repo, previous, token)
    uploaded = upload_asset(release, asset, token)
    print(json.dumps({"repo": args.repo, "tag": tag, "release": release["html_url"],
                      "asset": uploaded.get("browser_download_url", uploaded.get("name")),
                      "sha256": sha, "size": uploaded.get("size")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
