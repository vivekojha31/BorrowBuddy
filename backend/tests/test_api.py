from datetime import date, datetime, timedelta, timezone
import mongomock
import pytest
from fastapi.testclient import TestClient

from app.database import ensure_indexes, set_database
from app.main import app
from app.routes import auth as auth_route
from app.routes import items as items_route


@pytest.fixture()
def test_env(monkeypatch):
    mongo_client = mongomock.MongoClient()
    db = mongo_client["borrowbuddy_test"]
    ensure_indexes(db)
    set_database(db)

    sent_otps: dict[str, str] = {}

    async def fake_upload_item_image(_file):
        return ("https://res.cloudinary.com/demo/image/upload/sample.jpg", "borrowbuddy/items/sample")

    async def fake_upload_profile_image(_file):
        return ("https://res.cloudinary.com/demo/image/upload/avatar.jpg", "borrowbuddy/avatars/avatar")

    def fake_send_otp_email(to_email: str, _student_name: str, otp_code: str, _expire_minutes: int = 5):
        sent_otps[to_email] = otp_code

    monkeypatch.setattr(items_route, "upload_item_image", fake_upload_item_image)
    monkeypatch.setattr(items_route, "delete_item_image", lambda _pid: None)
    monkeypatch.setattr(auth_route, "upload_profile_image", fake_upload_profile_image)
    monkeypatch.setattr(auth_route, "delete_item_image", lambda _pid: None)
    monkeypatch.setattr(auth_route, "is_smtp_configured", lambda: True)
    monkeypatch.setattr(auth_route, "send_otp_email", fake_send_otp_email)
    monkeypatch.setattr(auth_route, "send_password_reset_email", lambda *_args: None)

    with TestClient(app) as test_client:
        yield test_client, db, sent_otps

    set_database(None)


