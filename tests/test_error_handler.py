import aiohttp
import pytest
from aiohttp import web
from aiohttp.pytest_plugin import AiohttpClient

from toadr3 import ToadrError, get_events
from toadr3._internal.query_handler import default_error_handler


async def test_default_error_handler_html_body(aiohttp_client: AiohttpClient) -> None:
    async def handler(_: web.Request) -> web.Response:
        return web.Response(
            text="<html><body>Forbidden</body></html>",
            status=403,
            content_type="text/html",
        )

    app = web.Application()
    app.router.add_get("/events", handler)
    client = await aiohttp_client(app)

    async with client.get("/events") as response:
        with pytest.raises(ToadrError) as excinfo:
            await default_error_handler(response, "Unexpected error status!")

    error = excinfo.value
    assert error.status_code == 403
    assert error.message == (
        "Unexpected error status! Unexpected response body (text/html)"
        " 403 - <html><body>Forbidden</body></html>"
    )
    assert error.json_response == b"<html><body>Forbidden</body></html>"


async def test_default_error_handler_json_body_with_wrong_content_type(
    aiohttp_client: AiohttpClient,
) -> None:
    async def handler(_: web.Request) -> web.Response:
        return web.Response(
            text='{"title": "Bad Gateway", "status": 403, "detail": "nope"}',
            status=403,
            content_type="text/html",
        )

    app = web.Application()
    app.router.add_get("/events", handler)
    client = await aiohttp_client(app)

    async with client.get("/events") as response:
        with pytest.raises(ToadrError) as excinfo:
            await default_error_handler(response)

    error = excinfo.value
    assert error.status_code == 403
    assert error.message == "Bad Gateway 403 - nope"
    assert error.json_response == {"title": "Bad Gateway", "status": 403, "detail": "nope"}


async def test_default_error_handler_invalid_json_body(aiohttp_client: AiohttpClient) -> None:
    async def handler(_: web.Request) -> web.Response:
        return web.Response(text="not json", status=500, content_type="application/json")

    app = web.Application()
    app.router.add_get("/events", handler)
    client = await aiohttp_client(app)

    async with client.get("/events") as response:
        with pytest.raises(ToadrError) as excinfo:
            await default_error_handler(response)

    error = excinfo.value
    assert error.status_code == 500
    assert error.message == "Unexpected response body (application/json) 500 - not json"
    assert error.json_response == b"not json"


async def test_get_events_html_error_response(aiohttp_client: AiohttpClient) -> None:
    async def handler(_: web.Request) -> web.Response:
        return web.Response(
            text="<html><body>Forbidden</body></html>",
            status=403,
            content_type="text/html",
        )

    app = web.Application()
    app.router.add_get("/events", handler)
    client = await aiohttp_client(app)

    async with aiohttp.ClientSession() as session:
        with pytest.raises(ToadrError, match="403 - <html><body>Forbidden</body></html>"):
            _ = await get_events(session, str(client.make_url("")).rstrip("/"), None)
