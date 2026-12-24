"""Session Manager — Kubernetes multi-user session lifecycle management.

Endpoints:
  POST   /sessions                    Create session (or return existing)
  DELETE /sessions/{username}         Tear down session
  POST   /sessions/{username}/heartbeat  Reset idle TTL
  GET    /authz                       Per-request auth gate (also counts as activity)
  GET    /sessions                    List active sessions
  GET    /health                      Health check

Registry: per-user JSON at /registry/<username>/meta.json (on PVC).

Session lifetime: a session is torn down after TTL_MINUTES without an
authenticated /s/<slug>/ request (every one passes /authz, which records the
activity and slides the cookie), and MAX_SESSION_HOURS after its pod was
created whether idle or not. An open web tab pings /health every 15 s, so it
counts as activity; the hard cap is what frees a forgotten tab.
Resources per session: workspace PVC (Retain), temp PVC (Delete), Pod, Service, Ingress rule.

All k8s resource names are derived from APP_PREFIX (default "ppxai").
Set env vars to customize for different deployments (e.g. APP_PREFIX=coder).

Authentication:
  AUTH_MODE=stub   — accept any username, no password required (default, POC)
  AUTH_MODE=ldap   — validate username+password against Active Directory
"""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from kubernetes import client as k8s
from kubernetes import config as k8s_config
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

