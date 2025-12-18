from flask import Flask, render_template_string, request
import requests
from datetime import timedelta, date
from datetime import datetime, timedelta

app = Flask(__name__)

# =====================================================
# HOME PAGE
# =====================================================
@app.route("/")
def home():
    return render_template_string("""
    <!DOCTYPE html>
<html>
<head>
    <title>Currency Analysis Toolkit</title>
    <style>
        body { font-family: Arial; text-align: center; background: #eef4ff; padding: 100px; }
        h1 { font-size: 42px; color: #0a3fa8; }
        .btn {
            display: inline-block;
            margin: 20px;
            padding: 20px 50px;
            font-size: 22px;
            background: #0a67c8;
            color: white;
            text-decoration: none;
            border-radius: 12px;
        }
        .btn:hover { background: #004a9f; }
    </style>
</head>
<body>
    <h1>Currency Analysis Toolkit</h1>
    <a class="btn" href="/converter">💱 Converter</a>
    <a class="btn" href="/trend">📈 Trend Analysis Graph</a>
    <a class="btn" href="/heatmap">🔥 Heatmap</a>
</body>
</html>
    """)

# =====================================================
# ------------------ CONVERTER ------------------------
# =====================================================
def convert_currency(amount, from_currency, to_currency):
    url = f"https://api.frankfurter.app/latest?from={from_currency.upper()}"
    response = requests.get(url)

    if response.status_code != 200:
        return None

    data = response.json()
    rates = data.get("rates", {})

    if to_currency.upper() not in rates:
        return None

    rate = rates[to_currency.upper()]
    return f"{amount} {from_currency.upper()} = {amount * rate:.2f} {to_currency.upper()}"

@app.route("/converter", methods=["GET", "POST"])
def converter():
    result = None

    if request.method == "POST":
        result = convert_currency(
            float(request.form["amount"]),
            request.form["from_currency"],
            request.form["to_currency"]
        )

    return render_template_string("""
   <!DOCTYPE html>
<html>
<head>
    <title>Currency Converter</title>
    <style>
        body {
            font-family: Arial;
            background: linear-gradient(135deg,#d5e8ff,#ffffff);
            display:flex;
            justify-content:center;
            align-items:center;
            height:100vh;
        }
        .container {
            width:900px;
            padding:30px;
            border-radius:18px;
            background:rgba(255,255,255,0.7);
            box-shadow:0 8px 30px rgba(0,0,0,0.18);
            animation:slideUp 1s;
        }
        @keyframes slideUp {
            from {transform:translateY(40px);opacity:0;}
            to {transform:translateY(0);opacity:1;}
        }
        h1 {
            text-align:center;
            color:#0a4fb3;
        }
        .converter-box {
            margin-top:20px;
            padding:20px;
            border-radius:14px;
            background:rgba(255,255,255,0.55);
            backdrop-filter:blur(12px);
        }
        .row {
            display:flex;
            gap:30px;
        }
        select, input[type="number"], input[type="text"] {
            width:100%;
            padding:10px;
            margin-top:5px;
            border-radius:8px;
            border:1px solid #c7c7c7;
        }
        button {
            margin-top:20px;
            padding:14px;
            width:100%;
            background:#0a67c8;
            color:white;
            border:none;
            border-radius:10px;
            cursor:pointer;
            font-size:18px;
            transition:0.3s;
        }
        button:hover {
            background:#004b9c;
            transform:translateY(-3px);
        }
        .result {
            margin-top:20px;
            padding:15px;
            background:#eef3ff;
            border-radius:10px;
            font-weight:bold;
            text-align:center;
            color:#0a3b8c;
            animation:fadeIn 1s;
        }
        @keyframes fadeIn {
            from {opacity:0;}
            to {opacity:1;}
        }
    </style>
</head>
<body>
<div class="container">
    <h1>Currency Converter</h1>
    <form method="POST">
        <div class="converter-box">
            <div class="row">
                <div>
                    <label>From Currency</label>
                    <select name="from_currency">
                        <option value="USD">USD - US Dollar</option>
                        <option value="INR">INR - Indian Rupee</option>
                        <option value="EUR">EUR - Euro</option>
                        <option value="GBP">GBP - British Pound</option>
                    </select>
                    <label>Amount</label>
                    <input type="number" name="amount" step="0.01" required>
                </div>
                <div>
                    <label>To Currency</label>
                    <select name="to_currency">
                        <option value="INR">INR - Indian Rupee</option>
                        <option value="USD">USD - US Dollar</option>
                        <option value="EUR">EUR - Euro</option>
                        <option value="GBP">GBP - British Pound</option>
                    </select>
                    <label>Converted Value</label>
                    <input type="text" value="{{ result }}" disabled>
                </div>
            </div>
            <button type="submit">Convert Now</button>
        </div>
    </form>

    {% if result %}
    <div class="result">{{ result }}</div>
    {% endif %}
</div>
</body>
</html>
    """, result=result)

