from flask import Flask, request, render_template_string
import requests
import matplotlib.pyplot as plt
import os
from datetime import date, timedelta
import mysql.connector

app = Flask(__name__)

# ===============================
# Supported currencies
# ===============================
CURRENCIES = {
    "USD": "US Dollar",
    "INR": "Indian Rupee",
    "EUR": "Euro",
    "GBP": "British Pound",
    "AUD": "Australian Dollar",
    "CNY": "Chinese Yuan",
    "JPY": "Japanese Yen",
    "CAD": "Canadian Dollar"
}

CODES = list(CURRENCIES.keys())

# ===============================
# HOME PAGE / CURRENCY CONVERTER
# ===============================
def convert_currency(amount, from_currency, to_currency):
    url = f"https://api.frankfurter.app/latest?from={from_currency.upper()}"
    try:
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()
        rate = data["rates"].get(to_currency.upper())
        if rate is None:
            return None
        return f"{amount} {from_currency.upper()} = {amount * rate:.2f} {to_currency.upper()}"
    except:
        return None

converter_html = """
<h1>Currency Converter</h1>
<form method="POST">
    Amount: <input type="number" step="0.01" name="amount" required><br>
    From: 
    <select name="from_currency">
        {% for code, name in currencies.items() %}
            <option value="{{ code }}">{{ name }} ({{ code }})</option>
        {% endfor %}
    </select><br>
    To: 
    <select name="to_currency">
        {% for code, name in currencies.items() %}
            <option value="{{ code }}">{{ name }} ({{ code }})</option>
        {% endfor %}
    </select><br>
    <button type="submit">Convert</button>
</form>
{% if result %}
    <p>{{ result }}</p>
{% endif %}
<p><a href="/trend">Trend Analysis</a> | <a href="/heatmap">1-Week Heatmap</a></p>
"""

@app.route("/", methods=["GET", "POST"])
def converter():
    result = None
    if request.method == "POST":
        amount = float(request.form["amount"])
        from_currency = request.form["from_currency"]
        to_currency = request.form["to_currency"]
        result = convert_currency(amount, from_currency, to_currency)
    return render_template_string(converter_html, currencies=CURRENCIES, result=result)

# ===============================
# TREND ANALYSIS
# ===============================
def fetch_currency_data(frm, to, start, end):
    url = f"https://api.frankfurter.app/{start}..{end}?from={frm}&to={to}"
    try:
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()
        rates = data.get("rates", {})
        if not rates:
            return None, "No data available"
        return rates, None
    except Exception as e:
        return None, f"Error: {e}"

def generate_table_name(frm, to, start, end):
    return f"{frm}_{to}_{start.replace('-', '')}_{end.replace('-', '')}"

def save_to_db(table_name, rates, to_currency):
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="1234",
        database="project1_currency"
    )
    cursor = conn.cursor()
    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS {table_name} (
            date DATE PRIMARY KEY,
            rate FLOAT
        )
    """)
    for d, r in rates.items():
        cursor.execute(f"""
            INSERT INTO {table_name} (date, rate) VALUES (%s,%s)
            ON DUPLICATE KEY UPDATE rate=%s
        """, (d, r[to_currency], r[to_currency]))
    conn.commit()
    conn.close()

trend_html = """
<h1>Currency Trend Analysis</h1>
<form method="POST">
    From: 
    <select name="from_currency">
        {% for code, name in currencies.items() %}
            <option value="{{ code }}" {% if code==selected_from %}selected{% endif %}>{{ name }} ({{ code }})</option>
        {% endfor %}
    </select><br>
    To: 
    <select name="to_currency">
        {% for code, name in currencies.items() %}
            <option value="{{ code }}" {% if code==selected_to %}selected{% endif %}>{{ name }} ({{ code }})</option>
        {% endfor %}
    </select><br>
    Start Date: <input type="text" name="start_date" required><br>
    End Date: <input type="text" name="end_date" required><br>
    <button type="submit">Show Trend & Save</button>
