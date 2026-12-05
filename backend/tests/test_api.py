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
    return verify_res.json()


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_passwordless_otp_registration_login_and_security(test_env):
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

    # Invalid 8-digit numeric registration number rejected
    bad_reg = client.post(
        "/api/auth/register",
        data={
            "name": "Bad Reg",
            "email": "bad@campus.edu",
            "department": "CSE",
            "hostel": "BH1",
            "registration_number": "1234ABCD",
        },
        files={"photo": ("avatar.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert bad_reg.status_code == 400

    # Register account without password -> is_verified = False and hashed OTP stored
    reg_res = client.post(
        "/api/auth/register",
        data={
            "name": "Vivek Student",
            "email": "vivek@campus.edu",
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

    otp_code = sent_otps["vivek@campus.edu"]
    otp_doc = db.email_otps.find_one({"email": "vivek@campus.edu"})
    assert otp_doc is not None
    assert otp_doc["otp_hash"] != otp_code

    # Wrong OTP fails
    wrong_otp = "000000" if otp_code != "000000" else "111111"
    assert (
        client.post(
            "/api/auth/verify-otp",
            json={"email": "vivek@campus.edu", "otp": wrong_otp},
        ).status_code
        == 400
    )

    # Resend OTP is rate-limited within 60s
    assert client.post("/api/auth/resend-otp", json={"email": "vivek@campus.edu"}).status_code == 429

    # Expired OTP fails
    db.email_otps.update_one(
        {"email": "vivek@campus.edu"},
        {
            "$set": {
                "expires_at": datetime.now(timezone.utc) - timedelta(minutes=1),
                "last_sent_at": datetime.now(timezone.utc) - timedelta(seconds=65),
            }
        },
    )
    expired_res = client.post(
        "/api/auth/verify-otp",
        json={"email": "vivek@campus.edu", "otp": otp_code},
    )
    assert expired_res.status_code == 400
    assert "expired" in expired_res.json()["detail"].lower()

    # Resend succeeds after cooldown and sends fresh OTP
    resend_res = client.post("/api/auth/resend-otp", json={"email": "vivek@campus.edu"})
    assert resend_res.status_code == 200
    fresh_otp = sent_otps["vivek@campus.edu"]

    # Verify with fresh OTP marks account verified and issues JWT
    ok_verify = client.post(
        "/api/auth/verify-otp",
        json={"email": "vivek@campus.edu", "otp": fresh_otp},
    )
    assert ok_verify.status_code == 200
    auth_data = ok_verify.json()
    assert auth_data["user"]["is_verified"] is True
    assert auth_data["access_token"]

    # Protected /api/auth/me works with JWT
    me_res = client.get("/api/auth/me", headers=_auth_header(auth_data["access_token"]))
    assert me_res.status_code == 200

    # Passwordless login for unregistered email returns 404
    assert (
        client.post("/api/auth/login", json={"email": "unknown@campus.edu"}).status_code == 404
    )

    # Simulate cooldown passed, then passwordless login sends fresh OTP and returns JWT on verify
    db.email_otps.delete_many({"email": "vivek@campus.edu"})
    login_req = client.post("/api/auth/login", json={"email": "vivek@campus.edu"})
    assert login_req.status_code == 200
    assert "access_token" not in login_req.json()
    login_otp = sent_otps["vivek@campus.edu"]

    login_verify = client.post(
        "/api/auth/verify-otp",
        json={"email": "vivek@campus.edu", "otp": login_otp},
    )
    assert login_verify.status_code == 200
    assert login_verify.json()["access_token"]


def test_full_borrowing_lifecycle(test_env):
    client, _db, sent_otps = test_env

    owner = _register_and_verify(client, sent_otps, "Alice Owner", "alice@campus.edu", "12200001", "GH1", "Physics")
    borrower1 = _register_and_verify(client, sent_otps, "Bob Borrower", "bob@campus.edu", "12200002", "BH2", "Math")
    borrower2 = _register_and_verify(client, sent_otps, "Cara Student", "cara@campus.edu", "12200003", "GH2", "Chemistry")

    # Duplicate email and duplicate registration number rejected
    dup_email = client.post(
        "/api/auth/register",
        data={
            "name": "Alice Two",
            "email": "alice@campus.edu",
            "department": "Physics",
            "hostel": "GH1",
            "registration_number": "12200099",
        },
        files={"photo": ("avatar.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert dup_email.status_code == 409

    dup_reg = client.post(
        "/api/auth/register",
        data={
            "name": "Other User",
            "email": "other@campus.edu",
            "department": "Physics",
            "hostel": "GH1",
            "registration_number": "12200001",
        },
        files={"photo": ("avatar.jpg", b"fake-avatar-bytes", "image/jpeg")},
    )
    assert dup_reg.status_code == 409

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

    # Borrowing dates and overlap checks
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
    assert ret_res.json()["status"] == "returned"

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
