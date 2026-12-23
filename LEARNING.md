# Project walkthrough

This project was developed with AI assistance. The aim of the walkthrough is to understand and modify the code independently.

## 1. Follow one calculation

Start with `summarize()` in `energy.py`. Trace this data:

```python
device = {"name": "Heater", "category": "Heating & cooling", "watts": 1000,
          "hours": 2, "quantity": 1, "reduction": 25}
```

A watt measures power; a kilowatt-hour measures energy. Divide watts by 1000, multiply by time and device count. Adding a 5-euro monthly fixed charge to the variable cost returns €19.40. Explain why annual consumption uses 365 days instead of 12 times the selected billing period.

## 2. Understand the request cycle

A form in `index.html` collects appliance data. The submit handler in `app.js` calls `fetch()` to send JSON to `POST /api/devices`. The server validates the values in `device_data()`, inserts a row into SQLite using bound parameters, and returns a fresh calculation. The client rerenders the table and cards with the response. The database is the source of truth.

## 3. Study the database

Open `init_db()` in `app.py`. There are two tables: appliances and a single settings row. Each appliance gets a unique integer ID. Device IDs allow the correct entry to be updated or removed, even if names match. Parameterized SQL separates user data from SQL syntax.

## 4. Learn the tests

Run `python -m unittest discover -s tests -v`. Change the expected value of a calculation to see what failure looks like, then restore it. Add a test case for a 60 W bulb used six hours a day.

## 5. Practice independent changes

1. Add "Bathroom" to the categories in Python, HTML and JavaScript. Why must all three agree?
2. Add a new annual energy metric to the UI (the server already returns annual kWh).
3. Add a unit test for an appliance that never runs.
4. Explain what happens if the user enters 25 hours per day.
5. Explain the difference between client-side and server-side validation.
6. Explain what would need to change before using this as an internet-facing application.

## Interview preparation

- Describe the problem, your contribution, and AI assistance honestly.
- Show a real feature and trace it from the browser through the API and SQLite.
- Explain the units in the energy formula and disclose the limits of the estimation.
- Demonstrate a change, run the tests, and explain one bug or edge case.
- Be prepared to explain why the application binds to localhost and why it does not yet support multiple users.

