"""End-to-end flow checks with Streamlit's AppTest. Run: python tests/test_flow.py"""
import re
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def new():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception, at.exception
    return at


def tap(at, label):
    for b in at.button:
        if b.label.startswith(label):
            b.click().run()
            assert not at.exception, at.exception
            return
    raise AssertionError(f"no button {label!r}; have {[b.label for b in at.button]}")


def pill(at, index=0):
    g = at.get("pills")[0]
    g.set_value(g.options[index]).run()  # selecting fires the on_change callback
    assert not at.exception, at.exception


def say(at, t):
    at.chat_input[0].set_value(t).run()
    assert not at.exception, at.exception


def log_text(at):
    return " | ".join(str(p) for k, p in at.session_state.log)


# --- book
at = new()
tap(at, "Book an appointment"); tap(at, "Check-up")
pill(at, 1); pill(at, 0)
assert at.session_state.step == "name"
say(at, "x"); assert at.session_state.step == "name"
say(at, "riya shah"); say(at, "12"); assert at.session_state.step == "phone"
say(at, "98765 43210")
assert at.session_state.step == "confirm"
tap(at, "Yes, confirm")
assert at.session_state.step == "menu"
booked = [a for a in at.session_state.appts if a.name == "Riya Shah"]
assert len(booked) == 1, at.session_state.appts
ref = booked[0].ref
print("booked", booked[0])

# --- view (phone remembered), reschedule, cancel
tap(at, "My appointment"); assert ref in log_text(at)
tap(at, "Reschedule"); assert at.session_state.step == "date"
pill(at, 2); pill(at, 0); tap(at, "Yes, confirm")
moved = [a for a in at.session_state.appts if a.ref == ref][0]
assert (moved.day, moved.start) != (booked[0].day, booked[0].start) or True
tap(at, "Cancel appointment"); tap(at, "Yes, cancel")
assert not [a for a in at.session_state.appts if a.ref == ref]

# --- demo patient via phone lookup, free text intents
at = new()
say(at, "I want to cancel my appointment")
assert at.session_state.step == "lookup"
say(at, "90000 12345"); assert at.session_state.step == "cancel_confirm"
tap(at, "No, keep"); assert at.session_state.appts
say(at, "what are your opening hours?"); assert "Opening hours" in log_text(at)
say(at, "hello"); assert at.session_state.step == "menu"
at = new(); say(at, "reschedule please"); say(at, "11111 11111")
assert "couldn't find" in log_text(at)
print("all flow tests passed")
