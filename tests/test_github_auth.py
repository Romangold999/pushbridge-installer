import json
import os
import stat
import tempfile
import unittest

from pushbridge_installer.github_auth import (
    ACCESS_TOKEN_URL,
    DEVICE_CODE_URL,
    DeviceFlow,
    GitHubAuthError,
    TokenStore,
    get_valid_access_token,
)


class FakeResponse:
    def __init__(self, value):
        self.payload = json.dumps(value).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, _limit=-1):
        return self.payload


class FakeClock:
    def __init__(self):
        self.value = 1000.0
        self.sleeps = []

    def monotonic(self):
        return self.value

    def wall_time(self):
        return self.value

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.value += seconds


class FakeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request, timeout=20):
        self.requests.append((request, timeout))
        if not self.responses:
            raise AssertionError("Unexpected HTTP request")
        return FakeResponse(self.responses.pop(0))


class DeviceFlowTests(unittest.TestCase):
    def test_device_flow_pending_slow_down_then_success(self):
        clock = FakeClock()
        opener = FakeOpener([
            {
                "device_code": "device-secret",
                "user_code": "ABCD-EFGH",
                "verification_uri": "https://github.com/login/device",
                "expires_in": 90,
                "interval": 5,
            },
            {"error": "authorization_pending"},
            {"error": "slow_down"},
            {
                "access_token": "ghu-example",
                "refresh_token": "ghr-example",
                "expires_in": 28800,
                "refresh_token_expires_in": 15897600,
                "token_type": "bearer",
            },
        ])
        messages = []
        flow = DeviceFlow(
            "public-client-id",
            emit=messages.append,
            sleep=clock.sleep,
            monotonic=clock.monotonic,
            wall_time=clock.wall_time,
            opener=opener,
        )

        tokens = flow.authorize()

        self.assertEqual(tokens["access_token"], "ghu-example")
        self.assertEqual(tokens["refresh_token"], "ghr-example")
        self.assertEqual(clock.sleeps, [5, 5, 10])
        self.assertTrue(any("ABCD-EFGH" in message for message in messages))
        self.assertNotIn("device-secret", "\n".join(messages))
        self.assertEqual(len(opener.requests), 4)
        self.assertTrue(opener.requests[0][0].full_url.startswith(DEVICE_CODE_URL))
        self.assertTrue(opener.requests[1][0].full_url.startswith(ACCESS_TOKEN_URL))

    def test_access_denied_is_clear(self):
        clock = FakeClock()
        opener = FakeOpener([
            {
                "device_code": "not-logged",
                "user_code": "ABCD-EFGH",
                "verification_uri": "https://github.com/login/device",
                "expires_in": 30,
                "interval": 5,
            },
            {"error": "access_denied"},
        ])
        flow = DeviceFlow(
            "client-id",
            emit=lambda _: None,
            sleep=clock.sleep,
            monotonic=clock.monotonic,
            wall_time=clock.wall_time,
            opener=opener,
        )
        with self.assertRaisesRegex(GitHubAuthError, "denied"):
            flow.authorize()

    def test_refresh_rotates_tokens(self):
        clock = FakeClock()
        opener = FakeOpener([{
            "access_token": "ghu-new",
            "refresh_token": "ghr-new",
            "expires_in": 28800,
            "refresh_token_expires_in": 15897600,
        }])
        flow = DeviceFlow(
            "client-id",
            emit=lambda _: None,
            sleep=clock.sleep,
            monotonic=clock.monotonic,
            wall_time=clock.wall_time,
            opener=opener,
        )
        tokens = flow.refresh("ghr-old")
        self.assertEqual(tokens["access_token"], "ghu-new")
        self.assertEqual(tokens["refresh_token"], "ghr-new")

    def test_token_store_permissions_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "private", "auth.json")
            store = TokenStore(path)
            store.save({"access_token": "ghu-test", "refresh_token": "ghr-test"})
            self.assertEqual(store.load()["access_token"], "ghu-test")
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(path)).st_mode), 0o700)
            store.delete()
            self.assertIsNone(store.load())

    def test_expired_access_token_uses_refresh(self):
        clock = FakeClock()
        with tempfile.TemporaryDirectory() as directory:
            store = TokenStore(os.path.join(directory, "auth.json"))
            store.save({
                "access_token": "ghu-old",
                "refresh_token": "ghr-old",
                "expires_at": 1001,
            })
            opener = FakeOpener([{
                "access_token": "ghu-refreshed",
                "refresh_token": "ghr-rotated",
                "expires_in": 28800,
                "refresh_token_expires_in": 15897600,
            }])
            flow = DeviceFlow(
                "client-id",
                emit=lambda _: None,
                sleep=clock.sleep,
                monotonic=clock.monotonic,
                wall_time=clock.wall_time,
                opener=opener,
            )
            token = get_valid_access_token(
                flow, store, refresh_margin=120, now=clock.wall_time
            )
            self.assertEqual(token, "ghu-refreshed")
            self.assertEqual(store.load()["refresh_token"], "ghr-rotated")


if __name__ == "__main__":
    unittest.main()
