from streamlit.testing.v1 import AppTest
from frontend.components import api


def test_pagination_over_100_leads(client):
    csv_data = "company_name,industry,email\n"

    for i in range(125):
        csv_data += (
            f"Pagination Company {i},Pagination QA,"
            f"pagination{i}@example.com\n"
        )

    response = client.post(
        "/api/leads/import",
        files={"file": ("pagination.csv", csv_data, "text/csv")}
    )

    assert response.status_code == 200, response.text
    assert response.json()["inserted"] == 125

    ids = []

    for page in range(1, 6):
        response = client.get(
            "/api/leads",
            params={
                "industry": "Pagination QA",
                "page": page,
                "page_size": 25
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 125
        assert len(data["items"]) == 25

        ids.extend(item["lead_id"] for item in data["items"])

    assert len(ids) == len(set(ids)) == 125

    response = client.get(
        "/api/leads",
        params={"search": "pagination0@example.com"}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1

    response = client.get(
        "/api/leads",
        params={
            "industry": "Pagination QA",
            "page": 6,
            "page_size": 25
        }
    )

    assert response.json()["total"] == 125
    assert response.json()["items"] == []


def make_app(monkeypatch):
    records = [
        {
            "lead_id": i,
            "company_name": f"Company {i}",
            "contact_name": f"Contact {i}"
        }
        for i in range(1, 126)
    ]

    def fake_call(method, path, **kwargs):
        params = kwargs["params"]
        search = params.get("search", "").lower()

        matching = [
            item for item in records
            if search in item["company_name"].lower()
        ]

        page = params["page"]
        size = params["page_size"]
        offset = (page - 1) * size

        return {
            "total": len(matching),
            "page": page,
            "page_size": size,
            "items": matching[offset:offset + size]
        }

    monkeypatch.setattr(api, "call", fake_call)

    app = AppTest.from_string("""
from frontend.components.api import lead_picker
import streamlit as st

lead = lead_picker("qa_picker")
st.write(f"Selected ID: {lead['lead_id']}")
""")

    return app, records


def test_frontend_next_and_previous(monkeypatch):
    app, _ = make_app(monkeypatch)
    app.run()

    assert not app.exception
    assert app.button(key="qa_picker_pagination_previous").disabled

    app.button(key="qa_picker_pagination_next").click().run()

    assert not app.exception
    assert app.session_state["qa_picker_pagination_page"] == 2

    app.button(key="qa_picker_pagination_previous").click().run()

    assert not app.exception
    assert app.session_state["qa_picker_pagination_page"] == 1


def test_frontend_search_resets_page(monkeypatch):
    app, _ = make_app(monkeypatch)
    app.run()

    app.button(key="qa_picker_pagination_next").click().run()

    app.text_input(key="qa_picker_search").set_value(
        "Company 125"
    ).run()

    assert not app.exception
    assert app.session_state["qa_picker_pagination_page"] == 1
    assert app.selectbox(key="qa_picker").value == 125
    assert app.button(key="qa_picker_pagination_next").disabled


def test_frontend_page_size_change(monkeypatch):
    app, _ = make_app(monkeypatch)
    app.run()

    app.button(key="qa_picker_pagination_next").click().run()

    app.selectbox(
        key="qa_picker_pagination_size"
    ).set_value(50).run()

    assert not app.exception
    assert app.session_state["qa_picker_pagination_page"] == 1
    assert len(app.selectbox(key="qa_picker").options) == 50


def test_frontend_last_page_correction(monkeypatch):
    app, records = make_app(monkeypatch)
    app.run()

    for _ in range(4):
        app.button(
            key="qa_picker_pagination_next"
        ).click().run()

    assert app.session_state["qa_picker_pagination_page"] == 5
    assert app.button(key="qa_picker_pagination_next").disabled

    del records[100:]
    app.run()

    assert not app.exception
    assert app.session_state["qa_picker_pagination_page"] == 4


def test_frontend_empty_search(monkeypatch):
    app, _ = make_app(monkeypatch)
    app.run()

    app.text_input(key="qa_picker_search").set_value(
        "Nonexistent Company"
    ).run()

    assert not app.exception
    assert app.info
    assert app.button(key="qa_picker_pagination_next").disabled
