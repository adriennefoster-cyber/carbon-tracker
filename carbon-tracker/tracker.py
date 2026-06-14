"""Simple, accessible carbon footprint tracker.

This file provides small, well-named functions so beginners can follow
the logic easily and reuse the calculation functions in tests or other
programs. Interactive mode remains available for quick CLI usage.

Principles: keep prompts friendly, accept empty input as zero, and
offer a simple CSV export so users can track progress over time.
"""

import csv
import os
from datetime import date

# Emission factors (kg CO2)
CAR_EMISSION_PER_MILE = 0.404
ELECTRICITY_EMISSION_PER_KWH = 0.371
WASTE_EMISSION_PER_KG = 1.25

# Unit conversion
KM_TO_MILES = 0.621371
LB_TO_KG = 0.45359237

# Usability defaults (can be overridden)
DEFAULT_PRICE_PER_KWH = 0.15  # dollars per kWh — reasonable default estimate
DEFAULT_BAG_WEIGHT_KG = 5.0   # average weight per household garbage bag (kg)

# Small lookup of approximate national average residential electricity prices
# Values are USD per kWh (rounded estimates). Use as convenience defaults only.
NATIONAL_PRICE_PER_KWH = {
    'US': 0.15,
    'UK': 0.34,
    'EU': 0.25,
    'CA': 0.16,
    'AU': 0.30,
    'IN': 0.09,
}


def get_price_for_region(region):
    """Return an approximate price per kWh for a short region code.

    Falls back to `DEFAULT_PRICE_PER_KWH` if region is unknown or None.
    """
    if not region:
        return DEFAULT_PRICE_PER_KWH
    return float(NATIONAL_PRICE_PER_KWH.get(region.upper(), DEFAULT_PRICE_PER_KWH))


def _to_float(value, default=0.0):
    """Convert a value to float, returning default on failure or empty."""
    try:
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return float(default)
        return float(value)
    except (ValueError, TypeError):
        return float(default)


def calculate_weekly_emissions(miles_per_week,
                               kwh_per_month=0.0,
                               waste_kg_per_week=0.0,
                               electricity_dollars_per_month=None,
                               price_per_kwh=DEFAULT_PRICE_PER_KWH,
                               electricity_price_region=None,
                               waste_bags_per_week=None,
                               avg_bag_weight_kg=DEFAULT_BAG_WEIGHT_KG,
                               distance_unit='mi',
                               waste_unit='kg',
                               avg_bag_weight_unit='kg',
                               additional_miles_per_week=0.0):
    """Return a dict with breakdown and total weekly emissions.

    Inputs may be numbers or strings (useful for tests and simple UI).
    Electricity is entered per month but converted to a weekly average
    by dividing by 4 (simple approximation).
    Additional miles can be used for business travel separate from regular
    weekly miles.
    """
    miles = _to_float(miles_per_week, 0.0)
    additional_miles = _to_float(additional_miles_per_week, 0.0)

    # Convert distance if provided in km
    if distance_unit and str(distance_unit).lower() in ('km', 'k'):
        miles = miles * KM_TO_MILES
        additional_miles = additional_miles * KM_TO_MILES

    kwh = _to_float(kwh_per_month, 0.0)
    waste = _to_float(waste_kg_per_week, 0.0)

    # If user provided an electricity dollar amount instead of kWh, convert
    if (not kwh) and electricity_dollars_per_month is not None:
        dollars = _to_float(electricity_dollars_per_month, 0.0)
        # Determine which price to use: explicit price, region lookup, or default
        price = price_per_kwh
        if (not price or float(price) <= 0) and electricity_price_region:
            price = get_price_for_region(electricity_price_region)
        if price and float(price) > 0:
            kwh = dollars / float(price)

    # If user provided waste in bags, convert to kg (handle avg bag unit)
    if (not waste) and waste_bags_per_week is not None:
        bags = _to_float(waste_bags_per_week, 0.0)
        avg_bag = _to_float(avg_bag_weight_kg, DEFAULT_BAG_WEIGHT_KG)
        if avg_bag_weight_unit and str(avg_bag_weight_unit).lower() in ('lb', 'lbs'):
            avg_bag = avg_bag * LB_TO_KG
        waste = bags * avg_bag

    # If waste provided directly in pounds, convert to kg
    if waste_unit and str(waste_unit).lower() in ('lb', 'lbs'):
        waste = waste * LB_TO_KG

    total_miles = miles + additional_miles
    car = total_miles * CAR_EMISSION_PER_MILE
    electricity = (kwh * ELECTRICITY_EMISSION_PER_KWH) / 4.0
    waste_em = waste * WASTE_EMISSION_PER_KG
    total = car + electricity + waste_em

    return {
        "car": round(car, 3),
        "electricity": round(electricity, 3),
        "waste": round(waste_em, 3),
        "total_weekly": round(total, 3),
    }


