import importlib
import json
import sys
import types
from unittest.mock import MagicMock, patch


def _load_auth():
    if "auth" in sys.modules:
        return sys.modules["auth"]

    try:
        return importlib.import_module("auth")
    except ModuleNotFoundError:
        fastapi_mod = types.ModuleType("fastapi")

        class _HTTPException(Exception):
            def __init__(self, status_code, detail=""):
                super().__init__(detail)
                self.status_code = status_code
                self.detail = detail

        class _Status:
            HTTP_401_UNAUTHORIZED = 401

        fastapi_mod.Header = lambda default=None: default
        fastapi_mod.HTTPException = _HTTPException
        fastapi_mod.status = _Status

        jose_mod = types.ModuleType("jose")
        jose_mod.jwt = MagicMock()
        jose_mod.JWTError = type("JWTError", (Exception,), {})

        google_mod = types.ModuleType("google")
        google_oauth2 = types.ModuleType("google.oauth2")
        google_id_token = types.ModuleType("google.oauth2.id_token")
        google_id_token.verify_oauth2_token = MagicMock()
        google_auth = types.ModuleType("google.auth")
        google_transport = types.ModuleType("google.auth.transport")
        google_requests = types.ModuleType("google.auth.transport.requests")
        google_requests.Request = MagicMock()

        config_mod = types.ModuleType("config")
        config_mod.GOOGLE_CLIENT_ID = "client-id"
        config_mod.JWT_SECRET = "test-secret"
        config_mod.ALGORITHM = "HS256"

        stubs = {
            "fastapi": fastapi_mod,
            "jose": jose_mod,
            "google": google_mod,
            "google.oauth2": google_oauth2,
            "google.oauth2.id_token": google_id_token,
            "google.auth": google_auth,
            "google.auth.transport": google_transport,
            "google.auth.transport.requests": google_requests,
            "config": config_mod,
        }
        with patch.dict(sys.modules, stubs):
            return importlib.import_module("auth")


def test_verify_google_access_token_uses_authorization_header():
    auth = _load_auth()
    captured = {}

    class _FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return json.dumps(
                {
                    "sub": "g-123",
                    "email": "user@example.com",
                    "name": "Test User",
                    "picture": "https://example.com/p.png",
                }
            ).encode("utf-8")

    def _fake_urlopen(req, timeout=5):
        captured["url"] = req.full_url
        captured["auth"] = req.get_header("Authorization")
        return _FakeResponse()

    token = "ya29_secret&extra=1"
    with patch.object(auth.urllib.request, "urlopen", side_effect=_fake_urlopen):
        result = auth.verify_google_token(token)

    assert "access_token=" not in captured["url"]
    assert captured["url"] == "https://www.googleapis.com/oauth2/v3/userinfo"
    assert captured["auth"] == f"Bearer {token}"
    assert result["google_id"] == "g-123"


def test_verify_session_token_rejects_blank_sub():
    auth = _load_auth()
    for payload in ({}, {"sub": ""}, {"sub": "   "}, {"sub": 123}):
        with patch.object(auth.jwt, "decode", return_value=payload):
            try:
                auth.verify_session_token("tok")
                raise AssertionError(f"Expected HTTPException for {payload}")
            except auth.HTTPException as exc:
                assert exc.status_code == 401


def test_get_current_user_strips_and_rejects_blank_bearer_token():
    auth = _load_auth()
    for header in ("Bearer ", "Bearer    ", "Basic abc"):
        try:
            auth.get_current_user(header)
            raise AssertionError(f"Expected HTTPException for {header!r}")
        except auth.HTTPException as exc:
            assert exc.status_code == 401

    with patch.object(auth, "verify_session_token", return_value="user-1") as mock_verify:
        assert auth.get_current_user("Bearer   valid-token  ") == "user-1"
        mock_verify.assert_called_once_with("valid-token")


if __name__ == "__main__":
    test_verify_google_access_token_uses_authorization_header()
    test_verify_session_token_rejects_blank_sub()
    test_get_current_user_strips_and_rejects_blank_bearer_token()
    print("All auth unit tests passed successfully.")
