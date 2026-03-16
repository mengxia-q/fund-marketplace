import re

def extract_last_values(file_path):
    last_values = {}
    with open(file_path, 'r') as f:
        for line in f:
            if "INSERT INTO `fund_net_value_history`" in line:
                match = re.search(r"VALUES \('(\d+)', ([\d\.]+), '(\d{4}-\d{2}-\d{2})'\)", line)
                if match:
                    code = match.group(1)
                    val = float(match.group(2))
                    date = match.group(3)
                    
                    if code not in last_values or date > last_values[code]['date']:
                        last_values[code] = {'value': val, 'date': date}

    print("Last Values Found:")
    for code in sorted(last_values.keys()):
        print(f"Fund {code}: {last_values[code]['value']} on {last_values[code]['date']}")

if __name__ == "__main__":
    extract_last_values('/Users/vicky/Documents/project/fund-market/fund-marketplace/sql-script/test-data_20251122.sql')
