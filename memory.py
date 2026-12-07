"""Long-term notes about the user, saved in notes.json next to this file.

Each note looks like {"id": 1, "note": "Vegetarian"}.
"""

import json
import pathlib

# The notes file sits in the same folder as this file, so it works from any folder.
NOTES = pathlib.Path(__file__).parent / "notes.json"


def load_notes():
    """Return the saved notes, or an empty list if there is no notes file yet."""
    if not NOTES.exists():
        return []
    return json.loads(NOTES.read_text(encoding="utf-8"))


def save_notes(notes):
    """Write the list of notes to notes.json as indented JSON."""
    NOTES.write_text(json.dumps(notes, indent=2), encoding="utf-8")


def remember(note):
    """Add a note with the next free id, save it, and return a short confirmation."""
    notes = load_notes()
    # The next id is one more than the biggest id so far. An empty list starts at 1.
    next_id = max((n["id"] for n in notes), default=0) + 1
    notes.append({"id": next_id, "note": note})
    save_notes(notes)
    return f"Saved note {next_id}: {note}"


def forget(note_id):
    """Delete the note with this id. Say so if there is no such note."""
    notes = load_notes()
    remaining = [n for n in notes if n["id"] != note_id]
    # If nothing was removed, the id didn't exist.
    if len(remaining) == len(notes):
        return f"There is no note {note_id}."
    save_notes(remaining)
    return f"Deleted note {note_id}."


def as_text(notes):
    """Turn the notes into lines like "[1] Vegetarian", for the system prompt."""
    if not notes:
        return "(no notes yet)"
    return "\n".join(f"[{n['id']}] {n['note']}" for n in notes)
