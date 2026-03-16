import random
import uuid
import re
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP, getcontext

# Set precision
getcontext().prec = 20

# Configuration
START_DATE = datetime(2026, 2, 10)
END_DATE = datetime(2026, 2, 28)
OUTPUT_FILE = 'sql-script/update_test_data_2026-02-28.sql'
INPUT_FILE = 'sql-script/new_test_data_2026-02-09.sql'

# Initial values from existing data (2026-02-09)
funds = {
    '000001': {'value': Decimal('2.8593')},
    '000002': {'value': Decimal('1.2637')},
    '000003': {'value': Decimal('1.9780')},
    '000004': {'value': Decimal('1.3049')},
    '000005': {'value': Decimal('1.3333')},
    '000006': {'value': Decimal('1.2662')},
    '000007': {'value': Decimal('1.8038')},
    '000008': {'value': Decimal('1.4093')},
    '000009': {'value': Decimal('4.2379')},
    '000010': {'value': Decimal('5.6666')},
    '000011': {'value': Decimal('0.4846')},
    '000012': {'value': Decimal('1.7902')},
    '000013': {'value': Decimal('1.1135')},
    '000014': {'value': Decimal('1.3095')},
    '000015': {'value': Decimal('0.9385')},
}

def parse_user_assets(file_path):
    assets = {}
    try:
        with open(file_path, 'r') as f:
            content = f.read()
            # Regex to find user_asset inserts for user_id=1
            matches = re.finditer(r"INSERT INTO `user_asset`.*?VALUES\s*\(1,\s*'(\d+)',\s*([\d\.]+),\s*([\d\.]+),", content, re.IGNORECASE | re.DOTALL)
            for match in matches:
                code = match.group(1)
                shares = Decimal(match.group(2))
                cost = Decimal(match.group(3))
                assets[code] = {'shares': shares, 'cost': cost}
    except Exception as e:
        print(f"Warning: Could not parse assets: {e}")
    return assets

def generate_sql():
    user_assets = parse_user_assets(INPUT_FILE)
    print(f"Initial User Assets: {user_assets}")
    
    sql_statements = []
    
    current_date = START_DATE
    while current_date <= END_DATE:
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

            # 3. Generate Sales Stats (Random)
            total_sales = Decimal(random.uniform(100000, 5000000)).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
            sql = f"INSERT INTO `fund_sales_stats` (fund_code, total_amount, stats_date) VALUES ('{code}', {total_sales}, '{date_str}');"
            sql_statements.append(sql)

        # 2. Simulate User Orders (User 1)
        # 30% chance to trade each day
        if random.random() < 0.3:
            # Randomly choose a fund
            code = random.choice(list(funds.keys()))
            net_value = funds[code]['value']
            
            # Buy or Sell?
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
                # Sell
                current_shares = user_assets[code]['shares']
                # Sell between 10% and 100% of holding
                sell_ratio = Decimal(random.uniform(0.1, 1.0))
                shares = (current_shares * sell_ratio).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
                amount = (shares * net_value).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
                
                # Update cost (proportional reduction)
                if current_shares > 0:
                    cost_reduction = (shares / current_shares) * user_assets[code]['cost']
                else:
                    cost_reduction = Decimal('0')
                    
                user_assets[code]['shares'] -= shares
                user_assets[code]['cost'] -= cost_reduction
                
                trans_type = 1 # Sell

            order_id = str(uuid.uuid4())
            # confirmed_amount = amount for now
            sql = f"INSERT INTO `fund_order` (id, user_id, fund_code, transaction_type, amount, shares, transaction_price, confirmed_amount, status, create_time, update_time) VALUES ('{order_id}', 1, '{code}', {trans_type}, {amount}, {shares}, {net_value}, {amount}, 'CONFIRMED', '{date_str} 10:00:00', '{date_str} 10:00:00');"
            sql_statements.append(sql)

        current_date += timedelta(days=1)
    
    
    # 4. Final Updates
    sql_statements.append("\n-- Update Fund Products")
    for code, data in funds.items():
        sql = f"UPDATE `fund_product` SET net_value = {data['value']}, daily_growth_rate = {data['last_growth']}, update_time = NOW() WHERE code = '{code}';"
        sql_statements.append(sql)

    sql_statements.append("\n-- Update User Assets")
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
        
    print(f"Successfully generated {len(sql_statements)} statements to {OUTPUT_FILE}")

if __name__ == '__main__':
    generate_sql()
