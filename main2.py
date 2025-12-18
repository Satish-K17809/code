import requests

def convert_currency(amount, from_currency, to_currency):
    # API endpoint for latest rates
    url = f"https://api.frankfurter.app/latest?from={from_currency.upper()}"

    # Fetch data
    response = requests.get(url)
    if response.status_code != 200:
        print("Error fetching data.")
        return None

    data = response.json()

    # Check if TO currency exists
    rates = data.get("rates", {})
    if to_currency.upper() not in rates:
        print("Invalid target currency code.")
        return None

    # Manual conversion
    rate = rates[to_currency.upper()]
    converted_value = amount * rate

    print(f"\nRate: 1 {from_currency.upper()} = {rate:.4f} {to_currency.upper()}")
    return converted_value


# ------------------------------
# Main Program
# ------------------------------
print("Currency Converter (Frankfurter API)")
print("-----------------------------------")

from_currency = input("Enter FROM currency (e.g., USD, INR, EUR): ").upper()
to_currency = input("Enter TO currency (e.g., INR, USD, GBP): ").upper()

try:
    amount = float(input(f"Enter amount in {from_currency}: "))
except ValueError:
    print("Invalid amount.")
    exit()

result = convert_currency(amount, from_currency, to_currency)

if result is not None:
    print(f"{amount:.2f} {from_currency} = {result:.2f} {to_currency}")
