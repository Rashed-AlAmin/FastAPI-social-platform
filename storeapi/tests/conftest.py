import os
from typing import AsyncGenerator
import pytest
#from fastapi.testclient import TestClient
from httpx import AsyncClient,ASGITransport

os.environ["ENV_STATE"]="test"

from storeapi.database import database,user_table #noqa:E402
from storeapi.main import app  #noqa:E402

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

# @pytest.fixture()
# def client()->Generator:
#     yield TestClient(app)

@pytest.fixture(autouse=True)
async def db()->AsyncGenerator:
    await database.connect()
    if os.environ.get("ENV_STATE") == "test":
        await database.execute("DELETE FROM likes")
        await database.execute("DELETE FROM comments")
        await database.execute("DELETE FROM posts")
        await database.execute("DELETE FROM users")
    yield database
    await database.disconnect()

@pytest.fixture()
async def async_client()->AsyncGenerator:
    async with AsyncClient(transport=ASGITransport(app=app),
    base_url="http://test") as ac:
        yield ac

@pytest.fixture()
async def registered_user(async_client:AsyncClient)->dict:
    user_details={"email":"test@example.net","username":"tester","password":"1234"}
    await async_client.post("/register",json=user_details)
    query=user_table.select().where(user_table.c.email==user_details["email"])
    user=await database.fetch_one(query)
    user_details["id"]=user.id
    return user_details

@pytest.fixture()
async def confirmed_user(registered_user:dict)->dict:
    query=(
        user_table.update()
        .where(user_table.c.email==registered_user["email"])
        .values(confirmed=True)
    )
    await database.execute(query)
    return registered_user

@pytest.fixture()
async def logged_in_token(async_client:AsyncClient,confirmed_user:dict)->str:
    login_form={"username":confirmed_user["email"],"password":confirmed_user["password"]}
    response=await async_client.post("/token",data=login_form)
    return response.json()["access_token"]

