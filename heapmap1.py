from flask import Flask, render_template_string
from datetime import date, timedelta
import requests


app = Flask(__name__)

# 30 currencies
CODES = [
    "USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "CNY", "HKD", "NZD",
    "SEK", "KRW", "SGD", "NOK", "MXN", "INR", "RUB", "ZAR", "TRY", "BRL",
    "PLN", "DKK", "HUF", "CZK", "ILS", "CLP", "PHP", "MYR", "IDR", "THB"
]

# Fetch last 7 working days rates
def fetch_last_week_rates():
    symbols = ",".join([c for c in CODES if c != "USD"])
    day = date.today() - timedelta(days=1)
    data = []

    while len(data) < 7:
        try:
            response = requests.get(
                f"https://api.frankfurter.app/{day}?from=USD&to={symbols}"
            )
            response.raise_for_status()
            res_json = response.json()
            if "rates" in res_json and res_json["rates"]:
                res_json["rates"]["USD"] = 1.0
                data.append((day, res_json["rates"]))
        except requests.exceptions.HTTPError:
            # If 404 (non-working day), just skip
            pass
        day -= timedelta(days=1)

    return data[::-1]  # oldest first

# Build % change table
def build_heatmap_table():
    rates_list = fetch_last_week_rates()
    first_day_rates = rates_list[0][1]
    last_day_rates = rates_list[-1][1]

    table = [[""] + CODES]

    for base in CODES:
        row = [base]
        for target in CODES:
            if base == target:
                row.append("-")
            else:
                try:
                    percent = ((last_day_rates[target]/last_day_rates[base]) -
                               (first_day_rates[target]/first_day_rates[base])) / \
                              (first_day_rates[target]/first_day_rates[base]) * 100
                    row.append(f"{percent:+.2f}%")
                except:
                    row.append("N/A")
        table.append(row)
    return table

from flask import redirect

@app.route("/")
def home():
    table = build_heatmap_table()
    return render_template_string("""
<!DOCTYPE html>
<html>
<head>
    <title>Currency Heatmap - Last Week</title>
    <style>
        body { font-family: Arial; margin: 40px; }
        table { border-collapse: collapse; width: 95%; }
        td, th { border: 1px solid #333; padding: 6px; text-align: center; font-size:12px; }
        .positive { background-color: #c6f6c6; }  /* light green */
        .negative { background-color: #f6c6c6; }  /* light red */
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

if __name__ == "__main__":
    app.run(debug=True)
