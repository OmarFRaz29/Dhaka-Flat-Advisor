def test_frontend_is_served(client):
    r = client.get("/app/")
    assert r.status_code == 200 and "Dhaka Flat Advisor" in r.text
    js = client.get("/app/app.js")
    assert js.status_code == 200 and "/api/v1" in js.text
    assert client.get("/app/styles.css").status_code == 200


def test_root_redirects_to_ui_and_docs_still_open(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/app/"
    assert client.get("/docs").status_code == 200       # live link ei /docs
