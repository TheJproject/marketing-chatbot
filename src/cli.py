# ABOUTME: Rich console chat loop for the marketing data chatbot.
# ABOUTME: Handles user input, agent invocation with message_history, and formatted output.

import argparse
import asyncio

from pydantic_ai import Agent
from pydantic_ai.messages import (
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    ModelMessage,
    PartDeltaEvent,
    PartStartEvent,
    ThinkingPartDelta,
)
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax

from src.agent import agent, get_default_deps

console = Console()


async def _run_verbose(user_input: str, deps, history: list[ModelMessage]) -> tuple[list[ModelMessage], str]:
    """Run agent showing thinking and tool panels in real-time."""
    thinking_buffer = ""

    async with agent.iter(user_input, deps=deps, message_history=history) as run:
        async for node in run:
            if Agent.is_model_request_node(node):
                async with node.stream(run.ctx) as request_stream:
                    async for event in request_stream:
                        if isinstance(event, PartStartEvent):
                            if hasattr(event.part, "content") and event.part.content:
                                thinking_buffer += event.part.content
                        elif isinstance(event, PartDeltaEvent):
                            if isinstance(event.delta, ThinkingPartDelta) and event.delta.content_delta:
                                thinking_buffer += event.delta.content_delta

                    if thinking_buffer.strip():
                        console.print(Panel(thinking_buffer.strip(), title="Thinking", border_style="yellow"))
                        thinking_buffer = ""

            elif Agent.is_call_tools_node(node):
                async with node.stream(run.ctx) as tool_stream:
                    async for event in tool_stream:
                        if isinstance(event, FunctionToolCallEvent):
                            args_str = str(event.part.args) if event.part.args else "{}"
                            console.print(
                                Panel(
                                    Syntax(args_str, "json", word_wrap=True),
                                    title=f"Tool Call: {event.part.tool_name}",
                                    border_style="magenta",
                                )
                            )
                        elif isinstance(event, FunctionToolResultEvent):
                            content = str(event.result.content) if hasattr(event.result, "content") else str(event)
                            if len(content) > 500:
                                content = content[:500] + "..."
                            tool_name = event.result.tool_name if hasattr(event.result, "tool_name") else "tool"
                            console.print(Panel(content, title=f"Tool Result: {tool_name}", border_style="green"))

    return run.result.all_messages(), run.result.output


def chat_loop(verbose: bool = False) -> None:
    """Run the interactive chat loop with conversation history."""
    deps = get_default_deps()
    history: list[ModelMessage] = []

    console.print(
        Panel(
            "[bold]Marketing Data Chatbot[/bold]\n\n"
            "Ask questions about Danish marketing campaigns (Aug 2020 - Aug 2023).\n"
            "12,012 rows covering revenue, cost, media categories, products, and more.\n\n"
            "Type [bold]quit[/bold] or [bold]exit[/bold] to leave.",
            title="Welcome",
            border_style="blue",
        )
    )

    while True:
        try:
            user_input = console.input("\n[bold green]You:[/bold green] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit"):
            console.print("Goodbye!")
            break

        if verbose:
            all_messages, output = asyncio.run(_run_verbose(user_input, deps, history))
        else:
            with console.status("Thinking..."):
                result = agent.run_sync(user_input, deps=deps, message_history=history)
            all_messages, output = result.all_messages(), result.output

        history = all_messages
        console.print(Panel(Markdown(output), title="Assistant", border_style="cyan"))


def main() -> None:
    """Entry point for the chat CLI."""
    parser = argparse.ArgumentParser(description="Marketing Data Chatbot")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show agent thinking and tool calls")
    args = parser.parse_args()
    chat_loop(verbose=args.verbose)


if __name__ == "__main__":
    main()
