from flask import Flask, render_template_string, request
import requests
from datetime import datetime, timedelta
import os

app = Flask(__name__)

# ------------------------------
# Currency Converter
# ------------------------------
def convert_currency(amount, from_currency, to_currency):
    url = f"https://api.frankfurter.app/latest?from={from_currency.upper()}"
    r = requests.get(url)
    if r.status_code != 200:
        return None
    data = r.json()
    rates = data.get("rates", {})
    if to_currency.upper() not in rates:
        return None
    rate = rates[to_currency.upper()]
    return f"{amount} {from_currency.upper()} = {amount * rate:.2f} {to_currency.upper()}"


# ------------------------------
# Trend Analysis
# ------------------------------
CURRENCIES = {
    "USD": "United States Dollar",
    "INR": "Indian Rupee",
    "EUR": "Euro",
    "GBP": "British Pound",
    "AUD": "Australian Dollar",
    "CNY": "Chinese Yuan"
}

def get_trend_data(start_date, end_date, from_currency, to_currency):
    url = f"https://api.frankfurter.app/{start_date}..{end_date}?from={from_currency}&to={to_currency}"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    rates = {date: rate[to_currency] for date, rate in data["rates"].items()}
    return rates


# ------------------------------
# HOME PAGE
# ------------------------------
@app.route("/")
def home():
    html = """
    <html>
    <head>
        <title>Currency Toolkit</title>
        <style>
            body { font-family: Arial, sans-serif; text-align: center; background: linear-gradient(135deg,#a8c6ff,#ffffff); padding: 100px; }
            .btn { margin: 20px; padding: 20px 50px; font-size: 24px; background:#0a67c8; color:white; border-radius:12px; text-decoration:none; transition:0.3s; display:inline-block; }
            .btn:hover { background:#004a9f; transform:scale(1.05); }
            h1 { font-size:48px; color:#0a3fa8; animation: fadeIn 1.5s; }
            @keyframes fadeIn { from {opacity:0;} to{opacity:1;} }
        </style>
    </head>
    <body>
        <h1>Currency Toolkit</h1>
        <a class="btn" href="/converter">💱 Currency Converter</a>
        <a class="btn" href="/trend">📈 Trend Analysis</a>
    </body>
    </html>
    """
    return html


# ------------------------------
# CURRENCY CONVERTER PAGE
# ------------------------------
html_converter = """ 
<!DOCTYPE html>
<html>
<head>
    <title>Currency Converter</title>
    <style>
        body { font-family: Arial; background: linear-gradient(135deg,#d5e8ff,#ffffff); display:flex; justify-content:center; align-items:center; height:100vh; }
        .container { width:900px; padding:30px; border-radius:18px; background:rgba(255,255,255,0.7); box-shadow:0 8px 30px rgba(0,0,0,0.18); animation:slideUp 1s; }
        @keyframes slideUp { from {transform:translateY(40px);opacity:0;} to{transform:translateY(0);opacity:1;} }
        h1 { text-align:center; color:#0a4fb3; }
        .converter-box { margin-top:20px; padding:20px; border-radius:14px; background:rgba(255,255,255,0.55); backdrop-filter:blur(12px); }
        .row { display:flex; gap:30px; }
        select,input[type="number"],input[type="text"] { width:100%; padding:10px; margin-top:5px; border-radius:8px; border:1px solid #c7c7c7; }
        button { margin-top:20px; padding:14px; width:100%; background:#0a67c8; color:white; border:none; border-radius:10px; cursor:pointer; font-size:18px; transition:0.3s; }
        button:hover { background:#004b9c; transform:translateY(-3px); }
        .result { margin-top:20px; padding:15px; background:#eef3ff; border-radius:10px; font-weight:bold; text-align:center; color:#0a3b8c; animation:fadeIn 1s; }
        @keyframes fadeIn { from {opacity:0;} to{opacity:1;} }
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
"""

@app.route("/converter", methods=["GET","POST"])
def converter():
    result = None
    if request.method=="POST":
        amount = float(request.form["amount"])
        from_currency = request.form["from_currency"]
        to_currency = request.form["to_currency"]
        result = convert_currency(amount, from_currency, to_currency)
    return render_template_string(html_converter,result=result)


# ------------------------------
# TREND ANALYSIS PAGE
# ------------------------------
@app.route("/trend", methods=["GET","POST"])
def trend():
    dates = []
    values = []
    selected_from = "USD"
    selected_to = "INR"

    if request.method=="POST":
        selected_from = request.form["from_currency"]
        selected_to = request.form["to_currency"]
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]

        rates = get_trend_data(start_date,end_date,selected_from,selected_to)
        dates = sorted(rates.keys())
        values = [rates[d] for d in dates]

    html_trend = """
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
            .box { padding:20px; width:400px; margin:auto; background:rgba(255,255,255,0.8); border-radius:12px; animation:slideUp 1s; }
            @keyframes slideUp { from{transform:translateY(40px);opacity:0;} to{transform:translateY(0);opacity:1;} }
            button { padding:10px 20px; margin-top:10px; border:none; border-radius:8px; background:#0a67c8; color:white; cursor:pointer; transition:0.3s; }
            button:hover { background:#004a9f; transform:scale(1.05); }
        </style>
    </head>
    <body>
        <h1>Currency Trend Analysis</h1>
        <form method="POST" class="box">
            <label>From Currency:</label>
            <select name="from_currency" required>
                {% for code,name in currencies.items() %}
                    <option value="{{code}}" {% if code==selected_from %}selected{% endif %}>{{name}} ({{code}})</option>
                {% endfor %}
            </select><br><br>
            <label>To Currency:</label>
            <select name="to_currency" required>
                {% for code,name in currencies.items() %}
                    <option value="{{code}}" {% if code==selected_to %}selected{% endif %}>{{name}} ({{code}})</option>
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
                        tension:0.4 // smooth curve
                    }]
                },
                options:{animation:{duration:1500}}
            });
        </script>
        {% endif %}

        <script>
            flatpickr("#start_date",{dateFormat:"Y-m-d"});
            flatpickr("#end_date",{dateFormat:"Y-m-d"});
        </script>
    </body>
    </html>
    """

    return render_template_string(
        html_trend,
        currencies=CURRENCIES,
        dates=dates,
        values=values,
        selected_from=selected_from,
        selected_to=selected_to
    )


# ------------------------------
# RUN FLASK
# ------------------------------
if __name__=="__main__":
    if not os.path.exists("static"):
        os.makedirs("static")
    app.run(debug=True)
