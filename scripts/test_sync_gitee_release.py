import hashlib
import json
import tempfile
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import sync_gitee_release as sync


def release(tag: str, assets: tuple[sync.Asset, ...] = (), release_id: str = "") -> sync.Release:
    return sync.Release(tag=tag, name=f"Kyna Player {tag}", body="notes", assets=assets, release_id=release_id)


def asset(name: str, size: int, asset_id: str = "1") -> sync.Asset:
    return sync.Asset(name=name, size=size, url=f"https://example.test/{name}", asset_id=asset_id)


class PlanTests(unittest.TestCase):
    def test_keeps_newest_three_numeric_versions_oldest_first(self) -> None:
        github = [
            release("v0.2.9", (asset("SHA256SUMS", 10),)),
            release("v0.2.10", (asset("SHA256SUMS", 10),)),
            release("v0.2.17", (asset("SHA256SUMS", 12),)),
            release("v0.2.16", (asset("SHA256SUMS", 11),)),
            release("v0.2.15", (asset("SHA256SUMS", 11),)),
        ]
        gitee = [release("v0.2.14", (asset("SHA256SUMS", 9),), release_id="14")]
        plan = sync.build_plan(github, gitee)
        self.assertEqual([item.tag for item in plan.keep], ["v0.2.15", "v0.2.16", "v0.2.17"])
        self.assertEqual(plan.delete_release_ids, (("14", "v0.2.14"),))
        self.assertEqual(set(plan.upload_assets), {"v0.2.15", "v0.2.16", "v0.2.17"})

    def test_complete_asset_is_not_uploaded_again(self) -> None:
        installer = asset("Kyna-Player-v0.2.17-windows-x64.exe", 20)
        sums = asset("SHA256SUMS", 11)
        github = [release("v0.2.17", (installer, sums))]
        gitee = [release("v0.2.17", (installer, sums), release_id="17")]
        plan = sync.build_plan(github, gitee)
        self.assertEqual(plan.upload_assets, {})
        self.assertEqual(plan.delete_release_ids, ())

    def test_size_mismatch_is_uploaded_again(self) -> None:
        github = [release("v0.2.17", (asset("SHA256SUMS", 11),))]
        gitee = [release("v0.2.17", (asset("SHA256SUMS", 9),), release_id="17")]
        plan = sync.build_plan(github, gitee)
        self.assertEqual(plan.upload_assets["v0.2.17"], ("SHA256SUMS",))

    def test_rejects_asset_at_gitee_limit(self) -> None:
        github = [release("v0.2.17", (asset("SHA256SUMS", sync.MAX_ASSET_BYTES),))]
        with self.assertRaises(sync.SyncError):
            sync.build_plan(github, [])

    def test_requires_checksum_file(self) -> None:
        github = [release("v0.2.17", (asset("Kyna.exe", 10),))]
        with self.assertRaises(sync.SyncError):
            sync.build_plan(github, [])


class ChecksumTests(unittest.TestCase):
    def test_parses_star_and_plain_names(self) -> None:
        text = "aa" * 32 + " *Kyna.exe\n" + "bb" * 32 + "  SHA256SUMS\n"
        self.assertEqual(sync.parse_sha256sums(text), {"Kyna.exe": "aa" * 32, "SHA256SUMS": "bb" * 32})

    def test_verifies_listed_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload = b"installer"
            (root / "Kyna.exe").write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            (root / "SHA256SUMS").write_text(f"{digest} *Kyna.exe\n", encoding="utf-8")
            self.assertEqual(sync.verify_checksums(root), {"Kyna.exe": digest})

    def test_rejects_bad_line(self) -> None:
        with self.assertRaises(sync.SyncError):
            sync.parse_sha256sums("not-a-checksum\n")


class UploadTests(unittest.TestCase):
    def test_multipart_upload_sends_token_and_file_bytes(self) -> None:
        received: dict[str, object] = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers["Content-Length"])
                received["body"] = self.rfile.read(length)
                received["type"] = self.headers["Content-Type"]
                received["path"] = self.path
                response = json.dumps({"id": 7, "name": "SHA256SUMS"}).encode("utf-8")
                self.send_response(201)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(response)))
                self.end_headers()
                self.wfile.write(response)

            def log_message(self, fmt: str, *args: object) -> None:
                return

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        previous_base = sync.GITEE_API_BASE
        sync.GITEE_API_BASE = f"http://127.0.0.1:{server.server_address[1]}"
        self.addCleanup(setattr, sync, "GITEE_API_BASE", previous_base)
        client = sync.ApiClient(opener=urllib.request.build_opener(urllib.request.ProxyHandler({})))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "SHA256SUMS"
            path.write_bytes(b"checksum file\n")
            sync._post_gitee_asset(client, "local", "repo", "secret-token", "9", path)
        body = received["body"]
        self.assertIsInstance(body, bytes)
        assert isinstance(body, bytes)
        self.assertEqual(received["path"], "/repos/local/repo/releases/9/attach_files")
        self.assertTrue(str(received["type"]).startswith("multipart/form-data; boundary="))
        self.assertIn(b"secret-token", body)
        self.assertIn(b"checksum file\n", body)
        self.assertTrue(body.endswith(b"--\r\n"))


class RedactionTests(unittest.TestCase):
    def test_redacts_token_query(self) -> None:
        self.assertEqual(sync.redact("failed access_token=abc123&x=1"), "failed access_token=REDACTED&x=1")


class TagCleanupTests(unittest.TestCase):
    def test_only_removes_old_stable_tags(self) -> None:
        tags = ["v0.2.14", "v0.2.15", "v0.2.16", "v0.2.17", "docs", "v1.0.0-beta"]
        keep = ["v0.2.15", "v0.2.16", "v0.2.17"]
        self.assertEqual(sync.orphan_tags(tags, keep), ("v0.2.14",))

    def test_rejects_non_release_tag_names(self) -> None:
        with self.assertRaises(sync.SyncError):
            sync.delete_gitee_tag("owner", "repo", "token", "main")


if __name__ == "__main__":
    unittest.main()
