from flask import Flask, render_template_string, request
import requests
import matplotlib.pyplot as plt
import os

app = Flask(__name__)

API_URL = "https://api.frankfurter.app/latest"

html_code = """
<!DOCTYPE html>
<html>
<head>
    <title>Currency Comparison</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f4f6f8; }
        h1 { text-align: center; color: #333; }
        .container { width: 450px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
        label { font-weight: bold; display: block; margin-top: 12px; }
        select, button { width: 100%; padding: 8px; margin-top: 5px; }
        .checkbox-group input { margin-right: 6px; }
        button { background-color: #007bff; color: white; border: none; font-size: 16px; cursor: pointer; border-radius: 5px; }
        button:hover { background-color: #0056b3; }
        .graph { text-align: center; margin-top: 20px; }
        img { max-width: 100%; border-radius: 6px; border: 1px solid #ddd; }
    </style>
</head>
<body>

<h1>Currency Comparison</h1>
<div class="container">
    <form method="POST">
        <label>Base Currency</label>
        <select name="base_currency" required>
            <option value="INR">INR</option>
            <option value="USD">USD</option>
            <option value="EUR">EUR</option>
        </select>

        <label>Compare With</label>
        <div class="checkbox-group">
            <input type="checkbox" name="target_currencies" value="USD"> USD<br>
            <input type="checkbox" name="target_currencies" value="EUR"> EUR<br>
            <input type="checkbox" name="target_currencies" value="GBP"> GBP<br>
            <input type="checkbox" name="target_currencies" value="JPY"> JPY
        </div>

        <button type="submit">Compare Currencies</button>
    </form>

    {% if graph %}
    <div class="graph">
        <img src="{{ graph }}" alt="Currency Comparison Graph">
    </div>
    {% endif %}
</div>
</body>
</html>
"""

@app.route("/compare", methods=["GET", "POST"])
def compare_currencies():
    graph = None
    if request.method == "POST":
        base = request.form.get("base_currency")
        targets = request.form.getlist("target_currencies")

        if not targets:
            targets = []

        if targets:
            try:
                # Fetch latest rates
                params = {"from": base, "to": ",".join(targets)}
                response = requests.get(API_URL, params=params)
                response.raise_for_status()
                data = response.json()
                rates = data.get("rates", {})

                if rates:
                    # Create bar graph
                    plt.figure(figsize=(8,5))
                    plt.bar(rates.keys(), rates.values(), color='skyblue')
                    plt.xlabel("Currency")
                    plt.ylabel(f"Value in {base}")
                    plt.title(f"{base} vs Selected Currencies")
                    plt.tight_layout()

                    os.makedirs("static", exist_ok=True)
                    img_path = "static/currency_compare.png"
                    plt.savefig(img_path)
                    plt.close()

                    graph = img_path

            except Exception as e:
                graph = None

    return render_template_string(html_code, graph=graph)

if __name__ == "__main__":
    app.run(debug=True)
