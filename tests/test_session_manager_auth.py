"""Security tests for the k8s session-manager C1/H2 hardening.

Covers the per-user request-auth primitives landed in `79fbdec4`
(`feat(session-manager): per-user request auth (C1) + pod hardening (H2)`)
plus the pre-existing LDAP auth surface flagged untested in
debt-inventory Item 3. This is the "quick pass" scope: the signed-cookie
HMAC path, the /authz cross-user-takeover gate, fail-closed startup, the
k8s-name slug sanitizer, and LDAP fail-closed/hash behavior.

The session-manager lives under `deploy/images/session-manager/`, not in
the `ppxai` package, and its real deps (`kubernetes`, `ldap3`) are NOT in
the test venv — they ship only in the deploy image's requirements.txt.
So importing `main` requires (a) a valid SESSION_SIGNING_KEY in the env
*before* import (it fails closed otherwise — itself a test below), and
(b) stub `kubernetes` / `ldap3` modules injected into sys.modules so the
module-level `import kubernetes` and the in-cluster config load don't
explode. `_load_main()` does both. Tests that assert the fail-closed
startup behavior import in a subprocess-like isolated way via importlib
with the env deliberately unset.
"""

from __future__ import annotations

import hashlib
import hmac
import importlib
import sys
import types
from pathlib import Path

import pytest

SM_DIR = Path(__file__).resolve().parent.parent / "deploy" / "images" / "session-manager"
_SIGNING_KEY = "x" * 64  # >=32 bytes, hex-like; value is arbitrary for tests


def _install_fake_k8s() -> None:
    """Inject minimal fake `kubernetes` + `ldap3` modules so `import main` works.

    main.py does `import kubernetes`, `from kubernetes import client/config`,
    and at import time calls `load_incluster_config()` (falling back to
    `load_kube_config()`). We make the in-cluster load succeed silently so no
    real cluster / kubeconfig is touched.
    """
    if "kubernetes" not in sys.modules:
        k = types.ModuleType("kubernetes")
        client = types.ModuleType("kubernetes.client")
        config = types.ModuleType("kubernetes.config")

        # config.load_incluster_config() succeeds; ConfigException present for
        # the except clause main.py guards with.
        class ConfigException(Exception):
            pass

        config.ConfigException = ConfigException
        config.load_incluster_config = lambda *a, **k: None
        config.load_kube_config = lambda *a, **k: None

        # client.CoreV1Api() / NetworkingV1Api() just need to be callable; the
        # auth functions under test never touch them.
        client.CoreV1Api = lambda *a, **k: object()
        client.NetworkingV1Api = lambda *a, **k: object()
        # Attribute access for k8s resource builders used elsewhere in main.
        client.__getattr__ = lambda name: (lambda *a, **k: object())  # type: ignore[attr-defined]

        k.client = client
        k.config = config
        sys.modules["kubernetes"] = k
        sys.modules["kubernetes.client"] = client
        sys.modules["kubernetes.config"] = config

    if "ldap3" not in sys.modules:
        ldap3 = types.ModuleType("ldap3")
        ldap3.SIMPLE = "SIMPLE"
        ldap3.SUBTREE = "SUBTREE"
        ldap3.NONE = "NONE"
        ldap3.Server = lambda *a, **k: object()
        ldap3.Connection = lambda *a, **k: object()
        utils = types.ModuleType("ldap3.utils")
        conv = types.ModuleType("ldap3.utils.conv")
        conv.escape_filter_chars = lambda s: s
        utils.conv = conv
        core = types.ModuleType("ldap3.core")
        exc = types.ModuleType("ldap3.core.exceptions")

        class LDAPException(Exception):
            pass

        class LDAPBindError(LDAPException):
            pass

        exc.LDAPException = LDAPException
        exc.LDAPBindError = LDAPBindError
        core.exceptions = exc
        ldap3.core = core
        ldap3.utils = utils
        sys.modules["ldap3"] = ldap3
        sys.modules["ldap3.utils"] = utils
        sys.modules["ldap3.utils.conv"] = conv
        sys.modules["ldap3.core"] = core
        sys.modules["ldap3.core.exceptions"] = exc


