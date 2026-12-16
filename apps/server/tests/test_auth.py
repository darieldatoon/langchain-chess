import importlib.util
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from jwt.algorithms import OKPAlgorithm
from langgraph_sdk import Auth

from langchain_chess_server import auth as auth_module
from langchain_chess_server.auth import (
    ISSUER,
    JWKS_URL,
    OWNER,
    AccessPolicy,
    authenticate,
    keys_checked,
    own_games,
    player,
    policy_of,
    read_assistant,
    refusal,
    search_assistants,
    studio_only,
    user_for,
)
from langchain_chess_server.settings import ServerSettings
from langchain_chess_server.studio import STUDIO_REQUEST

POLICY = AccessPolicy(client_id="chess-app", organization_id="org-1")
KEY = Ed25519PrivateKey.generate()
OTHER_KEY = Ed25519PrivateKey.generate()


def claims(**overrides: Any) -> dict[str, Any]:
    return {
        "iss": ISSUER,
        "aud": ISSUER,
        "sub": "user-1",
        "exp": int(time.time()) + 300,
        "client_id": "chess-app",
        "organization_id": "org-1",
        "tenant_id": "workspace-1",
    } | overrides


def token(key: Ed25519PrivateKey = KEY, **overrides: Any) -> str:
    return jwt.encode(claims(**overrides), key, algorithm="EdDSA")


def our_key(_token: str) -> Any:
    return KEY.public_key()


def test_only_our_app_and_org_get_in():
    assert refusal(POLICY, claims()) is None
    assert "LangChain Chess app" in str(refusal(POLICY, claims(client_id="other-app")))
    assert "organization" in str(refusal(POLICY, claims(organization_id="org-2")))
    assert "organization" in str(refusal(POLICY, claims(organization_id=None)))


@pytest.mark.parametrize(
    "policy",
    [AccessPolicy(None, "org-1"), AccessPolicy("chess-app", None), AccessPolicy(None, None)],
)
def test_an_unset_policy_refuses_every_token(policy: AccessPolicy):
    assert refusal(policy, claims()) is not None


def test_a_member_gets_in_as_their_langsmith_user():
    assert user_for(f"Bearer {token()}", POLICY, our_key) == {"identity": "user-1"}
    assert user_for(f"  bearer   {token()} ", POLICY, our_key) == {"identity": "user-1"}


@pytest.mark.parametrize("authorization", [None, "", "Bearer", "Bearer  ", "Basic abc"])
def test_no_bearer_token_is_401(authorization: str | None):
    with pytest.raises(Auth.exceptions.HTTPException) as raised:
        user_for(authorization, POLICY, our_key)
    assert raised.value.status_code == 401


@pytest.mark.parametrize(
    "bad",
    [
        token(OTHER_KEY),
        token(exp=int(time.time()) - 60),
        token(aud=f"{ISSUER}/userinfo"),
        token(iss="https://eu.api.smith.langchain.com"),
        jwt.encode({k: v for k, v in claims().items() if k != "sub"}, KEY, algorithm="EdDSA"),
        "not-a-jwt",
    ],
    ids=["signature", "expired", "audience", "issuer", "no-sub", "garbage"],
)
def test_an_unverifiable_token_is_401(bad: str):
    with pytest.raises(Auth.exceptions.HTTPException) as raised:
        user_for(f"Bearer {bad}", POLICY, our_key)
    assert raised.value.status_code == 401


def test_a_verified_token_from_elsewhere_is_403():
    with pytest.raises(Auth.exceptions.HTTPException) as raised:
        user_for(f"Bearer {token(organization_id='org-2')}", POLICY, our_key)
    assert raised.value.status_code == 403
    assert "organization" in str(raised.value.detail)


def test_the_policy_comes_from_settings(env):
    assert policy_of(ServerSettings()) == AccessPolicy(None, None)
    env.setenv("OAUTH_CLIENT_ID", " chess-app ")
    env.setenv("ALLOWED_ORGANIZATION_ID", "")
    assert policy_of(ServerSettings()) == AccessPolicy("chess-app", None)


