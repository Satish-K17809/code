from flask import Flask, render_template_string
from datetime import date, timedelta
import requests

app = Flask(__name__)

CODES = ["USD", "INR", "GBP", "JPY", "CNY", "EUR", "CAD", "AUD"]

# -------------------------
# Fetch two previous working days
# -------------------------
def fetch_two_working_days():
    symbols = ",".join([c for c in CODES if c != "USD"])
    
    today = date.today()
    yesterday = today - timedelta(days=1)
    
    # Get yesterday's actual working day
    while True:
        r1 = requests.get(f"https://api.frankfurter.app/{yesterday}?from=USD&to={symbols}").json()
        if r1['rates']:
            break
        yesterday -= timedelta(days=1)
    yest_date = r1['date']
    yest_rates = r1['rates']
    yest_rates['USD'] = 1.0
    
    # Get day before yesterday's actual working day
    day_before = yesterday - timedelta(days=1)
    while True:
        r2 = requests.get(f"https://api.frankfurter.app/{day_before}?from=USD&to={symbols}").json()
        if r2['rates'] and r2['date'] != yest_date:
            break
        day_before -= timedelta(days=1)
    prev_date = r2['date']
    prev_rates = r2['rates']
    prev_rates['USD'] = 1.0
    
    return prev_rates, yest_rates

# -------------------------
# Build % change table
# -------------------------
def build_table():
    prev, yest = fetch_two_working_days()

    table = [["" for _ in range(len(CODES)+1)] for _ in range(len(CODES)+1)]

    # Header row/column
    for i, code in enumerate(CODES):
        table[0][i+1] = code
        table[i+1][0] = code

    for i, row in enumerate(CODES):
        for j, col in enumerate(CODES):
            if row == col:
                table[i+1][j+1] = "-"
            else:
                try:
                    change = ((yest[row]/yest[col] - prev[row]/prev[col]) / (prev[row]/prev[col])) * 100
                    # hide 0% changes
                    if round(change, 2) == 0:
                        table[i+1][j+1] = ""
                    else:
                        table[i+1][j+1] = f"{change:+.2f}%"
                except:
                    table[i+1][j+1] = "N/A"
    return table

# -------------------------
# HTML template
# -------------------------
html = """
<!DOCTYPE html>
<html>
<head>
    <title>Currency Heatmap Table</title>
    <style>
        body { font-family: Arial; margin: 40px; }
        table { border-collapse: collapse; width: 90%; }
        td, th { border: 1px solid #333; padding: 8px; text-align: center; }
        .positive { background-color: #c6f6c6; }  /* light green */
        .negative { background-color: #f6c6c6; }  /* light red */
    </style>
</head>
<body>
    <h1>Currency 1-Day Change Heatmap</h1>
    <form method="GET">
        <button type="submit">1 Day</button>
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
"""

# -------------------------
# Flask route
# -------------------------
@app.route("/", methods=["GET"])
def heatmap():
    table = build_table()
    return render_template_string(html, table=table)

# -------------------------
# Run Flask
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