</form>
{% if error %}
    <p>{{ error }}</p>
{% endif %}
{% if show_graph %}
    <h2>Trend Chart ({{ selected_from }} → {{ selected_to }})</h2>
    <img src="/static/trend.png"><br>
    <p>Saved to DB: {{ table_name }}</p>
{% endif %}
<p><a href="/">Back to Converter</a> | <a href="/heatmap">1-Week Heatmap</a></p>
"""

@app.route("/trend", methods=["GET","POST"])
def trend():
    selected_from = "USD"
    selected_to = "INR"
    show_graph = False
    error = None
    table_name = ""

    if request.method=="POST":
        selected_from = request.form["from_currency"]
        selected_to = request.form["to_currency"]
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]

        if start_date > end_date:
            error="Start date cannot be after End date."
        else:
            rates, err = fetch_currency_data(selected_from, selected_to, start_date, end_date)
            if err:
                error = err
            else:
                table_name = generate_table_name(selected_from, selected_to, start_date, end_date)
                save_to_db(table_name, rates, selected_to)

                # Plot
                dates = sorted(rates.keys())
                values = [rates[d][selected_to] for d in dates]
                plt.figure(figsize=(10,5))
                plt.plot(dates, values, marker="o", color="blue")
                plt.xticks(rotation=45)
                plt.title(f"{selected_from} → {selected_to} Trend")
                plt.xlabel("Date")
                plt.ylabel("Rate")
                plt.grid(True)
                plt.tight_layout()
                os.makedirs("static", exist_ok=True)
                plt.savefig("static/trend.png")
                plt.close()
                show_graph = True

    return render_template_string(trend_html, currencies=CURRENCIES,
                                  selected_from=selected_from,
                                  selected_to=selected_to,
                                  show_graph=show_graph,
                                  error=error,
                                  table_name=table_name)

# ===============================
# WEEKLY HEATMAP
# ===============================
def fetch_last_week_rates():
    symbols = ",".join([c for c in CODES if c != "USD"])
    today = date.today()
    rates_list = []
    day = today - timedelta(days=1)
    
    while len(rates_list) < 7:
        try:
            r = requests.get(f"https://api.frankfurter.app/{day}?from=USD&to={symbols}").json()
            if "rates" in r and r["rates"]:
                rates = r["rates"]
                rates["USD"] = 1.0
                rates_list.append((day, rates))
        except:
            pass
        day -= timedelta(days=1)
    
    rates_list.sort(key=lambda x: x[0])
    return rates_list

def build_8_currency_dicts_week():
    rates_list = fetch_last_week_rates()
    first_day_rates = rates_list[0][1]
    last_day_rates = rates_list[-1][1]

    ALL_DICTS = {}
    for base in CODES:
        ALL_DICTS[base] = {}
        for target in CODES:
            if base != target:
                first = first_day_rates[target] / first_day_rates[base]
                last = last_day_rates[target] / last_day_rates[base]
                ALL_DICTS[base][target] = [first, last]
    return ALL_DICTS, rates_list[0][0], rates_list[-1][0]

def build_table_from_dicts(ALL_DICTS):
    table = [["" for _ in range(len(CODES)+1)] for _ in range(len(CODES)+1)]
    for i, code in enumerate(CODES):
        table[0][i+1] = code
        table[i+1][0] = code

    for i, base in enumerate(CODES):
        for j, target in enumerate(CODES):
            if base == target:
                table[i+1][j+1] = "-"
            else:
                first, last = ALL_DICTS[base][target]
                percent = ((last - first) / first) * 100
                table[i+1][j+1] = f"{percent:+.2f}%"
    return table

heatmap_html = """
<h1>Currency 1-Week Change Heatmap</h1>
<table border="1" cellspacing="0" cellpadding="4">
    {% for row in table %}
    <tr>
        {% for cell in row %}
            <td>{{ cell if cell else '-' }}</td>
        {% endfor %}
    </tr>
    {% endfor %}
</table>
<p><a href="/">Back to Converter</a> | <a href="/trend">Trend Analysis</a></p>
"""

@app.route("/heatmap")
def heatmap():
    ALL_DICTS, first_date, last_date = build_8_currency_dicts_week()
    table = build_table_from_dicts(ALL_DICTS)
    return render_template_string(heatmap_html, table=table)

# ===============================
# RUN APP
# ===============================
if __name__=="__main__":
    app.run(debug=True)
