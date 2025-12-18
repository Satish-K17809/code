from flask import Flask, render_template_string
import requests
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import io
import base64

app = Flask(__name__)

# ==================================
# Fetch last 10 weeks USD→INR rates
# ==================================
def get_usd_inr_last_10_weeks():
    end_date = datetime.today().date()
    start_date = end_date - timedelta(days=70)

    url = (
        f"https://api.frankfurter.app/{start_date.isoformat()}..{end_date.isoformat()}"
        f"?from=USD&to=INR"
    )

    response = requests.get(url)
    response.raise_for_status()

    data = response.json()

    rates_dict = {
        date: info["INR"]
        for date, info in data["rates"].items()
    }

    return rates_dict


# ==================================
# Web route to show graph
# ==================================
@app.route("/")
def home():
    # Get last 10 weeks data
    rates = get_usd_inr_last_10_weeks()

    # Prepare data for plotting
    dates = sorted(rates.keys())
    values = [rates[d] for d in dates]

    # Generate plot
    plt.figure(figsize=(10, 5))
    plt.plot(dates, values, marker="o")
    plt.xticks(rotation=45)
    plt.title("USD to INR Exchange Rate - Last 10 Weeks")
    plt.xlabel("Date")
    plt.ylabel("INR Value")
    plt.tight_layout()

    # Save plot to bytes in memory
    img = io.BytesIO()
    plt.savefig(img, format="png")
    plt.close()
    img.seek(0)

    # Convert to Base64 so Flask can show it in HTML
    graph_url = base64.b64encode(img.getvalue()).decode()

    # HTML Template
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>USD-INR Trend</title>
        <style>
            body { font-family: Arial; text-align: center; padding: 20px; }
            img { border: 2px solid #000; border-radius: 10px; }
        </style>
    </head>
    <body>
        <h1>USD to INR - Last 10 Weeks</h1>
        <img src="data:image/png;base64,{{ graph_url }}" width="800">
    </body>
    </html>
    """

    return render_template_string(html, graph_url=graph_url)


# ==================================
# Run Flask
# ==================================
if __name__ == "__main__":
    app.run(debug=True)
