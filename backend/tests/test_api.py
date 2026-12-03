from datetime import date, timedelta
import mongomock
import pytest
from fastapi.testclient import TestClient

from app.database import ensure_indexes, set_database
from app.main import app
from app.routes import auth as auth_route
from app.routes import items as items_route


@pytest.fixture()
def client(monkeypatch):
    mongo_client = mongomock.MongoClient()
    db = mongo_client["borrowbuddy_test"]
    ensure_indexes(db)
    set_database(db)

    async def fake_upload_item_image(_file):
        return ("https://res.cloudinary.com/demo/image/upload/sample.jpg", "borrowbuddy/items/sample")

    async def fake_upload_profile_image(_file):
        return ("https://res.cloudinary.com/demo/image/upload/avatar.jpg", "borrowbuddy/avatars/avatar")

    monkeypatch.setattr(items_route, "upload_item_image", fake_upload_item_image)
    monkeypatch.setattr(items_route, "delete_item_image", lambda _pid: None)
    monkeypatch.setattr(auth_route, "upload_profile_image", fake_upload_profile_image)
    monkeypatch.setattr(auth_route, "delete_item_image", lambda _pid: None)

    with TestClient(app) as test_client:
        yield test_client

    set_database(None)


def _register(
    client: TestClient,
    name: str,
    email: str,
    reg_no: str,
    hostel: str = "BH1",
    department: str = "CS",
):
    res = client.post(
        "/api/auth/register",
        data={
            "name": name,
            "email": email,
            "password": "password123",
            "department": department,
            "hostel": hostel,
            "registration_number": reg_no,
        },
        files={"photo": ("avatar.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert res.status_code == 201, res.text
    return res.json()


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_full_borrowing_lifecycle_and_constraints(client: TestClient):
    # 1. Protected routes reject unauthenticated requests
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/requests/dashboard").status_code == 401

    # Invalid registration number length (not 10 chars) is rejected
    bad_reg = client.post(
        "/api/auth/register",
        data={
            "name": "Bad Reg",
            "email": "bad@campus.edu",
            "password": "password123",
            "department": "CSE",
            "hostel": "BH1",
            "registration_number": "1234ABCD",
        },
        files={"photo": ("avatar.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert bad_reg.status_code == 400

    # 2. Register owner and two borrowers
    owner = _register(client, "Alice Owner", "alice@campus.edu", "12200001", "GH1", "Physics")
    borrower1 = _register(client, "Bob Borrower", "bob@campus.edu", "12200002", "BH2", "Math")
    borrower2 = _register(client, "Cara Student", "cara@campus.edu", "12200003", "GH2", "Chemistry")

    assert owner["user"]["hostel"] == "GH1"
    assert owner["user"]["registration_number"] == "12200001"
    assert owner["user"]["photo_url"]

    # Duplicate email fails
    dup = client.post(
        "/api/auth/register",
        data={
            "name": "Alice Two",
            "email": "alice@campus.edu",
            "password": "password123",
            "department": "Physics",
            "hostel": "GH1",
            "registration_number": "12200099",
        },
        files={"photo": ("avatar.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert dup.status_code == 409

    # Login works with hostel, 8-char registration number, and photo
    login_res = client.post(
        "/api/auth/login",
        data={
            "email": "bob@campus.edu",
            "password": "password123",
            "hostel": "BH3",
            "registration_number": "12200002",
        },
        files={"photo": ("bob.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert login_res.status_code == 200, login_res.text
    assert login_res.json()["user"]["email"] == "bob@campus.edu"
    assert login_res.json()["user"]["hostel"] == "BH3"

    # Login with mismatched registration number fails
    bad_login = client.post(
        "/api/auth/login",
        data={
            "email": "bob@campus.edu",
            "password": "password123",
            "hostel": "BH3",
            "registration_number": "99999999",
        },
    )
    assert bad_login.status_code == 401

    # 3. Owner creates an item
    item_res = client.post(
        "/api/items",
        headers=_auth_header(owner["access_token"]),
        data={
            "name": "Casio fx-991EX Scientific Calculator",
            "description": "Works perfectly, solar powered with slide cover.",
            "category": "Electronics",
            "condition": "Like New",
            "is_available": "true",
        },
        files={"image": ("calc.jpg", b"fake-image-bytes", "image/jpeg")},
    )
    assert item_res.status_code == 201, item_res.text
    item = item_res.json()

    # 4. Explore search & category filter
    search_res = client.get("/api/items", params={"search": "Scientific", "category": "Electronics"})
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1

    # 5. Owner cannot borrow their own item
    today = date.today()
    d1 = (today + timedelta(days=1)).isoformat()
    d2 = (today + timedelta(days=3)).isoformat()
    d3 = (today + timedelta(days=2)).isoformat()
    d4 = (today + timedelta(days=4)).isoformat()

    self_req = client.post(
        "/api/requests",
        headers=_auth_header(owner["access_token"]),
        json={"item_id": item["id"], "start_date": d1, "end_date": d2, "note": "My own item"},
    )
    assert self_req.status_code == 400

    # 6. Two borrowers send overlapping pending requests
    req1 = client.post(
        "/api/requests",
        headers=_auth_header(borrower1["access_token"]),
        json={"item_id": item["id"], "start_date": d1, "end_date": d2, "note": "Need for exam"},
    )
    assert req1.status_code == 201
    req1_id = req1.json()["id"]

    req2 = client.post(
        "/api/requests",
        headers=_auth_header(borrower2["access_token"]),
        json={"item_id": item["id"], "start_date": d3, "end_date": d4, "note": "Need for lab"},
    )
    assert req2.status_code == 201
    req2_id = req2.json()["id"]

    # Non-owner cannot approve req1
    bad_approve = client.patch(
        f"/api/requests/{req1_id}/approve",
        headers=_auth_header(borrower1["access_token"]),
    )
    assert bad_approve.status_code == 403

    # Owner approves req1
    ok_approve = client.patch(
        f"/api/requests/{req1_id}/approve",
        headers=_auth_header(owner["access_token"]),
    )
    assert ok_approve.status_code == 200
    assert ok_approve.json()["status"] == "approved"

    # Approving overlapping req2 must fail with 409 Conflict
    overlap_approve = client.patch(
        f"/api/requests/{req2_id}/approve",
        headers=_auth_header(owner["access_token"]),
    )
    assert overlap_approve.status_code == 409

    # New request during approved range must also fail with 409 Conflict
    overlap_create = client.post(
        "/api/requests",
        headers=_auth_header(borrower2["access_token"]),
        json={"item_id": item["id"], "start_date": d1, "end_date": d2},
    )
    assert overlap_create.status_code == 409

    # 7. Dashboard check for borrower1 shows current_borrowed
    dash_b1 = client.get("/api/requests/dashboard", headers=_auth_header(borrower1["access_token"]))
    assert dash_b1.status_code == 200
    assert len(dash_b1.json()["current_borrowed"]) == 1

    # 8. Owner confirms return
    ret_res = client.patch(
        f"/api/requests/{req1_id}/return",
        headers=_auth_header(owner["access_token"]),
    )
    assert ret_res.status_code == 200
    assert ret_res.json()["status"] == "returned"
    assert ret_res.json()["returned_at"] is not None

    # 9. Borrower submits review for owner, reflected in owner profile
    rev_res = client.post(
        "/api/reviews",
        headers=_auth_header(borrower1["access_token"]),
        json={"request_id": req1_id, "rating": 5, "comment": "Super helpful!"},
    )
    assert rev_res.status_code == 201

    profile_res = client.get(
        f"/api/users/{owner['user']['id']}/profile",
        headers=_auth_header(borrower1["access_token"]),
    )
    assert profile_res.status_code == 200
    profile = profile_res.json()
    assert profile["user"]["rating_avg"] == 5.0
    assert profile["user"]["rating_count"] == 1
    assert profile["user"]["hostel"] == "GH1"
    assert len(profile["reviews"]) == 1
    assert len(profile["transactions"]) == 1


def test_fallback_db_upload_serves_image_bytes(monkeypatch):
    mongo_client = mongomock.MongoClient()
    db = mongo_client["borrowbuddy_upload_test"]
    ensure_indexes(db)
    set_database(db)

    from app.services import cloudinary_service

    monkeypatch.setattr(cloudinary_service, "_has_cloudinary_credentials", lambda: False)

    with TestClient(app) as test_client:
        reg = _register(test_client, "Upload User", "upload@campus.edu", "12200055")
        photo_url = reg["user"]["photo_url"]
        assert photo_url.startswith("/api/uploads/")

        img_res = test_client.get(photo_url)
        assert img_res.status_code == 200
        assert img_res.content == b"fake-avatar-bytes"
        assert img_res.headers["content-type"].startswith("image/jpeg")

    set_database(None)


def test_login_without_reuploading_photo_and_forgot_password(client: TestClient):
    user = _register(client, "Reset User", "reset@campus.edu", "12505012", "BH4", "CSE")

    # Login again WITHOUT sending photo should succeed using existing photo
    login_no_photo = client.post(
        "/api/auth/login",
        data={
            "email": "reset@campus.edu",
            "password": "password123",
            "hostel": "BH4",
            "registration_number": "12505012",
        },
    )
    assert login_no_photo.status_code == 200, login_no_photo.text
    assert login_no_photo.json()["user"]["photo_url"] == user["user"]["photo_url"]

    # Wrong registration number / hostel on forgot-password fails
    bad_verify = client.post(
        "/api/auth/forgot-password",
        json={
            "email": "reset@campus.edu",
            "hostel": "BH1",
            "registration_number": "12505012",
        },
    )
    assert bad_verify.status_code == 400

    # Correct details return a reset_token
    verify_res = client.post(
        "/api/auth/forgot-password",
        json={
            "email": "reset@campus.edu",
            "hostel": "BH4",
            "registration_number": "12505012",
        },
    )
    assert verify_res.status_code == 200, verify_res.text
    reset_token = verify_res.json()["reset_token"]

    # Normal access token cannot be used as reset token
    wrong_tok = client.post(
        "/api/auth/reset-password",
        json={"reset_token": user["access_token"], "new_password": "newpassword123"},
    )
    assert wrong_tok.status_code == 400

    # Valid reset_token updates password
    reset_res = client.post(
        "/api/auth/reset-password",
        json={"reset_token": reset_token, "new_password": "newpassword123"},
    )
    assert reset_res.status_code == 200, reset_res.text

    # Old password fails; new password succeeds
    old_login = client.post(
        "/api/auth/login",
        data={
            "email": "reset@campus.edu",
            "password": "password123",
            "hostel": "BH4",
            "registration_number": "12505012",
        },
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        data={
            "email": "reset@campus.edu",
            "password": "newpassword123",
            "hostel": "BH4",
            "registration_number": "12505012",
        },
    )
    assert new_login.status_code == 200