def _load_main(monkeypatch, **env):
    """Import the session-manager `main` module fresh with env applied."""
    monkeypatch.setenv("SESSION_SIGNING_KEY", env.pop("SESSION_SIGNING_KEY", _SIGNING_KEY))
    monkeypatch.setenv("AUTH_MODE", env.pop("AUTH_MODE", "stub"))
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    _install_fake_k8s()
    monkeypatch.syspath_prepend(str(SM_DIR))
    sys.modules.pop("main", None)
    return importlib.import_module("main")


@pytest.fixture
def main(monkeypatch):
    mod = _load_main(monkeypatch)
    yield mod
    sys.modules.pop("main", None)


# ---------------------------------------------------------------------------
# Fail-closed startup (the H2/C1 safety invariant)
# ---------------------------------------------------------------------------


class TestFailClosedStartup:
    def test_missing_signing_key_refuses_to_start(self, monkeypatch):
        with pytest.raises(RuntimeError, match="SESSION_SIGNING_KEY"):
            _load_main(monkeypatch, SESSION_SIGNING_KEY="")

    def test_short_signing_key_refuses_to_start(self, monkeypatch):
        # <32 bytes must fail closed — a short key is forgeable-weak.
        with pytest.raises(RuntimeError, match="32 bytes"):
            _load_main(monkeypatch, SESSION_SIGNING_KEY="tooshort")

    def test_exactly_32_byte_key_starts(self, monkeypatch):
        mod = _load_main(monkeypatch, SESSION_SIGNING_KEY="y" * 32)
        assert mod.SESSION_SIGNING_KEY == b"y" * 32
        sys.modules.pop("main", None)


# ---------------------------------------------------------------------------
# Slug sanitizer — k8s DNS-label safety + path-escape rejection
# ---------------------------------------------------------------------------


class TestSlugSanitizer:
    def test_basic_lowercase_hyphen(self, main):
        assert main._slug("Firstname.Lastname") == "firstname-lastname"

    def test_path_traversal_chars_stripped(self, main):
        # ".." and "/" must not survive into a k8s resource name.
        s = main._slug("../../etc/passwd")
        assert "/" not in s and ".." not in s
        assert all(c.isalnum() or c == "-" for c in s)

    def test_slash_in_username_neutralized(self, main):
        s = main._slug("evil/../other")
        assert "/" not in s

    def test_length_capped_at_32(self, main):
        assert len(main._slug("a" * 100)) <= 32

    def test_collapses_and_trims_hyphens(self, main):
        assert main._slug("--a..b--") == "a-b"

    def test_no_leading_trailing_hyphen(self, main):
        s = main._slug("...weird...")
        assert not s.startswith("-") and not s.endswith("-")


# ---------------------------------------------------------------------------
# C1 signed-cookie HMAC verification
# ---------------------------------------------------------------------------


