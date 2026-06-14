from flask import Flask, request, redirect, url_for, render_template_string
from tracker import (
    calculate_weekly_emissions,
    calculate_monthly_estimate,
    save_weekly_record,
    read_history,
    summarize_history,
    get_suggestions,
    get_daily_tip,
    get_resource_links,
    format_suggestions,
    format_daily_tip,
    format_resources,
)

app = Flask(__name__)

def format_input_summary(miles, distance_unit, kwh, edollars, price_per_kwh, price_region, waste, waste_unit, waste_bags, avg_bag, user_type, suggestion_region, business_name, employee_count, office_sqft, business_miles, notes):
    parts = []
    parts.append(f"User type: {user_type.capitalize()}")
    parts.append(f"Distance: {miles or '0'} {distance_unit}")
    if kwh:
        parts.append(f"Electricity: {kwh} kWh per month")
    elif edollars:
        price_text = f"${price_per_kwh}/kWh" if price_per_kwh else (f"{price_region} average" if price_region else "default average")
        parts.append(f"Electricity bill: ${edollars} per month using {price_text}")
    else:
        parts.append("Electricity: 0 kWh per month")

    if waste:
        parts.append(f"Waste: {waste} {waste_unit} per week")
    if waste_bags:
        avg_bag_text = f" at {avg_bag} {waste_unit} per bag" if avg_bag else ""
        parts.append(f"Waste bags: {waste_bags} bags/week{avg_bag_text}")
    if not waste and not waste_bags:
        parts.append("Waste: 0 per week")

    if suggestion_region:
        parts.append(f"Suggestion region: {suggestion_region}")
    if user_type == 'business':
        parts.append(f"Company/team: {business_name or 'N/A'}")
        parts.append(f"Employees on site: {employee_count or 'N/A'}")
        if office_sqft:
            parts.append(f"Office space: {office_sqft} sqft")
        if business_miles:
            parts.append(f"Business travel: {business_miles} miles/week")
    if notes:
        parts.append(f"Notes: {notes}")
    return "\n".join(parts)