def format_results(results):
    """Return human-friendly lines summarizing the results."""
    lines = []
    lines.append("================ RESULTS ================")
    lines.append(f"Car Travel Emissions:   {results['car']:.2f} kg CO2")
    lines.append(f"Electricity Emissions:  {results['electricity']:.2f} kg CO2")
    lines.append(f"Waste Emissions:        {results['waste']:.2f} kg CO2")
    lines.append("-----------------------------------------")
    lines.append(f"Total Weekly Footprint: {results['total_weekly']:.2f} kg CO2")

    # Friendly, non-judgmental suggestions
    if results['total_weekly'] < 50:
        lines.append("Great job! Your carbon footprint is relatively low.")
    elif results['total_weekly'] <= 150:
        lines.append("Your footprint is average. Consider small changes like carpooling or saving energy.")
    else:
        lines.append("Your footprint is higher than average. Consider reviewing travel and waste habits.")

    lines.append("=========================================")
    return "\n".join(lines)


def calculate_monthly_estimate(weekly_total):
    """Estimate monthly emissions from a weekly total."""
    return round(_to_float(weekly_total, 0.0) * 4.0, 3)


def summarize_history(records):
    """Return a summary of historical weekly records including monthly estimates."""
    if not records:
        return {
            'count': 0,
            'average_weekly': 0.0,
            'average_monthly': 0.0,
            'monthly_estimates': [],
        }

    estimates = [calculate_monthly_estimate(r.get('total_weekly', 0.0)) for r in records]
    average_weekly = round(sum(r.get('total_weekly', 0.0) for r in records) / len(records), 3)
    average_monthly = round(sum(estimates) / len(estimates), 3)
    return {
        'count': len(records),
        'average_weekly': average_weekly,
        'average_monthly': average_monthly,
        'monthly_estimates': estimates,
    }


REGION_SUGGESTIONS = {
    'US': [
        "Look into local utility programs for rebates on energy-efficient appliances.",
        "Use smart thermostats or time-of-use plans if your region offers them.",
        "Recycle electronics and batteries through local collection programs.",
    ],
    'UK': [
        "Consider installing a smart meter to track home energy use in real time.",
        "Explore government energy-saving voucher schemes and insulation grants.",
        "Use public transport, walking, or cycling for short trips.",
    ],
    'EU': [
        "Look for energy label ratings when buying appliances or electronics.",
        "Take advantage of local recycling and repair cafes.",
        "Try to combine errands into one trip to reduce travel emissions.",
    ],
    'CA': [
        "Check for provincial or federal incentives for home energy retrofits.",
        "Use cold-climate efficient appliances and LED lighting.",
        "Reduce food waste by planning meals and composting if available.",
    ],
    'AU': [
        "Investigate solar rebates and feed-in tariff programs in your state.",
        "Use drought-resistant landscaping to reduce water and energy needs.",
        "Cut down on air conditioning by using fans and shade cloth.",
    ],
    'IN': [
        "Use energy-efficient fans, lighting, and water pumps.",
        "Choose public transport, car-pooling, or bicycles when possible.",
        "Look for community recycling and upcycling programs.",
    ],
}

