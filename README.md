# Marketing Data CLI Chatbot

A Python CLI chatbot that answers natural-language questions about Danish marketing campaign data using SQL generation via an LLM.

## Setup

**Requirements:** Python 3.13+, [uv](https://docs.astral.sh/uv/)

```bash
# Clone
git clone git@github.com:TheJproject/marketing-chatbot.git
cd marketing-chatbot

# Install dependencies
uv sync

# Configure API key
cp .env.example .env
# Edit .env and add your OpenRouter API key
```

### `.env` configuration

```
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_MODEL=anthropic/claude-sonnet-4-5
```

Any model available on [OpenRouter](https://openrouter.ai/models) works.

## Usage

```bash
# Run the chatbot
uv run python -m src.cli

# Run with verbose mode (shows thinking + tool calls)
uv run python -m src.cli -v
```

### Example questions

1. `Total revenue in 2024?` — correctly reports no 2024 data
2. `Top 5 campaign names by revenue last quarter.`
3. `Revenue and cost trend by month.`
4. `Which media categories had the highest profit in Q2 2023?`
5. `Now only for Product = Product 1` — follow-up modifies the previous query

## Dataset

`marketing_data.csv` — 12,012 rows of Danish marketing campaigns (Aug 2020 – Aug 2023) with columns: Year, Quarter, Month, Week, Date, Country, Media Category, Media Name, Communication, Campaign Category, Product, Campaign Name, Revenue, Cost.

## Tests

```bash
uv run pytest tests/ -v
```

## Linting

```bash
uv run ruff format src/ tests/
uv run ruff check src/ tests/
```