# =====================================================
# ---------------- TREND ANALYSIS ---------------------
# =====================================================
CURRENCIES = {
    "USD": "US Dollar",
    "INR": "Indian Rupee",
    "EUR": "Euro",
    "GBP": "British Pound",
    "AUD": "Australian Dollar",
    "CNY": "Chinese Yuan"
}


import requests
from datetime import datetime, timedelta

def get_trend_data(start_date, end_date, from_currency, to_currency):
    """
    Fetch currency rates between start_date and end_date.
    Fill missing weekends/holidays with last known rate.
    Returns: dict {date: rate}, never None.
    """
    try:
        url = f"https://api.frankfurter.app/{start_date}..{end_date}?from={from_currency}&to={to_currency}"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except requests.exceptions.RequestException as e:
        print(f"API request failed: {e}")
        return {}

    rates_data = data.get("rates", {})
    if not rates_data:
        print("No rates returned, API may be down or invalid date range.")
        return {}

    # Generate continuous dictionary with last known rate
    result = {}
    last_known_rate = None
    current_date = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")

    while current_date <= end_dt:
        date_str = current_date.strftime("%Y-%m-%d")
        day_rates = rates_data.get(date_str)

        if day_rates and to_currency in day_rates:
            last_known_rate = day_rates[to_currency]
            result[date_str] = last_known_rate
        else:
            # Fill missing with last known rate if available
            if last_known_rate is not None:
                result[date_str] = last_known_rate
            else:
                # Look ahead for next available rate
                next_dt = current_date + timedelta(days=1)
                found = False
                while next_dt <= end_dt:
                    next_str = next_dt.strftime("%Y-%m-%d")
                    next_rates = rates_data.get(next_str)
                    if next_rates and to_currency in next_rates:
                        last_known_rate = next_rates[to_currency]
                        result[date_str] = last_known_rate
                        found = True
                        break
                    next_dt += timedelta(days=1)
                if not found:
                    result[date_str] = None  # No rate available
        current_date += timedelta(days=1)

    return result