DAILY_TIPS = [
    "Turn off lights when you leave a room and use natural daylight whenever possible.",
    "Unplug chargers and electronics when not in use to avoid phantom power drain.",
    "Use a reusable water bottle and avoid single-use plastics whenever you can.",
    "Wash clothes in cold water and only run full laundry loads.",
    "Air-dry clothes when the weather allows to save energy.",
    "Choose plant-based meals a few times a week to lower food-related emissions.",
    "Take a short walk or bike ride instead of driving for local errands.",
]

RESOURCE_LINKS = {
    'US': [
        {"title": "EPA Energy Saver", "url": "https://www.energy.gov/energysaver"},
        {"title": "Recycling Basics", "url": "https://www.epa.gov/recycle"},
    ],
    'UK': [
        {"title": "UK Energy Saving Trust", "url": "https://energysavingtrust.org.uk"},
        {"title": "Recycle Now", "url": "https://www.recyclenow.com"},
    ],
    'EU': [
        {"title": "European Environment Agency", "url": "https://www.eea.europa.eu"},
        {"title": "EU Energy Efficiency", "url": "https://energy.ec.europa.eu"},
    ],
    'CA': [
        {"title": "Natural Resources Canada", "url": "https://www.nrcan.gc.ca"},
        {"title": "Recycle BC", "url": "https://www.recyclebc.ca"},
    ],
    'AU': [
        {"title": "Your Home Guide", "url": "https://www.yourhome.gov.au"},
        {"title": "Recycle Near You", "url": "https://recyclingnearyou.com.au"},
    ],
    'IN': [
        {"title": "Bureau of Energy Efficiency", "url": "https://beeindia.gov.in"},
        {"title": "Swachh Bharat", "url": "https://swachhbharat.mygov.in"},
    ],
}

BUSINESS_SUGGESTIONS = [
    "Track energy use across your workspace and set measurable reduction goals.",
    "Promote flexible work options and commuting incentives for employees.",
    "Adopt efficient office equipment, reduce single-use supplies, and repurpose materials.",
]

BUSINESS_RESOURCES = [
    {"title": "Energy Star for Business", "url": "https://www.energystar.gov/buildings"},
    {"title": "EPA Green Business", "url": "https://www.epa.gov/green-business"},
    {"title": "UK Green Business Directory", "url": "https://www.gov.uk/guidance/government-green-business"},
]


def get_suggestions(total_weekly, region=None, user_type=None):
    suggestions = []
    if total_weekly < 50:
        suggestions.extend([
            "Keep up the good work: use LED bulbs and sleep your devices when not in use.",
            "Try reducing unnecessary car trips by planning errands in one outing.",
            "Recycling and composting can cut waste emissions even further.",
        ])
    elif total_weekly <= 150:
        suggestions.extend([
            "Consider switching to energy-efficient appliances and unplugging chargers.",
            "Use public transport, carpooling, or active travel for short trips.",
            "Reduce food and packaging waste by buying only what you need.",
        ])
    else:
        suggestions.extend([
            "Look into bigger changes like home insulation or upgrading to a more efficient vehicle.",
            "Consider a home energy audit or a business energy review.",
            "Set a regular recycling and composting routine to cut down waste.",
        ])
    if region:
        region = region.upper()
        suggestions.extend(REGION_SUGGESTIONS.get(region, ["Use local incentives and programs for energy savings."]))
    if user_type and str(user_type).strip().lower() in ('professional', 'business'):
        suggestions.extend(BUSINESS_SUGGESTIONS)
        suggestions.extend([
            "Measure emissions by employee or by square foot to track business progress.",
            "Encourage remote or hybrid work to reduce commuting emissions.",
            "Switch to low-carbon office supplies and reduce single-use items.",
        ])
    return suggestions


