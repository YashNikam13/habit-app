from conftest import sign_up


def test_home_shows_zeus_and_a_sign_up_form(client):
    page = client.get("/").get_data(as_text=True)
    assert "Turn big goals into small daily wins." in page
    assert 'action="/signup"' in page
    assert page.count('class="zeus-figure"') == 4  # hero plus three showcase outfits


def test_signing_up_from_the_home_page_works(client, db):
    response = client.post("/signup", data={"username": "ann", "email": "ann@example.com",
                                            "full_name": "", "password": "password1"},
                           follow_redirects=True)
    assert response.request.path == "/welcome/"
    assert len(db("SELECT * FROM users")) == 1


def test_logged_in_home_shows_your_zeus_and_bolts(client):
    sign_up(client)
    page = client.get("/").get_data(as_text=True)
    assert "Welcome back, ann!" in page
    assert "See today's tasks" in page
    assert 'action="/signup"' not in page
