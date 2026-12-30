import pytest
from httpx import AsyncClient
from storeapi import security
from storeapi.database import database,like_table

async def create_post(body:str,async_client:AsyncClient,logged_in_token:str)->dict:
    response=await async_client.post(
        "/post",
        json={"body":body},
        headers={"Authorization":f"Bearer {logged_in_token}"}
    )
    return response.json()

async def create_comment(body:str,post_id:int,async_client:AsyncClient,logged_in_token:str)->dict:
    response=await async_client.post(
        "/comment",
        json={"body":body,"post_id":post_id},
        headers={"Authorization":f"Bearer {logged_in_token}"}
    )
    return response.json()

async def like_post(
    post_id:int,async_client:AsyncClient,logged_in_token:str
)->dict:
    response=await async_client.post(
        "/like",
        json={"post_id":post_id},
        headers={"Authorization":f"Bearer {logged_in_token}"}
    )
    return response.json()

@pytest.fixture()
async def created_post(async_client:AsyncClient,logged_in_token:str):
    return await create_post("Test post",async_client,logged_in_token)

@pytest.fixture()
async def created_comment(async_client:AsyncClient,created_post:dict,logged_in_token:str):
    return await create_comment("Test comment",created_post["id"],async_client,logged_in_token)

@pytest.mark.anyio
async def test_create_post(async_client:AsyncClient,confirmed_user:dict,logged_in_token:str):
    body="Test Post"
    response=await async_client.post("/post",json={"body":body},
    headers={"Authorization":f"Bearer {logged_in_token}"})
    
    assert response.status_code==201
    assert {
        "id":1,
        "body":body,
        "user_id":confirmed_user["id"],
        "image_url":None
    }.items()<=response.json().items()

@pytest.mark.anyio
async def test_create_post_expired_token(
    async_client:AsyncClient,
    confirmed_user:dict,
    mocker
):
    mocker.patch("storeapi.security.access_token_expire_minutes",return_value=-1)
    token=security.create_access_token(confirmed_user["email"])
    response=await async_client.post(
        "/post",
        json={"body":"test post"},
        headers={"Authorization":f"Bearer {token}"}
    )
    assert response.status_code==401
    assert "token has expired" in response.json()["detail"]


@pytest.mark.anyio
async def test_create_post_missing_data(async_client:AsyncClient,logged_in_token:str):
    response=await async_client.post("/post",json={},
    headers={"Authorization":f"Bearer {logged_in_token}"})
    assert response.status_code==422

@pytest.mark.anyio
async def test_get_all_posts(async_client:AsyncClient,created_post:dict):
    response=await async_client.get("/post")

    assert response.status_code==200
    # assert response.json()==[{**created_post,"likes":0}]
    assert created_post.items()<=response.json()[0].items()

@pytest.mark.anyio
@pytest.mark.parametrize(
    "sorting, expected_order",
    [
        ("new",[2,1]),
        ("old",[1,2]),
    ]
)
async def test_get_all_posts_sorting(
    async_client:AsyncClient,
    logged_in_token:str,
    sorting:str,
    expected_order:list[int]
):
    await create_post("Test Post 1",async_client,logged_in_token)
    await create_post("Test Post 2",async_client,logged_in_token)
    response=await async_client.get("/post",params={"sorting":sorting})
    assert response.status_code==200

    data=response.json()
    post_ids=[post["id"] for post in data]
    assert post_ids==expected_order


@pytest.mark.anyio
async def test_get_all_posts_sort_likes(
    async_client:AsyncClient,
    logged_in_token:str
):
    await create_post("Test Post 1",async_client,logged_in_token)
    await create_post("Test Post 2",async_client,logged_in_token)
    await like_post(1,async_client,logged_in_token)
    response=await async_client.get("/post",params={"sorting":"most_likes"})
    assert response.status_code==200

    data=response.json()
    expected_order=[1,2]
    post_ids=[post["id"] for post in data]
    assert post_ids==expected_order

@pytest.mark.anyio
async def test_get_all_posts_wrong_sorting(async_client:AsyncClient):
    response=await async_client.get("/post",params={"sorting":"wrong"})
    assert response.status_code==422


#comment

@pytest.mark.anyio
async def test_create_comment(async_client:AsyncClient,
confirmed_user:dict,created_post:dict,logged_in_token:str):
    body="Test comment"
    response=await async_client.post(
        "/comment",
        json={"body":body,"post_id":created_post["id"]},
        headers={"Authorization":f"Bearer {logged_in_token}"}
    )
    assert response.status_code==201
    assert {
        "id":1,
        "body":body,
        "post_id":created_post["id"],
        "user_id":confirmed_user["id"]
    }.items()<=response.json().items()

