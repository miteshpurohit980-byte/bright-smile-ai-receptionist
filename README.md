# Bright Smile Dental Clinic: AI receptionist demo

A mobile-first chat receptionist for a fictional dental clinic. Patients can book, reschedule,
cancel and look up appointments, and ask for clinic hours.

- Scripted, deterministic logic. No LLM calls, no API costs, same behaviour every time.
- Clinic rules (hours, lunch break, service durations, slot availability) live in `clinic.py`.
- All names, numbers and addresses are fictional. Appointments live only in the visitor's browser session.
- Demo patient to try reschedule/cancel: phone `90000 12345`.

Run locally:

    pip install -r requirements.txt
    streamlit run app.py

Tests: `python tests/test_flow.py`