INDEX_HTML = """
<!doctype html>
<title>Carbon Tracker</title>
<style>
  body { font-family: Arial, sans-serif; background: #f2f8fb; color: #1b263b; margin: 0; padding: 1rem; }
  h1, h2 { color: #0d3b66; }
  form { background: white; border-radius: 16px; box-shadow: 0 10px 25px rgba(13, 59, 102, 0.12); padding: 24px; max-width: 700px; margin: 0 auto; }
  label { display: block; margin: 0.8rem 0 0.4rem; }
  input, select { width: 100%; max-width: 320px; padding: 8px 10px; border: 1px solid #d9e2ec; border-radius: 8px; }
  button { background: #0d3b66; color: white; padding: 10px 18px; border: none; border-radius: 10px; cursor: pointer; margin-top: 1rem; }
  button:hover { background: #174a7a; }
  .section-title { margin-top: 1.4rem; font-size: 1.05rem; color: #0d3b66; }
  .link-row { margin-top: 1.2rem; }
</style>
<h1>Sustainability Carbon Tracker</h1>
<form method="post" action="/submit">
    <label>User type: <select name="user_type" id="user_type"><option value="individual">Individual</option><option value="business">Business</option></select></label><br>
    <div id="business_fields" style="display:none; padding: 16px; background: #f8fbff; border: 1px solid #d9e2ec; border-radius: 14px; margin-top: 0.8rem;">
      <strong>Business details</strong>
      <p style="margin: 0.6rem 0 1rem; color: #334e68; font-size: 0.95rem;">Use this section for workplace emissions, team commuting, and business travel.</p>
      <label>Company or team name: <input name="business_name" type="text"></label><br>
      <label>Employees on site: <input name="employee_count" type="number" min="0"></label><br>
      <label>Office square footage (optional): <input name="office_sqft" type="number" step="any"></label><br>
      <label>Business travel miles per week: <input name="business_miles" type="number" step="any"></label><br>
    </div>
    <label>Miles driven per week: <input name="miles" type="number" step="any"></label><br>
    <label>Distance unit: <select name="distance_unit"><option value="mi">Miles</option><option value="km">Kilometers</option></select></label><br>
    <hr>
    <strong>Electricity</strong><br>
    <label>Electricity per month (kWh): <input name="kwh" type="number" step="any"></label><br>
    <label>Or electricity bill $ per month: <input name="edollars" type="number" step="any"></label><br>
    <label>Price per kWh (if using $): <input name="price_per_kwh" type="number" step="any" value="0.15"></label><br>
    <label>Or choose country average:
        <select name="price_region">
            <option value="">(none)</option>
            <option value="US">US</option>
            <option value="UK">UK</option>
            <option value="EU">EU</option>
            <option value="CA">CA</option>
            <option value="AU">AU</option>
            <option value="IN">IN</option>
        </select>
    </label><br>
    <label>Suggestion region: <select name="suggestion_region"><option value="">(use country average if available)</option><option value="US">US</option><option value="UK">UK</option><option value="EU">EU</option><option value="CA">CA</option><option value="AU">AU</option><option value="IN">IN</option></select></label><br>
    <hr>
    <strong>Waste</strong><br>
    <label>Waste per week: <input name="waste" type="number" step="any"></label>
    <label>Unit for both waste and bag weight: <select name="waste_unit" id="waste_unit"><option value="kg">kg</option><option value="lb">lb</option></select></label><br>
    <label>Or # of waste bags per week: <input name="waste_bags" type="number" step="any"></label><br>
    <label>Avg bag weight: <input name="avg_bag" type="number" step="any" value="5.0"></label>
    <span id="avg_bag_unit_label">kg</span><br>
    <hr>
    <label>Notes: <input name="notes" type="text"></label><br>
    <button type="submit">Calculate & Save</button>
</form>
<p><a href="/history">View saved history</a> • <a href="/business">Business Dashboard</a></p>
<script>
    // Auto-fill price_per_kwh when a region is selected
    const priceMap = { US:0.15, UK:0.34, EU:0.25, CA:0.16, AU:0.30, IN:0.09 };
    document.addEventListener('DOMContentLoaded', function(){
        const sel = document.querySelector('select[name="price_region"]');
        const priceInput = document.querySelector('input[name="price_per_kwh"]');
        const wasteUnit = document.querySelector('select[name="waste_unit"]');
        const avgBagLabel = document.getElementById('avg_bag_unit_label');
        const userType = document.getElementById('user_type');
        const businessFields = document.getElementById('business_fields');
        if (sel && priceInput) {
            sel.addEventListener('change', function(){
                const v = sel.value;
                if (v && priceMap[v]) {
                    priceInput.value = priceMap[v];
                }
            });
        }
        if (wasteUnit && avgBagLabel) {
            wasteUnit.addEventListener('change', function(){
                avgBagLabel.textContent = wasteUnit.value;
            });
        }
        if (userType && businessFields) {
            const updateBusinessFields = () => {
                if (userType.value === 'business') {
                    businessFields.style.display = 'block';
                } else {
                    businessFields.style.display = 'none';
                }
            };
            updateBusinessFields();
            userType.addEventListener('change', updateBusinessFields);
        }
    });
</script>
"""

