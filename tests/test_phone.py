import phone


def test_phone_page_shows_a_qr_code_for_the_public_address(client):
    response = client.get("/phone", base_url="https://habits.example.org")
    page = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "<svg" in page
    assert "https://habits.example.org/" in page
    assert "running on this computer" not in page


def test_local_app_uses_the_wifi_address_and_explains_the_steps(client, monkeypatch):
    monkeypatch.setattr(phone, "lan_ip", lambda: "192.168.1.20")
    page = client.get("/phone", base_url="http://127.0.0.1:5000").get_data(as_text=True)
    assert "http://192.168.1.20:5000/" in page
    assert "<svg" in page
    assert "--host 0.0.0.0" in page


def test_local_app_without_a_network_says_so(client, monkeypatch):
    monkeypatch.setattr(phone, "lan_ip", lambda: None)
    page = client.get("/phone", base_url="http://localhost:5000").get_data(as_text=True)
    assert "QR code for" not in page
    assert "doesn't seem to be on a network" in page


def test_every_page_links_to_the_phone_page(client):
    assert 'href="/phone"' in client.get("/").get_data(as_text=True)
