import random
import datetime
import uuid
import decimal

# Configuration
NUM_USERS = 10
NUM_FUNDS = 15  # Increased to allow variety with >8 holdings
DAYS_HISTORY = 450 # Requirement: >400 days
OUTPUT_FILE = "sql-script/test-data_20251122.sql"

# Constants
FUND_TYPES = [
    ("Equity", "US Large Cap Growth", 2.5, 0.03),
    ("Equity", "Global Tech Innovators", 3.2, 0.04),
    ("Equity", "Healthcare Opportunities", 1.8, 0.035),
    ("Bond", "US Treasury Bond", 1.05, 0.005),
    ("Bond", "Corporate High Yield", 1.12, 0.008),
    ("Bond", "Municipal Bond Fund", 1.03, 0.003),
    ("Hybrid", "Balanced Growth", 1.5, 0.015),
    ("Hybrid", "Income & Growth", 1.4, 0.012),
    ("Index", "S&P 500 Index", 4.5, 0.02),
    ("Index", "Nasdaq 100 Index", 5.2, 0.025),
    ("Equity", "Emerging Markets", 1.2, 0.045),
    ("Equity", "Dividend Appreciation", 1.6, 0.015),
    ("Bond", "Global Bond", 1.08, 0.006),
    ("Index", "Russell 2000", 2.1, 0.03),
    ("Hybrid", "Conservative Allocation", 1.1, 0.008)
]

# Helper functions
def random_date(start, end):
    return start + datetime.timedelta(
        seconds=random.randint(0, int((end - start).total_seconds())))

def format_decimal(value):
    return "{:.4f}".format(value)

def format_money(value):
    return "{:.2f}".format(value)

