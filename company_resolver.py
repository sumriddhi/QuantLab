"""
QuantLab - Company & Ticker Resolver
====================================

Resolves public companies, ETFs, and globally listed securities.

Resolution pipeline:
1. Detect known private companies.
2. Check known company aliases.
3. Validate direct ticker input.
4. Search Yahoo Finance.
5. Try international exchange suffixes.
6. Return one consistent response structure.
"""

from typing import Optional, Dict, Any
import yfinance as yf


# =========================================================
# PRIVATE COMPANIES
# =========================================================

PRIVATE_COMPANIES = {
    "spacex": "SpaceX",
    "openai": "OpenAI",
    "stripe": "Stripe",
    "epic games": "Epic Games",
    "databricks": "Databricks",
    "discord": "Discord",
    "canva": "Canva",
    "revolut": "Revolut",
    "anduril": "Anduril",
    "anthropic": "Anthropic",
    "figma": "Figma",
    "shein": "SHEIN",
    "bytedance": "ByteDance",
    "tiktok": "ByteDance / TikTok",
    "xai": "xAI",
    "mistral ai": "Mistral AI",
}


# =========================================================
# COMPANY ALIASES
# =========================================================

COMPANY_ALIASES = {

    # US TECHNOLOGY
    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "alphabet": "GOOGL",
    "amazon": "AMZN",
    "tesla": "TSLA",
    "nvidia": "NVDA",
    "meta": "META",
    "facebook": "META",
    "netflix": "NFLX",
    "amd": "AMD",
    "intel": "INTC",
    "oracle": "ORCL",
    "ibm": "IBM",
    "adobe": "ADBE",
    "salesforce": "CRM",
    "paypal": "PYPL",
    "uber": "UBER",
    "airbnb": "ABNB",
    "spotify": "SPOT",
    "snap": "SNAP",
    "snapchat": "SNAP",
    "palantir": "PLTR",
    "snowflake": "SNOW",
    "crowdstrike": "CRWD",
    "coinbase": "COIN",
    "shopify": "SHOP",
    "zoom": "ZM",

    # US FINANCIAL
    "jpmorgan": "JPM",
    "jp morgan": "JPM",
    "bank of america": "BAC",
    "goldman sachs": "GS",
    "morgan stanley": "MS",
    "visa": "V",
    "mastercard": "MA",
    "american express": "AXP",
    "blackrock": "BLK",
    "wells fargo": "WFC",

    # US CONSUMER
    "walmart": "WMT",
    "costco": "COST",
    "coca cola": "KO",
    "coca-cola": "KO",
    "pepsi": "PEP",
    "mcdonalds": "MCD",
    "nike": "NKE",
    "starbucks": "SBUX",
    "disney": "DIS",

    # US INDUSTRIAL / ENERGY
    "boeing": "BA",
    "caterpillar": "CAT",
    "general electric": "GE",
    "exxon": "XOM",
    "exxon mobil": "XOM",
    "chevron": "CVX",

    # INDIA
    "reliance": "RELIANCE.NS",
    "reliance industries": "RELIANCE.NS",
    "tcs": "TCS.NS",
    "tata consultancy services": "TCS.NS",
    "infosys": "INFY.NS",
    "hdfc bank": "HDFCBANK.NS",
    "icici bank": "ICICIBANK.NS",
    "sbi": "SBIN.NS",
    "state bank of india": "SBIN.NS",
    "bharti airtel": "BHARTIARTL.NS",
    "airtel": "BHARTIARTL.NS",
    "itc": "ITC.NS",
    "l&t": "LT.NS",
    "larsen and toubro": "LT.NS",
    "bajaj finance": "BAJFINANCE.NS",
    "axis bank": "AXISBANK.NS",
    "kotak bank": "KOTAKBANK.NS",
    "maruti": "MARUTI.NS",
    "maruti suzuki": "MARUTI.NS",
    "mahindra": "M&M.NS",
    "mahindra and mahindra": "M&M.NS",
    "tata motors": "TATAMOTORS.NS",
    "sun pharma": "SUNPHARMA.NS",
    "asian paints": "ASIANPAINT.NS",
    "titan": "TITAN.NS",
    "zomato": "ETERNAL.NS",
    "eternal": "ETERNAL.NS",
    "paytm": "PAYTM.NS",
    "nykaa": "NYKAA.NS",
    "adani enterprises": "ADANIENT.NS",
    "adani ports": "ADANIPORTS.NS",
    "adani green": "ADANIGREEN.NS",

    # UK
    "shell": "SHEL.L",
    "bp": "BP.L",
    "hsbc": "HSBA.L",
    "unilever": "ULVR.L",
    "barclays": "BARC.L",
    "vodafone": "VOD.L",
    "rolls royce": "RR.L",

    # EUROPE
    "sap": "SAP.DE",
    "siemens": "SIE.DE",
    "allianz": "ALV.DE",
    "mercedes": "MBG.DE",
    "volkswagen": "VOW3.DE",
    "lvmh": "MC.PA",
    "airbus": "AIR.PA",
    "loreal": "OR.PA",
    "asml": "ASML.AS",
    "philips": "PHIA.AS",
    "nestle": "NESN.SW",
    "novartis": "NOVN.SW",
    "ubs": "UBSG.SW",

    # JAPAN
    "toyota": "7203.T",
    "sony": "6758.T",
    "softbank": "9984.T",
    "nintendo": "7974.T",

    # CHINA / HONG KONG
    "alibaba": "9988.HK",
    "tencent": "0700.HK",
    "xiaomi": "1810.HK",
    "byd": "1211.HK",

    # SOUTH KOREA
    "samsung": "005930.KS",
    "samsung electronics": "005930.KS",
    "hyundai": "005380.KS",

    # AUSTRALIA
    "bhp": "BHP.AX",
    "rio tinto australia": "RIO.AX",
    "commonwealth bank": "CBA.AX",

    # CANADA
    "royal bank of canada": "RY.TO",
    "td bank": "TD.TO",
    "shopify canada": "SHOP.TO",

    # BRAZIL
    "petrobras": "PETR4.SA",
    "vale": "VALE3.SA",
}


