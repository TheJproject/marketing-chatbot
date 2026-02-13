# ABOUTME: PydanticAI agent definition for the marketing data chatbot.
# ABOUTME: Configures the LLM via OpenRouter, system prompt with embedded schema, and imports tools.

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.openrouter import OpenRouterModel
from pydantic_ai.providers.openrouter import OpenRouterProvider

from src.database import get_schema_summary, load_csv_to_sqlite
from src.deps import MarketingDeps

load_dotenv()

# Load data and build schema at import time (12K rows loads in milliseconds)
_CSV_PATH = Path(__file__).resolve().parent.parent / "marketing_data.csv"
_db_conn = load_csv_to_sqlite(_CSV_PATH)
_schema_summary = get_schema_summary(_db_conn)

_provider = OpenRouterProvider(api_key=os.environ.get("OPENROUTER_API_KEY", ""))

model = OpenRouterModel(
    os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4-5"),
    provider=_provider,
)

_SYSTEM_PROMPT = f"""\
You are a marketing data analyst assistant. You answer natural-language questions
about Danish marketing campaign data by generating and executing SQL queries.

{_schema_summary}

IMPORTANT DATA NOTES:
- The data covers August 2020 to August 2023 ONLY. There is NO 2024 data.
  If asked about 2024, explain that the dataset does not cover that period.
- Quarter format is "2023 Q2" (year first, then Q-number).
- Month format is "2020M08" (year then M then zero-padded month).
- Profit = Revenue - Cost (compute as: revenue - cost).
- "Last quarter" refers to 2023 Q2 (the last complete quarter in the dataset).
- All monetary values are in the same currency (unspecified).

QUERY GUIDELINES:
- Use the run_sql tool to execute SQL queries against the marketing_data table.
- Round monetary values to 2 decimal places using ROUND().
- When asked for "top N", use ORDER BY ... DESC LIMIT N.
- For follow-up questions like "same but..." or "now only for...", modify the
  previous query accordingly.
- Always show the SQL query you used in your response.
- Format results clearly using markdown tables when appropriate.
- Make the results easy to read
"""

agent = Agent(
    model,
    deps_type=MarketingDeps,
    retries=2,
    system_prompt=_SYSTEM_PROMPT,
)


def get_default_deps() -> MarketingDeps:
    """Create MarketingDeps with the module-level database connection."""
    return MarketingDeps(db_conn=_db_conn)


# Import tools module to register @agent.tool decorators.
# Must be at the bottom because src.tools imports `agent` from this module.
import src.tools  # noqa: E402, F401