RESULT_HTML = """
<!doctype html>
<title>Result</title>
<style>
  body { font-family: Arial, sans-serif; background: #eef7ff; color: #102a43; margin: 0; padding: 1rem; }
  h1, h2 { color: #0d3b66; }
  .container { max-width: 860px; margin: 0 auto; }
  .card { background: white; border-radius: 18px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.08); padding: 22px; margin-bottom: 18px; }
  .status-low { border-left: 8px solid #2e7d32; }
  .status-medium { border-left: 8px solid #f9a825; }
  .status-high { border-left: 8px solid #c62828; }
  .summary-pre, .suggestion-pre { white-space: pre-wrap; background: #f0f7ff; padding: 16px; border-radius: 12px; border: 1px solid #dbe9f9; }
  table { border-collapse: collapse; width: 100%; margin-top: 0.75rem; }
  th, td { border: 1px solid #cfd8dc; padding: 10px; text-align: left; }
  th { background: #f8fbff; }
  .link-row { margin-top: 1rem; }
  a { color: #0d3b66; text-decoration: none; }
  a:hover { text-decoration: underline; }
</style>
<div class="container">
  <h1>Weekly Carbon Results</h1>
  <div class="card {{status_class}}">
    <h2>Result status</h2>
    <p>{{status_text}}</p>
  </div>
  <div class="card">
    <h2>Input summary</h2>
    <div class="summary-pre">{{input_summary_text}}</div>
  </div>
  <div class="card">
    <h2>Calculated results</h2>
    <div class="summary-pre">{{results_text}}</div>
  </div>
  {% if user_type and user_type != 'individual' %}
  <div class="card">
    <h2>Professional insights</h2>
    <p>Business users get tailored suggestions and resources to support energy efficiency, employee commuting, and workspace sustainability.</p>
    <div class="summary-pre">
      <strong>Business metrics:</strong>
      <div style="margin-top: 0.5rem;">
        Annualized footprint: {{ annual_footprint }} kg CO2
      </div>
      {% if employee_count %}
        <div>Employees on site: {{ employee_count }}</div>
      {% endif %}
      {% if annual_per_employee %}
        <div>Annual emissions per employee: {{ annual_per_employee }} kg CO2</div>
      {% endif %}
      {% if office_sqft %}
        <div>Office size: {{ office_sqft }} sqft</div>
      {% endif %}
      {% if annual_per_sqft %}
        <div>Annual emissions per sqft: {{ annual_per_sqft }} kg CO2</div>
      {% endif %}
    </div>
    {% if business_actions %}
    <div class="summary-pre" style="margin-top: 1rem;">
      <strong>Business action plan:</strong>
      {% for action in business_actions %}
        - {{ action }}
      {% endfor %}
    </div>
    {% endif %}
  </div>
  {% endif %}
  {% if history_summary %}
  <div class="card">
    <h2>Historical summary</h2>
    <p>Recorded <strong>{{history_summary.count}}</strong> weeks. Average weekly footprint: <strong>{{history_summary.average_weekly}} kg CO2</strong>. Average monthly footprint: <strong>{{history_summary.average_monthly}} kg CO2</strong>.</p>
    <table>
      <tr><th>Date</th><th>Weekly total (kg)</th><th>Monthly estimate (kg)</th></tr>
      {% for row in history_monthly_rows %}
      <tr>
        <td>{{row.date}}</td>
        <td>{{"%.2f"|format(row.weekly)}}</td>
        <td>{{"%.2f"|format(row.monthly)}}</td>
      </tr>
      {% endfor %}
    </table>
  </div>
  {% endif %}
  {% if suggestions_text %}
  <div class="card">
    <h2>Suggested ideas</h2>
    <div class="suggestion-pre">{{suggestions_text}}</div>
  </div>
  {% endif %}
  {% if daily_tip %}
  <div class="card">
    <h2>Daily tip</h2>
    <p><strong>{{daily_tip}}</strong></p>
  </div>
  {% endif %}
  {% if resources_text %}
  <div class="card">
    <h2>Learn more</h2>
    <div class="suggestion-pre">{{resources_text}}</div>
  </div>
  {% endif %}
  <p class="link-row"><a href="/">Back</a> • <a href="/history">View history</a>{% if user_type and user_type != 'individual' %} • <a href="/business">Business Dashboard</a>{% endif %}</p>
</div>
"""

HISTORY_HTML = """
<!doctype html>
<title>History</title>
<style>
  body { font-family: Arial, sans-serif; background: #f4fafc; color: #102a43; margin: 0; padding: 1rem; }
  h1, h2 { color: #0d3b66; }
  .container { max-width: 860px; margin: 0 auto; }
  .card { background: white; border-radius: 18px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.08); padding: 22px; margin-bottom: 18px; }
  table { border-collapse: collapse; width: 100%; margin-top: 0.75rem; }
  th, td { border: 1px solid #cfd8dc; padding: 10px; text-align: left; }
  th { background: #f8fbff; }
  .chart-note { margin-top: 0.5rem; color: #334e68; }
  .status-low { background: rgba(46, 125, 50, 0.09); }
  .status-medium { background: rgba(249, 168, 37, 0.12); }
  .status-high { background: rgba(198, 40, 40, 0.12); }
  .link-row { margin-top: 1rem; }
</style>
<div class="container">
  <h1>Saved Weekly History</h1>
  {% if records %}
  <div class="card">
    <h2>History table</h2>
    <table>
      <tr><th>Date</th><th>Car (kg)</th><th>Electricity (kg)</th><th>Waste (kg)</th><th>Total (kg)</th><th>Notes</th></tr>
      {% for r in records %}
      <tr class="{% if r.total_weekly < 50 %}status-low{% elif r.total_weekly <= 150 %}status-medium{% else %}status-high{% endif %}">
        <td>{{r.date}}</td>
        <td>{{"%.2f"|format(r.car)}}</td>
        <td>{{"%.2f"|format(r.electricity)}}</td>
        <td>{{"%.2f"|format(r.waste)}}</td>
        <td>{{"%.2f"|format(r.total_weekly)}}</td>
        <td>{{r.notes}}</td>
      </tr>
      {% endfor %}
    </table>
  </div>
  {% if chart_data %}
  <div class="card">
    <h2>Weekly footprint trend</h2>
    <svg width="100%" height="280" viewBox="0 0 860 280" role="img" aria-label="Weekly carbon footprint chart">
      <text x="20" y="30" font-size="16" fill="#0d3b66">Weekly total (kg CO2)</text>
      {% for bar in chart_data %}
        <rect x="{{bar.x}}" y="{{bar.y}}" width="{{bar.width}}" height="{{bar.height}}" fill="{{bar.color}}"></rect>
        <text x="{{bar.x + (bar.width / 2)}}" y="255" font-size="10" text-anchor="middle" fill="#102a43">{{bar.label}}</text>
      {% endfor %}
    </svg>
    <p class="chart-note">Colored bars show the size of each week’s footprint. Green is lower, amber is average, and red shows higher emissions.</p>
  </div>
  {% endif %}
  {% else %}
  <div class="card">
    <p>No history found. Save a record first from the <a href="/">main page</a>.</p>
  </div>
  {% endif %}
  <p class="link-row"><a href="/">Back</a> • <a href="/business">Business Dashboard</a></p>
</div>
"""