# =========================================================
# STANDARD RESPONSE
# =========================================================

def _response(
    status: str,
    ticker: Optional[str] = None,
    company_name: str = "",
    exchange: str = "MARKET",
    quote_type: str = "EQUITY",
    message: str = ""
) -> Dict[str, Any]:

    return {
        "status": status,
        "ticker": ticker,
        "company_name": company_name,
        "exchange": exchange,
        "quote_type": quote_type,
        "display_symbol": (
            f"{ticker} • {exchange}"
            if ticker
            else ""
        ),
        "message": message
    }


# =========================================================
# VALIDATE TICKER
# =========================================================

def _validate_ticker(
    ticker: str
) -> Optional[Dict[str, Any]]:
    """
    Validate a ticker using Yahoo Finance.

    Returns None when the ticker cannot be validated.
    """

    if not ticker:
        return None

    ticker = ticker.strip().upper()

    if not ticker:
        return None

    try:

        ticker_obj = yf.Ticker(ticker)

        history = ticker_obj.history(
            period="5d",
            auto_adjust=False
        )

        if history is None or history.empty:
            return None

        company_name = ticker

        exchange = "MARKET"

        quote_type = "EQUITY"

        try:

            info = ticker_obj.info

            if isinstance(info, dict):

                company_name = (
                    info.get("longName")
                    or info.get("shortName")
                    or ticker
                )

                exchange = (
                    info.get("exchange")
                    or info.get("fullExchangeName")
                    or "MARKET"
                )

                quote_type = (
                    info.get("quoteType")
                    or "EQUITY"
                )

        except Exception:
            pass

        return _response(
            status="valid",
            ticker=ticker,
            company_name=str(company_name),
            exchange=str(exchange),
            quote_type=str(quote_type),
            message="Company resolved successfully."
        )

    except Exception:
        return None


