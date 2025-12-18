from flask import Flask, render_template_string
from datetime import date, timedelta
import requests

app = Flask(__name__)

CODES = ["USD", "INR", "GBP", "JPY", "CNY", "EUR", "CAD", "AUD"]

# ----------------------------------------------------
# STEP 1: FETCH LAST 7 WORKING DAYS RATES (USD BASE)
# ----------------------------------------------------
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
    
    # Sort ascending by date (oldest first)
    rates_list.sort(key=lambda x: x[0])
    return rates_list

# ----------------------------------------------------
# STEP 2: BUILD 8 DICTIONARIES (FIRST DAY → LAST DAY)
# ----------------------------------------------------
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

# ----------------------------------------------------
# STEP 3: BUILD % CHANGE TABLE
# ----------------------------------------------------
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

# ----------------------------------------------------
# PRINT TABLE IN TERMINAL
# ----------------------------------------------------
def print_terminal_table(table):
    for row in table:
        print("\t".join(cell if cell else "-" for cell in row))

# ----------------------------------------------------
# FLASK HTML
# ----------------------------------------------------
html = """
<!DOCTYPE html>
<html>
<head>
    <title>Currency Heatmap - Last Week</title>
    <style>
        body { font-family: Arial; margin: 40px; }
        table { border-collapse: collapse; width: 95%; }
        td, th { border: 1px solid #333; padding: 8px; text-align: center; }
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
"""

# ----------------------------------------------------
# FLASK ROUTE
# ----------------------------------------------------
@app.route("/")
def heatmap():
    ALL_DICTS, first_date, last_date = build_8_currency_dicts_week()
    table = build_table_from_dicts(ALL_DICTS)
    print(f"Rates from {first_date} to {last_date}\n")
    print_terminal_table(table)
    return render_template_string(html, table=table)

# ----------------------------------------------------
# RUN FLASK
# ----------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