BUSINESS_HTML = """
<!doctype html>
<title>Business Carbon Report</title>
<style>
  body { font-family: Arial, sans-serif; background: #e8f2f7; color: #0d3b66; margin: 0; padding: 1.5rem; }
  h1 { color: #0d3b66; text-align: center; margin-bottom: 0.5rem; }
  .container { max-width: 1000px; margin: 0 auto; }
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }
  .kpi-tile { background: white; padding: 20px; border-radius: 14px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); text-align: center; border-top: 4px solid #0d3b66; }
  .kpi-value { font-size: 28px; font-weight: bold; color: #174a7a; margin: 10px 0; }
  .kpi-label { font-size: 12px; text-transform: uppercase; color: #667d94; letter-spacing: 0.5px; }
  .card { background: white; border-radius: 14px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); padding: 24px; margin-bottom: 20px; }
  h2 { color: #0d3b66; border-bottom: 2px solid #dbe9f9; padding-bottom: 12px; }
  table { width: 100%; border-collapse: collapse; margin-top: 12px; }
  th, td { padding: 10px; text-align: left; border: 1px solid #dbe9f9; }
  th { background: #f0f7ff; font-weight: 600; color: #0d3b66; }
  .status-low { background: rgba(46, 125, 50, 0.08); }
  .status-medium { background: rgba(249, 168, 37, 0.1); }
  .status-high { background: rgba(198, 40, 40, 0.1); }
  svg { max-width: 100%; height: auto; }
  .chart-note { margin-top: 0.75rem; font-size: 0.9rem; color: #667d94; }
  .link-row { text-align: center; margin-top: 1.5rem; }
  a { color: #0d3b66; text-decoration: none; margin: 0 12px; }
  a:hover { text-decoration: underline; }
  .no-data { color: #667d94; font-style: italic; }
</style>
<div class="container">
  <h1>Business Carbon Dashboard</h1>
  {% if not records %}
  <div class="card">
    <p class="no-data">No history found. Save business emissions records from the <a href="/">main page</a> to see your dashboard.</p>
  </div>
  {% else %}
  <div class="kpi-grid">
    <div class="kpi-tile">
      <div class="kpi-label">Weekly Average</div>
      <div class="kpi-value">{{ average_weekly|round(1) }}</div>
      <div style="font-size: 0.85rem; color: #667d94;">kg CO2</div>
    </div>
    <div class="kpi-tile">
      <div class="kpi-label">Annual Projection</div>
      <div class="kpi-value">{{ (average_weekly * 52)|round(0)|int }}</div>
      <div style="font-size: 0.85rem; color: #667d94;">kg CO2</div>
    </div>
    {% if per_employee %}
    <div class="kpi-tile">
      <div class="kpi-label">Per Employee (Annual)</div>
      <div class="kpi-value">{{ per_employee|round(0)|int }}</div>
      <div style="font-size: 0.85rem; color: #667d94;">kg CO2</div>
    </div>
    {% endif %}
    {% if per_sqft %}
    <div class="kpi-tile">
      <div class="kpi-label">Per Sqft (Annual)</div>
      <div class="kpi-value">{{ per_sqft|round(2) }}</div>
      <div style="font-size: 0.85rem; color: #667d94;">kg CO2</div>
    </div>
    {% endif %}
  </div>

  <div class="card">
    <h2>Weekly Emissions Trend</h2>
    <svg width="100%" height="300" viewBox="0 0 920 300" role="img" aria-label="Weekly carbon emissions trend">
      <text x="20" y="25" font-size="14" fill="#0d3b66" font-weight="600">Weekly Total (kg CO2)</text>
      <line x1="50" y1="50" x2="50" y2="250" stroke="#cfd8dc" stroke-width="2"></line>
      <line x1="50" y1="250" x2="900" y2="250" stroke="#cfd8dc" stroke-width="2"></line>
      {% for bar in chart_data %}
        <rect x="{{bar.x}}" y="{{bar.y}}" width="{{bar.width}}" height="{{bar.height}}" fill="{{bar.color}}" opacity="0.8"></rect>
        <text x="{{bar.x + (bar.width / 2)}}" y="270" font-size="9" text-anchor="middle" fill="#667d94">{{bar.label}}</text>
      {% endfor %}
    </svg>
    <p class="chart-note">Green (&lt;50 kg) = excellent | Amber (50–150 kg) = average | Red (&gt;150 kg) = review needed</p>
  </div>

  <div class="card">
    <h2>Emissions Breakdown (Last Record)</h2>
    <table>
      <tr>
        <th>Category</th>
        <th>Emissions (kg CO2)</th>
        <th>% of Total</th>
      </tr>
      <tr>
        <td>Travel</td>
        <td>{{ last_record.car|round(2) }}</td>
        <td>{{ ((last_record.car / last_record.total_weekly) * 100)|round(1) }}%</td>
      </tr>
      <tr>
        <td>Electricity</td>
        <td>{{ last_record.electricity|round(2) }}</td>
        <td>{{ ((last_record.electricity / last_record.total_weekly) * 100)|round(1) }}%</td>
      </tr>
      <tr>
        <td>Waste</td>
        <td>{{ last_record.waste|round(2) }}</td>
        <td>{{ ((last_record.waste / last_record.total_weekly) * 100)|round(1) }}%</td>
      </tr>
      <tr style="background: #f0f7ff; font-weight: 600;">
        <td>Total</td>
        <td>{{ last_record.total_weekly|round(2) }}</td>
        <td>100%</td>
      </tr>
    </table>
  </div>

  <div class="card">
    <h2>Recent Records</h2>
    <table>
      <tr>
        <th>Date</th>
        <th>Travel</th>
        <th>Electricity</th>
        <th>Waste</th>
        <th>Total</th>
        <th>Status</th>
      </tr>
      {% for r in recent_records %}
      <tr class="{% if r.total_weekly < 50 %}status-low{% elif r.total_weekly <= 150 %}status-medium{% else %}status-high{% endif %}">
        <td>{{ r.date }}</td>
        <td>{{ r.car|round(2) }}</td>
        <td>{{ r.electricity|round(2) }}</td>
        <td>{{ r.waste|round(2) }}</td>
        <td><strong>{{ r.total_weekly|round(2) }}</strong></td>
        <td>
          {% if r.total_weekly < 50 %}✓ Low
          {% elif r.total_weekly <= 150 %}➣ Avg
          {% else %}⚠ High{% endif %}
        </td>
      </tr>
      {% endfor %}
    </table>
  </div>

  <div class="card">
    <h2>Action Steps</h2>
    <ul>
      <li>Monitor emissions trends week-over-week to identify cost-saving opportunities.</li>
      <li>Set targets to reduce per-employee or per-sqft emissions by 10% annually.</li>
      <li>Implement green commuting programs and renewable energy where feasible.</li>
      <li>Share monthly reports with leadership to track progress toward sustainability goals.</li>
    </ul>
  </div>
  {% endif %}

  <div class="link-row">
    <a href="/">← Back to Tracker</a> | <a href="/history">View Full History</a>
  </div>
</div>
"""

