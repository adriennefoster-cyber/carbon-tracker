import sys
import os
import csv

# Ensure the parent directory (where tracker.py lives) is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from tracker import calculate_weekly_emissions, format_results, save_weekly_record


def test_calculate_basic():
    r = calculate_weekly_emissions(100, 350, 7)
    # values rounded to 3 decimals in the implementation
    assert round(r['total_weekly'], 3) == 81.613


def test_calculate_empty_strings():
    r = calculate_weekly_emissions("", "", "")
    assert r['car'] == 0.0
    assert r['electricity'] == 0.0
    assert r['waste'] == 0.0
    assert r['total_weekly'] == 0.0


def test_save_weekly_record(tmp_path):
    results = calculate_weekly_emissions(10, 100, 2)
    csv_file = tmp_path / "history.csv"
    save_weekly_record(str(csv_file), results, notes="unit test")

    # verify CSV contents
    with open(csv_file, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        assert len(rows) == 1
        row = rows[0]
        assert float(row['car_kg']) == results['car']
        assert float(row['total_weekly_kg']) == results['total_weekly']
        assert row['notes'] == 'unit test'


def test_electricity_dollars_conversion():
    # $15/month at $0.15/kWh => 100 kWh/month -> weekly electricity emissions = (100*0.371)/4
    r = calculate_weekly_emissions(0, 0, 0, electricity_dollars_per_month=15, price_per_kwh=0.15)
    expected_elec = (100 * 0.371) / 4.0
    assert round(r['electricity'], 3) == round(expected_elec, 3)


def test_waste_bags_conversion():
    # 2 bags/week at 5kg each -> 10 kg/week * 1.25 kgCO2/kg = 12.5 kg CO2
    r = calculate_weekly_emissions(0, 0, 0, waste_bags_per_week=2, avg_bag_weight_kg=5)
    assert round(r['waste'], 3) == round(10 * 1.25, 3)


def test_electricity_region_conversion():
    # $15/month, use US average $0.15/kWh -> 100 kWh/month
    r = calculate_weekly_emissions(0, 0, 0, electricity_dollars_per_month=15, price_per_kwh=None, electricity_price_region='US')
    expected_elec = (100 * 0.371) / 4.0
    assert round(r['electricity'], 3) == round(expected_elec, 3)


def test_distance_km_conversion():
    # 10 km/week -> 6.21371 miles -> car emissions = miles * 0.404
    r = calculate_weekly_emissions(10, 0, 0, distance_unit='km')
    expected_car = (10 * 0.621371) * 0.404
    assert round(r['car'], 3) == round(expected_car, 3)


def test_waste_pounds_conversion():
    # 10 lb/week -> 4.5359237 kg -> waste emissions = kg * 1.25
    r = calculate_weekly_emissions(0, 0, 10, waste_unit='lb')
    expected_waste_em = (10 * 0.45359237) * 1.25
    assert round(r['waste'], 3) == round(expected_waste_em, 3)