def generate_sql():
    sql_statements = []
    
    sql_statements.append("-- Generated Test Data")
    sql_statements.append("SET FOREIGN_KEY_CHECKS = 0;")
    sql_statements.append("TRUNCATE TABLE `user`;")
    sql_statements.append("TRUNCATE TABLE `fund_product`;")
    sql_statements.append("TRUNCATE TABLE `fund_net_value_history`;")
    sql_statements.append("TRUNCATE TABLE `fund_order`;")
    sql_statements.append("TRUNCATE TABLE `user_asset`;")
    sql_statements.append("TRUNCATE TABLE `fund_sales_stats`;")
    sql_statements.append("SET FOREIGN_KEY_CHECKS = 1;")
    sql_statements.append("")

    # 1. Users
    users = []
    sql_statements.append("-- 1. Users")
    # BCrypt hash for '123456'
    password_hash = "$2a$10$p6h21S.PGfPmFHMXqA2eveg1a9uTeZkb56IHvGP645k8jTnzbyc16"
    
    for i in range(1, NUM_USERS + 1):
        username = f"user{i}"
        email = f"user{i}@example.com"
        phone = f"1380000{i:04d}"
        risk_level = random.randint(1, 5)
        users.append({"id": i, "username": username})
        
        sql = f"INSERT INTO `user` (id, username, password, email, phone, risk_level, create_time, update_time) VALUES ({i}, '{username}', '{password_hash}', '{email}', '{phone}', {risk_level}, NOW(), NOW());"
        sql_statements.append(sql)
    sql_statements.append("")

    # 2. Funds & 3. History
    funds = []
    fund_history = {} # code -> {date_str -> net_value}
    
    sql_statements.append("-- 2. Funds & 3. Net Value History")
    start_date = datetime.date.today() - datetime.timedelta(days=DAYS_HISTORY)
    
    for i in range(NUM_FUNDS):
        # Cycle through types if we have more funds than types
        type_idx = i % len(FUND_TYPES)
        f_type, f_suffix, base_price, volatility = FUND_TYPES[type_idx]
        code = f"{i+1:06d}"
        name = f"MM Fund - {f_suffix} {i+1}" # Unique names
        
        # Generate history first to get current net value
        current_price = base_price
        history_sql = []
        fund_history[code] = {}
        
        # Simulate random walk
        prices = []
        price = base_price
        for day_offset in range(DAYS_HISTORY + 1):
            date = start_date + datetime.timedelta(days=day_offset)
            date_str = date.strftime("%Y-%m-%d")
            
            # Random fluctuation
            change_pct = random.uniform(-volatility, volatility + 0.0002) # Slight upward bias
            price = price * (1 + change_pct)
            if price < 0.5: price = 0.5 # Floor
            
            prices.append((date_str, price))
            fund_history[code][date_str] = price
            
            history_sql.append(f"INSERT INTO `fund_net_value_history` (fund_code, net_value, value_date) VALUES ('{code}', {format_decimal(price)}, '{date_str}');")
            
        current_net_value = prices[-1][1]
        yesterday_net_value = prices[-2][1]
        daily_growth = (current_net_value - yesterday_net_value) / yesterday_net_value
        
        funds.append({"code": code, "name": name})
        
        sql = f"INSERT INTO `fund_product` (id, name, code, type, net_value, daily_growth_rate, risk_level, status, issuing_company, description, create_time, update_time) VALUES ('{uuid.uuid4()}', '{name}', '{code}', '{f_type}', {format_decimal(current_net_value)}, {format_decimal(daily_growth)}, {random.randint(1,3)}, 'TRADING', 'MM Fund Corp', 'Test Fund', NOW(), NOW());"
        sql_statements.append(sql)
        sql_statements.extend(history_sql)
        sql_statements.append("")

    # 4. Orders & 5. Assets
    sql_statements.append("-- 4. Orders & 5. Assets")
    orders = []
    user_assets = {} # (user_id, fund_code) -> {shares, cost}
    
    # Generate orders
    for user in users:
        user_id = user["id"]
        
        # Requirement: Each user holds at least 8 funds
        num_holdings = random.randint(8, 12)
        user_funds = random.sample(funds, k=min(num_holdings, len(funds)))
        
        # Requirement: Each user has 20 orders
        # We will distribute 20 orders across these funds
        # First, ensure we buy each of the selected funds at least once
        orders_to_create = []
        
        # 1. Initial Buys for all selected funds
        for fund in user_funds:
            orders_to_create.append({"type": "BUY", "fund": fund})
            
        # 2. Fill the rest with random Buy/Sell
        remaining_orders = 20 - len(orders_to_create)
        for _ in range(remaining_orders):
            fund = random.choice(user_funds)
            # 70% Buy, 30% Sell
            action = "BUY" if random.random() > 0.3 else "SELL"
            orders_to_create.append({"type": action, "fund": fund})
            
        # Shuffle orders to randomize timeline, but we need to handle logic (can't sell before buy)
        # So we'll process them in time order actually.
        # Let's assign random dates to them and sort.
        
        timed_orders = []
        for order in orders_to_create:
            # Random date within history
            day_offset = random.randint(0, DAYS_HISTORY - 1)
            date = start_date + datetime.timedelta(days=day_offset)
            timed_orders.append({"date": date, "type": order["type"], "fund": order["fund"]})
            
        # Sort by date
        timed_orders.sort(key=lambda x: x["date"])
        
        for order in timed_orders:
            fund_code = order["fund"]["code"]
            date_str = order["date"].strftime("%Y-%m-%d")
            price = fund_history[fund_code][date_str]
            
            # Check current holdings for this fund
            current_shares = 0.0
            if (user_id, fund_code) in user_assets:
                current_shares = user_assets[(user_id, fund_code)]["shares"]
            
            # If SELL but no shares, change to BUY
            if order["type"] == "SELL" and current_shares < 0.01:
                order["type"] = "BUY"
                
            if order["type"] == "BUY":
                amount = random.randint(1000, 10000)
                shares = amount / price
                
                order_id = str(uuid.uuid4())
                sql = f"INSERT INTO `fund_order` (id, user_id, fund_code, transaction_type, amount, shares, transaction_price, confirmed_amount, status, create_time, update_time) VALUES ('{order_id}', {user_id}, '{fund_code}', 0, {format_money(amount)}, {format_decimal(shares)}, {format_decimal(price)}, {format_money(amount)}, 'CONFIRMED', '{date_str} 10:00:00', '{date_str} 10:00:00');"
                sql_statements.append(sql)
                
                # Update asset
                if (user_id, fund_code) not in user_assets:
                    user_assets[(user_id, fund_code)] = {"shares": 0.0, "cost": 0.0}
                
                user_assets[(user_id, fund_code)]["shares"] += shares
                user_assets[(user_id, fund_code)]["cost"] += amount
                
            else: # SELL
                # Sell portion
                sell_shares = current_shares * random.uniform(0.1, 0.5)
                sell_amount = sell_shares * price
                
                order_id = str(uuid.uuid4())
                sql = f"INSERT INTO `fund_order` (id, user_id, fund_code, transaction_type, amount, shares, transaction_price, confirmed_amount, status, create_time, update_time) VALUES ('{order_id}', {user_id}, '{fund_code}', 1, {format_money(sell_amount)}, {format_decimal(sell_shares)}, {format_decimal(price)}, {format_money(sell_amount)}, 'CONFIRMED', '{date_str} 14:00:00', '{date_str} 14:00:00');"
                sql_statements.append(sql)
                
                # Update asset
                avg_cost = user_assets[(user_id, fund_code)]["cost"] / user_assets[(user_id, fund_code)]["shares"]
                user_assets[(user_id, fund_code)]["shares"] -= sell_shares
                user_assets[(user_id, fund_code)]["cost"] -= sell_shares * avg_cost

    # Generate Asset SQL
    sql_statements.append("")
    sql_statements.append("-- User Assets (Calculated)")
    for (user_id, fund_code), asset in user_assets.items():
        shares = asset["shares"]
        if shares < 0.001: continue # Ignore negligible shares
        
        cost = asset["cost"]
        avg_cost = cost / shares if shares > 0 else 0
        
        # Current value based on latest price
        latest_date_str = (start_date + datetime.timedelta(days=DAYS_HISTORY)).strftime("%Y-%m-%d")
        latest_price = fund_history[fund_code][latest_date_str]
        current_value = shares * latest_price
        profit_loss = current_value - cost
        profit_loss_pct = (profit_loss / cost) if cost > 0 else 0
        
        sql = f"INSERT INTO `user_asset` (user_id, fund_code, total_shares, total_cost, average_cost, current_value, total_profit_loss, profit_loss_percentage, create_time, update_time) VALUES ({user_id}, '{fund_code}', {format_decimal(shares)}, {format_money(cost)}, {format_decimal(avg_cost)}, {format_money(current_value)}, {format_money(profit_loss)}, {format_decimal(profit_loss_pct)}, NOW(), NOW());"
        sql_statements.append(sql)

    # 6. Sales Stats (Simple aggregation)
    sql_statements.append("")
    sql_statements.append("-- 6. Sales Stats (Sample)")
    # Just generate some random stats for the last 30 days
    for i in range(30):
        date = start_date + datetime.timedelta(days=DAYS_HISTORY - i)
        date_str = date.strftime("%Y-%m-%d")
        for fund in funds:
             if random.random() > 0.5:
                 amount = random.randint(10000, 1000000)
                 sql = f"INSERT INTO `fund_sales_stats` (fund_code, total_amount, stats_date) VALUES ('{fund['code']}', {format_money(amount)}, '{date_str}');"
                 sql_statements.append(sql)

    return "\n".join(sql_statements)

if __name__ == "__main__":
    sql_content = generate_sql()
    with open(OUTPUT_FILE, "w") as f:
        f.write(sql_content)
    print(f"Generated SQL to {OUTPUT_FILE}")