@app.route('/')
def index():
    return render_template_string(INDEX_HTML)


@app.route('/submit', methods=['POST'])
def submit():
    miles = request.form.get('miles', '')
    kwh = request.form.get('kwh', '')
    edollars = request.form.get('edollars', '')
    price_per_kwh = request.form.get('price_per_kwh', '')
    waste = request.form.get('waste', '')
    waste_bags = request.form.get('waste_bags', '')
    avg_bag = request.form.get('avg_bag', '')
    distance_unit = request.form.get('distance_unit', 'mi')
    waste_unit = request.form.get('waste_unit', 'kg')
    user_type = request.form.get('user_type', 'individual')
    suggestion_region = request.form.get('suggestion_region', '')
    business_name = request.form.get('business_name', '')
    employee_count = request.form.get('employee_count', '')
    office_sqft = request.form.get('office_sqft', '')
    business_miles = request.form.get('business_miles', '')
    notes = request.form.get('notes', '')

    # Prefer explicit kWh; if empty and edollars provided, pass dollars and price
    kwargs = {}
    if edollars:
        kwargs['electricity_dollars_per_month'] = edollars
        if price_per_kwh:
            kwargs['price_per_kwh'] = price_per_kwh
        elif request.form.get('price_region'):
            kwargs['electricity_price_region'] = request.form.get('price_region')
    if waste_bags:
        kwargs['waste_bags_per_week'] = waste_bags
    # avg_bag is passed explicitly below; do not duplicate into kwargs

    results = calculate_weekly_emissions(
        miles,
        kwh_per_month=kwh,
        waste_kg_per_week=waste,
        distance_unit=distance_unit,
        waste_unit=waste_unit,
        avg_bag_weight_kg=avg_bag,
        avg_bag_weight_unit=waste_unit,
        additional_miles_per_week=business_miles,
        **kwargs,
    )
    if results['total_weekly'] < 50:
        status_text = "Low footprint — you’re doing well. Keep going with small daily changes."
        status_class = "status-low"
    elif results['total_weekly'] <= 150:
        status_text = "Average footprint — there are easy wins to reduce your impact."
        status_class = "status-medium"
    else:
        status_text = "Higher footprint — consider reviewing travel, energy, and waste habits."
        status_class = "status-high"
    # Save the record
    try:
        save_weekly_record('tracker_history.csv', results, notes=notes)
        saved = True
    except Exception:
        saved = False

    history_records = read_history('tracker_history.csv')
    history_summary = summarize_history(history_records) if len(history_records) > 2 else None
    history_monthly_rows = [
        {
            'date': r['date'],
            'weekly': r['total_weekly'],
            'monthly': calculate_monthly_estimate(r['total_weekly']),
        }
        for r in history_records
    ] if len(history_records) > 2 else []

    # Reuse format_results to create readable text
    from tracker import format_results
    results_text = format_results(results)
    if saved:
        results_text = results_text + "\nSaved to tracker_history.csv"
    else:
        results_text = results_text + "\nFailed to save record."

    # Build a short conversion note to show assumptions used
    conversion_note = ""
    if 'electricity_dollars_per_month' in kwargs and kwargs.get('electricity_dollars_per_month'):
        dollars = kwargs.get('electricity_dollars_per_month')
        if kwargs.get('price_per_kwh'):
            conversion_note = f"Converted ${dollars}/month to kWh using explicit price ${kwargs.get('price_per_kwh')}/kWh."
        elif kwargs.get('electricity_price_region'):
            conversion_note = f"Converted ${dollars}/month using {kwargs.get('electricity_price_region')} average price per kWh."
        else:
            conversion_note = f"Converted ${dollars}/month using default price per kWh."

    if 'waste_bags_per_week' in kwargs and kwargs.get('waste_bags_per_week'):
        bags = kwargs.get('waste_bags_per_week')
        if avg_bag:
            conversion_note += (" " if conversion_note else "") + f"Assumed {avg_bag}{waste_unit}/bag for {bags} bags/week."
    if business_miles:
        conversion_note += (" " if conversion_note else "") + f"Included business travel of {business_miles} {distance_unit}/week in car emissions."

    annual_footprint = round(results['total_weekly'] * 52, 3)
    annual_per_employee = None
    annual_per_sqft = None
    if user_type == 'business':
        try:
            employee_count_val = float(employee_count) if employee_count else 0.0
        except ValueError:
            employee_count_val = 0.0
        try:
            office_sqft_val = float(office_sqft) if office_sqft else 0.0
        except ValueError:
            office_sqft_val = 0.0
        if employee_count_val > 0:
            annual_per_employee = round(annual_footprint / employee_count_val, 3)
        if office_sqft_val > 0:
            annual_per_sqft = round(annual_footprint / office_sqft_val, 4)

    business_actions = [
        "Set a reduction goal for emissions per employee or per square foot.",
        "Track energy use and waste each month to measure progress.",
        "Encourage green commuting and reduce business travel when possible.",
    ] if user_type == 'business' else []

    # Suggestions, daily tip, and resources
    region_for_suggestions = suggestion_region or request.form.get('price_region', '')
    suggestions = get_suggestions(results['total_weekly'], region=region_for_suggestions, user_type=user_type)
    daily_tip = format_daily_tip(get_daily_tip())
    resources_text = format_resources(get_resource_links(region=region_for_suggestions, user_type=user_type))
    suggestions_text = format_suggestions(suggestions)
    input_summary_text = format_input_summary(
        miles,
        distance_unit,
        kwh,
        edollars,
        price_per_kwh,
        request.form.get('price_region', ''),
        waste,
        waste_unit,
        waste_bags,
        avg_bag,
        user_type,
        suggestion_region,
        business_name,
        employee_count,
        office_sqft,
        business_miles,
        notes,
    )

    return render_template_string(
        RESULT_HTML,
        input_summary_text=input_summary_text,
        results_text=results_text,
        conversion_note=conversion_note,
        history_summary=history_summary,
        history_monthly_rows=history_monthly_rows,
        suggestions_text=suggestions_text,
        daily_tip=daily_tip,
        resources_text=resources_text,
        user_type=user_type,
        employee_count=employee_count,
        office_sqft=office_sqft,
        annual_footprint=annual_footprint,
        annual_per_employee=annual_per_employee,
        annual_per_sqft=annual_per_sqft,
        business_actions=business_actions,
    )


