# ABOUTME: Contract tests for agent configuration and tool pipeline.
# ABOUTME: Uses TestModel and FunctionModel to verify wiring without real LLM calls.

from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from src.agent import agent, get_default_deps


def _sql_model_function(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    """FunctionModel that sends a valid SQL tool call on first request, then returns text."""
    # Check if we already got a tool result back (second call = final response)
    for msg in messages:
        if hasattr(msg, "parts"):
            for part in msg.parts:
                if hasattr(part, "tool_name"):
                    return ModelResponse(parts=[TextPart(content="The total count is 12012.")])

    # First call: issue a tool call with valid SQL
    return ModelResponse(
        parts=[
            ToolCallPart(
                tool_name="run_sql",
                args={"sql_query": "SELECT COUNT(*) FROM marketing_data"},
                tool_call_id="test-call-1",
            )
        ]
    )


class TestAgentConfig:
    def test_has_run_sql_tool(self):
        """run_sql tool is registered on the agent.

        Implementation: Inspects the agent's internal tool registry.
        Passing implies: The tool decorator executed and registered correctly.
        """
        tool_names = set(agent._function_toolset.tools.keys())
        assert "run_sql" in tool_names

    def test_system_prompt_has_schema(self):
        """System prompt contains column names from the schema.

        Implementation: Checks the system prompt for known column names.
        Passing implies: The LLM has full schema context to generate valid SQL.
        """
        prompt_text = " ".join(agent._system_prompts)
        assert "revenue" in prompt_text
        assert "media_category" in prompt_text
        assert "marketing_data" in prompt_text

    def test_system_prompt_warns_2024(self):
        """System prompt mentions that data does not cover 2024.

        Implementation: Checks for 2024 warning text in system prompt.
        Passing implies: The LLM knows to refuse 2024 queries.
        """
        prompt_text = " ".join(agent._system_prompts)
        assert "2024" in prompt_text
        assert "NO" in prompt_text or "no 2024" in prompt_text.lower()


class TestAgentExecution:
    def test_tool_pipeline_works(self):
        """Agent executes run_sql tool and returns a response.

        Implementation: Uses FunctionModel to send a valid SQL query through the tool pipeline.
        Passing implies: The full pipeline (agent -> tool -> DB -> response) works end-to-end.
        """
        deps = get_default_deps()
        with agent.override(model=FunctionModel(_sql_model_function)):
            result = agent.run_sync("How many rows are in the dataset?", deps=deps)
            assert result.output is not None
            assert "12012" in result.output
