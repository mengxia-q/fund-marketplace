"""Writes the 15 synthetic fund factsheets used as the chat's fund knowledge base.

The code, name, type, risk level, issuer and start date match the platform's fund_product table.
Everything else (objective, fees, holdings, manager) is illustrative demo content, and each
factsheet says so. NAVs are deliberately left out: the live NAV comes from the platform.

Run: python make_factsheets.py  (writes factsheet_<code>.txt next to this script)
"""
from pathlib import Path

AS_OF = "2026-11-30"
RISK = {1: "1 (lower risk on the platform's 1 to 3 scale)",
        2: "2 (medium risk on the platform's 1 to 3 scale)",
        3: "3 (higher risk on the platform's 1 to 3 scale)"}

# code: (name, type, risk, benchmark, expense %, manager, objective, holdings, allocation, risks)
FUNDS = {
    "000001": ("US Large Cap Growth 1", "Equity", 3, "Russell 1000 Growth Index", 0.62, "Dana Whitfield",
               "Long-term capital growth by investing in large US companies with above-average earnings growth.",
               [("NVIDIA", 9.8), ("Microsoft", 8.9), ("Apple", 7.6), ("Amazon", 6.1), ("Alphabet Class A", 5.4)],
               "Information technology 46%, communication services 14%, consumer discretionary 15%, health care 9%, other 13%, cash 3%",
               "Concentration in a few large technology companies; growth stocks can fall sharply when interest rates rise."),
    "000002": ("Global Tech Innovators 2", "Equity", 2, "MSCI ACWI Information Technology Index", 0.78, "Priya Raman",
               "Long-term growth from technology companies worldwide, including semiconductors, cloud software and AI infrastructure.",
               [("NVIDIA", 8.7), ("Taiwan Semiconductor (TSMC)", 7.9), ("Microsoft", 7.2), ("Advanced Micro Devices (AMD)", 4.6), ("ASML Holding", 4.1)],
               "Semiconductors 41%, software 33%, hardware and equipment 17%, IT services 6%, cash 3%; United States 68%, Taiwan 9%, Netherlands 5%, Japan 5%, other 13%",
               "Sector concentration; currency risk on non-US holdings; export controls on chips can affect semiconductor holdings."),
    "000003": ("Healthcare Opportunities 3", "Equity", 2, "S&P 500 Health Care Index", 0.70, "Marcus Lee",
               "Long-term growth from pharmaceutical, biotechnology, medical device and health services companies.",
               [("Eli Lilly", 9.1), ("UnitedHealth Group", 6.3), ("Johnson & Johnson", 5.8), ("AbbVie", 5.2), ("Intuitive Surgical", 3.9)],
               "Pharmaceuticals 38%, biotechnology 21%, medical devices 19%, health services 17%, cash 5%",
               "Drug approval and pricing regulation; patent expiries; sector concentration."),
    "000004": ("US Treasury Bond 4", "Bond", 1, "Bloomberg US Treasury Index", 0.15, "Helen Ortiz",
               "Current income and capital preservation by investing in US Treasury notes and bonds.",
               [("US Treasury 4.25% 2030", 8.2), ("US Treasury 3.875% 2033", 7.5), ("US Treasury 4.5% 2027", 6.9), ("US Treasury 4.0% 2035", 6.1), ("US Treasury 4.625% 2045", 4.8)],
               "US Treasury notes and bonds 97%, cash 3%; average duration 6.1 years; average credit quality AAA",
               "Interest rate risk: bond prices fall when rates rise; inflation can reduce real returns."),
    "000005": ("Corporate High Yield 5", "Bond", 2, "ICE BofA US High Yield Index", 0.68, "Victor Chen",
               "High current income from bonds issued by companies rated below investment grade.",
               [("CCO Holdings 5.125% 2029", 1.9), ("Carnival 6.0% 2029", 1.7), ("Tenet Healthcare 6.125% 2030", 1.6), ("Ford Motor Credit 5.113% 2029", 1.5), ("Venture Global LNG 9.5% 2029", 1.4)],
               "BB-rated 52%, B-rated 37%, CCC-rated 7%, cash 4%; average duration 3.4 years",
               "Credit and default risk; prices can fall sharply in recessions; liquidity risk."),
    "000006": ("Municipal Bond Fund 6", "Bond", 2, "Bloomberg Municipal Bond Index", 0.35, "Grace Kim",
               "Income exempt from US federal income tax, by investing in investment-grade municipal bonds.",
               [("New York City GO 5.0% 2034", 3.1), ("California State GO 4.0% 2038", 2.8), ("Texas Transportation Commission 5.0% 2036", 2.4), ("Illinois State GO 5.0% 2031", 2.2), ("Massachusetts School Building Authority 5.0% 2040", 2.0)],
               "General obligation 41%, revenue bonds 55%, cash 4%; average duration 5.8 years; average credit quality AA",
               "Interest rate risk; credit risk of state and local issuers; changes in tax law."),
    "000007": ("Balanced Growth 7", "Hybrid", 2, "60% S&P 500 Index / 40% Bloomberg US Aggregate Bond Index", 0.55, "Samuel Brooks",
               "Growth with moderate volatility, through a mix of about 60% stocks and 40% bonds, rebalanced quarterly.",
               [("S&P 500 Index 9 (affiliated fund)", 34.0), ("US Treasury Bond 4 (affiliated fund)", 22.0), ("US Large Cap Growth 1 (affiliated fund)", 14.0), ("Global Bond 13 (affiliated fund)", 12.0), ("Dividend Appreciation 12 (affiliated fund)", 10.0)],
               "Stocks 60%, bonds 38%, cash 2%",
               "Both stock and bond markets can fall at the same time; allocation decisions may not work as intended."),
    "000008": ("Income & Growth 8", "Hybrid", 1, "40% S&P 500 Index / 60% Bloomberg US Aggregate Bond Index", 0.50, "Laura Bennett",
               "Regular income with some growth, through about 40% dividend-paying stocks and 60% bonds.",
               [("US Treasury Bond 4 (affiliated fund)", 30.0), ("Dividend Appreciation 12 (affiliated fund)", 25.0), ("Global Bond 13 (affiliated fund)", 20.0), ("Municipal Bond Fund 6 (affiliated fund)", 10.0), ("S&P 500 Index 9 (affiliated fund)", 12.0)],
               "Stocks 39%, bonds 59%, cash 2%; pays income quarterly",
               "Interest rate risk on the bond part; dividend cuts on the stock part."),
    "000009": ("S&P 500 Index 9", "Index", 2, "S&P 500 Index", 0.05, "Index team (passive)",
               "Track the S&P 500 Index of large US companies, before fees.",
               [("NVIDIA", 7.4), ("Apple", 6.8), ("Microsoft", 6.3), ("Amazon", 3.9), ("Alphabet Class A", 2.4)],
               "Information technology 33%, financials 13%, health care 9%, consumer discretionary 10%, communication services 10%, other 25%",
               "Market risk: the fund falls when the index falls; tracking difference from fees and cash."),
    "000010": ("Nasdaq 100 Index 10", "Index", 3, "Nasdaq-100 Index", 0.20, "Index team (passive)",
               "Track the Nasdaq-100 Index of the largest non-financial companies listed on Nasdaq, before fees.",
               [("NVIDIA", 9.6), ("Apple", 8.4), ("Microsoft", 8.1), ("Amazon", 5.5), ("Broadcom", 5.0)],
               "Information technology 60%, communication services 16%, consumer discretionary 13%, other 11%; holds Advanced Micro Devices (AMD) at 1.7%",
               "High concentration in technology; higher volatility than broad market indices."),
    "000011": ("Emerging Markets 11", "Equity", 2, "MSCI Emerging Markets Index", 0.85, "Arjun Mehta",
               "Long-term growth from companies in emerging economies in Asia, Latin America and Europe.",
               [("Taiwan Semiconductor (TSMC)", 9.9), ("Tencent Holdings", 4.6), ("Samsung Electronics", 3.4), ("Alibaba Group", 2.7), ("HDFC Bank", 1.6)],
               "China 26%, Taiwan 20%, India 18%, South Korea 10%, Brazil 5%, other 18%, cash 3%",
               "Political and currency risk; less liquid markets; different accounting standards."),
    "000012": ("Dividend Appreciation 12", "Equity", 1, "S&P US Dividend Growers Index", 0.40, "Robert Hale",
               "Long-term growth and rising income from US companies with a record of increasing their dividends.",
               [("Microsoft", 4.9), ("JPMorgan Chase", 4.2), ("Broadcom", 4.0), ("Procter & Gamble", 3.1), ("Johnson & Johnson", 3.0)],
               "Financials 22%, information technology 21%, health care 15%, industrials 14%, consumer staples 12%, other 14%, cash 2%",
               "Dividends can be cut; the fund can lag in strong growth markets."),
    "000013": ("Global Bond 13", "Bond", 1, "Bloomberg Global Aggregate Index (USD hedged)", 0.30, "Ingrid Larsen",
               "Income and diversification from investment-grade government and corporate bonds worldwide, with currency risk hedged to US dollars.",
               [("US Treasury 4.0% 2031", 6.5), ("Japan Government Bond 1.0% 2034", 4.8), ("German Bund 2.5% 2035", 4.1), ("UK Gilt 4.25% 2032", 3.2), ("France OAT 3.0% 2034", 2.9)],
               "Government bonds 63%, corporate bonds 24%, securitized 9%, cash 4%; average duration 6.6 years",
               "Interest rate risk in several countries; hedging costs; credit risk on corporate bonds."),
    "000014": ("Russell 2000 14", "Index", 2, "Russell 2000 Index", 0.10, "Index team (passive)",
               "Track the Russell 2000 Index of small US companies, before fees.",
               [("Credo Technology", 0.6), ("Fabrinet", 0.4), ("IonQ", 0.4), ("Ensign Group", 0.3), ("Carpenter Technology", 0.3)],
               "Industrials 18%, financials 18%, health care 16%, information technology 14%, consumer discretionary 10%, other 24%",
               "Small companies are more volatile and less liquid than large ones."),
    "000015": ("Conservative Allocation 15", "Hybrid", 3, "30% MSCI ACWI Index / 70% Bloomberg US Aggregate Bond Index", 0.48, "Elena Petrova",
               "Income and capital preservation with some growth, through about 30% stocks and 70% bonds. The platform rates this fund at risk level 3 because it may use options and futures to adjust its allocation.",
               [("US Treasury Bond 4 (affiliated fund)", 35.0), ("Global Bond 13 (affiliated fund)", 25.0), ("S&P 500 Index 9 (affiliated fund)", 18.0), ("Emerging Markets 11 (affiliated fund)", 7.0), ("Corporate High Yield 5 (affiliated fund)", 8.0)],
               "Stocks 30%, bonds 68%, cash 2%; may use options and futures up to 20% of assets",
               "Derivatives can magnify losses; interest rate risk on the bond part."),
}


