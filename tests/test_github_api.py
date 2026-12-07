import base64
import json
import unittest
import urllib.parse

from pushbridge_installer.github_api import GitHubAPI, GitHubAPIError


class FakeResponse:
    def __init__(self, value):
        self.payload = json.dumps(value).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, _limit=-1):
        return self.payload


class FakeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request, timeout=25):
        self.requests.append((request, timeout))
        return FakeResponse(self.responses.pop(0))


class GitHubAPITests(unittest.TestCase):
    def test_create_public_repository_payload_and_visibility(self):
        opener = FakeOpener([{
            "full_name": "demo/pushbridge-device",
            "private": False,
            "visibility": "public",
            "default_branch": "main",
        }])
        api = GitHubAPI(lambda: "ghu-not-a-real-token", opener=opener)
        result = api.create_public_repository("pushbridge-device", "Personal bridge")
        self.assertIs(result["private"], False)
        body = json.loads(opener.requests[0][0].data.decode())
        self.assertIs(body["private"], False)
        self.assertIs(body["auto_init"], True)
        self.assertNotIn("ghu-not-a-real-token", opener.requests[0][0].full_url)

    def test_private_repository_response_is_rejected(self):
        opener = FakeOpener([{"full_name":"demo/repo","private":True}])
        api = GitHubAPI(lambda:"token",opener=opener)
        with self.assertRaises(GitHubAPIError):
            api.create_public_repository("repo")

    def test_invalid_repo_name_is_rejected_before_network(self):
        opener = FakeOpener([])
        api = GitHubAPI(lambda: "token", opener=opener)
        with self.assertRaises(ValueError):
            api.create_public_repository("../bad")
        self.assertEqual(opener.requests, [])

    def test_create_branch_uses_base_sha(self):
        opener = FakeOpener([
            {"object": {"sha": "a" * 40}},
            {"ref": "refs/heads/push-bridge"},
        ])
        api = GitHubAPI(lambda: "token", opener=opener)
        api.create_branch("demo", "repo", "push-bridge", "main")
        payload = json.loads(opener.requests[1][0].data.decode())
        self.assertEqual(payload["sha"], "a" * 40)
        self.assertEqual(payload["ref"], "refs/heads/push-bridge")

    def test_file_content_is_base64_encoded(self):
        opener = FakeOpener([{"content": {"path": "README.md"}}])
        api = GitHubAPI(lambda: "token", opener=opener)
        api.put_text_file(
            "demo", "repo", "README.md", "hello",
            branch="push-bridge", message="add readme"
        )
        payload = json.loads(opener.requests[0][0].data.decode())
        self.assertEqual(base64.b64decode(payload["content"]).decode(), "hello")

    def test_rejected_request_reports_required_permissions_without_token(self):
        import urllib.error
        from email.message import Message

        class ForbiddenOpener:
            def __call__(self, request, timeout=25):
                headers = Message()
                headers["X-Accepted-GitHub-Permissions"] = "contents=write"
                raise urllib.error.HTTPError(
                    request.full_url, 403, "Forbidden", headers,
                    __import__("io").BytesIO(b'{"message":"Resource not accessible"}')
                )

        api = GitHubAPI(lambda: "secret-token", opener=ForbiddenOpener())
        with self.assertRaises(GitHubAPIError) as caught:
            api.request("PUT", "/repos/demo/repo/contents/file.txt", {"content": "x"})
        self.assertEqual(caught.exception.status, 403)
        self.assertIn("contents=write", str(caught.exception))
        self.assertNotIn("secret-token", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
