import pytest

from unsaid.service import ServiceError
from unsaid.web import create_app


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr("unsaid.web.has_api_key", lambda: False)
    application = create_app()
    application.config.update(TESTING=True)
    return application


def _form(**overrides: str) -> dict[str, str]:
    data = {
        "scenario": "decline",
        "relationship": "colleague",
        "tone": "gentle",
        "draft": "",
        "intent": "Decline Friday drinks; need to pick up my kid.",
    }
    data.update(overrides)
    return data


def test_index_shows_form_and_key_notice(app) -> None:
    html = app.test_client().get("/").get_data(as_text=True)

    assert "No Gemini API key detected" in html
    assert 'name="api_key"' in html
    assert 'name="draft"' in html
    assert 'data-custom-for="tone" hidden' in html
    assert "<option value=\"other\"" in html


def test_key_field_is_hidden_when_key_is_configured(app, monkeypatch) -> None:
    monkeypatch.setattr("unsaid.web.has_api_key", lambda: True)
    html = app.test_client().get("/").get_data(as_text=True)

    assert 'name="api_key"' not in html
    assert "No Gemini API key detected" not in html


def test_configured_key_ignores_a_posted_key(app, monkeypatch) -> None:
    monkeypatch.setattr("unsaid.web.has_api_key", lambda: True)
    seen: dict = {}

    def fake_rewrite(request, *, api_key=None, **kwargs):
        seen["key"] = api_key
        return "Done."

    monkeypatch.setattr("unsaid.web.rewrite", fake_rewrite)
    html = app.test_client().post(
        "/rewrite", data=_form(api_key="secret-abc-123")
    ).get_data(as_text=True)

    assert seen["key"] is None
    assert "secret-abc-123" not in html


def test_missing_key_is_rejected_before_calling_gemini(app, monkeypatch) -> None:
    def unexpected(*args: object, **kwargs: object) -> None:
        raise AssertionError("Gemini must not be called without a key")

    monkeypatch.setattr("unsaid.web.rewrite", unexpected)
    response = app.test_client().post("/rewrite", data=_form())

    assert response.status_code == 400
    assert "No Gemini API key found" in response.get_data(as_text=True)


def test_key_from_form_is_used_and_not_echoed(app, monkeypatch) -> None:
    seen: dict = {}

    def fake_rewrite(request, *, api_key=None, **kwargs):
        seen["key"] = api_key
        seen["request"] = request
        return "  Thanks for asking, but I cannot make it Friday.  "

    monkeypatch.setattr("unsaid.web.rewrite", fake_rewrite)
    html = app.test_client().post(
        "/rewrite", data=_form(api_key="secret-test-key")
    )

    assert html.status_code == 200
    assert seen["key"] == "secret-test-key"
    assert seen["request"].scenario.value == "decline"
    assert seen["request"].intent == _form()["intent"]
    assert "Thanks for asking, but I cannot make it Friday." in html.get_data(
        as_text=True
    )
    assert "secret-test-key" not in html.get_data(as_text=True)
    assert "No Gemini API key detected" not in html.get_data(as_text=True)


def test_configured_key_is_used_when_form_is_blank(app, monkeypatch) -> None:
    monkeypatch.setattr("unsaid.web.has_api_key", lambda: True)
    seen: dict = {}

    def fake_rewrite(request, *, api_key=None, **kwargs):
        seen["key"] = api_key
        return "Done."

    monkeypatch.setattr("unsaid.web.rewrite", fake_rewrite)
    html = app.test_client().post("/rewrite", data=_form()).get_data(as_text=True)

    assert seen["key"] is None
    assert "Done." in html
    assert "No Gemini API key detected" not in html


def test_custom_other_values_are_used_and_preserved(app, monkeypatch) -> None:
    seen: dict = {}

    def fake_rewrite(request, *, api_key=None, **kwargs):
        seen["request"] = request
        return "Done."

    monkeypatch.setattr("unsaid.web.rewrite", fake_rewrite)
    html = app.test_client().post(
        "/rewrite",
        data=_form(
            scenario="other",
            scenario_other="asking my landlord",
            relationship="other",
            relationship_other="landlord",
            tone="other",
            tone_other="warm but firm",
            api_key="secret-abc-123",
        ),
    ).get_data(as_text=True)

    request = seen["request"]
    assert request.scenario_label == "asking my landlord"
    assert request.relationship_label == "landlord"
    assert request.tone_label == "warm but firm"
    assert 'data-custom-for="scenario" hidden' not in html
    assert 'value="asking my landlord"' in html
    assert "secret-abc-123" not in html


def test_other_without_description_uses_the_plain_value(app, monkeypatch) -> None:
    seen: dict = {}

    def fake_rewrite(request, *, api_key=None, **kwargs):
        seen["request"] = request
        return "Done."

    monkeypatch.setattr("unsaid.web.rewrite", fake_rewrite)
    response = app.test_client().post(
        "/rewrite",
        data=_form(scenario="other", scenario_other="  ", api_key="secret-abc-123"),
    )

    assert response.status_code == 200
    assert seen["request"].scenario_label == "other"


def test_empty_message_shows_validation_error(app) -> None:
    response = app.test_client().post(
        "/rewrite", data=_form(draft="   ", intent=" ", api_key="secret-abc-123")
    )

    assert response.status_code == 400
    assert "Provide a draft, an intent, or both" in response.get_data(as_text=True)
    assert "secret-abc-123" not in response.get_data(as_text=True)


def test_invalid_choice_shows_error(app) -> None:
    response = app.test_client().post(
        "/rewrite", data=_form(scenario="bogus", api_key="secret-abc-123")
    )

    assert response.status_code == 400
    assert "valid scenario" in response.get_data(as_text=True)


def test_service_error_is_displayed(app, monkeypatch) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        raise ServiceError("Gemini returned no message. Try again.")

    monkeypatch.setattr("unsaid.web.rewrite", fail)
    response = app.test_client().post(
        "/rewrite", data=_form(api_key="secret-abc-123")
    )

    assert response.status_code == 502
    assert "Gemini returned no message" in response.get_data(as_text=True)