NAMESPACE = os.getenv("NAMESPACE", "ppxai-system")
REGISTRY_DIR = Path(os.getenv("REGISTRY_DIR", "/registry"))
MAX_SESSIONS = int(os.getenv("MAX_SESSIONS", "3"))
TTL_MINUTES = int(os.getenv("TTL_MINUTES", "10"))
# Hard cap on one session, idle or not: the pod is reaped this long after it
# was created and a cookie stops working this long after its login, however
# often it was slid. 0 = no cap (an open tab then keeps a session forever).
MAX_SESSION_HOURS = float(os.getenv("MAX_SESSION_HOURS", "12"))
_MAX_SESSION_SECONDS = int(MAX_SESSION_HOURS * 3600)
# /authz records activity (a meta.json write) at most this often per slug.
ACTIVITY_WRITE_SECONDS = int(os.getenv("ACTIVITY_WRITE_SECONDS", "60"))
# /authz re-issues the cookie once it is this old, so an active user's cookie
# never reaches TTL_MINUTES. A quarter of the TTL, at least a minute.
_COOKIE_REFRESH_SECONDS = max(60, TTL_MINUTES * 60 // 4)
SERVER_IMAGE = os.getenv("SERVER_IMAGE", "registry.ppxai-system.svc:5000/ppxai-server:latest")
WORKSPACE_SIZE = os.getenv("WORKSPACE_SIZE", "5Gi")
TEMP_SIZE = os.getenv("TEMP_SIZE", "2Gi")
# Unauthenticated ingress: /api + /login + catch-all. Static manifest,
# NEVER patched by this service. (Was INGRESS_NAME; kept for back-compat.)
INGRESS_NAME = os.getenv("INGRESS_NAME", "ppxai-sessions-ingress")
# Authenticated ingress: per-user /s/<slug> paths only. Created + patched at
# runtime by this service, carries the auth-url annotation (C1). Split from
# INGRESS_NAME because ingress-nginx auth annotations apply to EVERY path in an
# Ingress — gating /login/​/api would make login impossible (chicken-and-egg).
SESSIONS_INGRESS_NAME = os.getenv("SESSIONS_INGRESS_NAME", f"{os.getenv('APP_PREFIX', 'ppxai')}-sessions-ingress-auth")
# Set false where no ingress-nginx serves /s/<slug> (e.g. a Gateway API
# controller routing /s/ to a static auth proxy that calls /authz itself):
# the per-user Ingress above is then never created, patched or reconciled.
SESSIONS_INGRESS_ENABLED = os.getenv("SESSIONS_INGRESS_ENABLED", "true").lower() == "true"
# TLS secret shared with the unauth ingress (same host). Empty = no TLS block.
TLS_SECRET_NAME = os.getenv("TLS_SECRET_NAME", "star-trad-int")

# Naming & storage config — override these for different deployments
APP_PREFIX = os.getenv("APP_PREFIX", "ppxai")
WORKSPACE_SC = os.getenv("WORKSPACE_SC", "ppxai-workspace")
EPHEMERAL_SC = os.getenv("EPHEMERAL_SC", "ppxai-ephemeral")
CONFIG_CM = os.getenv("CONFIG_CM", f"{APP_PREFIX}-server-config")
SECRET_NAME = os.getenv("SECRET_NAME", f"{APP_PREFIX}-api-keys")
# More env vars for the server pods, each read from one key of another Secret:
# "ENV=secret/key[,ENV=secret/key...]", e.g. LITELLM_API_KEY=litellm-key-coder/key
# for a key that its issuer keeps in a Secret of its own, which must not be
# copied into SECRET_NAME. Each reference is optional: before its Secret exists
# a pod still starts, only without that variable.
SECRET_ENV = os.getenv("SECRET_ENV", "")

_ENV_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_SECRET_NAME_RE = re.compile(r"[a-z0-9]([-a-z0-9.]{0,251}[a-z0-9])?")
_SECRET_KEY_RE = re.compile(r"[-._a-zA-Z0-9]{1,253}")


def _parse_secret_env(spec: str) -> list[tuple[str, str, str]]:
    """(env name, Secret name, data key) for each entry of a SECRET_ENV value.

    Raises ValueError on a malformed entry, so a typo stops the start instead
    of leaving every pod without the key.
    """
    entries: list[tuple[str, str, str]] = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        env, _, ref = item.partition("=")
        secret, _, key = ref.partition("/")
        env, secret, key = env.strip(), secret.strip(), key.strip()
        if not (
            _ENV_NAME_RE.fullmatch(env)
            and _SECRET_NAME_RE.fullmatch(secret)
            and _SECRET_KEY_RE.fullmatch(key)
        ):
            raise ValueError(f"SECRET_ENV entry {item!r}: expected ENV=secret/key")
        entries.append((env, secret, key))
    return entries


_SECRET_ENV_ENTRIES = _parse_secret_env(SECRET_ENV)


def _secret_env_vars() -> list:
    """The server pod's env entries for SECRET_ENV (optional secretKeyRefs)."""
    return [
        k8s.V1EnvVar(
            name=env,
            value_from=k8s.V1EnvVarSource(
                secret_key_ref=k8s.V1SecretKeySelector(name=secret, key=key, optional=True)
            ),
        )
        for env, secret, key in _SECRET_ENV_ENTRIES
    ]


# Authentication: "stub" (no password) or "ldap" (AD bind)
AUTH_MODE = os.getenv("AUTH_MODE", "stub")

# --- C1: per-request session cookie auth --------------------------------------
# Signed (HMAC-SHA256) cookie binds every /s/<slug>/ request to the
# LDAP-authenticated identity. Verified by the /authz endpoint that
# ingress-nginx calls via auth_request on each request. The signing key is a
# persistent secret (stable across restarts, else all live cookies invalidate).
SESSION_SIGNING_KEY = os.getenv("SESSION_SIGNING_KEY", "").encode()
COOKIE_NAME = os.getenv("COOKIE_NAME", "coder_session")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() == "true"
COOKIE_DOMAIN = os.getenv("COOKIE_DOMAIN", "") or None
# When true, /authz also checks the slug still has a live registry entry so a
# torn-down session's cookie stops working immediately (behind a short cache).
REQUIRE_LIVE_SESSION = os.getenv("REQUIRE_LIVE_SESSION", "true").lower() == "true"
_LIVE_SESSION_CACHE_TTL = float(os.getenv("LIVE_SESSION_CACHE_TTL", "5"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("session-manager")

# Fail closed: a running-but-unsigned session-manager would mint forgeable
# cookies (or empty-key HMACs), silently defeating the C1 gate. Refuse to start.
if not SESSION_SIGNING_KEY or len(SESSION_SIGNING_KEY) < 32:
    raise RuntimeError(
        "SESSION_SIGNING_KEY missing or <32 bytes — refusing to start. "
        "Generate with `openssl rand -hex 32` and supply via the "
        "coder-session-signing secret. Auth would be unsafe without it."
    )

# ---------------------------------------------------------------------------
# LDAP authenticator (lazy init — only when AUTH_MODE=ldap)
# ---------------------------------------------------------------------------

ldap_auth = None
if AUTH_MODE == "ldap":
    from ldap_auth import LDAPAuthenticator
    ldap_auth = LDAPAuthenticator()
elif AUTH_MODE == "stub":
    # stub mode issues a valid signed cookie for ANY username with no
    # password (POC/dev only). The C1 per-user gate then enforces cookie
    # integrity but cannot enforce identity, so any caller can mint a
    # cookie for any victim's slug. Make this impossible to run silently
    # in a shared/multi-tenant cluster by logging a loud startup warning.
    log.warning(
        "AUTH_MODE=stub — NO real authentication (any username, no "
        "password). This is POC/dev only. Set AUTH_MODE=ldap for any "
        "multi-tenant or production deployment."
    )
    log.info("LDAP authentication enabled")

# ---------------------------------------------------------------------------
# Kubernetes clients
# ---------------------------------------------------------------------------

try:
    k8s_config.load_incluster_config()
except k8s_config.ConfigException:
    k8s_config.load_kube_config()

core = k8s.CoreV1Api()
net = k8s.NetworkingV1Api()

# ---------------------------------------------------------------------------
# Registry helpers
# ---------------------------------------------------------------------------


class SessionMeta:
    def __init__(
        self,
        username: str,
        pod_name: str,
        svc_name: str,
        workspace_pvc: str,
        temp_pvc: str,
        created_at: str,
        last_heartbeat: str,
        workspace_pv: str = "",
    ):
        self.username = username
        self.pod_name = pod_name
        self.svc_name = svc_name
        self.workspace_pvc = workspace_pvc
        self.temp_pvc = temp_pvc
        self.created_at = created_at
        self.last_heartbeat = last_heartbeat
        self.workspace_pv = workspace_pv

    def to_dict(self) -> dict:
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d: dict) -> "SessionMeta":
        # Backward compat: old meta.json files lack workspace_pv
        if "workspace_pv" not in d:
            d["workspace_pv"] = ""
        return cls(**d)


def _meta_path(username: str) -> Path:
    return REGISTRY_DIR / username / "meta.json"


def _load_meta(username: str) -> SessionMeta | None:
    path = _meta_path(username)
    if not path.exists():
        return None
    try:
        return SessionMeta.from_dict(json.loads(path.read_text()))
    except Exception as e:
        log.warning(f"Corrupt meta for {username}: {e}")
        return None


# Serialises a read-modify-write of one meta.json against its deletion, so an
# activity write racing a teardown cannot recreate the file of a session that
# is already gone (a ghost would pass REQUIRE_LIVE_SESSION and hold a slot).
_meta_lock = threading.Lock()


def _save_meta(meta: SessionMeta) -> None:
    # Write-then-rename: /authz now writes meta.json while other requests read
    # it, and a half-written file reads as "no session" (a spurious 401).
    path = _meta_path(meta.username)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(meta.to_dict(), indent=2))
    os.replace(tmp, path)


def _delete_meta(username: str) -> None:
    path = _meta_path(username)
    with _meta_lock:
        if path.exists():
            path.unlink()
    try:
        path.parent.rmdir()
    except OSError:
        pass


def _touch_meta(username: str) -> bool:
    """Record activity for *username* now. False if it has no session."""
    with _meta_lock:
        meta = _load_meta(username)
        if meta is None:
            return False
        meta.last_heartbeat = _now_iso()
        _save_meta(meta)
        return True


def _list_sessions() -> list[SessionMeta]:
    sessions = []
    if not REGISTRY_DIR.exists():
        return sessions
    for user_dir in REGISTRY_DIR.iterdir():
        if user_dir.is_dir():
            meta = _load_meta(user_dir.name)
            if meta:
                sessions.append(meta)
    return sessions


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slug(username: str) -> str:
    """Convert username to a k8s-safe DNS label (lowercase, hyphenated, max 32 chars)."""
    slug = re.sub(r"[^a-z0-9-]", "-", username.lower())
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug[:32]


# --- C1: signed session cookie helpers ----------------------------------------
#
# Cookie value: "<slug>.<issued_at>.<auth_at>.<hex_hmac_sha256(key, slug.iat.auth_at)>"
# (unix seconds). Slug (not raw username) so it matches the URL path exactly.
# issued_at gives server-side idle expiry independent of the browser-controlled
# Max-Age and moves each time /authz re-issues the cookie; auth_at is the login
# and never moves, so MAX_SESSION_HOURS bounds even a stolen cookie that keeps
# being slid. The slug charset matches _slug()'s output ([a-z0-9-], <=32) so
# URL-slug extraction in /authz lines up byte-for-byte. The older 3-part form
# is not accepted: its holders log in once more.

# Anchored on _slug()'s charset + length. Used to pull the requested slug out of
# the original request path ingress-nginx forwards to /authz.
_URL_SLUG_RE = re.compile(r"^/s/([a-z0-9-]{1,32})(?:/|$)")


def _sign_cookie(slug: str, issued_at: int, auth_at: int) -> str:
    msg = f"{slug}.{issued_at}.{auth_at}".encode()
    return hmac.new(SESSION_SIGNING_KEY, msg, hashlib.sha256).hexdigest()


def _make_cookie_value(slug: str, auth_at: int | None = None) -> str:
    """A fresh cookie for *slug*; *auth_at* None means this is the login."""
    iat = int(time.time())
    auth_at = iat if auth_at is None else auth_at
    return f"{slug}.{iat}.{auth_at}.{_sign_cookie(slug, iat, auth_at)}"


def _parse_cookie(raw: str) -> tuple[str, int, int] | None:
    """(slug, issued_at, auth_at) if the cookie is genuine and unexpired, else None."""
    if not raw:
        return None
    parts = raw.split(".")
    if len(parts) != 4:
        return None
    slug, iat_str, auth_str, sig = parts
    try:
        iat = int(iat_str)
        auth_at = int(auth_str)
    except ValueError:
        return None
    expected = _sign_cookie(slug, iat, auth_at)
    if not hmac.compare_digest(sig, expected):
        return None  # tampered / forged
    now = int(time.time())
    if now - iat > TTL_MINUTES * 60:
        return None  # idle expiry (independent of browser Max-Age)
    if _MAX_SESSION_SECONDS and now - auth_at > _MAX_SESSION_SECONDS:
        return None  # hard cap since login, however often it was slid
    return slug, iat, auth_at


def _verify_cookie(raw: str) -> str | None:
    """Return the authenticated slug if the cookie is valid + unexpired, else None."""
    parsed = _parse_cookie(raw)
    return parsed[0] if parsed else None


def _extract_url_slug(headers) -> str | None:
    """Pull the requested slug from the original request URL ingress forwards.

    ingress-nginx auth_request fires on the ORIGINAL $request_uri (pre
    rewrite-target), so the /s/<slug>/... path is intact. X-Original-URL carries
    scheme+host+path; X-Original-URI carries just the path. Prefer the former.
    """
    orig = headers.get("x-original-url") or headers.get("x-original-uri") or ""
    path = urlparse(orig).path if "://" in orig else orig
    m = _URL_SLUG_RE.match(path)
    return m.group(1) if m else None


# Tiny TTL cache so an SSE burst for one user collapses to one PVC scan per few
# seconds (mirrors the LDAP_CACHE_TTL pattern). {slug: (exists, checked_at)}.
_live_session_cache: dict[str, tuple[bool, float]] = {}


# {slug: monotonic time of the last activity write} — the per-slug throttle.
_last_activity_write: dict[str, float] = {}


def _record_activity(slug: str) -> None:
    """Slide the idle timer of *slug*'s session; at most one write per interval."""
    now = time.monotonic()
    last = _last_activity_write.get(slug)
    if last is not None and now - last < ACTIVITY_WRITE_SECONDS:
        return
    _last_activity_write[slug] = now
    for meta in _list_sessions():
        if _slug(meta.username) == slug:
            _touch_meta(meta.username)
            return


def _slug_session_exists(slug: str) -> bool:
    """True if the slug still maps to a live registry session (cached ~5s)."""
    cached = _live_session_cache.get(slug)
    if cached is not None and (time.monotonic() - cached[1]) < _LIVE_SESSION_CACHE_TTL:
        return cached[0]
    exists = any(_slug(m.username) == slug for m in _list_sessions())
    _live_session_cache[slug] = (exists, time.monotonic())
    return exists


# ---------------------------------------------------------------------------
# Kubernetes resource helpers
# ---------------------------------------------------------------------------


def _create_workspace_pvc(username: str, volume_name: str = "") -> str:
    """Create or reuse the workspace PVC for a user.

    If *volume_name* is provided (from SessionMeta.workspace_pv), the PVC
    is created with an explicit ``volumeName`` so Kubernetes binds it to
    the exact same PV that held the user's data previously.  Before
    binding, any stale ``claimRef`` on the target PV is cleared so the
    Retain-policy PV accepts the new PVC.
    """
    slug = _slug(username)
    name = f"{APP_PREFIX}-ws-{slug}"
    try:
        core.read_namespaced_persistent_volume_claim(name, NAMESPACE)
        log.info(f"Workspace PVC {name} already exists — reusing")
        return name
    except k8s.ApiException as e:
        if e.status != 404:
            raise

    # If we know the exact PV, clear its stale claimRef so it can rebind
    if volume_name:
        try:
            pv = core.read_persistent_volume(volume_name)
            claim_ref = pv.spec.claim_ref
            if claim_ref and pv.status.phase == "Released":
                log.info(f"Clearing stale claimRef on PV {volume_name}")
                core.patch_persistent_volume(
                    volume_name,
                    {"spec": {"claimRef": None}},
                )
        except k8s.ApiException as e:
            log.warning(f"Could not prepare PV {volume_name}: {e.reason}")
            volume_name = ""  # fall back to dynamic binding

    pvc = k8s.V1PersistentVolumeClaim(
        metadata=k8s.V1ObjectMeta(name=name, namespace=NAMESPACE),
        spec=k8s.V1PersistentVolumeClaimSpec(
            access_modes=["ReadWriteOnce"],
            storage_class_name=WORKSPACE_SC,
            resources=k8s.V1ResourceRequirements(requests={"storage": WORKSPACE_SIZE}),
            volume_name=volume_name or None,
        ),
    )
    core.create_namespaced_persistent_volume_claim(NAMESPACE, pvc)
    log.info(f"Created workspace PVC {name}" + (f" → PV {volume_name}" if volume_name else ""))
    return name


def _create_temp_pvc(username: str) -> str:
    slug = _slug(username)
    name = f"{APP_PREFIX}-tmp-{slug}"
    # Delete stale temp PVC if present (session restart)
    try:
        core.delete_namespaced_persistent_volume_claim(name, NAMESPACE, body=k8s.V1DeleteOptions())
        log.info(f"Deleted stale temp PVC {name}")
    except k8s.ApiException:
        pass
    pvc = k8s.V1PersistentVolumeClaim(
        metadata=k8s.V1ObjectMeta(name=name, namespace=NAMESPACE),
        spec=k8s.V1PersistentVolumeClaimSpec(
            access_modes=["ReadWriteOnce"],
            storage_class_name=EPHEMERAL_SC,
            resources=k8s.V1ResourceRequirements(requests={"storage": TEMP_SIZE}),
        ),
    )
    core.create_namespaced_persistent_volume_claim(NAMESPACE, pvc)
    log.info(f"Created temp PVC {name}")
    return name


def _create_server_pod(username: str, workspace_pvc: str, temp_pvc: str) -> str:
    slug = _slug(username)
    name = f"{APP_PREFIX}-server-{slug}"
    # Remove stale pod if present
    try:
        core.delete_namespaced_pod(
            name, NAMESPACE, body=k8s.V1DeleteOptions(grace_period_seconds=0)
        )
        log.info(f"Deleted stale pod {name}")
    except k8s.ApiException:
        pass

    pod = k8s.V1Pod(
        metadata=k8s.V1ObjectMeta(
            name=name,
            namespace=NAMESPACE,
            labels={"app": f"{APP_PREFIX}-server", f"{APP_PREFIX}/user": slug},
        ),
        spec=k8s.V1PodSpec(
            restart_policy="Always",
            # H2: fsGroup chowns the local-path PVC mounts so a process can write
            # them without root file ownership. (runAsNonRoot is Phase 2 — the
            # image is currently built to run as root; cap-drop + no-priv-esc +
            # seccomp below shrink the blast radius without that image change.)
            security_context=k8s.V1PodSecurityContext(fs_group=1000),
            containers=[
                k8s.V1Container(
                    name="server",
                    image=SERVER_IMAGE,
                    image_pull_policy="Always",
                    working_dir="/workspace",
                    # H2: drop all Linux capabilities, forbid privilege
                    # escalation, pin the default seccomp profile. The agent runs
                    # arbitrary shell in here; this caps what a container escape
                    # can reach. readOnlyRootFilesystem is NOT set — the agent
                    # writes throughout /workspace + the HOME-symlink wrapper.
                    security_context=k8s.V1SecurityContext(
                        allow_privilege_escalation=False,
                        capabilities=k8s.V1Capabilities(drop=["ALL"]),
                        seccomp_profile=k8s.V1SeccompProfile(type="RuntimeDefault"),
                    ),
                    # v1.18.7: HOME=/workspace makes Path.home()/.ppxai
                    # resolve to the workspace PVC for user state
                    # (sessions, logs, usage). The image bundles
                    # ~/.ppxai/web/ at /root/.ppxai/ because BUILDER's HOME
                    # was /root — that is an image-versioned static asset,
                    # not user state. We symlink it in on every container
                    # start so the server (which looks at
                    # Path.home()/.ppxai/web) finds it. The symlink
                    # regenerates on each start, so an image upgrade
                    # transparently delivers a new web UI without touching
                    # the PVC. ln -sfn is idempotent: it replaces an existing
                    # symlink but won't clobber a real directory if a user
                    # ever creates one at that path.
                    # v1.19.1: AGENTS.md is NO LONGER symlinked from the image
                    # — it is subPath-mounted from the coder-server-config
                    # ConfigMap (key: AGENTS.md) at /workspace/.ppxai/AGENTS.md,
                    # so the global agent hints are editable via ConfigMap.
                    command=["bash", "-c"],
                    args=[
                        "set -e; "
                        "mkdir -p /workspace/.ppxai; "
                        "ln -sfn /root/.ppxai/web /workspace/.ppxai/web; "
                        # AGENTS.md is no longer symlinked from the baked image —
                        # it is subPath-mounted from the coder-server-config
                        # ConfigMap (see volume_mounts below). This lets the
                        # global agent hints change with a ConfigMap apply + pod
                        # restart, no image rebuild.
                        "exec python -m ppxai.server.http --host 0.0.0.0 --port 54320"
                    ],
                    ports=[k8s.V1ContainerPort(container_port=54320)],
                    env=[
                        k8s.V1EnvVar(name="PPXAI_WORKING_DIR", value="/workspace"),
                        # v1.18.7: HOME=/workspace makes Path.home() / ".ppxai"
                        # resolve to /workspace/.ppxai, putting sessions / logs /
                        # usage / debug-log toggle on the workspace PVC. Without
                        # this, $HOME is /root and everything in ~/.ppxai lives in
                        # ephemeral container storage — kubelet's first SIGKILL
                        # (typically a liveness-probe timeout during a long LLM
                        # stream) wipes the user's chat history mid-session.
                        # The earlier PPXAI_DATA_DIR env was dead weight: ppxai's
                        # loader hardcodes Path.home(), and that's the right
                        # contract to use — we move the goal post via $HOME
                        # rather than carry a parallel env var.
                        k8s.V1EnvVar(name="HOME", value="/workspace"),
                        k8s.V1EnvVar(name="PPXAI_USERNAME", value=username),
                        # debt (u): per-user pods bind 0.0.0.0 (ingress-nginx must
                        # reach them cross-pod), so ppxai's Host-validation would
                        # otherwise fall back to permissive. Declare the ingress
                        # host so the pod ENFORCES it (anti-rebinding /
                        # defense-in-depth atop the (v) ingress NetworkPolicy).
                        # Requests arrive with Host=<INGRESS_HOST>; kubelet /health
                        # probes are exempt by path, TCP readiness is unaffected.
                        k8s.V1EnvVar(name="PPXAI_TRUSTED_HOSTS", value=INGRESS_HOST),
                        # Same-origin UI makes CORS inert for the normal flow; set
                        # the explicit origin anyway so any cross-origin call is
                        # controlled rather than wildcard-reflected.
                        k8s.V1EnvVar(
                            name="PPXAI_ALLOWED_ORIGINS",
                            value=f"https://{INGRESS_HOST}",
                        ),
                        # Keys kept in Secrets of their own (SECRET_ENV). An
                        # explicit env entry wins over the same name in envFrom.
                        *_secret_env_vars(),
                    ],
                    env_from=[
                        k8s.V1EnvFromSource(
                            secret_ref=k8s.V1SecretEnvSource(
                                name=SECRET_NAME, optional=True
                            )
                        ),
                    ],
                    volume_mounts=[
                        k8s.V1VolumeMount(name="workspace", mount_path="/workspace"),
                        k8s.V1VolumeMount(name="temp", mount_path="/tmp/session"),
                        # v1.18.7: mount lands on the workspace PVC because
                        # HOME=/workspace, so Path.home() / ".ppxai" =
                        # /workspace/.ppxai. Survives pod restarts.
                        k8s.V1VolumeMount(
                            name="server-config",
                            mount_path="/workspace/.ppxai/ppxai-config.json",
                            sub_path="ppxai-config.json",
                        ),
                        # v1.19.1: AGENTS.md is now ConfigMap-delivered (2nd key
                        # in coder-server-config), same subPath pattern as the
                        # config. Replaces the image-baked COPY + symlink, so the
                        # global agent hints can be updated with `kubectl apply` +
                        # pod restart — no image rebuild. HOME=/workspace, so the
                        # bootstrap's ~/.ppxai/AGENTS.md resolves here.
                        k8s.V1VolumeMount(
                            name="server-config",
                            mount_path="/workspace/.ppxai/AGENTS.md",
                            sub_path="AGENTS.md",
                        ),
                    ],
                    resources=k8s.V1ResourceRequirements(
                        requests={"cpu": "1", "memory": "1Gi"},
                        limits={"cpu": "4", "memory": "4Gi"},
                    ),
                    liveness_probe=k8s.V1Probe(
                        http_get=k8s.V1HTTPGetAction(path="/health", port=54320),
                        initial_delay_seconds=30,
                        period_seconds=60,
                        # v1.18.7: bumped 10s→30s + threshold 5→10 after a
                        # MiniMax-M2.7 long-reasoning stall blocked the event
                        # loop for ~3 minutes and triggered SIGKILL mid-chat,
                        # wiping the user's session. New budget tolerates up to
                        # ~10 minutes of intermittent unresponsiveness before
                        # giving up on a truly dead pod (10 × 60s period).
                        timeout_seconds=30,
                        failure_threshold=10,
                    ),
                    readiness_probe=k8s.V1Probe(
                        # TCP probe — succeeds when uvicorn binds the socket.
                        # HTTP readiness was failing during LLM streaming because
                        # the single-worker event loop can't serve /health while
                        # streaming tokens. TCP avoids that — it only checks the
                        # socket is open, not that the app can process a request.
                        tcp_socket=k8s.V1TCPSocketAction(port=54320),
                        initial_delay_seconds=5,
                        period_seconds=10,
                        timeout_seconds=2,
                        failure_threshold=3,
                    ),
                )
            ],
            volumes=[
                k8s.V1Volume(
                    name="workspace",
                    persistent_volume_claim=k8s.V1PersistentVolumeClaimVolumeSource(
                        claim_name=workspace_pvc
                    ),
                ),
                k8s.V1Volume(
                    name="temp",
                    persistent_volume_claim=k8s.V1PersistentVolumeClaimVolumeSource(
                        claim_name=temp_pvc
                    ),
                ),
                k8s.V1Volume(
                    name="server-config",
                    config_map=k8s.V1ConfigMapVolumeSource(name=CONFIG_CM),
                ),
            ],
        ),
    )
    core.create_namespaced_pod(NAMESPACE, pod)
    log.info(f"Created pod {name}")
    return name


def _create_server_service(username: str) -> str:
    slug = _slug(username)
    name = f"{APP_PREFIX}-svc-{slug}"
    try:
        core.delete_namespaced_service(name, NAMESPACE)
    except k8s.ApiException:
        pass
    svc = k8s.V1Service(
        metadata=k8s.V1ObjectMeta(name=name, namespace=NAMESPACE),
        spec=k8s.V1ServiceSpec(
            selector={"app": f"{APP_PREFIX}-server", f"{APP_PREFIX}/user": slug},
            ports=[k8s.V1ServicePort(port=54320, target_port=54320)],
        ),
    )
    core.create_namespaced_service(NAMESPACE, svc)
    log.info(f"Created service {name}")
    return name


def _create_sessions_ingress(host: str, first_path: k8s.V1HTTPIngressPath) -> None:
    """Create the AUTHENTICATED sessions Ingress with the first user path.

    Separate from the static unauthenticated coder-ingress (which holds /api,
    /login, catch-all). This Ingress holds only /s/<slug> paths and carries the
    auth-url annotation so ingress-nginx calls /authz on every request (C1).
    Same host + TLS secret as the unauth ingress; ingress-nginx merges paths
    across same-host Ingresses, applying auth only to the paths defined here.
    """
    annotations = {
        "nginx.ingress.kubernetes.io/rewrite-target": "/$2",
        "nginx.ingress.kubernetes.io/use-regex": "true",
        "nginx.ingress.kubernetes.io/force-ssl-redirect": "true",
        "nginx.ingress.kubernetes.io/proxy-read-timeout": "3600",
        "nginx.ingress.kubernetes.io/proxy-send-timeout": "3600",
        "nginx.ingress.kubernetes.io/proxy-buffering": "off",
        "nginx.ingress.kubernetes.io/proxy-http-version": "1.1",
        # C1 auth gate: ingress-nginx calls /authz (this service) per request.
        # 401 -> redirect to /login (auth-signin); 403 (slug mismatch) -> deny.
        "nginx.ingress.kubernetes.io/auth-url": (
            f"http://session-manager.{NAMESPACE}.svc.cluster.local:8080/authz"
        ),
        "nginx.ingress.kubernetes.io/auth-signin": f"https://{host}/login",
    }
    spec = k8s.V1IngressSpec(
        ingress_class_name="nginx",
        rules=[
            k8s.V1IngressRule(
                host=host,
                http=k8s.V1HTTPIngressRuleValue(paths=[first_path]),
            )
        ],
    )
    if TLS_SECRET_NAME:
        spec.tls = [k8s.V1IngressTLS(hosts=[host], secret_name=TLS_SECRET_NAME)]
    ingress = k8s.V1Ingress(
        metadata=k8s.V1ObjectMeta(
            name=SESSIONS_INGRESS_NAME,
            namespace=NAMESPACE,
            annotations=annotations,
        ),
        spec=spec,
    )
    net.create_namespaced_ingress(NAMESPACE, ingress)
    log.info(f"Created authenticated sessions Ingress {SESSIONS_INGRESS_NAME}")


def _ingress_path_rule(slug: str, svc_name: str) -> k8s.V1HTTPIngressPath:
    return k8s.V1HTTPIngressPath(
        path=f"/s/{slug}(/|$)(.*)",
        path_type="ImplementationSpecific",
        backend=k8s.V1IngressBackend(
            service=k8s.V1IngressServiceBackend(
                name=svc_name,
                port=k8s.V1ServiceBackendPort(number=54320),
            )
        ),
    )


def _patch_ingress_add(username: str, svc_name: str) -> None:
    if not SESSIONS_INGRESS_ENABLED:
        return
    slug = _slug(username)
    path_rule = _ingress_path_rule(slug, svc_name)
    try:
        ingress = net.read_namespaced_ingress(SESSIONS_INGRESS_NAME, NAMESPACE)
    except k8s.ApiException as e:
        if e.status == 404:
            # First session — create the authenticated sessions ingress
            _create_sessions_ingress(INGRESS_HOST, path_rule)
            log.info(f"Sessions ingress created with /s/{slug}")
            return
        raise
    paths = ingress.spec.rules[0].http.paths or []
    # Remove any existing rule for this user
    paths = [p for p in paths if slug not in (p.path or "")]
    # Insert user path at front (nginx matches in order; more specific first)
    paths.insert(0, path_rule)
    ingress.spec.rules[0].http.paths = paths
    net.replace_namespaced_ingress(SESSIONS_INGRESS_NAME, NAMESPACE, ingress)
    log.info(f"Sessions ingress patched: added /s/{slug}")


def _patch_ingress_remove(username: str) -> None:
    if not SESSIONS_INGRESS_ENABLED:
        return
    slug = _slug(username)
    try:
        ingress = net.read_namespaced_ingress(SESSIONS_INGRESS_NAME, NAMESPACE)
    except k8s.ApiException as e:
        if e.status == 404:
            return
        raise
    paths = ingress.spec.rules[0].http.paths or []
    paths = [p for p in paths if slug not in (p.path or "")]
    if not paths:
        # Last session removed — delete the ingress rather than leaving empty paths
        net.delete_namespaced_ingress(SESSIONS_INGRESS_NAME, NAMESPACE)
        log.info("Sessions ingress deleted (no sessions remaining)")
        return
    ingress.spec.rules[0].http.paths = paths
    net.replace_namespaced_ingress(SESSIONS_INGRESS_NAME, NAMESPACE, ingress)
    log.info(f"Sessions ingress patched: removed /s/{slug}")


def _teardown_session(meta: SessionMeta) -> None:
    """Delete pod, service, temp PVC, ingress rule. Keep workspace PVC."""
    def _try_delete(fn, *args, **kwargs):
        try:
            fn(*args, **kwargs)
        except k8s.ApiException as e:
            if e.status != 404:
                log.warning(f"Error in {fn.__name__}: {e}")

    _try_delete(
        core.delete_namespaced_pod,
        meta.pod_name, NAMESPACE, body=k8s.V1DeleteOptions(grace_period_seconds=5),
    )
    log.info(f"Deleted pod {meta.pod_name}")

    _try_delete(core.delete_namespaced_service, meta.svc_name, NAMESPACE)
    log.info(f"Deleted service {meta.svc_name}")

    _try_delete(
        core.delete_namespaced_persistent_volume_claim,
        meta.temp_pvc, NAMESPACE, body=k8s.V1DeleteOptions(),
    )
    log.info(f"Deleted temp PVC {meta.temp_pvc}")

    _patch_ingress_remove(meta.username)
    _delete_meta(meta.username)
    log.info(f"Session {meta.username} torn down")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(title=f"{APP_PREFIX} Session Manager")


class CreateSessionRequest(BaseModel):
    username: str
    password: str | None = None


def _set_session_cookie(response: Response, slug: str, auth_at: int | None = None) -> None:
    """Attach the signed C1 session cookie. Path=/ so it's always sent to /authz;
    the authorization decision comes from the signed payload, not cookie scoping.
    *auth_at* None means a login; /authz passes the original one when it slides."""
    value = _make_cookie_value(slug, auth_at)
    max_age = TTL_MINUTES * 60
    if _MAX_SESSION_SECONDS:
        login = int(value.split(".")[2])
        max_age = max(0, min(max_age, login + _MAX_SESSION_SECONDS - int(time.time())))
    response.set_cookie(
        key=COOKIE_NAME,
        value=value,
        max_age=max_age,
        path="/",
        domain=COOKIE_DOMAIN,
        secure=COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )


@app.post("/sessions", status_code=201)
def create_session(req: CreateSessionRequest, response: Response):
    username = req.username.strip()
    if not username or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,31}", username):
        raise HTTPException(400, "Invalid username — use letters, digits, dots, hyphens, underscores")

    # Authenticate if LDAP is enabled
    if AUTH_MODE == "ldap":
        if not req.password:
            raise HTTPException(400, "Password is required")
        if not ldap_auth.authenticate(username, req.password):
            raise HTTPException(401, "Invalid credentials")

    # Return existing session if pod is actually running; otherwise rebuild
    existing = _load_meta(username)
    stored_pv = ""
    if existing:
        stored_pv = existing.workspace_pv or ""
        try:
            pod = core.read_namespaced_pod(name=existing.pod_name, namespace=NAMESPACE)
            # A pod past the hard cap is rebuilt now rather than handed back
            # for the watchdog to reap within the minute.
            if pod.status.phase in ("Running", "Pending") and not _past_cap(existing):
                _touch_meta(username)
                # Re-add ingress rule in case it was lost (e.g., Helm recreated ingress)
                _patch_ingress_add(username, existing.svc_name)
                slug = _slug(username)
                _set_session_cookie(response, slug)
                return {"status": "existing", "username": username, "path": f"/s/{slug}/"}
        except k8s.ApiException as e:
            if e.status != 404:
                raise
        # Pod is gone or past the cap — tear down stale resources and recreate below
        log.info(f"Stale session for {username} (pod missing or past the cap) — recreating")
        _teardown_session(existing)

    active = _list_sessions()
    if len(active) >= MAX_SESSIONS:
        raise HTTPException(503, f"Max sessions ({MAX_SESSIONS}) reached — try again later")

    workspace_pvc = _create_workspace_pvc(username, volume_name=stored_pv)
    temp_pvc = _create_temp_pvc(username)
    pod_name = _create_server_pod(username, workspace_pvc, temp_pvc)
    svc_name = _create_server_service(username)
    _patch_ingress_add(username, svc_name)

    # Read back the actual PV name after binding and persist it
    bound_pv = ""
    try:
        pvc_obj = core.read_namespaced_persistent_volume_claim(workspace_pvc, NAMESPACE)
        bound_pv = pvc_obj.spec.volume_name or ""
    except k8s.ApiException:
        pass

    now = _now_iso()
    meta = SessionMeta(
        username=username,
        pod_name=pod_name,
        svc_name=svc_name,
        workspace_pvc=workspace_pvc,
        temp_pvc=temp_pvc,
        created_at=now,
        last_heartbeat=now,
        workspace_pv=bound_pv,
    )
    _save_meta(meta)
    log.info(f"Session created for {username}")
    slug = _slug(username)
    _set_session_cookie(response, slug)
    return {"status": "created", "username": username, "path": f"/s/{slug}/"}


