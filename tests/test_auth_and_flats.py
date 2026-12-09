from tests.conftest import auth_headers

FLAT = {
    "project_name": "Test Tower", "builder_name": "Concord", "location": "Gulshan", "latitude": 23.79,
    "longitude": 90.41, "status": "Complete", "handover_year": 2020, "size_sqft": 1800, "bedrooms": 3,
    "bathrooms": 3, "balconies": 2, "floor": 5, "facing": "South", "lift": True, "parking": True,
    "price_bdt": 15_000_000,
}


def test_health_and_docs(client):
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200


def test_register_login_me(client, buyer):
    me = client.get("/api/v1/auth/me", headers=buyer).json()
    assert me["email"] == "buyer@test.com" and me["role"] == "buyer" and "hashed_password" not in me


def test_duplicate_register_is_409(client, buyer):
    r = client.post("/api/v1/auth/register", json={"email": "BUYER@test.com", "password": "BuyerPass123"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "conflict"


def test_login_same_error_for_wrong_email_and_wrong_password(client, buyer):
    a = client.post("/api/v1/auth/login", data={"username": "nobody@test.com", "password": "whatever123"})
    b = client.post("/api/v1/auth/login", data={"username": "buyer@test.com", "password": "wrongpass123"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_bad_and_missing_token_is_401(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not.a.token"}).status_code == 401


def test_expired_token_is_401(client, monkeypatch):
    from app.core import security
    monkeypatch.setattr(security.settings, "access_token_expire_minutes", -1)
    token, _ = security.create_access_token(1)
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_validation_is_422_without_stack_trace(client):
    r = client.post("/api/v1/auth/register", json={"email": "bad", "password": "short"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"
    assert "Traceback" not in r.text


def test_flats_need_login(client):
    assert client.get("/api/v1/flats").status_code == 401


def test_list_filter_sort_paginate(client, buyer):
    r = client.get("/api/v1/flats?location=gulshan&min_size=1500&max_size=2000&sort_by=price_bdt&order=desc&limit=3",
                   headers=buyer).json()
    assert r["total"] > 0 and len(r["items"]) <= 3
    prices = [f["price_bdt"] for f in r["items"]]
    assert prices == sorted(prices, reverse=True)
    assert all(f["location"] == "Gulshan" and 1500 <= f["size_sqft"] <= 2000 for f in r["items"])
    assert "price_per_sqft" in r["items"][0]
    assert client.get("/api/v1/flats?limit=0", headers=buyer).status_code == 422
    assert client.get("/api/v1/flats/meta/locations", headers=buyer).json().count("Gulshan") == 1


def test_get_one_and_404(client, buyer):
    assert client.get("/api/v1/flats/1", headers=buyer).status_code == 200
    r = client.get("/api/v1/flats/999999", headers=buyer)
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_writes_are_admin_only(client, buyer, admin):
    assert client.post("/api/v1/flats", json=FLAT).status_code == 401
    assert client.post("/api/v1/flats", json=FLAT, headers=buyer).status_code == 403
    created = client.post("/api/v1/flats", json=FLAT, headers=admin)
    assert created.status_code == 201
    fid = created.json()["id"]
    assert client.patch(f"/api/v1/flats/{fid}", json={"price_bdt": 16_000_000}, headers=buyer).status_code == 403
    patched = client.patch(f"/api/v1/flats/{fid}", json={"price_bdt": 16_000_000}, headers=admin).json()
    assert patched["price_bdt"] == 16_000_000 and patched["location"] == "Gulshan"
    put = client.put(f"/api/v1/flats/{fid}", json={**FLAT, "location": "Uttara"}, headers=admin).json()
    assert put["location"] == "Uttara"
    assert client.delete(f"/api/v1/flats/{fid}", headers=buyer).status_code == 403
    assert client.delete(f"/api/v1/flats/{fid}", headers=admin).status_code == 204
    assert client.get(f"/api/v1/flats/{fid}", headers=admin).status_code == 404
    assert client.post("/api/v1/flats", json={**FLAT, "bedrooms": 0}, headers=admin).status_code == 422
