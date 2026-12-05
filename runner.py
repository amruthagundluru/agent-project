"""The same personal assistant, built on the SDK's Tool Runner (Agents Part 2).

Compare with agent.py, which runs the loop by hand. Here the runner does most of
the harness work for us.

Harness jobs:
- The runner does these for us: keep the conversation, call the model, run the
  tools, and decide when to stop (through max_iterations).
- We still do these: turn errors into results (each tool raises ToolError, and
  the runner sends the message back to the model), and print the tool calls and
  the final answer.
"""

import json
import sys
import argparse

from anthropic import Anthropic, beta_tool
from anthropic.lib.tools import ToolError
from dotenv import load_dotenv

import toolbox
from agent import MAX_STEPS, MODEL, SYSTEM, TEST_QUESTIONS

# Read the .env file so ANTHROPIC_API_KEY is available.
load_dotenv()

# The client talks to the Anthropic API.
client = Anthropic()


@beta_tool
def get_weather(city: str) -> str:
    """Get live weather for a city: the current temperature and sky, and the forecast for each of the next 7 days. Use this whenever I ask about the weather. The city is a name only, like Atlanta or Hyderabad.

    Args:
        city: The city name only, like Atlanta or Hyderabad.
    """
    try:
        return json.dumps(toolbox.get_weather(city))
    except (LookupError, ConnectionError) as e:
        # ToolError tells the runner this tool failed. The runner sends the message to the model.
        raise ToolError(str(e))


@beta_tool
def get_my_trips() -> str:
    """Get my upcoming trips: the city, the leave and return dates, and why I am going. Call this first when I mention a trip without saying the city or the dates.
    """
    return json.dumps(toolbox.get_my_trips())


@beta_tool
def add_reminder(text: str, date: str) -> str:
    """Save a reminder for a day. This changes my reminders, so use it only when I ask for one. The date must be in YYYY-MM-DD format, from today up to 30 days ahead. The tool fails if the date is in the past.

    Args:
        text: What the reminder is about.
        date: The day for the reminder, in YYYY-MM-DD format.
    """
    try:
        return json.dumps(toolbox.add_reminder(text, date))
    except ValueError as e:
        raise ToolError(str(e))


def ask(question):
    """Answer one question with the Tool Runner."""
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=8000,
        system=SYSTEM,
        tools=[get_weather, get_my_trips, add_reminder],
        messages=[{"role": "user", "content": question}],
        max_iterations=MAX_STEPS,
    )

    # Looping over the runner gives us each message the model sends back.
    last_message = None
    for message in runner:
        # Show each tool the model asked for.
        for block in message.content:
            if block.type == "tool_use":
                print(f"  -> {block.name}({json.dumps(block.input)})")
        last_message = message

    # Join the text blocks of the last message into one answer.
    if last_message is not None:
        answer = "".join(block.text for block in last_message.content if block.type == "text")
        if answer:
            return answer

    # No text came back, so the runner ran out of steps or ended without an answer.
    return f"Sorry, I couldn't finish that within {MAX_STEPS} steps."


def main():
    parser = argparse.ArgumentParser(description="Personal assistant on the Tool Runner.")
    parser.add_argument(
        "question",
        nargs="?",
        help='A question in quotes, like "What is the weather in Atlanta?"',
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Ask each question in TEST_QUESTIONS one after another.",
    )
    args = parser.parse_args()

    if args.test:
        questions = TEST_QUESTIONS
    elif args.question:
        questions = [args.question]
    else:
        print('Usage: python runner.py "a question"  or  python runner.py --test')
        sys.exit(1)

    for question in questions:
        print(f"You: {question}")
        answer = ask(question)
        print(f"Assistant: {answer}")
        print()


if __name__ == "__main__":
    main()
