# ShiftDesk | SOC alert triage in Python and SQL

Which alerts belong in the same ticket? ShiftDesk turns eight fictional alerts
into six reviewable cases and a Markdown handoff. All processing is local.
Start with [the handoff](handoff.md), then inspect [the query](queue.sql).

## Run on Windows or Linux

Extract the folder, open it in VS Code and run these commands in Terminal.
Use Python 3.12 with its standard SQLite module. No pip installs or credentials.

~~~sh
python desk.py
python -m unittest -v
python desk.py alerts.csv
~~~

## Decision log

A1 is an unusual sign-in. A2 and A3 are endpoint alerts on the same account
and device 7 and 12 minutes later. Escalate the three IDs together. Ask L2 to
verify session ownership and inspect the device timeline before taking action.
A shared device or routine maintenance could explain the overlap.

A4 belongs to another account on that host. A5 and A6 are 18 minutes apart.
A7 precedes A8. Keep these five alerts separate for manual review. Missing
logs and clock skew can hide links. No case is automatically closed.

## Design and limits

- Input columns must exactly match alerts.csv. IDs, host and user are case
  sensitive, 1–64 ASCII letters, digits, dots, hyphens or underscores. Use UTC
  timestamps to the second and the two source/signal pairs shown in the sample.
  IDs must be unique. Bad records stop the run before a report is printed.
- Python validates input and uses a temporary in-memory SQLite database.
  SQL ranks eligible identity records per endpoint by newest time, then
  smallest ID. Each endpoint appears once. The window is 0–900 seconds inclusive.
  A case ID is the anchor alert ID. The elapsed time uses the first matched endpoint.
- This is a small batch exercise. The window is an assumption. It has no live
  SIEM connection, persistent ticket store, measured accuracy or response actions.
  Keep all practice data fictional. The workflow runs tests after GitHub upload
  when Actions is enabled.

## Interview exercise

Copy alerts.csv to practice.csv. Change A6 to 09:30:00Z on the same date.
Predict the result before running `python desk.py practice.csv`. Expect five
cases and two escalations. Explain how widening a window could increase both
coverage and false positives. Try one second later to check the boundary.
