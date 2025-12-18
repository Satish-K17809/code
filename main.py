from flask import Flask, render_template, request
import requests

app = Flask(__name__)

def convert_currency(amount, from_currency, to_currency):
    url = f"https://api.frankfurter.app/latest?from={from_currency}"
    response = requests.get(url)

    if response.status_code != 200:
        return None

    data = response.json()
    rates = data.get("rates", {})

    if to_currency not in rates:
        return None

    rate = rates[to_currency]
    converted_value = amount * rate

    return f"{amount} {from_currency} = {converted_value:.2f} {to_currency}"

@app.route("/", methods=["GET", "POST"])
def index():
    result = None

    if request.method == "POST":
        amount = float(request.form["amount"])
        from_currency = request.form["from_currency"].upper()
        to_currency = request.form["to_currency"].upper()

        result = convert_currency(amount, from_currency, to_currency)

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run()
