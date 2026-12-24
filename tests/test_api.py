def test_register_and_login(client):
    r = client.post("/api/auth/register", json={
        "username": "alice", "email": "alice@example.com", "password": "password123"
    })
    assert r.status_code == 201
    assert "access_token" in r.json

def test_duplicate_registration(client):
    payload = {"username":"alice","email":"alice@example.com","password":"password123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409

def test_login_rejects_wrong_password(client):
    client.post("/api/auth/register", json={
        "username":"bob","email":"bob@example.com","password":"password123"
    })
    r = client.post("/api/auth/login", json={
        "email":"bob@example.com","password":"wrong-password"
    })
    assert r.status_code == 401

def test_tasks_require_token(client):
    assert client.get("/api/tasks").status_code == 401

def test_create_and_list_task(client, auth_headers):
    r = client.post("/api/tasks", headers=auth_headers,
                    json={"title":"Prepare report","description":"Draft"})
    assert r.status_code == 201
    tasks = client.get("/api/tasks", headers=auth_headers)
    assert tasks.status_code == 200
    assert tasks.json[0]["title"] == "Prepare report"

def test_update_task_status(client, auth_headers):
    created = client.post("/api/tasks", headers=auth_headers, json={"title":"Move me"})
    task_id = created.json["id"]
    updated = client.put(f"/api/tasks/{task_id}", headers=auth_headers,
                         json={"status":"done"})
    assert updated.status_code == 200
    assert updated.json["status"] == "done"

def test_invalid_status_rejected(client, auth_headers):
    created = client.post("/api/tasks", headers=auth_headers, json={"title":"Task"})
    r = client.put(f"/api/tasks/{created.json['id']}", headers=auth_headers,
                   json={"status":"unknown"})
    assert r.status_code == 400

def test_admin_route_forbidden_for_regular_user(client, auth_headers):
    assert client.get("/api/admin/users", headers=auth_headers).status_code == 403
