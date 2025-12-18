from flask import Flask, request, render_template_string
import requests

app = Flask(__name__)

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


html_code = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Currency Converter</title>

    <style>

        /* ---------- GLOBAL ---------- */
        body {
            margin: 0;
            font-family: 'Poppins', sans-serif;
            background: linear-gradient(135deg, #d5e8ff, #ffffff);
            height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            animation: fadeIn 1.3s ease-in-out;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(30px); }
            to   { opacity: 1; transform: translateY(0); }
        }

        /* ---------- CARD ---------- */
        .container {
            width: 900px;
            padding: 30px;
            border-radius: 18px;
            backdrop-filter: blur(14px);
            background: rgba(255, 255, 255, 0.7);
            box-shadow: 0 8px 30px rgba(0,0,0,0.18);
            animation: slideUp 1s ease;
        }

        @keyframes slideUp {
            from { transform: translateY(40px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }

        h1 {
            margin: 0;
            font-size: 32px;
            text-align: center;
            color: #0a4fb3;
            letter-spacing: .5px;
            font-weight: 600;
            animation: fadeText 1.2s ease-in-out;
        }

        @keyframes fadeText {
            from { opacity: 0; letter-spacing: 4px; }
            to { opacity: 1; letter-spacing: .5px; }
        }

        /* ---------- CURRENCY BOX ---------- */
        .converter-box {
            margin-top: 28px;
            padding: 25px;
            border-radius: 14px;
            background: rgba(255,255,255,0.55);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(255,255,255,0.4);
            box-shadow: 0 3px 12px rgba(0,0,0,0.1);
            animation: fadeIn 1s;
        }

        .row {
            display: flex;
            gap: 30px;
            animation: smoothPop 1.1s ease;
        }

        @keyframes smoothPop {
            from { transform: scale(0.95); opacity: 0; }
            to { transform: scale(1); opacity: 1; }
        }

        .currency-box {
            flex: 1;
            transition: transform .3s ease, box-shadow .3s ease;
        }

        .currency-box:hover {
            transform: translateY(-6px);
            box-shadow: 0 8px 18px rgba(0,0,0,0.15);
        }

        /* ---------- SELECT BOX ---------- */
        .label {
            font-size: 14px;
            color: #3b3b3b;
            font-weight: 500;
        }

        .select-box {
            margin-top: 6px;
            display: flex;
            align-items: center;
            background: white;
            border-radius: 10px;
            padding: 8px 12px;
            border: 1px solid #c7c7c7;
            transition: all .3s ease;
        }

        .select-box:hover {
            border-color: #0a67c8;
            box-shadow: 0 0 8px rgba(10,103,200,0.4);
        }

        select {
            width: 100%;
            background: transparent;
            border: none;
            outline: none;
            font-size: 16px;
        }

        /* ---------- INPUT BOX ---------- */
        input[type="number"], input[type="text"] {
            width: 100%;
            padding: 12px;
            margin-top: 10px;
            border-radius: 10px;
            border: 1px solid #c7c7c7;
            font-size: 16px;
            transition: all .25s ease;
        }

        input:focus {
            border-color: #0a67c8;
            box-shadow: 0 0 8px rgba(10,103,200,0.4);
            outline: none;
        }

        /* ---------- SWAP ---------- */
        .swap {
            font-size: 30px;
            display: flex;
            align-items: center;
            font-weight: bold;
            color: #0a67c8;
            transition: transform .3s ease;
            cursor: pointer;
        }

        .swap:hover {
            transform: rotate(180deg);
        }

        /* ---------- BUTTON ---------- */
        button {
            width: 100%;
            margin-top: 25px;
            padding: 14px;
            background: linear-gradient(135deg, #0a67c8, #004b9c);
            color: white;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-size: 18px;
            transition: all .35s ease, transform .25s ease;
            box-shadow: 0 4px 10px rgba(0,0,0,0.15);
        }

        button:hover {
            background: linear-gradient(135deg, #0d7dff, #0052a8);
            transform: translateY(-4px);
            box-shadow: 0 8px 20px rgba(0,0,0,0.2);
        }

        /* ---------- RESULT BOX ---------- */
        .result {
            margin-top: 25px;
            padding: 18px;
            background: #eef3ff;
            border-radius: 12px;
            border: 1px solid #cddaff;
            text-align: center;
            font-size: 18px;
            font-weight: 600;
            color: #0a3b8c;
            animation: fadeIn .9s ease;
        }

    </style>
</head>
<body>

<div class="container">

    <h1>Currency Converter</h1>

    <form method="POST">
        <div class="converter-box">

            <div class="row">
                <div class="currency-box">
                    <div class="label">From Currency</div>

                    <div class="select-box">
                        <select name="from_currency">
                            <option value="USD">USD - US Dollar</option>
                            <option value="INR">INR - Indian Rupee</option>
                            <option value="EUR">EUR - Euro</option>
                            <option value="GBP">GBP - British Pound</option>
                        </select>
                    </div>

                    <div class="label" style="margin-top:12px;">Amount</div>
                    <input type="number" name="amount" step="0.01" required>
                </div>

                <div class="swap">↔</div>

                <div class="currency-box">
                    <div class="label">To Currency</div>

                    <div class="select-box">
                        <select name="to_currency">
                            <option value="INR">INR - Indian Rupee</option>
                            <option value="USD">USD - US Dollar</option>
                            <option value="EUR">EUR - Euro</option>
                            <option value="GBP">GBP - British Pound</option>
                        </select>
                    </div>

                    <div class="label" style="margin-top:12px;">Converted Value</div>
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


@app.route("/", methods=["GET", "POST"])
def index():
    result = None

    if request.method == "POST":
        amount = float(request.form["amount"])
        from_currency = request.form["from_currency"]
        to_currency = request.form["to_currency"]

        result = convert_currency(amount, from_currency, to_currency)

    return render_template_string(html_code, result=result)


if __name__ == "__main__":
    app.run(debug=True)