def get_daily_tip():
    tip_index = date.today().day % len(DAILY_TIPS)
    return DAILY_TIPS[tip_index]


def get_resource_links(region=None, user_type=None):
    links = []
    if region:
        region = region.upper()
        links.extend(RESOURCE_LINKS.get(region, []))
    if user_type and str(user_type).strip().lower() in ('professional', 'business'):
        links.extend(BUSINESS_RESOURCES)
    return links


def format_suggestions(suggestions):
    if not suggestions:
        return ""
    lines = ["Suggested ideas:"]
    for item in suggestions:
        lines.append(f"- {item}")
    return "\n".join(lines)


def format_daily_tip(tip):
    return f"Daily tip: {tip}"


def format_resources(resources):
    if not resources:
        return ""
    lines = ["Learn more:"]
    for item in resources:
        lines.append(f"- {item['title']}: {item['url']}")
    return "\n".join(lines)


def save_weekly_record(csv_path, results, notes=""):
    """Append a weekly record to a CSV file. Creates file with header if needed."""
    exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(["date", "car_kg", "electricity_kg", "waste_kg", "total_weekly_kg", "notes"])
        writer.writerow([date.today().isoformat(), results['car'], results['electricity'], results['waste'], results['total_weekly'], notes])


def read_history(csv_path):
    """Read tracker CSV and return list of records with numeric fields.

    Returns list of dicts: {date, car, electricity, waste, total_weekly, notes}
    If the file doesn't exist, returns an empty list.
    """
    if not os.path.exists(csv_path):
        return []
    records = []
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                records.append({
                    'date': row.get('date', ''),
                    'car': float(row.get('car_kg', 0.0)),
                    'electricity': float(row.get('electricity_kg', 0.0)),
                    'waste': float(row.get('waste_kg', 0.0)),
                    'total_weekly': float(row.get('total_weekly_kg', 0.0)),
                    'notes': row.get('notes', ''),
                })
            except (ValueError, TypeError):
                continue
    return records


def display_ascii_trend(records, key='total_weekly', limit=12, max_width=40):
    """Print a simple ASCII bar chart for the last `limit` records.

    The chart scales the longest value to `max_width` characters.
    """
    if not records:
        print("No history found to display.")
        return

    slice_records = records[-limit:]
    values = [r.get(key, 0.0) for r in slice_records]
    max_val = max(values) if values else 0.0
    if max_val == 0:
        max_val = 1.0

    print("\n=== Recent carbon footprint (kg CO2) ===")
    for r in slice_records:
        val = r.get(key, 0.0)
        bar_len = int((val / max_val) * max_width)
        bar = '█' * bar_len
        label = f"{r.get('date','')}: {val:.2f}"
        print(f"{label:<25} {bar}")
    print("========================================\n")


def history_cli(csv_path='tracker_history.csv'):
    records = read_history(csv_path)
    if not records:
        print("No history file found (tracker_history.csv). Try saving a record first.")
        return
    try:
        n = int(input("How many recent weeks to show? (default 12): ") or 12)
    except ValueError:
        n = 12
    display_ascii_trend(records, limit=n)


def _input_float(prompt_text):
    """Simple prompt that treats empty input as zero and invalid input as zero."""
    raw = input(prompt_text + " (leave blank for 0): ")
    return _to_float(raw, 0.0)