@app.get("/authz")
def authz(request: Request, response: Response):
    """auth_request backend (C1). Called on every /s/<slug>/ request.

    200 -> allow. 401 -> missing/forged/expired cookie (auth-signin redirects to
    /login). 403 -> valid cookie but slug mismatch (the cross-user attack; no
    redirect, just forbidden).

    A 200 is also the session's activity signal: it slides the idle timer and,
    once the cookie is a quarter-TTL old, answers with a re-issued cookie
    (same login time) that the proxy must hand to the browser — coder-router
    does it with auth_request_set + add_header Set-Cookie.
    """
    parsed = _parse_cookie(request.cookies.get(COOKIE_NAME, ""))
    if parsed is None:
        raise HTTPException(401, "No valid session")
    cookie_slug, issued_at, auth_at = parsed

    url_slug = _extract_url_slug(request.headers)
    if url_slug is None:
        # auth_request only annotates /s/ paths, so a non-/s URL here is anomalous.
        raise HTTPException(403, "Forbidden")

    if not hmac.compare_digest(cookie_slug, url_slug):
        log.warning(f"Cross-user access denied: cookie={cookie_slug!r} url={url_slug!r}")
        raise HTTPException(403, "Forbidden")

    if REQUIRE_LIVE_SESSION and not _slug_session_exists(cookie_slug):
        raise HTTPException(401, "Session no longer active")

    _record_activity(cookie_slug)
    if int(time.time()) - issued_at >= _COOKIE_REFRESH_SECONDS:
        _set_session_cookie(response, cookie_slug, auth_at)
    return {"ok": True}


