"""Bright Smile Dental Clinic: AI receptionist demo (fictional clinic, scripted logic, no API calls)."""
from __future__ import annotations

import html
import re
from datetime import date

import streamlit as st
import streamlit.components.v1 as components

import clinic as C

st.set_page_config(page_title="Bright Smile Dental - AI Receptionist", page_icon=None,
                   layout="centered", initial_sidebar_state="collapsed")

CSS = """
<style>
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"] {display:none !important;}
header[data-testid="stHeader"] {background:transparent; height:0;}
html, body, [data-testid="stApp"] {background:#F3F7FA;}
[data-testid="stMain"] {scroll-behavior:smooth;}
.block-container {max-width:480px; padding:0 14px 120px 14px !important;}
* {font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;}

.topbar {position:sticky; top:0; z-index:50; margin:0 -14px 14px -14px; padding:12px 16px;
  background:linear-gradient(135deg,#0B6E7A,#0E9AA7); color:#fff; display:flex; gap:12px; align-items:center;
  box-shadow:0 2px 10px rgba(11,46,58,.18);}
.logo {width:42px; height:42px; border-radius:50%; background:#fff; color:#0B6E7A; font-weight:800;
  display:flex; align-items:center; justify-content:center; letter-spacing:.5px; flex:none;}
.tb-title {font-size:16px; font-weight:700; line-height:1.2;}
.tb-sub {font-size:12.5px; opacity:.92; display:flex; align-items:center; gap:6px; margin-top:2px;}
.dot {width:8px; height:8px; border-radius:50%; background:#7CF29A; display:inline-block;}
.demo-note {text-align:center; font-size:11.5px; color:#6B8793; margin:-4px 0 12px 0;}

.row {display:flex; margin:6px 0;}
.row.user {justify-content:flex-end;}
.bubble {max-width:86%; padding:10px 14px; border-radius:18px; font-size:15.5px; line-height:1.45;
  word-wrap:break-word;}
.bot .bubble {background:#fff; color:#0B2E3A; border:1px solid #E1EAF0; border-bottom-left-radius:6px;}
.user .bubble {background:#0E8F9C; color:#fff; border-bottom-right-radius:6px;}
.card {width:92%; background:#fff; border:1px solid #D5E5EA; border-left:5px solid #0E8F9C;
  border-radius:14px; padding:12px 14px; margin:6px 0; box-shadow:0 1px 4px rgba(11,46,58,.06);}
.card h4 {margin:0 0 8px 0; font-size:14px; letter-spacing:.3px; text-transform:uppercase; color:#0B6E7A;}
.card .kv {display:flex; justify-content:space-between; gap:12px; padding:5px 0;
  border-top:1px solid #EEF3F6; font-size:14.5px;}
.card .kv:first-of-type {border-top:none;}
.card .k {color:#6B8793;} .card .v {font-weight:600; text-align:right;}
.card.ok {border-left-color:#1FA463;} .card.bad {border-left-color:#D9534F;}

.hint {font-size:12.5px; color:#6B8793; margin:10px 2px 6px 2px;}

/* Buttons */
.stButton > button {width:100%; min-height:50px; border-radius:14px; border:1.5px solid #BFDDE2;
  background:#fff; color:#0B4E5A; font-weight:600; font-size:15.5px; padding:8px 14px; box-shadow:none;}
.stButton > button:hover {border-color:#0E8F9C; color:#0B6E7A; background:#F0FAFB;}
.stButton > button:active {background:#DDF1F3;}
.stButton > button[kind="primary"] {background:#0E8F9C; border-color:#0E8F9C; color:#fff;}
.stButton > button[kind="primary"]:hover {background:#0B7B87; color:#fff;}
.stButton > button[kind="tertiary"] {border:none; background:transparent; color:#6B8793; min-height:40px;
  font-weight:500; text-decoration:underline;}
/* Pills (dates, times) */
[data-testid="stButtonGroup"] button, [data-testid="stButtonGroup"] [role="button"] {min-height:46px !important;
  padding:0 16px !important; border-radius:999px !important; border:1.5px solid #BFDDE2 !important;
  background:#fff !important; color:#0B4E5A !important; font-weight:600 !important; font-size:15px !important;}
[data-testid="stButtonGroup"] button:hover {border-color:#0E8F9C !important; background:#F0FAFB !important;}
[data-testid="stButtonGroup"] [data-baseweb="button-group"], [data-testid="stButtonGroup"] > div > div {gap:8px !important; flex-wrap:wrap;}

/* Chat input */
[data-testid="stBottom"] {background:linear-gradient(180deg,rgba(243,247,250,0),#F3F7FA 30%);}
[data-testid="stBottom"] > div {max-width:480px; margin:0 auto;}
[data-testid="stChatInput"] {border-radius:26px; border:1.5px solid #BFDDE2; background:#fff;}
[data-testid="stChatInput"] textarea {font-size:16px !important;}
@media (min-width: 700px) {
  .block-container {padding-top:24px !important;}
  .topbar {border-radius:18px; margin-top:0;}
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

MENU = ["Book an appointment", "Reschedule", "Cancel appointment", "My appointment", "Clinic hours & info"]


# ---------------------------------------------------------------- state
def init() -> None:
    if "log" in st.session_state:
        return
    s = st.session_state
    s.log = []          # list of (kind, payload)
    s.appts = []        # active appointments (this browser session only)
    s.counter = 1001
    s.step = "menu"
    s.ctx = {}
    s.phone = None      # patient phone remembered in this session
    s.appts.append(C.demo_appointment([]))
    bot("Hi, I'm the virtual receptionist at **Bright Smile Dental Clinic**. I can book, move or cancel an "
        "appointment in under a minute. What would you like to do?")


def bot(text: str) -> None:
    st.session_state.log.append(("bot", text))


def user(text: str) -> None:
    st.session_state.log.append(("user", text))


def card(title: str, rows: list[tuple[str, str]], tone: str = "") -> None:
    st.session_state.log.append(("card", (title, rows, tone)))


def appt_rows(a: C.Appointment) -> list[tuple[str, str]]:
    return [("Patient", a.name), ("Service", a.service), ("Date", C.fmt_date(a.day, True)),
            ("Time", f"{C.fmt_time(a.start)} - {C.fmt_time(a.end)}"), ("Reference", a.ref)]


def others(ref: str | None = None) -> list[C.Appointment]:
    return [a for a in st.session_state.appts if a.ref != ref]


def mine() -> list[C.Appointment]:
    p = st.session_state.phone
    return [a for a in st.session_state.appts if p and a.phone == p]


# ---------------------------------------------------------------- flow
def go_menu(msg: str | None = None) -> None:
    st.session_state.step = "menu"
    st.session_state.ctx = {}
    bot(msg or "Anything else I can help with?")


def ask_service() -> None:
    st.session_state.step = "service"
    bot("Sure. What do you need?")


def ask_date(flow: str) -> None:
    ctx = st.session_state.ctx
    days = C.bookable_days()
    st.session_state.step = "date"
    ctx["flow"] = flow
    ctx["days"] = {C.fmt_date(d): d for d in days[:8]}
    bot(f"Which day works for **{ctx['service']}**? These are the next days with openings.")


def ask_time() -> None:
    ctx = st.session_state.ctx
    units = C.SERVICES[ctx["service"]][0]
    ignore = ctx.get("ref")
    starts = C.free_starts(ctx["day"], units, st.session_state.appts, ignore_ref=ignore)
    if not starts:
        bot("That day just filled up. Please pick another one.")
        ask_date(ctx["flow"])
        return
    st.session_state.step = "time"
    ctx["times"] = {C.fmt_time(s): s for s in starts}
    bot(f"Here's what's open on **{C.fmt_date(ctx['day'], True)}**. Pick a start time.")


def ask_lookup(mode: str) -> None:
    st.session_state.step = "lookup"
    st.session_state.ctx = {"mode": mode}
    bot("Sure. What phone number is the appointment under? (Demo patient: 90000 12345)")


def after_lookup(mode: str) -> None:
    found = mine()
    if not found:
        bot("I couldn't find an upcoming appointment under that number.")
        go_menu("Want to book one, or try another number?")
        return
    if mode == "view":
        bot(f"Found it. Here {'is your appointment' if len(found) == 1 else 'are your appointments'}:")
        for a in found:
            card("Your appointment", appt_rows(a))
        go_menu()
        return
    if len(found) == 1:
        pick_appt(found[0].ref, mode)
    else:
        st.session_state.step = "pick"
        st.session_state.ctx = {"mode": mode}
        bot("You have more than one appointment. Which one?")


def pick_appt(ref: str, mode: str) -> None:
    a = next(x for x in st.session_state.appts if x.ref == ref)
    ctx = st.session_state.ctx = {"mode": mode, "ref": ref, "service": a.service,
                                  "name": a.name, "phone": a.phone}
    card("Current appointment", appt_rows(a))
    if mode == "cancel":
        st.session_state.step = "cancel_confirm"
        bot("Do you want me to cancel this one?")
    else:
        ask_date("resched")


def confirm_summary() -> None:
    ctx = st.session_state.ctx
    a = C.Appointment(ctx.get("ref") or "(pending)", ctx["name"], ctx["phone"], ctx["service"],
                      ctx["day"], ctx["time"])
    st.session_state.step = "confirm"
    title = "New time" if ctx["flow"] == "resched" else "Please confirm"
    card(title, appt_rows(a)[:4])
    bot("Shall I lock this in?")


def finish_booking() -> None:
    s, ctx = st.session_state, st.session_state.ctx
    if ctx["flow"] == "resched":
        a = next(x for x in s.appts if x.ref == ctx["ref"])
        a.day, a.start = ctx["day"], ctx["time"]
        card("Rescheduled", appt_rows(a), "ok")
        bot("Done, your appointment has been moved. A reminder will go out the evening before.")
    else:
        s.counter += 1
        a = C.Appointment(f"BSD-{s.counter}", ctx["name"], ctx["phone"], ctx["service"], ctx["day"], ctx["time"])
        s.appts.append(a)
        s.phone = a.phone
        card("Booked", appt_rows(a), "ok")
        bot("You're all set. A reminder will go out the evening before. Please arrive 10 minutes early.")
    go_menu()


# ---------------------------------------------------------------- actions
def info() -> None:
    card("Opening hours", C.HOURS_TEXT)
    card("Find us", [("Address", "12 Example Lane, Sample Nagar (fictional)"), ("Phone", "+00 000 000 0000"),
                     ("Emergencies", "Call us, we keep same-day slots")])
    go_menu()


def intent(text: str) -> bool:
    t = text.lower()
    if re.search(r"\b(menu|start over|restart|hi|hello|hey)\b", t):
        go_menu("Sure. What would you like to do?")
    elif re.search(r"resched|move|change|postpone|another (time|day)", t):
        ask_lookup("resched") if not mine() else (after_lookup("resched"))
    elif re.search(r"cancel", t):
        ask_lookup("cancel") if not mine() else (after_lookup("cancel"))
    elif re.search(r"my appoint|view|check|status|when is", t):
        ask_lookup("view") if not mine() else (after_lookup("view"))
    elif re.search(r"hour|open|close|where|address|location|timing|contact", t):
        info()
    elif re.search(r"book|appoint|schedule|visit|see a dentist|pain|whiten|clean|filling|braces|root", t):
        st.session_state.ctx = {"flow": "book"}
        ask_service()
    else:
        return False
    return True


def on_choice(kind: str, value: str) -> None:
    """Called when the user taps a button or pill."""
    s = st.session_state
    ctx = s.ctx
    if value is None:
        return
    user(value)
    if kind == "menu":
        if value == "Book an appointment":
            s.ctx = {"flow": "book"}
            ask_service()
        elif value == "Reschedule":
            ask_lookup("resched") if not mine() else after_lookup("resched")
        elif value == "Cancel appointment":
            ask_lookup("cancel") if not mine() else after_lookup("cancel")
        elif value == "My appointment":
            ask_lookup("view") if not mine() else after_lookup("view")
        else:
            info()
    elif kind == "service":
        ctx["service"] = value
        ask_date("book")
    elif kind == "date":
        ctx["day"] = ctx["days"][value]
        ask_time()
    elif kind == "time":
        ctx["time"] = ctx["times"][value]
        if ctx["flow"] == "resched":
            confirm_summary()
        else:
            s.step = "name"
            bot("Great. What's your full name?")
    elif kind == "pick":
        pick_appt(value, ctx["mode"])
    elif kind == "confirm":
        if value.startswith("Yes"):
            finish_booking()
        else:
            go_menu("No problem, nothing was changed.")
    elif kind == "cancel_confirm":
        if value.startswith("Yes"):
            a = next(x for x in s.appts if x.ref == ctx["ref"])
            s.appts.remove(a)
            card("Cancelled", appt_rows(a), "bad")
            bot("Your appointment is cancelled and the slot is released. We hope to see you soon.")
            go_menu()
        else:
            go_menu("Okay, your appointment stays as is.")
    elif kind == "nav":
        go_menu("Sure. What would you like to do?")


def on_pill(kind: str, key: str) -> None:
    v = st.session_state.get(key)
    if v is not None:
        on_choice(kind, v if kind != "pick" else v.split(" | ")[0])


def on_text() -> None:
    s = st.session_state
    text = (s.get("chat_in") or "").strip()
    if not text:
        return
    user(text)
    step, ctx = s.step, s.ctx
    if step == "name" and not intent_override(text):
        if C.valid_name(text):
            ctx["name"] = " ".join(w.capitalize() for w in text.split())
            s.step = "phone"
            bot(f"Thanks, {ctx['name'].split()[0]}. What's a phone number we can reach you on?")
        else:
            bot("Sorry, I didn't catch a name there. Could you type your full name?")
    elif step == "phone" and not intent_override(text):
        p = C.normalize_phone(text)
        if p:
            ctx["phone"] = p
            confirm_summary()
        else:
            bot("That doesn't look like a 10-digit phone number. Could you try again?")
    elif step == "lookup":
        p = C.normalize_phone(text)
        if p:
            s.phone = p
            after_lookup(ctx["mode"])
        elif not intent(text):
            bot("Please type the 10-digit phone number, for example 90000 12345.")
    elif not intent(text):
        bot("I can help with booking, rescheduling, cancelling, or checking an appointment, and I can share our "
            "hours. Tap an option below, or tell me what you need.")


def intent_override(text: str) -> bool:
    return bool(re.fullmatch(r"\s*(menu|start over|restart)\s*", text.lower())) and (go_menu("Sure. What would you like to do?") or True)


# ---------------------------------------------------------------- render
def render_log() -> None:
    parts = []
    for kind, payload in st.session_state.log:
        if kind in ("bot", "user"):
            body = html.escape(payload)
            body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", body)
            parts.append(f'<div class="row {kind}"><div class="bubble">{body}</div></div>')
        else:
            title, rows, tone = payload
            kv = "".join(f'<div class="kv"><span class="k">{html.escape(k)}</span>'
                         f'<span class="v">{html.escape(v)}</span></div>' for k, v in rows)
            parts.append(f'<div class="row bot"><div class="card {tone}"><h4>{html.escape(title)}</h4>{kv}</div></div>')
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_controls() -> None:
    s = st.session_state
    step, ctx, n = s.step, s.ctx, len(s.log)
    if step == "menu":
        for label in MENU:
            st.button(label, key=f"m{n}{label}", on_click=on_choice, args=("menu", label), use_container_width=True)
        return
    if step == "service":
        for name, (_, dur) in C.SERVICES.items():
            st.button(f"{name}  ·  {dur}", key=f"s{n}{name}", on_click=on_choice,
                      args=("service", name), use_container_width=True)
    elif step == "date":
        st.pills("Day", list(ctx["days"]), key=f"d{n}", label_visibility="collapsed",
                 on_change=on_pill, args=("date", f"d{n}"))
    elif step == "time":
        st.pills("Time", list(ctx["times"]), key=f"t{n}", label_visibility="collapsed",
                 on_change=on_pill, args=("time", f"t{n}"))
    elif step == "pick":
        for a in mine():
            st.button(f"{a.service}, {C.fmt_date(a.day)} {C.fmt_time(a.start)}", key=f"p{n}{a.ref}",
                      on_click=on_choice, args=("pick", a.ref), use_container_width=True)
    elif step == "confirm":
        st.button("Yes, confirm", key=f"c{n}y", type="primary", on_click=on_choice,
                  args=("confirm", "Yes, confirm"), use_container_width=True)
        st.button("No, go back", key=f"c{n}n", on_click=on_choice, args=("confirm", "No, go back"),
                  use_container_width=True)
    elif step == "cancel_confirm":
        st.button("Yes, cancel it", key=f"x{n}y", type="primary", on_click=on_choice,
                  args=("cancel_confirm", "Yes, cancel it"), use_container_width=True)
        st.button("No, keep it", key=f"x{n}n", on_click=on_choice, args=("cancel_confirm", "No, keep it"),
                  use_container_width=True)
    elif step in ("name", "phone", "lookup"):
        hint = {"name": "Type your name below", "phone": "Type your phone number below",
                "lookup": "Type the phone number below"}[step]
        st.markdown(f'<div class="hint">{hint}</div>', unsafe_allow_html=True)
    if step != "menu":
        st.button("Back to menu", key=f"b{n}", type="tertiary", on_click=on_choice, args=("nav", "Back to menu"),
                  use_container_width=True)


def scroll_bottom() -> None:
    components.html(
        f"<script>/*{len(st.session_state.log)}*/setTimeout(function(){{var m=window.parent.document."
        "querySelector('[data-testid=\"stMain\"]');if(m){m.scrollTo({top:m.scrollHeight,behavior:'smooth'});}},120);"
        "</script>", height=0)


init()
st.markdown(
    '<div class="topbar"><div class="logo">BS</div><div><div class="tb-title">Bright Smile Dental Clinic</div>'
    '<div class="tb-sub"><span class="dot"></span>AI receptionist &middot; replies instantly</div></div></div>'
    '<div class="demo-note">Demo clinic. All names and details are fictional.</div>',
    unsafe_allow_html=True)
render_log()
st.markdown("<div style=\"height:8px\"></div>", unsafe_allow_html=True)
render_controls()
placeholder = {"name": "Your full name", "phone": "Your phone number", "lookup": "Phone number"}.get(
    st.session_state.step, "Type a message...")
st.chat_input(placeholder, key="chat_in", on_submit=on_text)
scroll_bottom()
