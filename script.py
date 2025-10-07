import requests
import os
import csv
import time
from dotenv import load_dotenv
from datetime import datetime
import snowflake.connector
load_dotenv()



POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")
LIMIT = 1000
CALL_LIMIT = 5
DELAY = 60 / CALL_LIMIT
DS = '2025-10-07'

def run_stock_job():
    DS = datetime.now().strftime('%Y-%m-%d')
    
    url = f"https://api.polygon.io/v3/reference/tickers?market=stocks&active=true&order=asc&limit={LIMIT}&sort=ticker&apiKey={POLYGON_API_KEY}"
    response = requests.get(url)
    print(response.json())
    tickers = []

    data = response.json()
    for ticker in data['results']:
        ticker['ds'] = DS
        tickers.append(ticker)

    while 'next_url' in data:
        print('Requesting next page', data['next_url'])
        time.sleep(DELAY)
        response = requests.get(data['next_url'] + f'&apiKey={POLYGON_API_KEY}')
        data = response.json()
        print(data)
        for ticker in data['results']:
            ticker['ds'] = DS
            tickers.append(ticker)

    print(len(tickers))

    example_ticker = {
                'ticker': 'HUBCZ', 
                'name': 'Hub Cyber Security Ltd. Warrant', 
                'market': 'stocks', 
                'locale': 'us', 
                'primary_exchange': 'XNAS', 
                'type': 'WARRANT', 'active': True, 
                'currency_name': 'usd', 
                'cik': '0001905660', 
                'last_updated_utc': '2025-09-13T06:11:08.183299718Z',
                'ds': '2025-10-07'
                }

    # Load to CSV
    fieldnames = list(example_ticker.keys())
    output_csv = 'stock_data.csv'
    with open(output_csv, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for t in tickers:
            row = {key: t.get(key, '') for key in fieldnames}
            writer.writerow(row)
    print(f'Wrote {len(tickers)} rows to {output_csv}')

    # Load to Snowflake
    load_to_snowflake(tickers, fieldnames)
    print(f'Loaded {len(tickers)} rows into Snowflake')





def load_to_snowflake(rows, fieldnames):
    # Build connection kwargs from environment
    connection_kwargs = {
        'user': os.getenv('SNOWFLAKE_USER'),
        'password': os.getenv('SNOWFLAKE_PASSWORD')
    }
    account = os.getenv('SNOWFLAKE_ACCOUNT')
    if account:
        connection_kwargs['account'] = account

    warehouse = os.getenv('SNOWFLAKE_WAREHOUSE')
    database = os.getenv('SNOWFLAKE_DATABASE')
    schema = os.getenv('SNOWFLAKE_SCHEMA')
    role = os.getenv('SNOWFLAKE_ROLE')
    if warehouse:
        connection_kwargs['warehouse'] = warehouse
    if database:
        connection_kwargs['database'] = database
    if schema:
        connection_kwargs['schema'] = schema
    if role:
        connection_kwargs['role'] = role

    print(connection_kwargs)
    conn = snowflake.connector.connect(
        user=connection_kwargs['user'],
        password=connection_kwargs['password'],
        account=connection_kwargs['account'],
        database=connection_kwargs['database'],
        schema=connection_kwargs['schema'],
        role=connection_kwargs['role'],
        session_parameters={
            "CLIENT_TELEMETRY_ENABLED": False
        }
    )
    try:
        cs = conn.cursor()
        try: 
            table_name = os.getenv('SNOWFLAKE_TABLE', 'stock_tickers')

            # Define typed schema based on example_ticker
            type_overrides = {
                'ticker': 'VARCHAR',
                'name': 'VARCHAR',
                'market': 'VARCHAR',
                'locale': 'VARCHAR',
                'primary_exchange': 'VARCHAR',
                'type': 'VARCHAR',
                'active': 'BOOLEAN',
                'currency_name': 'VARCHAR',
                'cik': 'VARCHAR',
                'last_updated_utc': 'TIMESTAMP_NTZ',
                'ds': 'VARCHAR'
            }
            columns_sql_parts = []
            for col in fieldnames:
                col_type = type_overrides.get(col, 'VARCHAR')
                columns_sql_parts.append(f"{col.upper()} {col_type}")

            create_table_sql = f'CREATE TABLE IF NOT EXISTS {table_name} (' + ', '.join(columns_sql_parts) + ' )' 
            cs.execute(create_table_sql)

            column_list = ', '.join([f'"{c.upper()}"' for c in fieldnames])
            placeholders = ", ".join([f'%({c})s' for c in fieldnames])
            insert_sql = f"INSERT INTO {table_name} ( {column_list} ) VALUES ( {placeholders} )"

            # Conform rows into fieldnames
            transformed = []
            for t in rows:
                row = {}
                for k in fieldnames:
                    row[k] = t.get(k, None)
                print(row)
                transformed.append(row)

            if transformed:
                cs.executemany(insert_sql, transformed)
        finally: 
            cs.close()
    finally:
        conn.close()



if __name__ == '__main__':
    run_stock_job()
