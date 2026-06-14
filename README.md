# Carbon Tracker

A user-friendly sustainability tracker for measuring and managing personal and business carbon footprints.

## Features

### Individual User Path
- Track weekly emissions from:
  - **Transport**: Miles driven (supports miles/km conversion)
  - **Electricity**: kWh usage or monthly bill amount
  - **Waste**: Weight or number of bags per week
- Region-aware pricing for electricity estimates
- Historical tracking with trend visualization
- Daily sustainability tips
- Region-specific resources and recommendations

### Business User Path
- Company/team name and employee count
- Office square footage tracking
- Business travel miles separate from regular commute
- Professional KPI dashboard showing:
  - Annual emissions projection
  - Emissions per employee
  - Emissions per square foot
  - Emissions breakdown by category (travel, electricity, waste)
- Dedicated business report with:
  - Weekly trend charts
  - Recent records table
  - Business action steps
- Actionable business sustainability recommendations

## Tech Stack

- **Backend**: Python 3.9+ with Flask
- **Data**: CSV-based history persistence
- **Frontend**: HTML/CSS/JavaScript (inline templates)
- **Testing**: pytest

## Getting Started

### Prerequisites
- Python 3.9+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/adriennefoster-cyber/carbon-tracker.git
cd carbon-tracker

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install flask

# Run tests
pytest -q
```

### Running the App

```bash
cd carbon-tracker
python web.py
```

The app will be available at `http://127.0.0.1:5000`

## Usage

### For Individuals
1. Select "Individual" as user type
2. Enter your weekly transport, electricity, and waste data
3. Choose your region for localized tips
4. View results with suggestions and historical trends

### For Businesses
1. Select "Business" as user type
2. Enter company details, employee count, and office size
3. Track business travel separately from commute
4. Access the business dashboard at `/business`
5. Monitor KPIs and implement action steps

## Project Structure

```
carbon-tracker/
├── carbon-tracker/
│   ├── web.py           # Flask app with routes and templates
│   ├── tracker.py       # Core emissions calculations
│   ├── tests/
│   │   └── test_tracker.py
│   └── scripts/
│       └── start_server.command
├── .venv/               # Virtual environment
├── .gitignore
├── README.md
└── tracker_history.csv  # Persisted user records (generated on first run)
```

## Emissions Factors

- **Car**: 0.404 kg CO2 per mile
- **Electricity**: 0.371 kg CO2 per kWh
- **Waste**: 1.25 kg CO2 per kg

## Routes

- `/` — Main form for entering emissions data
- `/submit` — Process form submission and display results
- `/history` — View full history with trends chart
- `/business` — Business-only dashboard with KPIs and analytics

## Contributing

Feel free to fork and submit pull requests!

## License

MIT

## Author

Adrienne Foster
