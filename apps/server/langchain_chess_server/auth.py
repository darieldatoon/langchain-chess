"""Who may call the deployment, and which games each caller may touch.

Sign-in: LangSmith issues "Sign in with LangSmith" tokens to any user of any OAuth app, so only
tokens issued to this app for members of this deployment's org get in. API keys never reach
`authenticate`: `allow_langsmith_api_keys` in langgraph.json sends requests without an
`Authorization` header to LangSmith's own key check, and `langgraph dev` lets them through.

Games: a game is a thread, and it belongs to the player who started it (`metadata.owner`, their
LangSmith user id). Players see and change only their own; assistants are theirs to read, and
the rest of the API is not theirs at all. Studio, and `langgraph dev` without sign-in, see
everything. Both LangSmith paths reach the handlers as a `StudioUser`, Studio and API keys
alike, so studio.py marks Studio's requests by their `x-auth-scheme: langsmith` header.
"""

import asyncio
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import cache
from typing import Any

import jwt
from langgraph_sdk import Auth
from langgraph_sdk.auth import is_studio_user

from langchain_chess_server.settings import ServerSettings
from langchain_chess_server.studio import STUDIO_REQUEST

ISSUER = "https://api.smith.langchain.com"
JWKS_URL = f"{ISSUER}/.well-known/jwks.json"

type SigningKey = Callable[[str], Any]
"""The public key that signed a token, looked up by its `kid`."""


@dataclass(frozen=True)
class AccessPolicy:
    """Unset refuses every token: a deployment without the OAuth app takes API keys only."""

    client_id: str | None
    organization_id: str | None


def policy_of(settings: ServerSettings) -> AccessPolicy:
    return AccessPolicy(settings.oauth_client_id, settings.allowed_organization_id)


def refusal(policy: AccessPolicy, claims: Mapping[str, Any]) -> str | None:
    """Why a verified token may not use this deployment, or None when it may."""
    if policy.client_id is None or claims.get("client_id") != policy.client_id:
        return "Sign in through the LangChain Chess app to use this server."
    if policy.organization_id is None or claims.get("organization_id") != policy.organization_id:
        return "This LangSmith account isn't in the organization that runs this server."
    return None


def verified_claims(token: str, signing_key: SigningKey) -> dict[str, Any]:
    # Without `resource` at sign-in the audience is /userinfo only, and such a token fails here.
    return jwt.decode(
        token,
        signing_key(token),
        algorithms=["EdDSA"],
        issuer=ISSUER,
        audience=ISSUER,
        options={"require": ["exp", "iss", "aud", "sub"]},
    )


def user_for(
    authorization: str | None, policy: AccessPolicy, signing_key: SigningKey
) -> Auth.types.MinimalUserDict:
    scheme, _, token = (authorization or "").strip().partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise Auth.exceptions.HTTPException(
            401, "Sign in with LangSmith, or send a LangSmith API key as X-Api-Key."
        )
    try:
        claims = verified_claims(token.strip(), signing_key)
    except jwt.PyJWTError as error:
        raise Auth.exceptions.HTTPException(
            401, "Your LangSmith sign-in is invalid or has expired. Sign in again."
        ) from error
    if reason := refusal(policy, claims):
        raise Auth.exceptions.HTTPException(403, reason)
    return {"identity": claims["sub"]}


@cache
def _policy() -> AccessPolicy:
    return policy_of(ServerSettings())


@cache
def _jwks() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(JWKS_URL)


def _signing_key(token: str) -> Any:
    return _jwks().get_signing_key_from_jwt(token).key


auth = Auth()


@auth.authenticate
async def authenticate(authorization: str | None) -> Auth.types.MinimalUserDict:
    # Off the event loop: settings read `.env`, and PyJWKClient fetches keys synchronously.
    return await asyncio.to_thread(lambda: user_for(authorization, _policy(), _signing_key))


OWNER = "owner"
"""The thread metadata key that names a game's player."""

# Writes the threads handler stamps with the caller as owner. A run on a new thread creates it
# with the run's metadata.
_STAMPED = frozenset({"create", "create_run", "update"})


def keys_checked() -> bool:
    """False under `langgraph dev`, which takes every request without a credential as Studio's."""
    return os.environ.get("LANGGRAPH_AUTH_TYPE") == "langsmith"


def player(user: Any, *, studio: bool, checked: bool) -> str | None:
    """The LangSmith user whose games this caller is limited to; None for one who sees every game.

    A signed-in token names its user in `sub`. An API key arrives as a `StudioUser` whose
    `identity` is LangSmith's sign-in provider id, not that user id: `ls_user_id` is the one
    that matches `sub`. A key with no user (some service keys) is refused.
    """
    if not is_studio_user(user):
        return user.identity
    if studio or not checked:
        return None
    ls_user_id = (
        user.get("ls_user_id") if isinstance(user, Mapping) else getattr(user, "ls_user_id", None)
    )
    if not ls_user_id:
        raise Auth.exceptions.HTTPException(
            403, "This LangSmith API key belongs to no user. Use a personal access token."
        )
    return ls_user_id


def _player(ctx: Auth.types.AuthContext) -> str | None:
    return player(ctx.user, studio=STUDIO_REQUEST.get(), checked=keys_checked())


@auth.on
async def studio_only(ctx: Auth.types.AuthContext, value: Any) -> None:
    """What players don't need: writing assistants, crons and the store."""
    if _player(ctx) is not None:
        raise Auth.exceptions.HTTPException(403, "Only Studio can do this on this server.")


@auth.on.assistants.read
async def read_assistant(ctx: Auth.types.AuthContext, value: Any) -> None:
    _player(ctx)


@auth.on.assistants.search
async def search_assistants(ctx: Auth.types.AuthContext, value: Any) -> None:
    _player(ctx)


@auth.on.threads
async def own_games(ctx: Auth.types.AuthContext, value: Any) -> Auth.types.FilterType | None:
    """A player's games are the threads that name them as owner; a game they start names them.

    Filtered out reads 404, the same as a thread that doesn't exist.
    """
    owner = _player(ctx)
    if owner is None:
        return None
    if ctx.action in _STAMPED:
        # In place: the server keeps its own reference to the dict it passed.
        metadata = value.get("metadata")
        if metadata is None:
            value["metadata"] = metadata = {}
        metadata[OWNER] = owner
    return {OWNER: owner}