class TestCookieVerification:
    def test_roundtrip_valid_cookie(self, main):
        raw = main._make_cookie_value("alice")
        assert main._verify_cookie(raw) == "alice"

    def test_forged_signature_rejected(self, main):
        raw = main._make_cookie_value("alice")
        slug, iat, auth_at, _sig = raw.split(".")
        forged = f"{slug}.{iat}.{auth_at}.{'0' * 64}"
        assert main._verify_cookie(forged) is None

    def test_tampered_slug_rejected(self, main):
        # Take alice's valid cookie, swap the slug to bob — sig no longer matches.
        raw = main._make_cookie_value("alice")
        _slug, iat, auth_at, sig = raw.split(".")
        tampered = f"bob.{iat}.{auth_at}.{sig}"
        assert main._verify_cookie(tampered) is None

    def test_expired_cookie_rejected(self, main, monkeypatch):
        # issued_at far enough in the past to exceed TTL_MINUTES*60.
        old_iat = 1  # epoch ~1970
        slug = "alice"
        sig = main._sign_cookie(slug, old_iat, old_iat)
        assert main._verify_cookie(f"{slug}.{old_iat}.{old_iat}.{sig}") is None

    def test_malformed_cookie_rejected(self, main):
        for bad in ("", "onlyonepart", "two.parts", "a.b.c.d", "slug.notanint.1.sig", "a.b.c.d.e"):
            assert main._verify_cookie(bad) is None

    def test_signature_uses_configured_key(self, main):
        # Sanity: _sign_cookie is a real HMAC-SHA256 over "<slug>.<iat>.<auth_at>".
        expected = hmac.new(main.SESSION_SIGNING_KEY, b"alice.123.100", hashlib.sha256).hexdigest()
        assert main._sign_cookie("alice", 123, 100) == expected

    def test_legacy_three_part_cookie_rejected(self, main):
        # The pre-sliding "<slug>.<iat>.<sig>" form, even correctly signed, is
        # refused: it carries no login time, so the hard cap could not bind it.
        iat = int(main.time.time())
        sig = hmac.new(main.SESSION_SIGNING_KEY, f"alice.{iat}".encode(), hashlib.sha256).hexdigest()
        assert main._verify_cookie(f"alice.{iat}.{sig}") is None

    def test_cookie_past_hard_cap_rejected_even_if_recently_slid(self, main):
        # issued_at is fresh (slid a moment ago) but the login was 13 h back.
        now = int(main.time.time())
        login = now - 13 * 3600
        raw = f"alice.{now}.{login}.{main._sign_cookie('alice', now, login)}"
        assert main._verify_cookie(raw) is None

    def test_no_cap_accepts_old_login(self, main, monkeypatch):
        monkeypatch.setattr(main, "_MAX_SESSION_SECONDS", 0)
        now = int(main.time.time())
        login = now - 100 * 3600
        raw = f"alice.{now}.{login}.{main._sign_cookie('alice', now, login)}"
        assert main._verify_cookie(raw) == "alice"


# ---------------------------------------------------------------------------
# /authz URL-slug extraction + the cross-user-takeover gate
# ---------------------------------------------------------------------------


class TestUrlSlugExtraction:
    def test_extracts_slug_from_original_uri(self, main):
        h = {"x-original-uri": "/s/alice/some/path"}
        assert main._extract_url_slug(h) == "alice"

    def test_extracts_slug_from_full_url(self, main):
        h = {"x-original-url": "https://coder.example.com/s/bob/"}
        assert main._extract_url_slug(h) == "bob"

    def test_non_s_path_returns_none(self, main):
        assert main._extract_url_slug({"x-original-uri": "/login"}) is None

    def test_missing_headers_returns_none(self, main):
        assert main._extract_url_slug({}) is None


class TestAuthzGate:
    """The /authz endpoint is the cross-user-takeover gate (the C1 attack)."""

    def _fake_request(self, main, cookie_val, original_uri):
        class _Req:
            cookies = {main.COOKIE_NAME: cookie_val}
            headers = {"x-original-uri": original_uri}

        return _Req()

    @pytest.fixture(autouse=True)
    def _no_registry_writes(self, main, monkeypatch):
        # Activity recording is covered in TestSessionLifetime; here it must
        # not touch a real /registry.
        monkeypatch.setattr(main, "_record_activity", lambda slug: None)

    def test_valid_same_user_allowed(self, main, monkeypatch):
        # Bypass the live-session registry check (no real PVCs in tests).
        monkeypatch.setattr(main, "REQUIRE_LIVE_SESSION", False)
        raw = main._make_cookie_value("alice")
        req = self._fake_request(main, raw, "/s/alice/")
        assert main.authz(req, main.Response()) == {"ok": True}

    def test_cross_user_access_forbidden_403(self, main, monkeypatch):
        # alice's valid cookie, requesting bob's path → 403 (the attack).
        monkeypatch.setattr(main, "REQUIRE_LIVE_SESSION", False)
        raw = main._make_cookie_value("alice")
        req = self._fake_request(main, raw, "/s/bob/")
        with pytest.raises(main.HTTPException) as ei:
            main.authz(req, main.Response())
        assert ei.value.status_code == 403

    def test_no_cookie_unauthorized_401(self, main):
        req = self._fake_request(main, "", "/s/alice/")
        with pytest.raises(main.HTTPException) as ei:
            main.authz(req, main.Response())
        assert ei.value.status_code == 401

    def test_forged_cookie_unauthorized_401(self, main):
        raw = main._make_cookie_value("alice")
        slug, iat, auth_at, _ = raw.split(".")
        req = self._fake_request(main, f"{slug}.{iat}.{auth_at}.{'0'*64}", "/s/alice/")
        with pytest.raises(main.HTTPException) as ei:
            main.authz(req, main.Response())
        assert ei.value.status_code == 401

    def test_torn_down_session_rejected_when_required(self, main, monkeypatch):
        # REQUIRE_LIVE_SESSION on + slug not in registry → 401.
        monkeypatch.setattr(main, "REQUIRE_LIVE_SESSION", True)
        monkeypatch.setattr(main, "_slug_session_exists", lambda slug: False)
        raw = main._make_cookie_value("alice")
        req = self._fake_request(main, raw, "/s/alice/")
        with pytest.raises(main.HTTPException) as ei:
            main.authz(req, main.Response())
        assert ei.value.status_code == 401


