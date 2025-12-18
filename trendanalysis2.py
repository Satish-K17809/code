from flask import Flask, render_template_string, request
import requests
import csv
import matplotlib.pyplot as plt
import os

app = Flask(__name__)

# ---------------------------
# Supported currencies
# ---------------------------
CURRENCIES = {
    "USD": "United States Dollar",
    "INR": "Indian Rupee",
    "CNY": "Chinese Yuan",
    "AUD": "Australian Dollar",
    "EUR": "Euro",
    "GBP": "British Pound",
    "JPY": "Japanese Yen"
}

# ---------------------------
# HTML Template
# ---------------------------
html = """
<!DOCTYPE html>
<html>
<head>
    <title>Currency Trend Analysis</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css">
    <script src="https://cdn.jsdelivr.net/npm/flatpickr"></script>
    <style>
        body { font-family: Arial; margin: 40px; }
        .box { padding: 20px; width: 400px; }
        img { margin-top: 20px; width: 700px; border-radius: 8px; }
    </style>
</head>
<body>
    <h1>Currency Trend Analysis</h1>

    <form method="POST" class="box">
        <label>Select From Currency:</label><br>
        <select name="from_currency" required>
            {% for code, name in currencies.items() %}
                <option value="{{ code }}" {% if code == selected_from %}selected{% endif %}>{{ name }} ({{ code }})</option>
            {% endfor %}
        </select><br><br>

        <label>Select To Currency:</label><br>
        <select name="to_currency" required>
            {% for code, name in currencies.items() %}
                <option value="{{ code }}" {% if code == selected_to %}selected{% endif %}>{{ name }} ({{ code }})</option>
            {% endfor %}
        </select><br><br>

        <label>Select Start Date:</label><br>
        <input type="text" id="start_date" name="start_date" required><br><br>

        <label>Select End Date:</label><br>
        <input type="text" id="end_date" name="end_date" required><br><br>

        <button type="submit">Show Trend</button>
    </form>

    <hr>

    {% if error %}
        <p style="color:red;">{{ error }}</p>
    {% endif %}

    {% if show_graph %}
        <h2>Trend Chart ({{ selected_from }} → {{ selected_to }})</h2>
        <img src="/static/trend.png">
    {% endif %}

    <script>
        flatpickr("#start_date", {dateFormat: "Y-m-d"});
        flatpickr("#end_date", {dateFormat: "Y-m-d"});
    </script>
</body>
</html>
"""

# ---------------------------
# Fetch data from API safely
# ---------------------------
def fetch_currency_data(frm, to, start, end):
    url = f"https://api.frankfurter.app/{start}..{end}?from={frm}&to={to}"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        rates = data.get("rates", {})
        if not rates:
            return None, "No data available for this range (weekends/holidays?)."
        return rates, None
    except requests.exceptions.HTTPError as e:
        return None, f"HTTP Error: {e}"
    except requests.exceptions.RequestException as e:
        return None, f"Request Error: {e}"

# ---------------------------
# Route
# ---------------------------
@app.route("/", methods=["GET", "POST"])
def trend():
    selected_from = "USD"
    selected_to = "INR"
    show_graph = False
    error = None

    if request.method == "POST":
        selected_from = request.form["from_currency"]
        selected_to = request.form["to_currency"]
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]

        if start_date > end_date:
            error = "Start date cannot be after End date."
        else:
            rates, err = fetch_currency_data(selected_from, selected_to, start_date, end_date)
            if err:
                error = err
            else:
                # Save to CSV
                csv_file = f"static/{selected_from}_{selected_to}_trend.csv"
                os.makedirs("static", exist_ok=True)
                with open(csv_file, mode="w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Date", "Rate"])
                    for d in sorted(rates.keys()):
                        writer.writerow([d, rates[d][selected_to]])

                # Plot using matplotlib
                dates = sorted(rates.keys())
                values = [rates[d][selected_to] for d in dates]
                plt.figure(figsize=(10,5))
                plt.plot(dates, values, marker="o", linestyle="-", color="blue")
                plt.xticks(rotation=45)
                plt.title(f"{selected_from} → {selected_to} Trend")
                plt.xlabel("Date")
                plt.ylabel("Rate")
                plt.grid(True)
                plt.tight_layout()
                plt.savefig("static/trend.png")
                plt.close()
                show_graph = True

    return render_template_string(html,
                                  currencies=CURRENCIES,
                                  selected_from=selected_from,
                                  selected_to=selected_to,
                                  show_graph=show_graph,
                                  error=error)

# ---------------------------
# Main
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True)
