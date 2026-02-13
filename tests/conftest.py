# ABOUTME: Shared test fixtures for the marketing data chatbot test suite.
# ABOUTME: Provides ALLOW_MODEL_REQUESTS guard and test database fixture.

from pathlib import Path

import pydantic_ai.models
import pytest

from src.database import load_csv_to_sqlite

# Prevent accidental LLM calls during testing
pydantic_ai.models.ALLOW_MODEL_REQUESTS = False

_CSV_PATH = Path(__file__).resolve().parent.parent / "marketing_data.csv"


@pytest.fixture
def test_db():
    """Load the real CSV into an in-memory SQLite database for testing."""
    return load_csv_to_sqlite(_CSV_PATH)