# ---------------------------------------------------------------------------
# Session lifetime: activity via /authz, sliding cookie, hard cap
# ---------------------------------------------------------------------------


def _cookie(main, slug, iat, auth_at):
    return f"{slug}.{iat}.{auth_at}.{main._sign_cookie(slug, iat, auth_at)}"


def _set_cookie_header(resp):
    return [v.decode() for k, v in resp.raw_headers if k.decode().lower() == "set-cookie"]


@pytest.fixture
def registry(main, monkeypatch, tmp_path):
    monkeypatch.setattr(main, "REGISTRY_DIR", tmp_path)
    main._last_activity_write.clear()

    def make(username, created_ago=0.0, heartbeat_ago=0.0):
        now = main.datetime.now(main.timezone.utc)
        meta = main.SessionMeta(
            username=username, pod_name="p", svc_name="s", workspace_pvc="w", temp_pvc="t",
            created_at=(now - main.timedelta(seconds=created_ago)).isoformat(),
            last_heartbeat=(now - main.timedelta(seconds=heartbeat_ago)).isoformat(),
        )
        main._save_meta(meta)
        return meta

    return make


class TestSessionLifetime:
    def _req(self, main, cookie_val, slug):
        class _Req:
            cookies = {main.COOKIE_NAME: cookie_val}
            headers = {"x-original-uri": f"/s/{slug}/"}

        return _Req()

    def test_authz_slides_idle_timer(self, main, registry):
        registry("alice", heartbeat_ago=50 * 60)
        before = main._load_meta("alice").last_heartbeat
        main.authz(self._req(main, main._make_cookie_value("alice"), "alice"), main.Response())
        assert main._load_meta("alice").last_heartbeat > before

    def test_activity_writes_are_throttled(self, main, registry, monkeypatch):
        registry("alice")
        writes = []
        monkeypatch.setattr(main, "_touch_meta", lambda u: writes.append(u) or True)
        for _ in range(5):
            main._record_activity("alice")
        assert writes == ["alice"]

    def test_rejected_request_records_no_activity(self, main, registry, monkeypatch):
        registry("alice")
        seen = []
        monkeypatch.setattr(main, "_record_activity", lambda slug: seen.append(slug))
        with pytest.raises(main.HTTPException):
            main.authz(self._req(main, main._make_cookie_value("alice"), "bob"), main.Response())
        assert seen == []

    def test_fresh_cookie_is_not_reissued(self, main, registry):
        registry("alice")
        resp = main.Response()
        main.authz(self._req(main, main._make_cookie_value("alice"), "alice"), resp)
        assert _set_cookie_header(resp) == []

    def test_aging_cookie_is_reissued_with_the_same_login(self, main, registry):
        registry("alice")
        now = int(main.time.time())
        login = now - 3 * 3600
        old = _cookie(main, "alice", now - main._COOKIE_REFRESH_SECONDS, login)
        resp = main.Response()
        main.authz(self._req(main, old, "alice"), resp)
        (header,) = _set_cookie_header(resp)
        value = header.split(";")[0].split("=", 1)[1]
        slug, iat, auth_at, _ = value.split(".")
        assert (slug, int(auth_at)) == ("alice", login)
        assert int(iat) >= now
        assert main._verify_cookie(value) == "alice"

    def test_cookie_max_age_never_outlives_the_cap(self, main):
        now = int(main.time.time())
        login = now - main._MAX_SESSION_SECONDS + 120  # two minutes of cap left
        resp = main.Response()
        main._set_session_cookie(resp, "alice", login)
        (header,) = _set_cookie_header(resp)
        max_age = int(header.lower().split("max-age=")[1].split(";")[0])
        assert 0 < max_age <= 120

    def test_watchdog_reaps_idle_and_capped_keeps_active(self, main, registry, monkeypatch):
        ttl = main.TTL_MINUTES * 60
        registry("active", heartbeat_ago=30)
        registry("idle", heartbeat_ago=ttl + 60)
        registry("capped", created_ago=main._MAX_SESSION_SECONDS + 60, heartbeat_ago=30)
        reaped = []
        monkeypatch.setattr(main, "_teardown_session", lambda m: reaped.append(m.username))
        main._check_ttl()
        assert sorted(reaped) == ["capped", "idle"]

    def test_no_cap_never_reaps_an_active_old_session(self, main, registry, monkeypatch):
        monkeypatch.setattr(main, "_MAX_SESSION_SECONDS", 0)
        registry("old", created_ago=1000 * 3600, heartbeat_ago=30)
        reaped = []
        monkeypatch.setattr(main, "_teardown_session", lambda m: reaped.append(m.username))
        main._check_ttl()
        assert reaped == []

    def test_activity_cannot_resurrect_a_deleted_session(self, main, registry):
        registry("alice")
        main._delete_meta("alice")
        assert main._touch_meta("alice") is False
        assert main._load_meta("alice") is None

    def test_save_leaves_no_temp_files(self, main, registry):
        registry("alice")
        main._touch_meta("alice")
        assert [p.name for p in (main.REGISTRY_DIR / "alice").iterdir()] == ["meta.json"]


