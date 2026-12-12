"""End-to-end API verification tests for AtlasMind AI."""

import os
import uuid

os.environ.setdefault("QDRANT_PATH", ":memory:")

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_root_and_health(client):
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "AtlasMind AI" in r_root.json()["message"]

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "healthy"

    r_status = client.get("/api/v1/system/status")
    assert r_status.status_code == 200
    body = r_status.json()
    assert body["status"] == "online"
    assert len(body["engines"]) >= 7


def test_auth_register_login_and_me(client, monkeypatch):
    suffix = uuid.uuid4().hex[:8]
    username = f"testuser_{suffix}"
    email = f"{username}@example.com"
    password = "StrongDemoPassword123!"

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": email,
            "password": password,
            "role": "Researcher",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["username"] == username

    login = client.post(
        "/api/v1/auth/login",
        data={"username": username, "password": password},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert token

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email

    login_by_email = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login_by_email.status_code == 200
    assert login_by_email.json()["access_token"]

    # Forgot email hint
    hint_resp = client.post("/api/v1/auth/forgot-email", json={"username": username})
    assert hint_resp.status_code == 200
    assert hint_resp.json()["masked_email"] is not None

    # Email-only password reset flow (capture code via monkeypatched email sender)
    captured = {}

    def _fake_send_reset_email(to_email, uname, code):
        captured["email"] = to_email
        captured["code"] = code
        return True

    monkeypatch.setattr("app.routers.auth_router.send_reset_email", _fake_send_reset_email)
    fp_resp = client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert fp_resp.status_code == 200
    assert captured["email"] == email

    new_pw = "UpdatedPass456!"
    rp_resp = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": captured["code"], "new_password": new_pw},
    )
    assert rp_resp.status_code == 200

    relogin = client.post("/api/v1/auth/login", data={"username": email, "password": new_pw})
    assert relogin.status_code == 200
    new_token = relogin.json()["access_token"]

    # Update profile username & password
    updated_user = f"upd_{suffix}"
    prof_resp = client.put(
        "/api/v1/auth/profile",
        json={
            "new_username": updated_user,
            "current_password": new_pw,
            "new_password": "FinalPass789!",
        },
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert prof_resp.status_code == 200
    assert prof_resp.json()["user"]["username"] == updated_user

    final_login = client.post(
        "/api/v1/auth/login",
        data={"username": updated_user, "password": "FinalPass789!"},
    )
    assert final_login.status_code == 200

    # Passwordless Email OTP login
    otp_captured = {}

    def _fake_send_otp(to_email, uname, code, purpose="Sign In"):
        otp_captured["email"] = to_email
        otp_captured["code"] = code
        otp_captured["purpose"] = purpose
        return True

    monkeypatch.setattr("app.routers.auth_router.send_otp_email", _fake_send_otp)
    send_otp_resp = client.post("/api/v1/auth/send-login-otp", json={"identifier": email})
    assert send_otp_resp.status_code == 200
    assert otp_captured["email"] == email

    verify_otp_resp = client.post(
        "/api/v1/auth/login-otp",
        json={"identifier": email, "code": otp_captured["code"]},
    )
    assert verify_otp_resp.status_code == 200
    assert verify_otp_resp.json()["access_token"]

    # OTP-verified email replacement
    new_email = f"new_{suffix}@example.com"
    req_email_otp = client.post(
        "/api/v1/auth/request-email-reset-otp",
        json={"username": updated_user, "password": "FinalPass789!", "new_email": new_email},
    )
    assert req_email_otp.status_code == 200
    assert otp_captured["email"] == new_email

    conf_email_otp = client.post(
        "/api/v1/auth/confirm-email-reset-otp",
        json={"username": updated_user, "new_email": new_email, "code": otp_captured["code"]},
    )
    assert conf_email_otp.status_code == 200
    new_jwt = conf_email_otp.json()["access_token"]

    me_after = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_jwt}"})
    assert me_after.status_code == 200
    assert me_after.json()["email"] == new_email


def test_knowledge_graph_extraction(client):
    resp = client.post(
        "/api/v1/knowledge/extract",
        json={"text": "Apple was founded by Steve Jobs in Cupertino, California."},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert len(data["entities"]) >= 2
    assert isinstance(data["relations"], list)


def test_prediction_forecast_and_anomalies(client):
    series = [
        {"ds": f"2026-01-{day:02d}", "y": 100.0 + day * 1.5}
        for day in range(1, 21)
    ]
    f_resp = client.post(
        "/api/v1/prediction/forecast",
        json={"time_series_data": series, "periods": 7},
    )
    assert f_resp.status_code == 200
    f_data = f_resp.json()
    assert f_data["status"] == "success"
    assert len(f_data["forecast"]) == 7

    a_resp = client.post(
        "/api/v1/prediction/anomalies",
        json={"data": [10.0, 10.2, 9.9, 10.1, 95.0, 10.0, 9.8, 10.3]},
    )
    assert a_resp.status_code == 200
    a_data = a_resp.json()
    assert a_data["status"] == "success"
    assert any(item["value"] == 95.0 for item in a_data["anomalies"])


def test_decision_reasoning_memory_and_agents(client):
    d_resp = client.post(
        "/api/v1/decision/recommend",
        json={"state": {"cpu": 92, "memory": 86, "latency_ms": 180, "error_rate": 2.5}},
    )
    assert d_resp.status_code == 200
    d_data = d_resp.json()
    assert d_data["status"] == "success"
    assert d_data["priority"] == "CRITICAL"

    r_resp = client.post(
        "/api/v1/reasoning/reason",
        json={"query": "Why did latency spike?", "evidence": ["CPU reached 92%"]},
    )
    assert r_resp.status_code == 200
    assert r_resp.json()["status"] == "success"

    uid = f"u_{uuid.uuid4().hex[:6]}"
    m_store = client.post(
        "/api/v1/memory/store",
        json={"user_id": uid, "content": "AtlasMind uses Qdrant for vector memory."},
    )
    assert m_store.status_code == 200
    assert m_store.json()["status"] == "success"

    m_ret = client.post(
        "/api/v1/memory/retrieve",
        json={"user_id": uid, "query": "What does AtlasMind use for vector memory?"},
    )
    assert m_ret.status_code == 200
    assert len(m_ret.json()["memories"]) >= 1

    ag_resp = client.post(
        "/api/v1/agents/orchestrate",
        json={"prompt": "Evaluate Qdrant deployment health in Mumbai."},
    )
    assert ag_resp.status_code == 200
    assert ag_resp.json()["status"] == "success"


def test_vision_and_language_rag(client):
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(10, 20, 30)).save(buf, format="PNG")
    buf.seek(0)
    v_resp = client.post(
        "/api/v1/vision/detect",
        files={"file": ("sample.png", buf.getvalue(), "image/png")},
    )
    assert v_resp.status_code == 200
    assert v_resp.json()["status"] == "success"

    doc_text = (
        "AtlasMind AI integrates YOLOv8 for vision, Qdrant for vector memory, "
        "spaCy for knowledge graphs, and Prophet for time-series forecasting."
    )
    up_resp = client.post(
        "/api/v1/language/upload_document",
        files={"file": ("overview.txt", doc_text.encode("utf-8"), "text/plain")},
    )
    assert up_resp.status_code == 200
    assert up_resp.json()["status"] == "success"

    chat_resp = client.post(
        "/api/v1/language/chat",
        json={"query": "What does AtlasMind AI use for vector memory?"},
    )
    assert chat_resp.status_code == 200
    assert "answer" in chat_resp.json()
    assert "Qdrant" in chat_resp.json()["context"]
