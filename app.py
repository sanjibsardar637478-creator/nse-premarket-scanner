
import streamlit as st
import pandas as pd
import numpy as np
import re

st.set_page_config(
    page_title="NSE F&O Bullish Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 NSE F&O BULLISH PRE-MARKET SCANNER")
st.caption("CSV Upload | Bullish Filter | Strength Ranking")

st.info(
    "Pre-market mode: সম্ভাব্য bullish gap বিশ্লেষণ। "
    "First 5-minute mode: প্রকৃত OHLCV candle বিশ্লেষণ।"
)

def clean_num(series):
    return pd.to_numeric(
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.replace("₹", "", regex=False)
        .str.strip(),
        errors="coerce"
    )

def find_col(df, aliases):
    normalized = {
        re.sub(r"[^a-z0-9]", "", str(c).lower()): c
        for c in df.columns
    }
    for alias in aliases:
        key = re.sub(r"[^a-z0-9]", "", alias.lower())
        if key in normalized:
            return normalized[key]
    return None

def map_col(df, label, aliases, required=False):
    found = find_col(df, aliases)
    options = ["Not available"] + list(df.columns)
    default = options.index(found) if found in options else 0
    choice = st.selectbox(
        label, options, index=default, key=label
    )
    if required and choice == "Not available":
        st.warning(f"{label} নির্বাচন করো।")
    return None if choice == "Not available" else choice

mode = st.radio(
    "Scanner Mode",
    ["Pre-Market 9:08", "First 5-Minute Candle"],
    horizontal=True
)

uploaded = st.file_uploader(
    "NSE CSV Data Upload করো",
    type=["csv"]
)

fo_file = st.file_uploader(
    "F&O Symbol List (Optional CSV)",
    type=["csv"]
)