async def test_the_handler_checks_against_settings_and_langsmith_keys(env, monkeypatch):
    env.setenv("OAUTH_CLIENT_ID", "chess-app")
    env.setenv("ALLOWED_ORGANIZATION_ID", "org-1")
    auth_module._policy.cache_clear()
    looked_up: list[str] = []

    class FakeJwks:
        def get_signing_key_from_jwt(self, jwt_token: str) -> Any:
            looked_up.append(jwt_token)
            return jwt.PyJWK.from_dict(OKPAlgorithm.to_jwk(KEY.public_key(), as_dict=True))

    monkeypatch.setattr(auth_module, "_jwks", FakeJwks)
    try:
        signed = token()
        assert await authenticate(f"Bearer {signed}") == {"identity": "user-1"}
        assert looked_up == [signed]
    finally:
        auth_module._policy.cache_clear()


def test_keys_come_from_langsmith():
    auth_module._jwks.cache_clear()
    assert auth_module._jwks().uri == JWKS_URL


# Who's calling: a signed-in player, a key's user, a key with no user, Studio.
SIGNED_IN = SimpleNamespace(identity="user-1")
"""A "Sign in with LangSmith" caller: `authenticate` returned the token's `sub`."""


class KeyUser(Auth.types.StudioUser):
    """What LangSmith key auth makes of an API key, Studio's session included."""

    def __init__(self, ls_user_id: str | None, identity: str | None = "provider-id") -> None:
        super().__init__(identity, is_authenticated=True)
        self.ls_user_id = ls_user_id


PERSONAL_KEY = KeyUser("user-1")
SERVICE_KEY = KeyUser(None, identity=None)


