import base64

from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import headers

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 50


def encoded(data: bytes) -> str:
    return base64.b64encode(data).decode()


async def test_a_picture_is_public_by_its_token_only(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    made = await client.post(
        "/api/shares", json={"image": encoded(PNG)}, headers=headers(make_init_data)
    )
    assert made.status_code == 201
    path = made.json()["path"]

    # Telegram has no initData: the address itself is the secret.
    got = await client.get(path)
    assert got.status_code == 200
    assert got.headers["content-type"] == "image/png"
    assert got.content == PNG
    assert (await client.get("/api/shares/" + "a" * 43 + ".png")).status_code == 404
    assert (await client.get("/api/shares/..%2F..%2Fetc%2Fpasswd.png")).status_code == 404


async def test_only_a_png_of_a_signed_in_user_is_stored(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    anonymous = await client.post("/api/shares", json={"image": encoded(PNG)})
    assert anonymous.status_code in {401, 403}
    for image in (encoded(b"<html>"), "not base64!!"):
        response = await client.post(
            "/api/shares", json={"image": image}, headers=headers(make_init_data)
        )
        assert response.status_code == 422
