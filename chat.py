"""A chat that remembers facts about you between runs.

The model has one tool, remember, which saves a short fact about you to
notes.json (see memory.py). The notes are put into the system prompt on every
model call, so they are there in the next chat too. The messages in this chat
are kept only while the program runs.
"""

import argparse
import json

from anthropic import Anthropic
from dotenv import load_dotenv

import memory

# Read the .env file so ANTHROPIC_API_KEY is available.
load_dotenv()

# The client talks to the Anthropic API.
client = Anthropic()

MODEL = "claude-haiku-5-5"

# The most times the model may be called for one reply.
MAX_STEPS = 5

# The one tool the model can use: save a fact about the user.
TOOLS = [
    {
        "name": "remember",
        "description": (
            "Save one short, lasting fact the user told you about themselves, like "
            "'Vegetarian' or 'Lives in Pune'. Do not save one-off requests. Never save "
            "passwords or card numbers. Only save what the user said, never a guess."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "note": {
                    "type": "string",
                    "description": "The fact, in a few words.",
                },
            },
            "required": ["note"],
        },
    },
    {
        "name": "forget",
        "description": (
            "Delete one note by its id, when the user asks you to or when a fact has "
            "changed. For a changed fact, delete the old note, then save the new fact "
            "with remember."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "note_id": {
                    "type": "integer",
                    "description": "The id of the note to delete, like 2 for [2].",
                },
            },
            "required": ["note_id"],
        },
    },
]


def system_prompt():
    """Build the system prompt. It is built again on every model call, so it has the newest notes."""
    notes = memory.as_text(memory.load_notes())
    return (
        "You are a friendly helper. Keep answers short.\n\n"
        "Notes about the user from earlier chats:\n"
        + notes
    )


def run_tool(name, tool_input):
    """Run the tool the model asked for and return its result as text."""
    if name == "remember":
        return memory.remember(tool_input["note"])
    if name == "forget":
        return memory.forget(tool_input["note_id"])
    return f"Error: unknown tool {name!r}"


def reply(messages):
    """Get the model's answer to the conversation so far, running tools when it asks."""
    for step in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=8000,
            system=system_prompt(),
            tools=TOOLS,
            messages=messages,
        )

        # Add the model's answer to the conversation.
        messages.append({"role": "assistant", "content": response.content})

        # If the model didn't ask for a tool, its text is the answer.
        if response.stop_reason != "tool_use":
            return "".join(block.text for block in response.content if block.type == "text")

        # The model asked for tools. Run each one and collect the results.
        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"  -> {block.name}({json.dumps(block.input)})")
                output = run_tool(block.name, block.input)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": output,
                })
        messages.append({"role": "user", "content": results})

    return f"Sorry, I couldn't finish that within {MAX_STEPS} steps."


def main():
    # Read the command line. --notes and --forget do one job and exit, without a chat.
    parser = argparse.ArgumentParser(description="A chat that remembers facts about you.")
    parser.add_argument("--notes", action="store_true", help="Print the saved notes and exit.")
    parser.add_argument("--forget", type=int, metavar="ID", help="Delete the note with this id and exit.")
    args = parser.parse_args()

    if args.notes:
        print(memory.as_text(memory.load_notes()))
        return
    if args.forget is not None:
        print(memory.forget(args.forget))
        return

    # This list holds only this chat. Saved notes persist through notes.json.
    messages = []
    print("Chat started. Type quit to stop.")

    while True:
        line = input("You: ").strip()
        if line.lower() == "quit":
            break
        if not line:
            continue
        messages.append({"role": "user", "content": line})
        answer = reply(messages)
        print(f"Assistant: {answer}")


if __name__ == "__main__":
    main()