@app.delete("/sessions/{username}", status_code=204)
def delete_session(username: str):
    meta = _load_meta(username)
    if not meta:
        raise HTTPException(404, "Session not found")
    _teardown_session(meta)
    return Response(status_code=204)


@app.post("/sessions/{username}/heartbeat")
def heartbeat(username: str):
    if not _touch_meta(username):
        raise HTTPException(404, "Session not found")
    return {"ok": True}


@app.get("/sessions")
def list_sessions():
    sessions = _list_sessions()
    return {
        "count": len(sessions),
        "max": MAX_SESSIONS,
        "sessions": [s.to_dict() for s in sessions],
    }


@app.get("/health")
def health():
    result = {"ok": True, "auth_mode": AUTH_MODE}
    if ldap_auth:
        ldap_ok = ldap_auth.ping()
        result["ldap"] = "reachable" if ldap_ok else "unreachable"
        if not ldap_ok:
            result["ok"] = False
    return result


# ---------------------------------------------------------------------------
# TTL watchdog
# ---------------------------------------------------------------------------


def _past_cap(meta: SessionMeta) -> bool:
    """True once *meta*'s pod is older than MAX_SESSION_HOURS (never with no cap)."""
    if not _MAX_SESSION_SECONDS:
        return False
    age = datetime.now(timezone.utc) - datetime.fromisoformat(meta.created_at)
    return age > timedelta(seconds=_MAX_SESSION_SECONDS)


