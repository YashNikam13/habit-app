from conftest import sign_up


def seed(app, *args):
    result = app.test_cli_runner().invoke(
        args=["seed-demo", "--username", "alex", "--password", "demo-pass-123", *args])
    assert result.exit_code == 0, result.output
    return result.output


def test_seed_demo_creates_a_full_account(app, client):
    assert "Demo account 'alex' is ready" in seed(app)
    client.post("/login", data={"username": "alex", "password": "demo-pass-123"})
    for page, text in [("/today/", "Up next"), ("/goals/", "Run a half marathon"),
                       ("/stats/", "Zeus noticed"), ("/zeus/", "Wearing")]:
        assert text in client.get(page).get_data(as_text=True)


def test_seed_demo_only_replaces_the_demo_account(app, client, db):
    sign_up(client)
    seed(app)
    seed(app)  # running it again replaces the demo account instead of failing
    names = [row["username"] for row in db("SELECT username FROM users ORDER BY id")]
    assert names == ["ann", "alex"]


def test_seed_demo_needs_a_proper_password(app):
    result = app.test_cli_runner().invoke(
        args=["seed-demo", "--username", "alex", "--password", "short"])
    assert result.exit_code != 0
