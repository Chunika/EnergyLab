"""Pure calculations and validation for EnergyLab."""
import math
import unicodedata

CATEGORIES = ("Heating & cooling", "Kitchen", "Lighting", "Electronics", "Other")
DEMO_DEVICES = [
    dict(name="Refrigerator", category="Kitchen", watts=140, hours=8, quantity=1, reduction=0),
    dict(name="Laptop", category="Electronics", watts=65, hours=6, quantity=1, reduction=10),
    dict(name="LED lights", category="Lighting", watts=9, hours=5, quantity=8, reduction=20),
    dict(name="Electric heater", category="Heating & cooling", watts=1500, hours=2, quantity=1, reduction=20),
    dict(name="Washing machine", category="Other", watts=1000, hours=.5, quantity=1, reduction=10),
]
DEFAULT_SETTINGS = dict(rate=.24, alternate_rate=.19, fixed_fee=5, alternate_fee=7, days=30)

def numeric(value, name, minimum, maximum, integer=False):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a number.")
    try:
        n = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a number.") from None
    if not math.isfinite(n) or not minimum <= n <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}.")
    if integer and n != int(n):
        raise ValueError(f"{name} must be a whole number.")
    return int(n) if integer else n

def device_data(raw):
    if not isinstance(raw, dict):
        raise ValueError("Expected an object.")
    value = raw.get("name")
    if not isinstance(value, str):
        raise ValueError("Device name must be text.")
    name = value.strip()
    if not 1 <= len(name) <= 70 or any(unicodedata.category(c) in ("Cc", "Cf") for c in name):
        raise ValueError("Device name must be 1–70 printable characters.")
    category = raw.get("category")
    if category not in CATEGORIES:
        raise ValueError("Choose a valid category.")
    return dict(name=name, category=category,
                watts=numeric(raw.get("watts"), "Power (W)", 0, 100000),
                hours=numeric(raw.get("hours"), "Hours/day", 0, 24),
                quantity=numeric(raw.get("quantity"), "Quantity", 1, 1000, True),
                reduction=numeric(raw.get("reduction", 0), "Reduction (%)", 0, 100))

def settings_data(raw):
    if not isinstance(raw, dict):
        raise ValueError("Expected an object.")
    return dict(rate=numeric(raw.get("rate"), "Current tariff", 0, 10),
                alternate_rate=numeric(raw.get("alternate_rate"), "Alternative tariff", 0, 10),
                fixed_fee=numeric(raw.get("fixed_fee"), "Current fixed fee", 0, 10000),
                alternate_fee=numeric(raw.get("alternate_fee"), "Alternative fixed fee", 0, 10000),
                days=numeric(raw.get("days"), "Billing days", 28, 31, True))

def summarize(devices, settings):
    r, a = settings["rate"], settings["alternate_rate"]
    f, af, days = settings["fixed_fee"], settings["alternate_fee"], settings["days"]
    rows = []
    for d in devices:
        daily = d["watts"] / 1000 * d["hours"] * d["quantity"]
        monthly = daily * days
        saved = monthly * d["reduction"] / 100
        rows.append(dict(d, daily_kwh=daily, monthly_kwh=monthly, yearly_kwh=daily*365,
                         monthly_cost=monthly*r, yearly_cost=daily*365*r,
                         saved_monthly_kwh=saved, saved_yearly_kwh=daily*365*d["reduction"]/100))
    monthly = sum(x["monthly_kwh"] for x in rows)
    yearly = sum(x["yearly_kwh"] for x in rows)
    saved_m = sum(x["saved_monthly_kwh"] for x in rows)
    saved_y = sum(x["saved_yearly_kwh"] for x in rows)
    current = monthly*r+f
    alt = monthly*a+af
    scenario = (monthly-saved_m)*r+f
    return dict(devices=rows, monthly_kwh=monthly, yearly_kwh=yearly,
                monthly_cost=current, yearly_cost=yearly*r+12*f, monthly_variable=monthly*r,
                alternative_monthly_cost=alt, alternative_yearly_cost=yearly*a+12*af,
                alternative_monthly_saving=current-alt,
                alternative_yearly_saving=yearly*(r-a)+12*(f-af),
                scenario_monthly_cost=scenario, scenario_monthly_saving=saved_m*r,
                scenario_yearly_saving=saved_y*r, scenario_monthly_kwh=monthly-saved_m,
                scenario_yearly_kwh=yearly-saved_y)