def _check_ttl() -> None:
    ttl = timedelta(minutes=TTL_MINUTES)
    now = datetime.now(timezone.utc)
    for meta in _list_sessions():
        try:
            if _past_cap(meta):
                log.info(f"Session {meta.username} reached the {MAX_SESSION_HOURS}h cap — expiring")
                _teardown_session(meta)
                continue
            last = datetime.fromisoformat(meta.last_heartbeat)
            if (now - last) > ttl:
                log.info(f"Session {meta.username} idle for {now - last} — expiring")
                _teardown_session(meta)
        except Exception as e:
            log.error(f"TTL watchdog error for {meta.username}: {e}")


async def _ttl_watchdog() -> None:
    while True:
        await asyncio.sleep(60)
        try:
            _check_ttl()
        except Exception as e:
            log.error(f"TTL watchdog loop error: {e}")


INGRESS_HOST = os.getenv("INGRESS_HOST", "ppxai.local")


@app.on_event("startup")
async def startup() -> None:
    REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
    _reconcile_ingress()
    asyncio.create_task(_ttl_watchdog())
    log.info(
        f"Session manager ready (max={MAX_SESSIONS}, ttl={TTL_MINUTES}m, "
        f"cap={MAX_SESSION_HOURS}h, auth={AUTH_MODE}, namespace={NAMESPACE}, "
        f"secret_env={[e for e, _, _ in _SECRET_ENV_ENTRIES]})"
    )


def _reconcile_ingress() -> None:
    """Re-add all registry sessions to the sessions Ingress (recovers from helm upgrades)."""
    if not SESSIONS_INGRESS_ENABLED:
        log.info("Sessions Ingress disabled (SESSIONS_INGRESS_ENABLED=false)")
        return
    sessions = _list_sessions()
    if not sessions:
        return
    for meta in sessions:
        try:
            _patch_ingress_add(meta.username, meta.svc_name)
        except Exception as e:
            log.warning(f"Reconcile ingress for {meta.username}: {e}")