if uploaded:
    try:
        df = pd.read_csv(uploaded)
        df.columns = [str(c).strip() for c in df.columns]

        st.success(f"CSV Loaded: {len(df)} rows")
        st.write("CSV Columns:", list(df.columns))

        symbol_col = map_col(
            df, "Symbol Column",
            ["SYMBOL", "Symbol", "Ticker", "Security"]
            , True
        )

        fo_symbols = None
        if fo_file:
            fo_df = pd.read_csv(fo_file)
            fo_col = find_col(
                fo_df, ["SYMBOL", "Symbol", "Ticker"]
            )
            if fo_col is None:
                fo_col = fo_df.columns[0]
            fo_symbols = set(
                fo_df[fo_col].astype(str).str.upper().str.strip()
            )

        if mode == "Pre-Market 9:08":
            prev_col = map_col(
                df, "Previous Close Column",
                ["PREV. CLOSE", "PREV_CLOSE",
                 "Previous Close", "Prev Close"], True
            )
            price_col = map_col(
                df, "Indicative / Final Price Column",
                ["IEP", "Indicative Price", "FINAL PRICE",
                 "Final Price", "Price"], True
            )
            buy_col = map_col(
                df, "Total Buy Quantity (Optional)",
                ["TOTAL BUY QUANTITY", "BUY QTY",
                 "Total Buy Qty"]
            )
            sell_col = map_col(
                df, "Total Sell Quantity (Optional)",
                ["TOTAL SELL QUANTITY", "SELL QTY",
                 "Total Sell Qty"]
            )

            if st.button("🔍 SCAN BULLISH STOCKS"):
                if not all([symbol_col, prev_col, price_col]):
                    st.error("প্রয়োজনীয় Column নির্বাচন করো।")
                else:
                    result = pd.DataFrame()
                    result["Symbol"] = df[symbol_col].astype(str)
                    prev = clean_num(df[prev_col])
                    price = clean_num(df[price_col])

                    result["Previous Close"] = prev
                    result["Pre-Market Price"] = price
                    result["Gap %"] = (
                        (price - prev) / prev * 100
                    )

                    score = (
                        result["Gap %"].clip(0, 5) / 5 * 70
                    )

                    if buy_col and sell_col:
                        buy = clean_num(df[buy_col]).fillna(0)
                        sell = clean_num(df[sell_col]).fillna(0)
                        imbalance = (
                            (buy - sell) / (buy + sell + 1)
                        )
                        score += (
                            imbalance.clip(0, 1) * 30
                        )

                    result["Strength Score"] = score.round(2)

                    result = result.replace(
                        [np.inf, -np.inf], np.nan
                    ).dropna(subset=["Gap %"])

                    result = result[
                        (result["Gap %"] > 0)
                        & (result["Strength Score"] > 0)
                    ]

                    if fo_symbols is not None:
                        result = result[
                            result["Symbol"].str.upper().str.strip()
                            .isin(fo_symbols)
                        ]

                    result = result.sort_values(
                        "Strength Score", ascending=False
                    )
                    result.insert(
                        0, "Rank", range(1, len(result) + 1)
                    )

                    st.subheader("🏆 Bullish Pre-Market Ranking")
                    st.dataframe(
                        result, use_container_width=True,
                        hide_index=True
                    )
                    st.download_button(
                        "Download Scanner Result",
                        result.to_csv(index=False),
                        "bullish_premarket.csv",
                        "text/csv"
                    )

        else:
            open_col = map_col(
                df, "Open Column", ["OPEN", "Open"], True
            )
            high_col = map_col(
                df, "High Column", ["HIGH", "High"], True
            )
            low_col = map_col(
                df, "Low Column", ["LOW", "Low"], True
            )
            close_col = map_col(
                df, "Close Column", ["CLOSE", "Close"], True
            )
            vol_col = map_col(
                df, "Volume Column",
                ["VOLUME", "Volume", "TOTTRDQTY"]
            )

            if st.button("🔍 SCAN FIRST 5-MINUTE CANDLE"):
                if not all([
                    symbol_col, open_col, high_col,
                    low_col, close_col
                ]):
                    st.error("OHLC Column নির্বাচন করো।")
                else:
                    result = pd.DataFrame()
                    result["Symbol"] = df[symbol_col].astype(str)

                    o = clean_num(df[open_col])
                    h = clean_num(df[high_col])
                    l = clean_num(df[low_col])
                    c = clean_num(df[close_col])

                    candle_range = h - l
                    body = c - o

                    result["Open"] = o
                    result["High"] = h
                    result["Low"] = l
                    result["Close"] = c
                    result["Change %"] = (
                        (c - o) / o * 100
                    )
                    result["Body %"] = (
                        body.abs() / candle_range * 100
                    )
                    result["Close Position %"] = (
                        (c - l) / candle_range * 100
                    )

                    score = (
                        (body / candle_range).clip(0, 1) * 35
                        + (result["Close Position %"]
                           .clip(0, 100) / 100 * 35)
                        + (result["Change %"].clip(0, 3) / 3 * 20)
                    )

                    if vol_col:
                        volume = clean_num(df[vol_col])
                        median_volume = volume.median()
                        if pd.notna(median_volume) and median_volume > 0:
                            score += (
                                (volume / median_volume)
                                .clip(0, 2) / 2 * 10
                            )

                    result["Strength Score"] = score.round(2)

                    result = result.replace(
                        [np.inf, -np.inf], np.nan
                    ).dropna(
                        subset=["Change %", "Strength Score"]
                    )

                    result = result[
                        (result["Close"] > result["Open"])
                        & (result["High"] > result["Low"])
                        & (result["Strength Score"] > 0)
                    ]

                    if fo_symbols is not None:
                        result = result[
                            result["Symbol"].str.upper().str.strip()
                            .isin(fo_symbols)
                        ]

                    result = result.sort_values(
                        "Strength Score", ascending=False
                    )
                    result.insert(
                        0, "Rank", range(1, len(result) + 1)
                    )

                    st.subheader("🏆 First 5-Minute Bullish Ranking")
                    st.dataframe(
                        result, use_container_width=True,
                        hide_index=True
                    )
                    st.download_button(
                        "Download Scanner Result",
                        result.to_csv(index=False),
                        "first_5min_bullish.csv",
                        "text/csv"
                    )

    except Exception as e:
        st.error(f"CSV Error: {e}")

st.divider()
st.caption(
    "Educational scanner only. Scores are ranking indicators, "
    "not guaranteed predictions or trading signals."
)
