import requests
import os
import csv
from dotenv import load_dotenv
load_dotenv()

POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")
LIMIT = 1000

url = f"https://api.polygon.io/v3/reference/tickers?market=stocks&active=true&order=asc&limit={LIMIT}&sort=ticker&apiKey={POLYGON_API_KEY}"

response = requests.get(url)

print(response.json())

tickers = []

data = response.json()
print(data.keys())
for ticker in data['results']:
    tickers.append(ticker)

while 'next_url' in data:
    if len(tickers) == 5000:
        break
    else:
        print('Requesting next page', data['next_url'])
        response = requests.get(data['next_url'] + f'&apiKey={POLYGON_API_KEY}')
        data = response.json()
        print(data)
        for ticker in data['results']:
            tickers.append(ticker)
        
print(len(tickers))


example_ticker = {'ticker': 'HUBCZ', 'name': 'Hub Cyber Security Ltd. Warrant', 'market': 'stocks', 
 'locale': 'us', 'primary_exchange': 'XNAS', 'type': 'WARRANT', 'active': True, 
 'currency_name': 'usd', 'cik': '0001905660', 'last_updated_utc': '2025-09-13T06:11:08.183299718Z'}
fieldnames = list(example_ticker.keys())
output_csv = 'stock_data.csv'
with open(output_csv, mode='w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for t in tickers:
        row = {key: t.get(key, '') for key in fieldnames}
        writer.writerow(row)
print(f'Wrote {len(tickers)} rows to {output_csv}')
