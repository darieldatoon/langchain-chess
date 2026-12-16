from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from langchain_chess_server.app import create_app
from langchain_chess_server.studio import STUDIO_REQUEST, MarkStudioRequests


async def mark(_: Request) -> JSONResponse:
    return JSONResponse({"studio": STUDIO_REQUEST.get()})


async def streamed(_: Request) -> StreamingResponse:
    async def body():
        yield b"first "
        yield str(STUDIO_REQUEST.get()).encode()

    return StreamingResponse(body())


def client() -> TestClient:
    app = Starlette(routes=[Route("/", mark), Route("/stream", streamed)])
    app.add_middleware(MarkStudioRequests)
    return TestClient(app)


def test_studio_requests_are_marked_by_their_auth_scheme():
    with client() as c:
        assert c.get("/", headers={"x-auth-scheme": "langsmith"}).json() == {"studio": True}
        assert c.get("/").json() == {"studio": False}
        assert c.get("/", headers={"x-api-key": "k"}).json() == {"studio": False}
        assert c.get("/", headers={"x-auth-scheme": "other"}).json() == {"studio": False}
        streamed = c.get("/stream", headers={"x-auth-scheme": "langsmith"})
        assert streamed.text == "first True"
    assert STUDIO_REQUEST.get() is False


def test_the_app_wraps_the_agent_server_in_it():
    assert MarkStudioRequests in [m.cls for m in create_app().user_middleware]
