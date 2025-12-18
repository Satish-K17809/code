import os, signal, subprocess
from flask import Flask, render_template_string, request
import requests
from datetime import date, timedelta, datetime
import webbrowser
from threading import Timer
import socket

# ---------------- Helper to kill process on port ----------------
def kill_port(port=5000):
    try:
        # Windows
        if os.name == 'nt':
            result = subprocess.run(f'netstat -ano | findstr :{port}', capture_output=True, text=True, shell=True)
            lines = result.stdout.strip().split('\n')
            for line in lines:
                parts = line.split()
                pid = parts[-1]
                subprocess.run(f'taskkill /PID {pid} /F', shell=True)
        else: # Unix
            result = subprocess.run(f'lsof -i :{port}', capture_output=True, text=True, shell=True)
            lines = result.stdout.strip().split('\n')[1:] # skip header
            for line in lines:
                pid = int(line.split()[1])
                os.kill(pid, signal.SIGKILL)
    except Exception as e:
        print(f"No process to kill on port {port} or failed: {e}")

kill_port(5000)

app = Flask(__name__)

# =================== DATA & UTILITIES ===================
CURRENCIES = {
    "USD": "US Dollar",
    "INR": "Indian Rupee",
    "EUR": "Euro",
    "GBP": "British Pound",
    "AUD": "Australian Dollar",
    "CNY": "Chinese Yuan"
}
CODES = list(CURRENCIES.keys())

# ---------------- Currency Converter ----------------
def convert_currency(amount, from_currency, to_currency):
    url = f"https://api.frankfurter.app/latest?from={from_currency}&to={to_currency}"
    resp = requests.get(url)
    if resp.status_code != 200:
        return None
    rate = resp.json()['rates'].get(to_currency.upper())
    if rate is None:
        return None
    return f"{amount} {from_currency.upper()} = {amount*rate:.2f} {to_currency.upper()}"

# ---------------- Trend Data ----------------
def get_trend_data(start_date, end_date, from_currency, to_currency):
    try:
        url = f"https://api.frankfurter.app/{start_date}..{end_date}?from={from_currency}&to={to_currency}"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except requests.exceptions.RequestException:
        return {}

    rates_data = data.get("rates", {})
    result = {}
    last_known = None
    current_date = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")

    while current_date <= end_dt:
        date_str = current_date.strftime("%Y-%m-%d")
        day_rates = rates_data.get(date_str)
        if day_rates and to_currency in day_rates:
            last_known = day_rates[to_currency]
            result[date_str] = last_known
        elif last_known is not None:
            result[date_str] = last_known
        current_date += timedelta(days=1)
    return result

# ---------------- Heatmap ----------------
def fetch_last_week_rates():
    symbols = ",".join([c for c in CODES if c != "USD"])
    day = date.today() - timedelta(days=1)
    data = []
    while len(data) < 7:
        response = requests.get(f"https://api.frankfurter.app/{day}?from=USD&to={symbols}").json()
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
                percent = ((last[target]/last[base]) - (first[target]/first[base]))/(first[target]/first[base])*100
                row.append(f"{percent:+.2f}%")
        table.append(row)
    return table

# =================== DASHBOARD ===================
@app.route('/', methods=['GET','POST'])
def dashboard():
    conv_result = ''
    trend_dates, trend_values = [], []

    if request.method == 'POST' and request.form.get('action') == 'convert':
        amt = float(request.form.get('amount',0))
        from_cur = request.form.get('from_currency')
        to_cur = request.form.get('to_currency')
        conv_result = convert_currency(amt, from_cur, to_cur)

    if request.method == 'POST' and request.form.get('action') == 'trend':
        start = request.form.get('start_date')
        end = request.form.get('end_date')
        from_cur = request.form.get('trend_from')
        to_cur = request.form.get('trend_to')
        trend = get_trend_data(start,end,from_cur,to_cur)
        trend_dates = sorted(trend.keys())
        trend_values = [trend[d] for d in trend_dates]

    heatmap_table = build_heatmap_table()

    return render_template_string(DASHBOARD_HTML,
        currencies=CURRENCIES,
        conv_result=conv_result,
        trend_dates=trend_dates,
        trend_values=trend_values,
        heatmap_table=heatmap_table
    )

