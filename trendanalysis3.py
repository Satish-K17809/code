from flask import Flask, render_template_string, request
import requests
from datetime import datetime
import matplotlib.pyplot as plt
import os
import csv

app = Flask(__name__)

# Supported currencies
CURRENCIES = {
    "USD": "United States Dollar",
    "INR": "Indian Rupee",
    "CNY": "Chinese Yuan",
    "AUD": "Australian Dollar",
    "EUR": "Euro"
}

# Fetch currency data from API
def get_trend_data(start_date, end_date, from_currency, to_currency):
    url = f"https://api.frankfurter.app/{start_date}..{end_date}?from={from_currency}&to={to_currency}"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    rates = {date: rate[to_currency] for date, rate in data["rates"].items()}
    return rates

@app.route("/", methods=["GET", "POST"])
def trend():

    dates = []
    values = []
    selected_from = "USD"
    selected_to = "INR"

    if request.method == "POST":
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]
        selected_from = request.form["from_currency"]
        selected_to = request.form["to_currency"]

        # Fetch trend data
        rates = get_trend_data(start_date, end_date, selected_from, selected_to)

        # Save data to CSV
        csv_file = f"static/{selected_from}_{selected_to}_trend.csv"
        with open(csv_file, mode="w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Rate"])
            for date in sorted(rates.keys()):
                writer.writerow([date, rates[date]])

        # Read CSV for plotting
        dates = []
        values = []
        with open(csv_file, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                dates.append(row["Date"])
                values.append(float(row["Rate"]))

        # Generate Matplotlib graph and save
        plt.figure(figsize=(10, 5))
        plt.plot(dates, values, marker="o", linestyle="-", color="blue")
        plt.xticks(rotation=45)
        plt.title(f"{selected_from} → {selected_to} Trend ({start_date} to {end_date})")
        plt.xlabel("Date")
        plt.ylabel("Exchange Rate")
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(f"static/{selected_from}_{selected_to}_trend.png")
        plt.close()

    # Updated HTML template with Flatpickr and Chart.js
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Trend Analysis</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

        <!-- Flatpickr CSS + JS -->
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css">
        <script src="https://cdn.jsdelivr.net/npm/flatpickr"></script>

        <style>
            body { font-family: Arial; margin: 40px; }
            .box { padding: 20px; width: 400px; }
        </style>
    </head>

    <body>
        <h1>Currency Trend Analysis</h1>

        <form method="POST" class="box">
            <label>Select From Currency:</label><br>
            <select name="from_currency" required>
                {% for code, name in currencies.items() %}
                    <option value="{{ code }}" {% if code == selected_from %}selected{% endif %}>
                        {{ name }} ({{ code }})
                    </option>
                {% endfor %}
            </select><br><br>

            <label>Select To Currency:</label><br>
            <select name="to_currency" required>
                {% for code, name in currencies.items() %}
                    <option value="{{ code }}" {% if code == selected_to %}selected{% endif %}>
                        {{ name }} ({{ code }})
                    </option>
                {% endfor %}
            </select><br><br>

            <label>Select Start Date:</label><br>
            <input type="text" id="start_date" name="start_date" required><br><br>

            <label>Select End Date:</label><br>
            <input type="text" id="end_date" name="end_date" required><br><br>

            <button type="submit">Show Trend</button>
        </form>

        <hr>

        {% if dates %}
            <h2>Trend Chart ({{ selected_from }} → {{ selected_to }})</h2>
            <canvas id="chart" width="500" height="200"></canvas>

            <script>
                const labels = {{ dates | safe }};
                const dataVals = {{ values | safe }};
                new Chart(document.getElementById('chart'), {
                    type: 'line',
                    data: {
                        labels: labels,
                        datasets: [{
                            label: "Trend",
                            data: dataVals,
                            borderWidth: 3
                        }]
                    }
                });
            </script>
        {% endif %}

        <script>
            flatpickr("#start_date", {dateFormat: "Y-m-d"});
            flatpickr("#end_date", {dateFormat: "Y-m-d"});
        </script>

    </body>
    </html>
    """

    return render_template_string(
        html,
        currencies=CURRENCIES,
        dates=dates,
        values=values,
        selected_from=selected_from,
        selected_to=selected_to
    )

if __name__ == "__main__":
    # Ensure static folder exists
    if not os.path.exists("static"):
        os.makedirs("static")
    app.run(debug=True)