@pytest.mark.anyio
async def test_get_comments_on_post(
    async_client:AsyncClient,created_post:dict,created_comment:dict
):
    response=await async_client.get(f"/post/{created_post['id']}/comment")
    assert response.status_code==200
    assert response.json()==[created_comment]

@pytest.mark.anyio
async def test_get_comments_on_empty_post(
    async_client:AsyncClient,created_post:dict
):
    response=await async_client.get(f"/post/{created_post['id']}/comment")
    assert response.status_code==200
    assert response.json()==[]


@pytest.mark.anyio
async def test_get_post_with_comments(
    async_client:AsyncClient,created_post:dict,created_comment:dict
):
    response=await async_client.get(f"/post/{created_post['id']}")
    assert response.status_code==200
    expected_post={**created_post,"likes":0,"liked_by_me":False,"username":"tester"}
    assert response.json()=={"post":expected_post,"comments":[created_comment]}

@pytest.mark.anyio
async def test_get_missing_post_with_comments(
    async_client:AsyncClient,created_post:dict,created_comment:dict
):
    response=await async_client.get("/post/2")
    assert response.status_code==404


#like
@pytest.mark.anyio
async def test_like_post(
    async_client:AsyncClient,created_post:dict,logged_in_token:str
):
    response=await async_client.post(
        "/like",
        json={"post_id":created_post["id"]},
        headers={"Authorization":f"Bearer {logged_in_token}"}
    )
    assert response.status_code==201

async def get_post(post_id:int,async_client:AsyncClient,token:str|None=None)->dict:
    headers={"Authorization":f"Bearer {token}"} if token else {}
    response=await async_client.get(f"/post/{post_id}",headers=headers)
    return response.json()["post"]

async def unlike_post(post_id:int,async_client:AsyncClient,token:str):
    return await async_client.delete(
        f"/like/{post_id}",
        headers={"Authorization":f"Bearer {token}"}
    )

@pytest.fixture()
async def second_token(async_client:AsyncClient)->str:
    user={"email":"second@example.net","username":"second","password":"1234"}
    await async_client.post("/register",json=user)
    response=await async_client.post(
        "/token",data={"username":user["email"],"password":user["password"]}
    )
    return response.json()["access_token"]

@pytest.mark.anyio
async def test_liking_twice_counts_once(
    async_client:AsyncClient,created_post:dict,logged_in_token:str
):
    first=await like_post(created_post["id"],async_client,logged_in_token)
    second=await like_post(created_post["id"],async_client,logged_in_token)
    assert first==second
    post=await get_post(created_post["id"],async_client,logged_in_token)
    assert post["likes"]==1

@pytest.mark.anyio
async def test_unlike_removes_only_my_like(
    async_client:AsyncClient,created_post:dict,logged_in_token:str,second_token:str
):
    await like_post(created_post["id"],async_client,logged_in_token)
    await like_post(created_post["id"],async_client,second_token)
    response=await unlike_post(created_post["id"],async_client,logged_in_token)
    assert response.status_code==204

    mine=await get_post(created_post["id"],async_client,logged_in_token)
    theirs=await get_post(created_post["id"],async_client,second_token)
    assert (mine["likes"],mine["liked_by_me"])==(1,False)
    assert (theirs["likes"],theirs["liked_by_me"])==(1,True)

@pytest.mark.anyio
async def test_old_duplicate_likes_count_once_and_unlike_together(
    async_client:AsyncClient,created_post:dict,confirmed_user:dict,logged_in_token:str
):
    row={"post_id":created_post["id"],"user_id":confirmed_user["id"]}
    await database.execute(like_table.insert().values(row))
    await database.execute(like_table.insert().values(row))
    post=await get_post(created_post["id"],async_client,logged_in_token)
    assert (post["likes"],post["liked_by_me"])==(1,True)

    await unlike_post(created_post["id"],async_client,logged_in_token)
    post=await get_post(created_post["id"],async_client,logged_in_token)
    assert (post["likes"],post["liked_by_me"])==(0,False)

@pytest.mark.anyio
@pytest.mark.parametrize("token",[None,"not-a-real-token"])
async def test_guest_can_still_read_the_feed(
    async_client:AsyncClient,created_post:dict,logged_in_token:str,token:str|None
):
    await like_post(created_post["id"],async_client,logged_in_token)
    post=await get_post(created_post["id"],async_client,token)
    assert (post["likes"],post["liked_by_me"])==(1,False)

@pytest.mark.anyio
async def test_unlike_needs_login_and_a_real_post(
    async_client:AsyncClient,created_post:dict,logged_in_token:str
):
    response=await async_client.delete(f"/like/{created_post['id']}")
    assert response.status_code==401
    response=await unlike_post(999,async_client,logged_in_token)
    assert response.status_code==404
