"""The same personal assistant, built on the Claude Agent SDK (Agents Part 2).

agent.py runs the loop by hand. runner.py uses the Tool Runner. This file uses
the Claude Agent SDK, which runs the loop for us and also brings its own
built-in tools, which we switch off below.

Harness jobs:
- The SDK does these for us: keep the conversation, call the model, run the
  tools, and decide when to stop (through max_turns).
- We still do these: define our tools and their error messages (turning errors
  into results), choose which tools may run, and print the tool calls and answer.
"""

import asyncio
import json
import sys

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKError,
    ResultMessage,
    ToolUseBlock,
    create_sdk_mcp_server,
    query,
    tool,
)
from dotenv import load_dotenv

import toolbox
from agent import MAX_STEPS, MODEL, SYSTEM, TEST_QUESTIONS

# Read the .env file so the API key is available to the SDK.
load_dotenv()


def ok(data):
    """Wrap a good result in the shape the SDK expects for a tool's reply."""
    return {"content": [{"type": "text", "text": json.dumps(data)}]}


def error(e):
    """Wrap an error as a tool reply, with is_error set, so the model can explain it."""
    return {"content": [{"type": "text", "text": f"Error: {e}"}], "is_error": True}


# Each tool below is an async function. @tool gives it a name, a description and its inputs.
@tool(
    "get_weather",
    "Get live weather for a city: the current temperature and sky, and the forecast for each of the next 7 days. Use this whenever I ask about the weather. The city is a name only, like Atlanta or Hyderabad.",
    {"city": str},
)
async def get_weather(args):
    try:
        return ok(toolbox.get_weather(args["city"]))
    except (LookupError, ConnectionError) as e:
        return error(e)


@tool(
    "get_my_trips",
    "Get my upcoming trips: the city, the leave and return dates, and why I am going. Call this first when I mention a trip without saying the city or the dates.",
    {},
)
async def get_my_trips(args):
    return ok(toolbox.get_my_trips())


@tool(
    "add_reminder",
    "Save a reminder for a day. This changes my reminders, so use it only when I ask for one. The date must be in YYYY-MM-DD format, from today up to 30 days ahead. The tool fails if the date is in the past.",
    {"text": str, "date": str},
)
async def add_reminder(args):
    try:
        return ok(toolbox.add_reminder(args["text"], args["date"]))
    except ValueError as e:
        return error(e)


# Put our three tools into one in-process server, named "toolbox".
toolbox_server = create_sdk_mcp_server(
    name="toolbox",
    tools=[get_weather, get_my_trips, add_reminder],
)

options = ClaudeAgentOptions(
    # Harness: which model answers.
    model=MODEL,
    # Harness: the instructions from agent.py, with today's date.
    system_prompt=SYSTEM,
    # Permission: turn off Claude Code's built-in tools (file access, shell and so on).
    # Only our toolbox tools are left.
    tools=[],
    # Harness: register our toolbox server, which holds the tools.
    mcp_servers={"toolbox": toolbox_server},
    # Permission: these three tools run without asking. The names are "mcp__<server>__<tool>".
    allowed_tools=[
        "mcp__toolbox__get_weather",
        "mcp__toolbox__get_my_trips",
        "mcp__toolbox__add_reminder",
    ],
    # Harness job: decide when to stop. The SDK stops after this many turns.
    max_turns=MAX_STEPS,
)


async def ask(question):
    """Answer one question with the Claude Agent SDK."""
    answer = None
    try:
        # query() runs the loop: it calls the model, runs the tools and sends results back.
        async for message in query(prompt=question, options=options):
            # Harness: show each tool the model asked for.
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, ToolUseBlock):
                        print(f"  -> {block.name}({json.dumps(block.input)})")
            # The final message holds the answer in .result.
            if isinstance(message, ResultMessage):
                answer = message.result
    except ClaudeSDKError:
        # The SDK raises this when it can't finish, for example when max_turns is reached.
        return f"Sorry, I couldn't finish that within {MAX_STEPS} steps."

    if answer is None:
        return f"Sorry, I couldn't finish that within {MAX_STEPS} steps."
    return answer


async def main():
    # Read the command line: either one question, or --test for all of TEST_QUESTIONS.
    args = sys.argv[1:]
    if args == ["--test"]:
        questions = TEST_QUESTIONS
    elif len(args) == 1 and not args[0].startswith("--"):
        questions = [args[0]]
    else:
        print('Usage: python agent_sdk.py "a question"  or  python agent_sdk.py --test')
        sys.exit(1)

    for question in questions:
        print(f"You: {question}")
        answer = await ask(question)
        print(f"Assistant: {answer}")
        print()


if __name__ == "__main__":
    asyncio.run(main())
