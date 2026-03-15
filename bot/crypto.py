import requests

COINGECKO_URL = "https://api.coingecko.com/api/v3"

COIN_IDS = {
    "BTC": "bitcoin", "ETH": "ethereum", "USDT": "tether",
    "BNB": "binancecoin", "SOL": "solana", "ADA": "cardano",
    "XRP": "ripple", "DOGE": "dogecoin", "TON": "the-open-network",
    "MATIC": "matic-network", "LTC": "litecoin", "DOT": "polkadot",
    "AVAX": "avalanche-2", "LINK": "chainlink", "UNI": "uniswap",
    "SHIB": "shiba-inu", "TRX": "tron", "ATOM": "cosmos",
    "XLM": "stellar", "NEAR": "near", "APT": "aptos",
    "ARB": "arbitrum", "OP": "optimism", "FLOKI": "floki",
    "PEPE": "pepe", "WIF": "dogwifcoin", "NOT": "notcoin",
    "DOGS": "dogs-coin", "HMSTR": "hamster-kombat",
}

FIAT_SYMBOLS = {
    "USD": "usd", "EUR": "eur", "RUB": "rub", "UAH": "uah",
    "KZT": "kzt", "GBP": "gbp", "CNY": "cny", "JPY": "jpy",
    "USDT": "usd", "USDC": "usd",
}

def get_price(coin_symbol: str, vs_currency: str = "usd") -> float | None:
    coin_id = COIN_IDS.get(coin_symbol.upper())
    if not coin_id:
        return None
    vs = vs_currency.lower()
    try:
        resp = requests.get(
            f"{COINGECKO_URL}/simple/price",
            params={"ids": coin_id, "vs_currencies": vs},
            timeout=10
        )
        data = resp.json()
        return data.get(coin_id, {}).get(vs)
    except Exception:
        return None

def convert(amount: float, from_sym: str, to_sym: str) -> str:
    from_sym = from_sym.upper()
    to_sym = to_sym.upper()

    if from_sym in FIAT_SYMBOLS and to_sym in COIN_IDS:
        price = get_price(to_sym, FIAT_SYMBOLS[from_sym])
        if price and price > 0:
            result = amount / price
            return f"💱 {amount:,.2f} {from_sym} = {result:,.8f} {to_sym}"
    elif from_sym in COIN_IDS and to_sym in FIAT_SYMBOLS:
        price = get_price(from_sym, FIAT_SYMBOLS[to_sym])
        if price:
            result = amount * price
            return f"💱 {amount:,.8f} {from_sym} = {result:,.2f} {to_sym}"
    elif from_sym in COIN_IDS and to_sym in COIN_IDS:
        price_from_usd = get_price(from_sym, "usd")
        price_to_usd = get_price(to_sym, "usd")
        if price_from_usd and price_to_usd:
            result = (amount * price_from_usd) / price_to_usd
            return f"💱 {amount:,.8f} {from_sym} = {result:,.8f} {to_sym}"

    return f"❌ Не могу конвертировать {from_sym} → {to_sym}. Проверь символы монет."

def get_top_prices() -> str:
    try:
        resp = requests.get(
            f"{COINGECKO_URL}/simple/price",
            params={
                "ids": "bitcoin,ethereum,the-open-network,solana,tether",
                "vs_currencies": "usd,rub"
            },
            timeout=10
        )
        data = resp.json()
        lines = ["💰 <b>Актуальные курсы:</b>\n"]
        coins = [
            ("bitcoin", "BTC"), ("ethereum", "ETH"),
            ("the-open-network", "TON"), ("solana", "SOL"), ("tether", "USDT")
        ]
        for cid, sym in coins:
            usd = data.get(cid, {}).get("usd", "?")
            rub = data.get(cid, {}).get("rub", "?")
            if isinstance(usd, (int, float)):
                usd_str = f"${usd:,.2f}"
            else:
                usd_str = str(usd)
            if isinstance(rub, (int, float)):
                rub_str = f"₽{rub:,.0f}"
            else:
                rub_str = str(rub)
            lines.append(f"• <b>{sym}</b>: {usd_str} / {rub_str}")
        return "\n".join(lines)
    except Exception as e:
        return f"❌ Ошибка получения курсов: {e}"