def factsheet(code: str) -> str:
    name, ftype, risk, bench, fee, manager, objective, holdings, alloc, risks = FUNDS[code]
    rows = "\n".join(f"{i}. {h}: {w:.1f}% of net assets" for i, (h, w) in enumerate(holdings, 1))
    return f"""Title: {name} Fund Factsheet
Fund code: {code}
As of: {AS_OF}
Publisher: MM Fund Corp

{name} (fund code {code}): Fund Factsheet as of {AS_OF}
Synthetic demo document for the Fund Marketplace platform. Figures are illustrative and are not real fund data. Not investment advice.

{name} (fund code {code}): key facts
Fund type: {ftype}. Platform risk level: {RISK[risk]}. Issuer: MM Fund Corp. Fund start date on the platform: 2025-11-23. Portfolio manager: {manager}. Benchmark: {bench}.

{name} (fund code {code}): fees and dealing
Annual expense ratio: {fee:.2f}%. Purchase fee: none. Redemption fee: 0.50% on shares held less than 30 days, otherwise none. Minimum first purchase: $100; minimum additional purchase: $10. Dealing: every business day; orders placed before 3:00 pm US Eastern Time use that day's NAV; redemption proceeds settle in 1 business day (T+1). The latest NAV is shown on the platform's fund page, not in this factsheet.

{name} (fund code {code}): investment objective and strategy
{objective}

{name} (fund code {code}): top 5 holdings as of {AS_OF}
{rows}

{name} (fund code {code}): allocation as of {AS_OF}
{alloc}.

{name} (fund code {code}): main risks
{risks} Past performance does not guarantee future results.
"""


if __name__ == "__main__":
    out = Path(__file__).parent
    for code in FUNDS:
        (out / f"factsheet_{code}.txt").write_text(factsheet(code), encoding="utf-8")
    print(f"Wrote {len(FUNDS)} factsheets to {out}")
