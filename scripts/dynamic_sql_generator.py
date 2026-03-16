import random
import uuid
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP, getcontext
import mysql.connector

# Set precision
getcontext().prec = 20

# Configuration
DB_HOST = "192.168.12.166"
DB_USER = "root"
DB_PASS = "123456"
DB_NAME = "fund_market"

OUTPUT_FILE = 'sql-script/dynamic_update_test_data.sql'
TODAY = datetime.today().date()

def get_db_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME
    )

def fetch_latest_state(cursor):
    """Fetches the latest fund net values and user assets from the database."""
    print("Fetching current database state...")
    
    # 1. Get the absolute maximum date present in fund_net_value_history
    cursor.execute("SELECT MAX(value_date) FROM fund_net_value_history;")
    max_date_row = cursor.fetchone()
    latest_db_date = max_date_row[0] if max_date_row and max_date_row[0] else TODAY
    
    print(f"Latest database date found: {latest_db_date}")
    
    if latest_db_date >= TODAY:
        return latest_db_date, {}, {}
    
    # 2. Extract latest fund values strictly on that max date
    cursor.execute("""
        SELECT fund_code, net_value 
        FROM fund_net_value_history 
        WHERE value_date = %s
    """, (latest_db_date,))
    
    funds = {}
    for row in cursor.fetchall():
        # Convert fetched float/Decimal to our standard Decimal
        funds[row[0]] = {'value': Decimal(str(row[1]))}
        
    # If history is missing some funds, fallback to fund_product table current values
    cursor.execute("SELECT code, net_value FROM fund_product;")
    for row in cursor.fetchall():
        code = row[0]
        if code not in funds:
            funds[code] = {'value': Decimal(str(row[1]))}

    # 3. Extract latest User Assets for User 1 (Our test subject)
    cursor.execute("""
        SELECT fund_code, total_shares, total_cost 
        FROM user_asset 
        WHERE user_id = 1
    """)
    user_assets = {}
    for row in cursor.fetchall():
        user_assets[row[0]] = {
            'shares': Decimal(str(row[1])),
            'cost': Decimal(str(row[2]))
        }
        
    return latest_db_date, funds, user_assets

def generate_sql():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        latest_date, funds, user_assets = fetch_latest_state(cursor)
        conn.close()
    except Exception as e:
        print(f"Failed to connect to Database: {e}")
        print("Please ensure you are connected to the network and credentials are correct.")
        return

    if latest_date >= TODAY:
        print(f"Database is already up to date ({latest_date}). No generation needed.")
        # Create an empty script to avoid confusion
        with open(OUTPUT_FILE, 'w') as f:
            f.write(f"-- Data is already up to date as of {latest_date}. No updates needed.\n")
        return

    print(f"Simulating data from {latest_date + timedelta(days=1)} to {TODAY}...")
    print(f"Baseline Funds: {len(funds)} found. Baseline Holdings: {len(user_assets)} found.")
    
    sql_statements = []
    sql_statements.append(f"-- Auto-generated missing data from {latest_date + timedelta(days=1)} to {TODAY}\n")
    
    # Start simulating from the day AFTER the latest database entry
    current_date = latest_date + timedelta(days=1)
    
    while current_date <= TODAY:
        date_str = current_date.strftime('%Y-%m-%d')
        
        # 1. Update Fund Net Values
        for code, data in funds.items():
            growth_rate = Decimal(random.uniform(-0.03, 0.03))
            new_value = data['value'] * (1 + growth_rate)
            new_value = new_value.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
            
            data['value'] = new_value
            data['last_growth'] = growth_rate.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
            
            sql = f"INSERT INTO `fund_net_value_history` (fund_code, net_value, value_date) VALUES ('{code}', {new_value}, '{date_str}');"
            sql_statements.append(sql)

            # 2. Generate Sales Stats (Random)
            total_sales = Decimal(random.uniform(100000, 5000000)).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
            sql = f"INSERT INTO `fund_sales_stats` (fund_code, total_amount, stats_date) VALUES ('{code}', {total_sales}, '{date_str}');"
            sql_statements.append(sql)

        # 3. Simulate User Orders (User 1)
        # 30% chance to trade each day
        if random.random() < 0.3:
            code = random.choice(list(funds.keys()))
            net_value = funds[code]['value']
            
            has_holding = code in user_assets and user_assets[code]['shares'] > 0
            
            if not has_holding:
                is_buy = True
            else:
                is_buy = random.random() < 0.5
            
            amount = Decimal('0.00')
            shares = Decimal('0.00')
            
            if is_buy:
                amount = Decimal(random.uniform(1000, 10000)).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
                shares = (amount / net_value).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
                
                if code not in user_assets:
                    user_assets[code] = {'shares': Decimal('0'), 'cost': Decimal('0')}
                
                user_assets[code]['shares'] += shares
                user_assets[code]['cost'] += amount
                
                trans_type = 0 # Buy
            else:
                current_shares = user_assets[code]['shares']
                sell_ratio = Decimal(random.uniform(0.1, 1.0))
                shares = (current_shares * sell_ratio).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
                amount = (shares * net_value).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
                
                if current_shares > 0:
                    cost_reduction = (shares / current_shares) * user_assets[code]['cost']
                else:
                    cost_reduction = Decimal('0')
                    
                user_assets[code]['shares'] -= shares
                user_assets[code]['cost'] -= cost_reduction
                
                trans_type = 1 # Sell

            order_id = str(uuid.uuid4())
            sql = f"INSERT INTO `fund_order` (id, user_id, fund_code, transaction_type, amount, shares, transaction_price, confirmed_amount, status, create_time, update_time) VALUES ('{order_id}', 1, '{code}', {trans_type}, {amount}, {shares}, {net_value}, {amount}, 'CONFIRMED', '{date_str} 10:00:00', '{date_str} 10:00:00');"
            sql_statements.append(sql)

        current_date += timedelta(days=1)
    
    # 4. Final Aggregated Updates (At the end of the simulation)
    sql_statements.append("\n-- Refresh Fund Products Latest Values")
    for code, data in funds.items():
        sql = f"UPDATE `fund_product` SET net_value = {data['value']}, daily_growth_rate = {data['last_growth']}, update_time = NOW() WHERE code = '{code}';"
        sql_statements.append(sql)

    sql_statements.append("\n-- Refresh User Assets Snapshots")
    for code, asset in user_assets.items():
        shares = asset['shares'].quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        cost = asset['cost'].quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
        if shares > 0:
            avg_cost = (cost / shares).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
            current_val = (shares * funds[code]['value']).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
            profit = (current_val - cost).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
            profit_pct = (profit / cost).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP) if cost > 0 else 0
            
            sql = f"""INSERT INTO `user_asset` (user_id, fund_code, total_shares, total_cost, average_cost, current_value, total_profit_loss, profit_loss_percentage, create_time, update_time) 
VALUES (1, '{code}', {shares}, {cost}, {avg_cost}, {current_val}, {profit}, {profit_pct}, NOW(), NOW())
ON DUPLICATE KEY UPDATE total_shares={shares}, total_cost={cost}, average_cost={avg_cost}, current_value={current_val}, total_profit_loss={profit}, profit_loss_percentage={profit_pct}, update_time=NOW();"""
            sql_statements.append(sql.replace('\n', ' '))
            
    with open(OUTPUT_FILE, 'w') as f:
        f.write('\n'.join(sql_statements))
        
    print(f"Success! {len(sql_statements)} missing days bridged.")
    print(f"Generated dynamic SQL saved to {OUTPUT_FILE}")

if __name__ == '__main__':
    generate_sql()