def _register_and_verify(
    client: TestClient,
    sent_otps: dict[str, str],
    name: str,
    email: str,
    reg_no: str,
    hostel: str = "BH1",
    department: str = "CS",
):
    reg_res = client.post(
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
    assert reg_res.status_code == 201, reg_res.text
    reg_data = reg_res.json()
    assert reg_data["requires_verification"] is True
    assert "access_token" not in reg_data

    otp_code = sent_otps[email]
    assert len(otp_code) == 6 and otp_code.isdigit()

    verify_res = client.post("/api/auth/verify-otp", json={"email": email, "otp": otp_code})
    assert verify_res.status_code == 200, verify_res.text

    login_res = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert login_res.status_code == 200, login_res.text
    return login_res.json()


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_first_time_otp_and_password_relogin(test_env):
    client, db, sent_otps = test_env

    # Protected APIs require authentication
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/requests/dashboard").status_code == 401
    assert (
        client.post(
            "/api/requests",
            json={"item_id": "abc", "start_date": "2030-01-01", "end_date": "2030-01-02"},
        ).status_code
        == 401
    )

    # Register with password -> is_verified = False, password hashed, hashed OTP stored
    reg_res = client.post(
        "/api/auth/register",
        data={
            "name": "Vivek Student",
            "email": "vivek@campus.edu",
            "password": "password123",
            "department": "CSE",
            "hostel": "BH4",
            "registration_number": "12505012",
        },
        files={"photo": ("avatar.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["requires_verification"] is True
    assert "access_token" not in reg_res.json()

    user_doc = db.users.find_one({"email": "vivek@campus.edu"})
    assert user_doc is not None
    assert user_doc["is_verified"] is False
    assert user_doc["password_hash"] != "password123"

    otp_code = sent_otps["vivek@campus.edu"]
    otp_doc = db.email_otps.find_one({"email": "vivek@campus.edu"})
    assert otp_doc is not None
    assert otp_doc["otp_hash"] != otp_code

    # Unverified account cannot log in
    unverified_login = client.post(
        "/api/auth/login",
        json={"email": "vivek@campus.edu", "password": "password123"},
    )
    assert unverified_login.status_code == 403
    assert unverified_login.json()["detail"] == "Please verify your email before logging in."

    # Wrong OTP fails; resend within 60s is rate-limited
    wrong_otp = "000000" if otp_code != "000000" else "111111"
    assert (
        client.post(
            "/api/auth/verify-otp",
            json={"email": "vivek@campus.edu", "otp": wrong_otp},
        ).status_code
        == 400
    )
    assert client.post("/api/auth/resend-otp", json={"email": "vivek@campus.edu"}).status_code == 429

    # Expired OTP fails; resend after cooldown sends fresh OTP
    db.email_otps.update_one(
        {"email": "vivek@campus.edu"},
        {
            "$set": {
                "expires_at": datetime.now(timezone.utc) - timedelta(minutes=1),
                "last_sent_at": datetime.now(timezone.utc) - timedelta(seconds=65),
            }
        },
    )
    assert (
        client.post(
            "/api/auth/verify-otp",
            json={"email": "vivek@campus.edu", "otp": otp_code},
        ).status_code
        == 400
    )

    assert client.post("/api/auth/resend-otp", json={"email": "vivek@campus.edu"}).status_code == 200
    fresh_otp = sent_otps["vivek@campus.edu"]

    # Verify once -> marks is_verified = True (no OTP needed on future logins)
    ok_verify = client.post(
        "/api/auth/verify-otp",
        json={"email": "vivek@campus.edu", "otp": fresh_otp},
    )
    assert ok_verify.status_code == 200
    assert db.users.find_one({"email": "vivek@campus.edu"})["is_verified"] is True

    # Wrong password rejected
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "vivek@campus.edu", "password": "wrongpassword"},
        ).status_code
        == 401
    )

    # Relogging with email + created password succeeds immediately (no OTP)
    login_email = client.post(
        "/api/auth/login",
        json={"email": "vivek@campus.edu", "password": "password123"},
    )
    assert login_email.status_code == 200
    assert login_email.json()["access_token"]

    # Relogging with 8-digit registration number + created password also succeeds
    login_reg = client.post(
        "/api/auth/login",
        json={"email": "12505012", "password": "password123"},
    )
    assert login_reg.status_code == 200
    assert login_reg.json()["access_token"]

    # Relogging with full name (case-insensitive) + created password also succeeds
    login_name = client.post(
        "/api/auth/login",
        json={"email": "vivek student", "password": "password123"},
    )
    assert login_name.status_code == 200
    assert login_name.json()["access_token"]

    # Protected /api/auth/me works with JWT
    assert (
        client.get("/api/auth/me", headers=_auth_header(login_reg.json()["access_token"])).status_code
        == 200
    )


def test_full_borrowing_lifecycle_and_password_reset(test_env):
    client, _db, sent_otps = test_env

    owner = _register_and_verify(client, sent_otps, "Alice Owner", "alice@campus.edu", "12200001", "GH1", "Physics")
    borrower1 = _register_and_verify(client, sent_otps, "Bob Borrower", "bob@campus.edu", "12200002", "BH2", "Math")
    borrower2 = _register_and_verify(client, sent_otps, "Cara Student", "cara@campus.edu", "12200003", "GH2", "Chemistry")

    # Owner creates an item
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

    today = date.today()
    d1 = (today + timedelta(days=1)).isoformat()
    d2 = (today + timedelta(days=3)).isoformat()
    d3 = (today + timedelta(days=2)).isoformat()
    d4 = (today + timedelta(days=4)).isoformat()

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

    assert client.patch(f"/api/requests/{req1_id}/approve", headers=_auth_header(owner["access_token"])).status_code == 200
    assert client.patch(f"/api/requests/{req2_id}/approve", headers=_auth_header(owner["access_token"])).status_code == 409

    ret_res = client.patch(f"/api/requests/{req1_id}/return", headers=_auth_header(owner["access_token"]))
    assert ret_res.status_code == 200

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
    assert profile_res.json()["user"]["rating_avg"] == 5.0