def interactive_main():
    print("=== Welcome to the Sustainability Carbon Footprint Tracker ===")
    print("Please enter your consumption data (weekly unless noted otherwise).\n")

    # Distance unit: miles or kilometers
    du = input("Distance unit — enter 'mi' for miles or 'km' for kilometers (default mi): ")
    if not du.strip():
        du = 'mi'
    miles = _input_float(f"Enter distance driven per week ({du}): ")

    # Electricity: allow either kWh/month or dollar amount per month
    kwh = _input_float("Enter electricity used per month (kWh)")
    electricity_dollars = None
    price = DEFAULT_PRICE_PER_KWH
    if kwh == 0.0:
        edollars = _input_float("Or enter electricity bill amount per month in $ (optional)")
        if edollars:
            electricity_dollars = edollars
            p = _input_float(f"Enter price per kWh to use (leave blank to choose a country average ${DEFAULT_PRICE_PER_KWH}): ")
            if p:
                price = p
                price_region = None
            else:
                # Let user pick a region to use a national average
                print("Choose a region for average price per kWh (press Enter for US):")
                for i, code in enumerate(sorted(NATIONAL_PRICE_PER_KWH.keys()), start=1):
                    print(f"  {i}. {code} (~${NATIONAL_PRICE_PER_KWH[code]:.2f}/kWh)")
                sel = input("Enter number or press Enter for US: ")
                price_region = None
                try:
                    if sel.strip() == "":
                        price_region = 'US'
                    else:
                        idx = int(sel.strip()) - 1
                        keys = sorted(NATIONAL_PRICE_PER_KWH.keys())
                        if 0 <= idx < len(keys):
                            price_region = keys[idx]
                except Exception:
                    price_region = 'US'

    # Waste: choose unit (kg or lb) or enter bags
    wu = input("Waste unit — enter 'kg' or 'lb' for pounds (default kg): ")
    if not wu.strip():
        wu = 'kg'
    waste = _input_float(f"Enter total waste generated per week ({wu}): ")
    waste_bags = None
    avg_bag = DEFAULT_BAG_WEIGHT_KG
    avg_bag_unit = 'kg'
    if waste == 0.0:
        wb = _input_float("Or enter number of waste bags per week (optional)")
        if wb:
            waste_bags = wb
            ab = _input_float(f"Average bag weight (enter number, default {DEFAULT_BAG_WEIGHT_KG}): ")
            ab_unit = input("Is that in 'kg' or 'lb'? (default kg): ")
            if not ab_unit.strip():
                ab_unit = 'kg'
            if ab:
                avg_bag = ab
                avg_bag_unit = ab_unit

    results = calculate_weekly_emissions(miles,
                                         kwh_per_month=kwh,
                                         waste_kg_per_week=waste,
                                         electricity_dollars_per_month=electricity_dollars,
                                         price_per_kwh=price,
                                         electricity_price_region=locals().get('price_region', None),
                                         waste_bags_per_week=waste_bags,
                                         avg_bag_weight_kg=avg_bag,
                                         distance_unit=du,
                                         waste_unit=wu,
                                         avg_bag_weight_unit=avg_bag_unit)
    print("\n" + format_results(results))

    suggestion_region = input("Enter a region code for local tips/resources (US/UK/EU/CA/AU/IN) or press Enter to skip: ")
    region_for_suggestions = suggestion_region.strip() or locals().get('price_region', None)
    if region_for_suggestions:
        print(f"\nUsing {region_for_suggestions.upper()} for localized tips and resources.")
    else:
        print("\nUsing general tips and resources.")

    suggestions = get_suggestions(results['total_weekly'], region=region_for_suggestions)
    daily_tip = format_daily_tip(get_daily_tip())
    resources_text = format_resources(get_resource_links(region=region_for_suggestions))

    print("\n" + format_suggestions(suggestions))
    print("\n" + daily_tip)
    if resources_text:
        print("\n" + resources_text)

    save = input("Would you like to save this weekly record to tracker_history.csv? (y/N): ")
    if save.strip().lower().startswith("y"):
        save_weekly_record("tracker_history.csv", results)
        print("Saved to tracker_history.csv")
    # Offer to view history after saving or by request
    view = input("Would you like to view history/trends now? (y/N): ")
    if view.strip().lower().startswith("y"):
        history_cli()


if __name__ == "__main__":
    interactive_main()