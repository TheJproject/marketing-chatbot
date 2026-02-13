# ABOUTME: Dependency container for the marketing data agent.
# ABOUTME: Holds the sqlite3 Connection injected into agent tools via RunContext.

import sqlite3

from pydantic import BaseModel, ConfigDict


class MarketingDeps(BaseModel):
    """Dependencies injected into agent tools via RunContext."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    db_conn: sqlite3.Connection