# ---------------------------------------------------------------------------
# SECRET_ENV — server-pod env vars read from Secrets other than SECRET_NAME
# ---------------------------------------------------------------------------


class _RecordingK8s:
    """Stands in for `kubernetes.client`: every V1* builder returns its kwargs."""

    class ApiException(Exception):
        pass

    def __getattr__(self, name):
        return lambda *a, **kw: types.SimpleNamespace(kind=name, **kw)


def _built_server_pod(mod, monkeypatch):
    """Run the real _create_server_pod against recording fakes; return the pod."""
    fake = _RecordingK8s()
    created = []

    def _no_stale_pod(*a, **kw):
        raise fake.ApiException()

    monkeypatch.setattr(mod, "k8s", fake)
    monkeypatch.setattr(
        mod,
        "core",
        types.SimpleNamespace(
            delete_namespaced_pod=_no_stale_pod,
            create_namespaced_pod=lambda ns, pod: created.append(pod),
        ),
    )
    mod._create_server_pod("alice", "ws-pvc", "tmp-pvc")
    assert len(created) == 1
    return created[0]


class TestSecretEnv:
    def test_unset_adds_nothing(self, main):
        assert main._SECRET_ENV_ENTRIES == []

    def test_entries_parse_with_spaces_and_empty_items(self, main):
        assert main._parse_secret_env(" A_KEY = s-one/key ,, B=s.two/data.k ,") == [
            ("A_KEY", "s-one", "key"),
            ("B", "s.two", "data.k"),
        ]

    @pytest.mark.parametrize(
        "bad",
        [
            "LITELLM_API_KEY=litellm-key-coder",  # no data key
            "LITELLM_API_KEY",  # no Secret at all
            "=litellm-key-coder/key",  # no env name
            "1KEY=litellm-key-coder/key",  # env name starts with a digit
            "KEY=Litellm-Key/key",  # Secret names are lower case
            "KEY=litellm-key-coder/",  # empty data key
            "KEY=litellm-key-coder/a/b",  # a data key has no slash
        ],
    )
    def test_malformed_entry_stops_the_start(self, monkeypatch, bad):
        with pytest.raises(ValueError, match="SECRET_ENV entry"):
            _load_main(monkeypatch, SECRET_ENV=bad)

    def test_server_pod_reads_the_key_by_optional_secret_ref(self, monkeypatch):
        mod = _load_main(monkeypatch, SECRET_ENV="LITELLM_API_KEY=litellm-key-coder/key")
        try:
            container = _built_server_pod(mod, monkeypatch).spec.containers[0]
            by_name = {e.name: e for e in container.env}
            ref = by_name["LITELLM_API_KEY"].value_from.secret_key_ref
            assert (ref.name, ref.key, ref.optional) == ("litellm-key-coder", "key", True)
            # The shared key Secret still comes in whole, and still optional.
            [env_from] = container.env_from
            assert (env_from.secret_ref.name, env_from.secret_ref.optional) == (
                mod.SECRET_NAME,
                True,
            )
        finally:
            sys.modules.pop("main", None)

    def test_server_pod_without_secret_env_has_no_secret_refs(self, main, monkeypatch):
        container = _built_server_pod(main, monkeypatch).spec.containers[0]
        assert [e.name for e in container.env if getattr(e, "value_from", None)] == []


