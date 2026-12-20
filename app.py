import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(
    page_title="Global Swing Scanner",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Tablet-first responsive styling. Streamlit remains the app shell;
# CSS adjusts spacing, tables, metrics and navigation for narrower screens.
st.markdown("""
<style>
:root { color-scheme: dark; }
.block-container {
    max-width: 1500px;
    padding: 1rem clamp(.65rem, 2.5vw, 2rem) 2rem;
}
header[data-testid="stHeader"] { height: 2.5rem; }
h1 { font-size: clamp(1.45rem, 3vw, 2.25rem) !important; }
h2 { font-size: clamp(1.12rem, 2.2vw, 1.55rem) !important; }
h3 { font-size: 1.05rem !important; }
[data-testid="stMetric"] {
    background: rgba(128,128,128,.09);
    border: 1px solid rgba(128,128,128,.16);
    border-radius: 12px;
    padding: .65rem .8rem;
    min-height: 92px;
}
[data-testid="stMetricLabel"] { font-size: .78rem !important; }
[data-testid="stMetricValue"] { font-size: clamp(1.15rem, 2.5vw, 1.7rem) !important; }
div[data-testid="stDataFrame"] { width: 100%; }
.stButton > button, .stDownloadButton > button {
    min-height: 2.7rem;
    border-radius: 10px;
}
div[role="radiogroup"] { gap: .35rem; }
div[role="radiogroup"] label {
    border: 1px solid rgba(128,128,128,.2);
    border-radius: 10px;
    padding: .45rem .7rem;
}
section[data-testid="stSidebar"] { min-width: 270px; }
@media (max-width: 900px) {
    .block-container { padding-top: .6rem; }
    [data-testid="stHorizontalBlock"] { gap: .45rem; }
    [data-testid="stMetric"] { padding: .55rem; min-height: 82px; }
    [data-testid="stMetricLabel"] { font-size: .7rem !important; }
    div[data-testid="stDataFrame"] { font-size: .8rem; }
}
@media (max-width: 600px) {
    .block-container { padding-left: .55rem; padding-right: .55rem; }
    [data-testid="stMetric"] { min-height: 75px; }
}
</style>
""", unsafe_allow_html=True)

ASSET_GROUPS = {
    "미국 주식·ETF": {
        "SPY":"S&P 500 ETF", "QQQ":"Nasdaq 100 ETF", "IWM":"Russell 2000 ETF",
        "DIA":"Dow Jones ETF", "AAPL":"Apple", "MSFT":"Microsoft",
        "NVDA":"NVIDIA", "AMZN":"Amazon", "META":"Meta", "GOOGL":"Alphabet",
        "TSLA":"Tesla", "GLD":"Gold ETF", "SLV":"Silver ETF",
        "USO":"Oil ETF", "TLT":"US Treasury 20Y ETF",
    },
    "한국 주식·ETF": {
        "069500.KS":"KODEX 200", "229200.KS":"KODEX 코스닥150",
        "005930.KS":"삼성전자", "000660.KS":"SK하이닉스",
        "035420.KS":"NAVER", "051910.KS":"LG화학", "005380.KS":"현대차",
    },
    "외환": {
        "EURUSD=X":"EUR/USD", "JPY=X":"USD/JPY", "GBPUSD=X":"GBP/USD",
        "AUDUSD=X":"AUD/USD", "USDKRW=X":"USD/KRW", "CHF=X":"USD/CHF",
    },
    "암호화폐": {
        "BTC-USD":"Bitcoin", "ETH-USD":"Ethereum", "SOL-USD":"Solana",
        "XRP-USD":"XRP", "BNB-USD":"BNB", "ADA-USD":"Cardano",
    },
    "원자재 선물": {
        "GC=F":"Gold Futures", "SI=F":"Silver Futures",
        "CL=F":"WTI Crude Futures", "NG=F":"Natural Gas Futures",
        "HG=F":"Copper Futures",
    },
}
ALL_ASSETS = {s:n for group in ASSET_GROUPS.values() for s,n in group.items()}

@st.cache_data(ttl=900, show_spinner=False)
def get_history(symbol, period):
    try:
        d = yf.download(symbol, period=period, interval="1d",
                        auto_adjust=True, progress=False, threads=False)
        if d is None or d.empty:
            return pd.DataFrame()
        if isinstance(d.columns, pd.MultiIndex):
            d.columns = d.columns.get_level_values(0)
        d.columns = [str(c).title() for c in d.columns]
        required = ["Open","High","Low","Close"]
        if not all(c in d.columns for c in required):
            return pd.DataFrame()
        if "Volume" not in d.columns:
            d["Volume"] = np.nan
        return d[["Open","High","Low","Close","Volume"]].dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()

def indicators(d):
    x = d.copy()
    c = x.Close
    x["EMA20"] = c.ewm(span=20, adjust=False).mean()
    x["EMA50"] = c.ewm(span=50, adjust=False).mean()
    x["EMA200"] = c.ewm(span=200, adjust=False).mean()
    delta = c.diff()
    up = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    down = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = up / down.replace(0, np.nan)
    x["RSI"] = 100 - 100/(1+rs)
    m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    x["MACD"] = m
    x["MACDSignal"] = m.ewm(span=9, adjust=False).mean()
    tr = pd.concat([x.High-x.Low, (x.High-c.shift()).abs(),
                    (x.Low-c.shift()).abs()], axis=1).max(axis=1)
    x["ATR"] = tr.ewm(alpha=1/14, adjust=False).mean()
    x["VolMA20"] = x.Volume.rolling(20).mean()
    return x

def signal_for(x):
    if len(x) < 205:
        return "데이터 부족", "200거래일 이상 필요"
    z = x.iloc[-1]
    trend = z.Close > z.EMA50 and z.EMA20 > z.EMA50
    momentum = z.RSI >= 50 and z.MACD > z.MACDSignal
    vol_ok = pd.isna(z.VolMA20) or pd.isna(z.Volume) or z.Volume >= z.VolMA20
    if trend and momentum and vol_ok:
        return "매수 관찰", "추세·모멘텀·거래량 조건 충족"
    if z.Close < z.EMA50 and z.EMA20 < z.EMA50:
        return "청산 관찰", "종가와 EMA 추세가 EMA50 아래"
    if trend:
        return "관심", "상승 추세이나 확인 조건 미충족"
    return "중립", "완성된 설정 없음"

def price(v):
    if pd.isna(v): return "—"
    return f"{v:,.4f}" if abs(v) < 10 else f"{v:,.2f}"

# Header and compact top navigation
head_l, head_r = st.columns([3,1])
with head_l:
    st.title("🌐 Global Swing Scanner")
    st.caption("태블릿 최적화 · 글로벌 멀티에셋 · 일봉 스윙 트레이딩")
with head_r:
    st.markdown("<div style='height:15px'></div>", unsafe_allow_html=True)
    if st.button("↻ 데이터 새로고침", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

with st.sidebar:
    st.header("스캐너 설정")
    groups = st.multiselect("자산군", list(ASSET_GROUPS), default=list(ASSET_GROUPS))
    history_period = st.selectbox("조회 기간", ["1y","2y","5y"], index=1)
    st.info("무료 프로토타입 데이터: Yahoo Finance 비공식 인터페이스")
    st.caption("실시간 시세·데이터 완전성은 보장되지 않습니다.")

universe = {}
for g in groups:
    universe.update(ASSET_GROUPS[g])

if not universe:
    st.warning("왼쪽 설정에서 자산군을 하나 이상 선택하세요.")
    st.stop()

# A single compact page selector is easier to use on touch screens than narrow tabs.
page = st.radio("화면", ["시장 요약", "시그널 스캐너", "종목 상세", "사용 안내"],
                horizontal=True, label_visibility="collapsed")

@st.cache_data(ttl=900, show_spinner=False)
def scan_universe(items, period):
    out = []
    for sym, name in items:
        raw = get_history(sym, period)
        if raw.empty:
            out.append({"티커":sym, "자산":name, "시그널":"데이터 없음"})
            continue
        x = indicators(raw)
        sig, why = signal_for(x)
        z = x.iloc[-1]
        prev = x.Close.iloc[-2] if len(x)>1 else np.nan
        change = (z.Close/prev-1)*100 if pd.notna(prev) and prev else np.nan
        out.append({
            "티커":sym, "자산":name, "종가":z.Close, "등락률(%)":change,
            "RSI":z.RSI, "추세":"상승" if z.EMA20>z.EMA50 else "하락",
            "시그널":sig, "근거":why,
            "손절 참고":z.Close-2*z.ATR if pd.notna(z.ATR) else np.nan,
            "목표 참고":z.Close+3*z.ATR if pd.notna(z.ATR) else np.nan,
            "기준일":x.index[-1].strftime("%Y-%m-%d")
        })
    return pd.DataFrame(out)

with st.spinner("선택한 글로벌 자산의 데이터를 불러오는 중입니다..."):
    result = scan_universe(tuple(universe.items()), history_period)

if page == "시장 요약":
    valid = result.dropna(subset=["종가"]) if "종가" in result else pd.DataFrame()
    buy_n = int((result.get("시그널",pd.Series(dtype=str))=="매수 관찰").sum())
    exit_n = int((result.get("시그널",pd.Series(dtype=str))=="청산 관찰").sum())
    a,b,c,d = st.columns(4)
    a.metric("감시 자산", len(universe))
    b.metric("데이터 수신", len(valid))
    c.metric("매수 관찰", buy_n)
    d.metric("청산 관찰", exit_n)
    st.subheader("시장 스냅샷")
    if not valid.empty:
        show = ["티커","자산","종가","등락률(%)","RSI","추세","시그널","기준일"]
        st.dataframe(valid[show], use_container_width=True, hide_index=True,
                     height=min(520, 43+len(valid)*36))
    else:
        st.warning("데이터를 가져오지 못했습니다. 잠시 후 새로고침하거나 다른 자산군을 선택하세요.")
    st.caption("종목 수와 데이터 수신 수는 다를 수 있습니다. 제공자가 일부 티커를 지원하지 않을 수 있습니다.")

elif page == "시그널 스캐너":
    st.subheader("시그널 스캐너")
    choices = ["매수 관찰","관심","중립","청산 관찰","데이터 부족","데이터 없음"]
    selected = st.multiselect("표시할 시그널", choices,
                              default=["매수 관찰","관심","청산 관찰"])
    view = result[result["시그널"].isin(selected)] if "시그널" in result else result
    st.dataframe(view, use_container_width=True, hide_index=True,
                 height=min(650, 45+len(view)*38))
    st.download_button("CSV 내려받기", view.to_csv(index=False).encode("utf-8-sig"),
                       "global_swing_signals.csv", "text/csv", use_container_width=True)

elif page == "종목 상세":
    st.subheader("종목별 기술적 분석")
    chosen = st.selectbox("분석할 자산", list(universe),
                          format_func=lambda s:f"{s} · {universe[s]}")
    raw = get_history(chosen, history_period)
    if raw.empty:
        st.error("해당 자산의 데이터를 가져오지 못했습니다.")
    else:
        x = indicators(raw)
        z = x.iloc[-1]
        sig, why = signal_for(x)
        a,b,c,d = st.columns(4)
        a.metric("최근 종가", price(z.Close))
        b.metric("RSI(14)", f"{z.RSI:.1f}" if pd.notna(z.RSI) else "—")
        c.metric("시그널", sig)
        d.metric("ATR(14)", price(z.ATR))
        st.caption(f"데이터 기준일: {x.index[-1].strftime('%Y-%m-%d')} · {why}")
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=x.index, open=x.Open, high=x.High,
                                     low=x.Low, close=x.Close, name="가격"))
        for col in ["EMA20","EMA50","EMA200"]:
            fig.add_trace(go.Scatter(x=x.index,y=x[col],name=col,mode="lines"))
        fig.update_layout(height=460, xaxis_rangeslider_visible=False,
                          margin=dict(l=5,r=5,t=25,b=5), legend=dict(orientation="h"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar":False})
        rf = go.Figure(go.Scatter(x=x.index,y=x.RSI,name="RSI 14"))
        rf.add_hline(y=70,line_dash="dash")
        rf.add_hline(y=30,line_dash="dash")
        rf.update_layout(height=210, margin=dict(l=5,r=5,t=15,b=5), yaxis_range=[0,100])
        st.plotly_chart(rf, use_container_width=True, config={"displayModeBar":False})
        st.subheader("ATR 참고 가격")
        stop = z.Close - 2*z.ATR
        target = z.Close + 3*z.ATR
        p,q,r = st.columns(3)
        p.metric("기준 종가",price(z.Close))
        q.metric("손절 참고",price(stop))
        r.metric("목표 참고",price(target))
        st.caption("기계적으로 계산한 참고값이며 실제 진입·손절·목표 가격 제안이 아닙니다.")

else:
    st.subheader("사용 방법 및 데이터 한계")
    st.markdown("""
- **매수 관찰:** 종가가 EMA50 위이고 EMA20이 EMA50 위이며, RSI와 MACD 모멘텀 및 거래량 조건이 충족된 상태입니다.
- **관심:** 상승 추세는 확인되지만 모든 조건이 충족되지는 않았습니다.
- **청산 관찰:** 종가와 EMA20이 EMA50 아래에 있는 상태입니다.
- **중립:** 위 조건에 해당하지 않습니다.

**중요한 한계**
- 이 MVP는 일봉 과거 데이터를 사용하며 거래소 실시간 시세를 보장하지 않습니다.
- 장중 마지막 일봉은 아직 확정되지 않았을 수 있습니다.
- FX 거래량은 중앙집중 거래소의 실제 거래량이 아닙니다.
- 선물 연속 계약은 만기 교체와 가격 조정에 한계가 있습니다.
- 전략은 아직 백테스트·워크포워드 검증을 거치지 않았으며 주문 기능이 없습니다.
- 투자 판단 전 데이터, 수수료, 스프레드, 슬리피지와 시장별 거래 규칙을 별도로 검증해야 합니다.
""")
    st.markdown("[Streamlit 배포 안내](https://docs.streamlit.io/deploy/streamlit-community-cloud)")

st.divider()
st.caption(f"Global Swing Scanner · Prototype · 화면 생성 시각 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
