"""Shared set-up for the checks: none of them may reach the model service or use a real key."""

import pytest

import model_client
from fake_api import FakeService


@pytest.fixture(autouse=True)
def no_real_service(monkeypatch):
    """A check that tried to create a real API client fails here instead of sending anything."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)

    def refuse(**options):
        raise AssertionError("a check tried to create a real API client")

    monkeypatch.setattr(model_client.anthropic, "Anthropic", refuse)


@pytest.fixture
def fake_service(monkeypatch, no_real_service):
    """Replace the SDK client with one that records each request and plays back prepared replies."""
    service = FakeService()
    monkeypatch.setattr(model_client.anthropic, "Anthropic", service.make_client)
    return service