# ---------------------------------------------------------------------------
# LDAP authenticator — hash + fail-closed (debt Item 3 quick pass)
# ---------------------------------------------------------------------------


@pytest.fixture
def ldap_auth(monkeypatch):
    _install_fake_k8s()
    monkeypatch.syspath_prepend(str(SM_DIR))
    for k, v in {
        "LDAP_URL": "ldaps://ad.example.com",
        "LDAP_BASE_DN": "dc=example,dc=com",
        "LDAP_BIND_DN": "cn=svc,dc=example,dc=com",
        "LDAP_BIND_PASSWORD": "svcpw",
    }.items():
        monkeypatch.setenv(k, v)
    sys.modules.pop("ldap_auth", None)
    mod = importlib.import_module("ldap_auth")
    yield mod.LDAPAuthenticator()
    sys.modules.pop("ldap_auth", None)


class TestLDAPAuth:
    def test_hash_password_is_sha256(self, ldap_auth):
        assert ldap_auth._hash_password("hunter2") == hashlib.sha256(b"hunter2").hexdigest()

    def test_cache_miss_returns_none(self, ldap_auth):
        assert ldap_auth._check_cache("alice", "pw") is None

    def test_cache_hit_matches_only_on_same_password(self, ldap_auth):
        ldap_auth._update_cache("alice", "rightpw")
        assert ldap_auth._check_cache("alice", "rightpw") is True
        assert ldap_auth._check_cache("alice", "wrongpw") is False

    def test_expired_cache_evicts_and_misses(self, ldap_auth, monkeypatch):
        ldap_auth._update_cache("alice", "pw")
        # Force expiry: jump monotonic past TTL.
        real = ldap_auth._cache["alice"]
        ldap_auth._cache["alice"] = (real[0], 0.0)  # expiry in the past
        assert ldap_auth._check_cache("alice", "pw") is None
        assert "alice" not in ldap_auth._cache  # evicted

    def test_authenticate_fail_closed_on_bind_error(self, ldap_auth, monkeypatch):
        # A bad-password bind raises LDAPBindError → authenticate returns False.
        import ldap3

        def _boom(*a, **k):
            raise ldap3.core.exceptions.LDAPBindError("bad creds")

        monkeypatch.setattr(ldap3, "Connection", lambda *a, **k: types.SimpleNamespace(bind=_boom, unbind=lambda: None))
        assert ldap_auth.authenticate("alice", "wrongpw") is False