@app.route("/trend", methods=["GET", "POST"])
def trend():
    dates = []
    values = []

    if request.method == "POST":
        rates = get_trend_data(
            request.form["start_date"],
            request.form["end_date"],
            request.form["from_currency"],
            request.form["to_currency"]
        )
        dates = sorted(rates.keys())
        values = [rates[d] for d in dates]

    return render_template_string("""
   <!DOCTYPE html>
<html>
<head>
    <title>Trend Analysis</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css">
    <script src="https://cdn.jsdelivr.net/npm/flatpickr"></script>

    <style>
        body { font-family:Arial; margin:40px; text-align:center; }
        h1 { animation:fadeIn 1.2s; }
        @keyframes fadeIn { from{opacity:0;} to{opacity:1;} }

        .box {
            padding:20px;
            width:400px;
            margin:auto;
            background:rgba(255,255,255,0.8);
            border-radius:12px;
            animation:slideUp 1s;
        }
        @keyframes slideUp {
            from{transform:translateY(40px);opacity:0;}
            to{transform:translateY(0);opacity:1;}
        }

        button {
            padding:10px 20px;
            margin-top:10px;
            border:none;
            border-radius:8px;
            background:#0a67c8;
            color:white;
            cursor:pointer;
            transition:0.3s;
        }
        button:hover {
            background:#004a9f;
            transform:scale(1.05);
        }
    </style>
</head>
<body>

<h1>Currency Trend Analysis</h1>

<form method="POST" class="box">
    <label>From Currency:</label>
    <select name="from_currency" required>
        {% for code,name in currencies.items() %}
        <option value="{{code}}" {% if code==selected_from %}selected{% endif %}>
            {{name}} ({{code}})
        </option>
        {% endfor %}
    </select><br><br>

    <label>To Currency:</label>
    <select name="to_currency" required>
        {% for code,name in currencies.items() %}
        <option value="{{code}}" {% if code==selected_to %}selected{% endif %}>
            {{name}} ({{code}})
        </option>
        {% endfor %}
    </select><br><br>

    <label>Start Date:</label>
    <input type="text" id="start_date" name="start_date" required><br><br>

    <label>End Date:</label>
    <input type="text" id="end_date" name="end_date" required><br><br>

    <button type="submit">Show Trend</button>
</form>

{% if dates %}
<h2>Trend Chart ({{ selected_from }} → {{ selected_to }})</h2>
<canvas id="chart" width="600" height="300"></canvas>

<script>
    const labels = {{ dates|safe }};
    const dataVals = {{ values|safe }};
    new Chart(document.getElementById('chart'), {
        type:'line',
        data:{
            labels:labels,
            datasets:[{
                label:"Trend",
                data:dataVals,
                borderWidth:3,
                borderColor:'blue',
                backgroundColor:'rgba(0,123,255,0.1)',
                tension:0.4
            }]
        },
        options:{ animation:{duration:1500} }
    });
</script>
{% endif %}

<script>
    flatpickr("#start_date",{dateFormat:"Y-m-d"});
    flatpickr("#end_date",{dateFormat:"Y-m-d"});
</script>

</body>
</html>
    """, dates=dates, values=values, currencies=CURRENCIES)

# =====================================================
# --------------------- HEATMAP -----------------------
# =====================================================
CODES = ["USD", "INR", "GBP", "JPY", "CNY", "EUR", "CAD", "AUD"]

def fetch_last_week_rates():
    symbols = ",".join([c for c in CODES if c != "USD"])
    day = date.today() - timedelta(days=1)
    data = []

    while len(data) < 7:
        response = requests.get(
            f"https://api.frankfurter.app/{day}?from=USD&to={symbols}"
        ).json()

        if "rates" in response:
            response["rates"]["USD"] = 1.0
            data.append((day, response["rates"]))

        day -= timedelta(days=1)

    return data[::-1]

def build_heatmap_table():
    rates = fetch_last_week_rates()
    first, last = rates[0][1], rates[-1][1]

    table = [[""] + CODES]

    for base in CODES:
        row = [base]
        for target in CODES:
            if base == target:
                row.append("-")
            else:
                percent = (
                    ((last[target] / last[base]) - (first[target] / first[base]))
                    / (first[target] / first[base])
                ) * 100
                row.append(f"{percent:+.2f}%")
        table.append(row)

    return table

@app.route("/heatmap")
def heatmap():
    table = build_heatmap_table()

    return render_template_string("""
    <!DOCTYPE html>
<html>
<head>
    <title>Currency Heatmap - Last Week</title>
    <style>
        body { font-family: Arial; margin: 40px; }
        table { border-collapse: collapse; width: 95%; }
        td, th {
            border: 1px solid #333;
            padding: 8px;
            text-align: center;
        }
        .positive { background-color: #c6f6c6; }
        .negative { background-color: #f6c6c6; }
    </style>
</head>
<body>

<h1>Currency 1-Week Change Heatmap</h1>

<form method="GET">
    <button type="submit">Last Week</button>
</form>

<br>

<table>
    {% for row in table %}
    <tr>
        {% for cell in row %}
            {% if cell.endswith('%') %}
                {% if cell.startswith('+') %}
                    <td class="positive">{{ cell }}</td>
                {% else %}
                    <td class="negative">{{ cell }}</td>
                {% endif %}
            {% else %}
                <td>{{ cell if cell else '-' }}</td>
            {% endif %}
        {% endfor %}
    </tr>
    {% endfor %}
</table>

</body>
</html>
    """, table=table)

# =====================================================
# MAIN
# =====================================================
if __name__ == "__main__":
    app.run(debug=True)