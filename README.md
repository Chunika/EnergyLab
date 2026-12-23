# EnergyLab ⚡

**Household energy planning, with transparent calculations and local data storage.**

EnergyLab is an independent portfolio project that estimates household electricity consumption, compares flat-rate tariffs, and models changes in appliance usage. The interface is built with HTML, CSS and JavaScript; all calculations, validation and persistence are handled in Python and SQLite. Developed with AI assistance, iterative testing and technical review.

## Quick start

Requirements: Python 3.10+ and a modern web browser. No external Python packages or API keys are required.

```bash
git clone https://github.com/Chunika/EnergyLab.git
cd EnergyLab
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). On Windows, use `py app.py` if `python` is unavailable.

EnergyLab starts with a clearly illustrative sample household. Add, edit or remove appliances to model your own usage. Change the tariff and fixed charges to match a bill. To restore the sample, use **Reset sample data** (asks for confirmation).

## Browser preview

The standalone, browser-only version is in [`docs/index.html`](docs/index.html). Download/open this file to try the interface without installing Python. It uses sample data, local browser storage, and a JavaScript implementation of the same formulas. The full application uses the Python HTTP API and SQLite. Regenerate the preview after frontend changes with `python build_demo.py`.

## Main features

- Appliance inventory: power rating, average daily hours, quantity and usage reduction.
- Monthly energy and estimated bill; annual projection uses **365 days**.
- Breakdown by appliance category and highest-consumption appliance.
- Comparison of two flat-rate electricity plans with separate monthly fixed fees.
- Savings scenario using reduced run times.
- Local SQLite persistence, CSV export and resettable sample data.
- Responsive layout, keyboard-accessible inputs and visible validation.

## Calculations

For each appliance:
- Daily energy (kWh) = watts / 1000 × hours per day × quantity.
- Monthly energy = daily energy × selected billing days (28–31).
- Annual energy = daily energy × 365.
- Monthly bill = total monthly kWh × tariff (€/kWh) + monthly fixed fee.
- Annual bill = annual kWh × tariff + 12 × monthly fixed fee.
- Scenario energy = base energy × (1 − reduction / 100).

Example: a 1,000 W heater used two hours per day uses 60 kWh in a 30-day period. At €0.24/kWh and a €5 fixed charge, the estimated monthly bill is €19.40. A 25% reduction in usage saves €3.60, without changing the fixed charge.

## Project structure

| File | Purpose |
| --- | --- |
| `energy.py` | Pure calculation functions and input validation |
| `app.py` | Local HTTP API, SQLite storage and CSV export |
| `static/index.html` | Dashboard and input forms |
| `static/style.css` | Responsive visual design |
| `static/app.js` | API calls, charts and interface updates |
| `tests/` | Calculation tests and HTTP API integration tests |

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/state | Household, settings and calculated summary |
| POST | /api/devices | Add an appliance |
| PUT | /api/devices/{id} | Update an appliance |
| DELETE | /api/devices/{id} | Remove an appliance |
| PUT | /api/settings | Update tariff settings |
| POST | /api/reset | Restore illustrative defaults |
| GET | /api/export.csv | Download a report |

The mutation endpoints require JSON. Input is validated server-side; database writes use parameterized SQL. The app binds to localhost by default and stores data under the ignored `data/` folder. This is a single-user local application, not an internet-facing multi-user service.

## Tests

```bash
python -m unittest discover -s tests -v
```

The test suite covers known calculation results, invalid input, fixed-charge behavior, the effect of billing periods, appliance CRUD, persistence, CSV export, cross-origin rejection and static routes. Tests run on a temporary database.

## Limitations

This is an estimator, not a utility meter or a provider quote. Actual bills may include taxes, regulated fees, tiered/time-of-use rates and seasonal usage. Set rates inclusive of relevant charges or account for those separately. For thermostatically controlled or cycling devices, use effective duty-cycle hours or measured average energy consumption. The example tariff rates are not live market prices, and annual savings are projections rather than guarantees.


Optional browser smoke test (requires Playwright and its Chromium installation):

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

This checks the dashboard, appliance creation/editing/removal, persisted data, tariff updates, CSV download, reset and horizontal overflow at a mobile viewport. It is also configured in the GitHub Actions workflow.