# =================== DASHBOARD HTML ===================
# Includes Bootstrap hover effects, interactive Chart.js tooltips, and card layout
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Interactive Currency Dashboard</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script src="https://cdn.jsdelivr.net/npm/flatpickr"></script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css">
<style>
body{padding:20px;}
.card{margin-bottom:20px;transition:transform 0.3s;}
.card:hover{transform:scale(1.02);}
.sidebar-btn{cursor:pointer;margin-bottom:5px;}
.positive{background-color:#c6f6c6;}
.negative{background-color:#f6c6c6;}
</style>
</head>
<body>
<div class="container-fluid">
<h1 class="text-center mb-4">Interactive Currency Dashboard</h1>
<div class="row">
<div class="col-md-2">
<div class="d-grid gap-2">
<button class="btn btn-primary sidebar-btn" onclick="showCard('converterCard')">Converter</button>
<button class="btn btn-primary sidebar-btn" onclick="showCard('trendCard')">Trend</button>
<button class="btn btn-primary sidebar-btn" onclick="showCard('heatmapCard')">Heatmap</button>
</div>
</div>
<div class="col-md-10">
<div id="converterCard" class="card">
<div class="card-header">💱 Currency Converter</div>
<div class="card-body">
<form method="POST">
<input type="hidden" name="action" value="convert">
<div class="row mb-2">
<div class="col"><input type="number" step="0.01" name="amount" class="form-control" placeholder="Amount" required></div>
<div class="col"><select name="from_currency" class="form-select">{% for code,name in currencies.items() %}<option value="{{code}}">{{name}} ({{code}})</option>{% endfor %}</select></div>
<div class="col"><select name="to_currency" class="form-select">{% for code,name in currencies.items() %}<option value="{{code}}">{{name}} ({{code}})</option>{% endfor %}</select></div>
<div class="col"><button type="submit" class="btn btn-primary w-100">Convert</button></div>
</div>
</form>
{% if conv_result %}<div class="alert alert-success mt-2">{{ conv_result }}</div>{% endif %}
</div>
</div>

<div id="trendCard" class="card d-none">
<div class="card-header">📈 Trend Analysis</div>
<div class="card-body">
<form method="POST" class="row g-2">
<input type="hidden" name="action" value="trend">
<div class="col-md-3"><label>From</label><select name="trend_from" class="form-select">{% for code,name in currencies.items() %}<option value="{{code}}">{{name}} ({{code}})</option>{% endfor %}</select></div>
<div class="col-md-3"><label>To</label><select name="trend_to" class="form-select">{% for code,name in currencies.items() %}<option value="{{code}}">{{name}} ({{code}})</option>{% endfor %}</select></div>
<div class="col-md-3"><label>Start Date</label><input type="text" name="start_date" id="start_date" class="form-control" required></div>
<div class="col-md-3"><label>End Date</label><input type="text" name="end_date" id="end_date" class="form-control" required></div>
<div class="col-12 mt-2"><button type="submit" class="btn btn-primary">Show Trend</button></div>
</form>
{% if trend_dates %}
<canvas id="trendChart" height="200"></canvas>
<script>
new Chart(document.getElementById('trendChart'), {
type:'line',
data:{labels:{{trend_dates|safe}},datasets:[{label:'Trend',data:{{trend_values|safe}},borderColor:'blue',backgroundColor:'rgba(0,123,255,0.1)',tension:0.4}]},
options:{plugins:{tooltip:{enabled:true,mode:'nearest',intersect:false}}}
});
</script>
{% endif %}
</div>
</div>

<div id="heatmapCard" class="card d-none">
<div class="card-header">🔥 Currency Heatmap - Last Week</div>
<div class="card-body">
<table class="table table-bordered text-center">
{% for row in heatmap_table %}<tr>{% for cell in row %}{% if cell.endswith('%') %}<td class="{% if cell.startswith('+') %}positive{% else %}negative{% endif %}">{{ cell }}</td>{% else %}<td>{{ cell if cell else '-' }}</td>{% endif %}{% endfor %}</tr>{% endfor %}
</table>
</div>
</div>
</div>
</div>
</div>
<script>
function showCard(id){
 document.querySelectorAll('.card').forEach(c=>c.classList.add('d-none'));
 document.getElementById(id).classList.remove('d-none');
}
flatpickr('#start_date',{dateFormat:'Y-m-d'});
flatpickr('#end_date',{dateFormat:'Y-m-d'});
</script>
</body>
</html>
"""

# =================== RUN APP ===================
if __name__ == '__main__':
    url = "http://127.0.0.1:5000/"
    Timer(1, lambda: webbrowser.open(url)).start()
    app.run(debug=True, use_reloader=False)