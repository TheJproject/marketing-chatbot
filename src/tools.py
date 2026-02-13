# ABOUTME: Agent tool definitions for SQL query execution.
# ABOUTME: Registers the run_sql tool on the agent via decorator.

from pydantic_ai import ModelRetry, RunContext

from src.agent import agent
from src.deps import MarketingDeps
from src.database import execute_query


@agent.tool
def run_sql(ctx: RunContext[MarketingDeps], sql_query: str) -> dict:
    """Execute a read-only SQL query against the marketing_data table.

    Args:
        ctx: Agent run context with database connection.
        sql_query: SQL SELECT query to execute.
    """
    try:
        columns, rows = execute_query(ctx.deps.db_conn, sql_query)
    except Exception as e:
        raise ModelRetry(f"SQL error: {e}") from e
    return {"columns": columns, "rows": rows, "row_count": len(rows)}
