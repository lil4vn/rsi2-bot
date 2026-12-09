"""RSI(2) de Larry Connors sur SPY, QQQ, IWM et DIA, PAPER uniquement. Lancé chaque jour de bourse à 15h50 NY par le village.
Règles figées (celles du banc d'essai gurus.py, ne pas retoucher) :
  achat si RSI(2) < 10 et clôture > MM200 ; vente si clôture > MM5. 25 % du capital par ETF, long seulement.
Garde-fous: refuse le compte réel sauf ALLOW_LIVE=1 ; kill-switch fichier STOP ; journal rsi2_journal.jsonl."""
import os, sys, json, math, statistics
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import requests

DIR = Path(__file__).parent
for line in (DIR / ".env").read_text().splitlines() if (DIR / ".env").exists() else []:
    k, _, v = line.partition("=")
    if k and not k.startswith("#"): os.environ.setdefault(k.strip(), v.strip())

SYMBOLS = ["SPY", "QQQ", "IWM", "DIA"]  # 25 % du capital chacun (portefeuille testé dans gurus)
BASE = os.environ.get("APCA_BASE_URL", "https://paper-api.alpaca.markets")
H = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", ""), "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "")}
JOURNAL = DIR / "rsi2_journal.jsonl"


def decide(c: list[float], holding: bool) -> str:
    """c = clôtures quotidiennes, la dernière = aujourd'hui. Renvoie 'buy', 'sell' ou 'hold'."""
    if len(c) < 201:
        return "hold"
    g = sum(max(c[j] - c[j - 1], 0) for j in (-2, -1)); l = sum(max(c[j - 1] - c[j], 0) for j in (-2, -1))
    rsi = 100 if l == 0 else 100 - 100 / (1 + g / l)
    if not holding and rsi < 10 and c[-1] > statistics.mean(c[-201:-1]):
        return "buy"
    if holding and c[-1] > statistics.mean(c[-6:-1]):
        return "sell"
    return "hold"


def api(method, path, **kw):
    r = requests.request(method, BASE + path, headers=H, timeout=20, **kw); r.raise_for_status()
    return r.json() if r.text else {}


def log(e):
    e["ts"] = datetime.now(timezone.utc).isoformat()
    with JOURNAL.open("a") as f: f.write(json.dumps(e) + "\n")
    print(json.dumps(e))


def main():
    if "paper" not in BASE and os.environ.get("ALLOW_LIVE") != "1":
        sys.exit("Refus: compte réel non autorisé (ALLOW_LIVE=1 requis).")
    if (DIR / "STOP").exists():
        sys.exit("Kill-switch STOP présent: aucune action.")
    if sys.argv[1:] == ["check"]:  # teste les clés sans rien passer
        a = api("GET", "/v2/account"); return print(json.dumps({"equity": a["equity"], "cash": a["cash"]}))
    if not api("GET", "/v2/clock")["is_open"]:
        return log({"action": "skip", "reason": "marché fermé"})
    ny = datetime.now(ZoneInfo("America/New_York"))
    if (ny.hour, ny.minute) < (15, 25):  # GitHub lance 2 horaires (été/hiver) : on n'agit qu'en fin de séance
        return print(json.dumps({"action": "skip", "reason": f"trop tôt ({ny:%H:%M} NY)"}))
    start = (datetime.now(timezone.utc) - timedelta(days=420)).date().isoformat()
    held = {p["symbol"] for p in api("GET", "/v2/positions")}
    acct = api("GET", "/v2/account")
    for sym in SYMBOLS:
        j = requests.get(f"https://data.alpaca.markets/v2/stocks/{sym}/bars", headers=H, timeout=20,
                         params={"timeframe": "1Day", "start": start, "limit": 1000, "adjustment": "all", "feed": "iex"}).json()
        c = [b["c"] for b in j.get("bars") or []]
        act = decide(c, sym in held)
        if act == "buy":
            qty = math.floor(min(float(acct["equity"]) * 0.25, float(acct["cash"])) * 0.98 / c[-1])
            if qty < 1:
                log({"symbol": sym, "action": "skip", "reason": "cash insuffisant", "price": c[-1]}); continue
            api("POST", "/v2/orders", json={"symbol": sym, "qty": qty, "side": "buy", "type": "market", "time_in_force": "day"})
            acct["cash"] = str(float(acct["cash"]) - qty * c[-1])
        elif act == "sell":
            api("DELETE", f"/v2/positions/{sym}")
        log({"symbol": sym, "action": act, "price": c[-1] if c else None, "bars": len(c), "holding": sym in held})


if __name__ == "__main__":
    main()
