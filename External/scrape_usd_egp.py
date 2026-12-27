"""Scrape the daily USD/EGP exchange rate from Yahoo Finance (ticker EGP=X).

Source : Yahoo Finance, https://finance.yahoo.com/quote/EGP=X/history
Endpoint used: https://query1.finance.yahoo.com/v8/finance/chart/EGP=X (the JSON feed
behind the public history page).
Terms  : Yahoo Terms of Service (https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html)
         allow personal, non-commercial use of the content; this is a university project.
         Data are for information only, not for trading.
Output : usd_egp_daily.csv  (date, usd_egp_close) - one row per trading day.
Run    : python scrape_usd_egp.py   (writes the file next to this script)
"""
import datetime as dt
import pathlib
import pandas as pd
import requests

URL = "https://query1.finance.yahoo.com/v8/finance/chart/EGP=X"
START, END = dt.datetime(2022, 10, 1), dt.datetime(2024, 12, 9)


def scrape(start=START, end=END):
    params = {"period1": int(start.replace(tzinfo=dt.timezone.utc).timestamp()),
              "period2": int(end.replace(tzinfo=dt.timezone.utc).timestamp()),
              "interval": "1d"}
    r = requests.get(URL, params=params, timeout=30,
                     headers={"User-Agent": "Mozilla/5.0 (university course project)"})
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    df = pd.DataFrame({"date": pd.to_datetime(res["timestamp"], unit="s").normalize(),
                       "usd_egp_close": res["indicators"]["quote"][0]["close"]})
    return df.dropna().drop_duplicates("date", keep="last").sort_values("date")


if __name__ == "__main__":
    out = pathlib.Path(__file__).with_name("usd_egp_daily.csv")
    df = scrape()
    df.to_csv(out, index=False, float_format="%.4f")
    print(f"saved {len(df)} rows to {out} ({df.date.min().date()} .. {df.date.max().date()})")
