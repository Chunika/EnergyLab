# EnergyLab ⚡

A household electricity consumption and tariff comparison tool.

[Live browser demo](https://chunika.github.io/EnergyLab/)

## Features

- Add and edit appliances, power ratings and daily usage
- Estimate monthly and annual energy costs
- Compare two tariffs, including fixed fees
- Model usage reductions, save data locally and export CSV reports

## Stack

Python, SQLite, HTML, CSS and JavaScript. No Python dependencies for the main application.

## Run locally

```bash
git clone https://github.com/Chunika/EnergyLab.git
cd EnergyLab
python app.py
```

Open http://127.0.0.1:8000. On Windows, use `py app.py` if needed.

## Tests

```bash
python -m unittest discover -s tests -v
```

Browser smoke tests also run in GitHub Actions.

Energy is calculated as power (W) / 1000 × hours × quantity. Annual estimates use 365 days. The browser demo uses sample data and local storage; the full version uses Python and SQLite. Rates are user-entered estimates, not live utility prices.

AI-assisted learning project.