@app.route('/history')
def history():
    records = read_history('tracker_history.csv')
    chart_data = []
    if records:
        max_total = max((r['total_weekly'] for r in records), default=1.0)
        chart_width = 700
        chart_height = 200
        bar_width = 40
        spacing = 20
        for idx, record in enumerate(records):
            bar_height = int((record['total_weekly'] / max_total) * chart_height)
            x = 50 + idx * (bar_width + spacing)
            y = 220 - bar_height
            value = record['total_weekly']
            if value < 50:
                color = '#2e7d32'
            elif value <= 150:
                color = '#f9a825'
            else:
                color = '#c62828'
            chart_data.append({
                'x': x,
                'y': y,
                'width': bar_width,
                'height': bar_height,
                'label': record['date'][5:],
                'color': color,
            })
    return render_template_string(HISTORY_HTML, records=records, chart_data=chart_data)


@app.route('/business')
def business():
    records = read_history('tracker_history.csv')
    if not records:
        return render_template_string(BUSINESS_HTML, records=[])
    
    # Calculate KPIs
    average_weekly = sum(r['total_weekly'] for r in records) / len(records)
    last_record = records[-1]
    
    # Try to extract employee count and sqft from CSV notes if available
    # (For now, use None; could be extended to store in CSV or session)
    per_employee = None
    per_sqft = None
    
    # Build chart data
    chart_data = []
    if records:
        max_total = max((r['total_weekly'] for r in records), default=1.0)
        chart_width = 850
        chart_height = 180
        bar_width = 35
        spacing = 16
        for idx, record in enumerate(records):
            if max_total > 0:
                bar_height = int((record['total_weekly'] / max_total) * chart_height)
            else:
                bar_height = 0
            x = 50 + idx * (bar_width + spacing)
            y = 230 - bar_height
            value = record['total_weekly']
            if value < 50:
                color = '#2e7d32'
            elif value <= 150:
                color = '#f9a825'
            else:
                color = '#c62828'
            chart_data.append({
                'x': x,
                'y': y,
                'width': bar_width,
                'height': bar_height,
                'label': record['date'][5:10],  # MM-DD format
                'color': color,
            })
    
    recent_records = records[-10:] if len(records) > 10 else records
    
    return render_template_string(
        BUSINESS_HTML,
        records=records,
        average_weekly=average_weekly,
        per_employee=per_employee,
        per_sqft=per_sqft,
        chart_data=chart_data,
        last_record=last_record,
        recent_records=recent_records,
    )


if __name__ == '__main__':
    app.run(port=5000, debug=True)