# =========================================================
# YAHOO FINANCE SEARCH
# =========================================================

def _search_yahoo(
    query: str
) -> Optional[Dict[str, Any]]:

    try:

        search = yf.Search(
            query,
            max_results=15
        )

        quotes = search.quotes

        if not quotes:
            return None

        # -------------------------------------------------
        # Prefer stocks
        # -------------------------------------------------

        for quote in quotes:

            if not isinstance(quote, dict):
                continue

            symbol = quote.get("symbol")

            quote_type = str(
                quote.get("quoteType", "")
            ).upper()

            if not symbol:
                continue

            if quote_type == "EQUITY":

                result = _validate_ticker(symbol)

                if result:
                    return result

        # -------------------------------------------------
        # Then ETFs
        # -------------------------------------------------

        for quote in quotes:

            if not isinstance(quote, dict):
                continue

            symbol = quote.get("symbol")

            quote_type = str(
                quote.get("quoteType", "")
            ).upper()

            if not symbol:
                continue

            if quote_type == "ETF":

                result = _validate_ticker(symbol)

                if result:
                    return result

    except Exception:
        return None

    return None


# =========================================================
# MAIN RESOLVER
# =========================================================

def resolve_company_or_ticker(
    query: str
) -> Dict[str, Any]:
    """
    Resolve a company name or ticker symbol.

    Always returns a dictionary containing:

        status
        ticker
        company_name
        exchange
        quote_type
        display_symbol
        message
    """

    # =====================================================
    # INPUT VALIDATION
    # =====================================================

    if not query or not query.strip():

        return _response(
            status="invalid",
            message=(
                "Please enter a company name or ticker symbol."
            )
        )

    clean_query = query.strip()

    query_lower = clean_query.lower()


    # =====================================================
    # PRIVATE COMPANY
    # =====================================================

    if query_lower in PRIVATE_COMPANIES:

        company = PRIVATE_COMPANIES[query_lower]

        return _response(
            status="private",
            company_name=company,
            message=(
                f"{company} is privately held and does not "
                "currently have publicly traded stock data."
            )
        )


    # =====================================================
    # COMPANY ALIAS
    # =====================================================

    if query_lower in COMPANY_ALIASES:

        ticker = COMPANY_ALIASES[query_lower]

        result = _validate_ticker(ticker)

        if result:
            return result


    # =====================================================
    # DIRECT TICKER
    # =====================================================

    direct_ticker = clean_query.upper()

    result = _validate_ticker(direct_ticker)

    if result:
        return result


    # =====================================================
    # YAHOO SEARCH
    # =====================================================

    result = _search_yahoo(clean_query)

    if result:
        return result


    # =====================================================
    # INTERNATIONAL EXCHANGE SUFFIXES
    # =====================================================

    exchange_suffixes = [

        ".NS",
        ".BO",

        ".L",

        ".TO",
        ".V",

        ".AX",

        ".T",

        ".HK",

        ".KS",
        ".KQ",

        ".SS",
        ".SZ",

        ".DE",

        ".PA",

        ".SW",

        ".AS",

        ".MI",

        ".MC",

        ".ST",

        ".CO",

        ".HE",

        ".OL",

        ".SI",

        ".SA",

        ".MX",

        ".TA",

        ".JO",
    ]


    # Avoid adding a suffix if the user already supplied one.

    if "." not in direct_ticker:

        for suffix in exchange_suffixes:

            candidate = (
                direct_ticker + suffix
            )

            result = _validate_ticker(candidate)

            if result:
                return result


    # =====================================================
    # INVALID
    # =====================================================

    return _response(
        status="invalid",
        company_name=clean_query,
        message=(
            f"No publicly traded security could be found "
            f"for '{clean_query}'. Try a listed company name "
            "or an exchange-qualified ticker."
        )
    )