@pytest.fixture
def deployed(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """A deployment: LangSmith checks keys (`langgraph dev` takes any request as Studio's)."""
    monkeypatch.setenv("LANGGRAPH_AUTH_TYPE", "langsmith")
    return monkeypatch


@pytest.fixture
def studio() -> Any:
    mark = STUDIO_REQUEST.set(True)
    yield
    STUDIO_REQUEST.reset(mark)


def context(user: Any, resource: str = "threads", action: str = "read") -> Any:
    return Auth.types.AuthContext(
        user=user,
        permissions=[],
        resource=resource,
        action=action,
    )


def test_keys_are_checked_only_with_langsmith_auth(monkeypatch):
    monkeypatch.delenv("LANGGRAPH_AUTH_TYPE", raising=False)
    assert not keys_checked()
    monkeypatch.setenv("LANGGRAPH_AUTH_TYPE", "noop")
    assert not keys_checked()
    monkeypatch.setenv("LANGGRAPH_AUTH_TYPE", "langsmith")
    assert keys_checked()


def test_a_signed_in_player_is_their_token_user():
    assert player(SIGNED_IN, studio=False, checked=True) == "user-1"
    # The Studio header doesn't make a token into Studio: such requests go to LangSmith auth.
    assert player(SIGNED_IN, studio=True, checked=True) == "user-1"


def test_a_personal_key_is_its_user_by_ls_user_id_not_identity():
    assert player(PERSONAL_KEY, studio=False, checked=True) == "user-1"
    as_dict = {"kind": "StudioUser", "identity": "provider-id", "ls_user_id": "user-1"}
    assert player(as_dict, studio=False, checked=True) == "user-1"


@pytest.mark.parametrize(
    "user",
    [SERVICE_KEY, KeyUser(""), {"kind": "StudioUser", "identity": None}],
    ids=["no-ls-user", "blank", "dict"],
)
def test_a_key_with_no_user_is_refused(user):
    with pytest.raises(Auth.exceptions.HTTPException) as raised:
        player(user, studio=False, checked=True)
    assert raised.value.status_code == 403
    assert "personal access token" in str(raised.value.detail)


@pytest.mark.parametrize("user", [PERSONAL_KEY, SERVICE_KEY])
def test_studio_and_langgraph_dev_see_every_game(user):
    assert player(user, studio=True, checked=True) is None
    assert player(user, studio=False, checked=False) is None


@pytest.mark.parametrize("action", ["create", "create_run", "update"])
async def test_a_game_a_player_writes_names_them_owner(deployed, action):
    value: dict[str, Any] = {"metadata": {OWNER: "someone-else", "surface": "web"}}
    metadata = value["metadata"]
    assert await own_games(ctx=context(SIGNED_IN, action=action), value=value) == {OWNER: "user-1"}
    # The server reads back the dict it passed, not the key.
    assert metadata == {OWNER: "user-1", "surface": "web"}
    no_metadata: dict[str, Any] = {"metadata": None}
    await own_games(ctx=context(PERSONAL_KEY, action=action), value=no_metadata)
    assert no_metadata["metadata"] == {OWNER: "user-1"}


@pytest.mark.parametrize("action", ["read", "search", "delete"])
async def test_a_player_reads_only_their_own_games(deployed, action):
    value: dict[str, Any] = {"thread_id": "t", "metadata": {}}
    assert await own_games(ctx=context(SIGNED_IN, action=action), value=value) == {OWNER: "user-1"}
    assert await own_games(ctx=context(PERSONAL_KEY, action=action), value=value) == {
        OWNER: "user-1"
    }
    assert value == {"thread_id": "t", "metadata": {}}
    other = SimpleNamespace(identity="user-2")
    assert await own_games(ctx=context(other, action=action), value=value) == {OWNER: "user-2"}


@pytest.mark.usefixtures("studio")
async def test_studio_reaches_every_game_and_owns_none(deployed):
    value: dict[str, Any] = {"metadata": {}}
    assert await own_games(ctx=context(PERSONAL_KEY, action="create"), value=value) is None
    assert value == {"metadata": {}}
    assert await own_games(ctx=context(SERVICE_KEY, action="search"), value=value) is None


async def test_langgraph_dev_without_sign_in_plays_every_game(monkeypatch):
    monkeypatch.delenv("LANGGRAPH_AUTH_TYPE", raising=False)
    local = Auth.types.StudioUser("langgraph-studio-user")
    value: dict[str, Any] = {"metadata": {}}
    assert await own_games(ctx=context(local, action="create"), value=value) is None
    assert value == {"metadata": {}}
    await studio_only(ctx=context(local, "assistants", "create"), value={})


@pytest.mark.parametrize("handler", [own_games, studio_only, read_assistant, search_assistants])
async def test_a_key_with_no_user_reaches_nothing(deployed, handler):
    with pytest.raises(Auth.exceptions.HTTPException) as raised:
        await handler(ctx=context(SERVICE_KEY), value={"metadata": {}})
    assert raised.value.status_code == 403


async def test_players_read_assistants(deployed):
    found: Any = {}
    for user in (SIGNED_IN, PERSONAL_KEY):
        assert await read_assistant(ctx=context(user, "assistants", "read"), value=found) is None
        searched = await search_assistants(ctx=context(user, "assistants", "search"), value=found)
        assert searched is None


@pytest.mark.parametrize(
    ("resource", "action"),
    [("assistants", "create"), ("assistants", "update"), ("crons", "create"), ("store", "put")],
)
async def test_the_rest_is_studio_only(deployed, studio, resource, action):
    await studio_only(ctx=context(PERSONAL_KEY, resource, action), value={})
    mark = STUDIO_REQUEST.set(False)
    try:
        for user in (SIGNED_IN, PERSONAL_KEY):
            with pytest.raises(Auth.exceptions.HTTPException) as raised:
                await studio_only(ctx=context(user, resource, action), value={})
            assert raised.value.status_code == 403
    finally:
        STUDIO_REQUEST.reset(mark)


def test_whatever_has_no_handler_of_its_own_is_studio_only():
    # The Agent Server allows any path with no handler at all.
    handlers = auth_module.auth
    assert handlers._global_handlers == [studio_only]
    assert set(handlers._handlers) == {
        ("threads", "*"),
        ("assistants", "read"),
        ("assistants", "search"),
    }


def test_the_copy_langgraph_loads_shares_the_studio_mark():
    # langgraph.json names auth.py by path; the server imports a second copy of it.
    path = Path(auth_module.__file__)
    spec = importlib.util.spec_from_file_location("apps__server__auth", path)
    assert spec is not None
    assert spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    assert loaded is not auth_module
    assert loaded.STUDIO_REQUEST is STUDIO_REQUEST
