# -*- coding: utf-8 -*-
"""자산 대시보드 — 내 자산 구성 도넛 + 서버 순자산 TOP5 (plotly).

홈 광장(경제 > 홈)에서 호출한다. 세션 상태와 market만으로 계산하므로
DB를 추가로 읽지 않는다(유저 목록은 1회만 읽는다).
"""
import streamlit as st
import plotly.graph_objects as go

from utils.config import USERS_FILE, estate_config, FORGE_DATA
from utils.database import load_db
from utils.core import format_korean_money

_PALETTE = ["#00E5FF", "#FFD600", "#00FF88", "#C084FC", "#FF6B9D", "#64748B"]


def _portfolio_parts(market):
    """(라벨, 금액) 목록 + 순자산. 세션 상태 기준."""
    prices = {k: v.get("price", 0) for k, v in market.get("stock_data", {}).items()}
    crypto = market.get("crypto_data", {})
    cash = int(st.session_state.get("global_cash", 0))
    stock = sum(p.get("qty", 0) * prices.get(sid, 0)
                for sid, p in st.session_state.get("portfolio", {}).items())
    coin = sum(c.get("qty", 0) * crypto.get(cid, {}).get("price", 0)
               for cid, c in st.session_state.get("crypto_portfolio", {}).items())
    estate = sum(estate_config[eid]["base_price"] * cnt * 0.8
                 for eid, cnt in st.session_state.get("real_estate", {}).items()
                 if eid in estate_config)
    w_lv = st.session_state.get("weapon_level", 0)
    weapon = FORGE_DATA[w_lv]["sell"] if w_lv in FORGE_DATA else 0
    loan = int(st.session_state.get("loan", 0))
    nw = cash + stock + coin + estate + weapon - loan
    parts = [
        ("현금", max(cash, 0)),
        ("주식", int(stock)),
        ("코인", int(coin)),
        ("부동산", int(estate)),
        ("무기", int(weapon)),
    ]
    return parts, nw, loan


def _server_ranking(market, limit=5):
    """서버 순자산 상위 limit명과 내 순위."""
    users = load_db(USERS_FILE, {})
    prices = {k: v.get("price", 0) for k, v in market.get("stock_data", {}).items()}
    crypto = market.get("crypto_data", {})
    rows = []
    me = st.session_state.get("logged_in_user", "")
    for uid, u in users.items():
        if uid in ("admin", "_id") or not isinstance(u, dict):
            continue
        w = u.get("cash", 0) - u.get("loan", 0)
        for sid, p in u.get("portfolio", {}).items():
            w += p.get("qty", 0) * prices.get(sid, 0)
        for cid, c in u.get("crypto_portfolio", {}).items():
            w += c.get("qty", 0) * crypto.get(cid, {}).get("price", 0)
        for eid, cnt in u.get("real_estate", {}).items():
            if eid in estate_config:
                w += estate_config[eid]["base_price"] * cnt * 0.8
        lv = u.get("weapon_level", 0)
        if lv in FORGE_DATA:
            w += FORGE_DATA[lv]["sell"]
        rows.append((uid, int(w)))
    rows.sort(key=lambda r: r[1], reverse=True)
    my_rank = next((i + 1 for i, (u, _) in enumerate(rows) if u == me), None)
    return rows[:limit], my_rank, len(rows)


def render_asset_dashboard(market, nw=None):
    """자산 구성 도넛 + 서버 TOP5 + 내 순위 카드."""
    parts, calc_nw, loan = _portfolio_parts(market)
    if nw is None:
        nw = calc_nw

    left, right = st.columns([1.15, 1])

    with left:
        labels = [p[0] for p in parts if p[1] > 0]
        values = [p[1] for p in parts if p[1] > 0]
        if not values:
            st.info("아직 보유 자산이 없습니다. 광산이나 일일 퀘스트로 첫 자본을 만들어 보세요!")
        else:
            fig = go.Figure(go.Pie(
                labels=labels, values=values, hole=0.58,
                marker=dict(colors=_PALETTE[:len(values)],
                            line=dict(color="rgba(6,10,20,0.9)", width=2)),
                textinfo="label+percent",
                textfont=dict(size=11, color="#E2E8F0"),
                hovertemplate="%{label}<br>%{value:,.0f}원<extra></extra>",
                sort=False,
            ))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False, margin=dict(t=10, b=10, l=10, r=10), height=250,
                annotations=[dict(
                    text=f"<b>순자산</b><br>{format_korean_money(nw)}",
                    x=0.5, y=0.5, showarrow=False,
                    font=dict(size=12, color="#00E5FF"),
                )],
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with right:
        top, my_rank, total = _server_ranking(market)
        if top:
            fig2 = go.Figure(go.Bar(
                x=[w for _, w in top][::-1],
                y=[f"{'👤 ' if u == st.session_state.get('logged_in_user') else ''}{u}" for u, _ in top][::-1],
                orientation="h",
                marker=dict(color=["#FFD600" if u == st.session_state.get("logged_in_user") else "#6C63FF"
                                   for u, _ in top][::-1]),
                text=[format_korean_money(w) for _, w in top][::-1],
                textposition="outside",
                textfont=dict(size=10, color="#CBD5E1"),
                hovertemplate="%{y}<br>%{x:,.0f}원<extra></extra>",
            ))
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=10, b=10, l=10, r=10), height=250,
                xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
                yaxis=dict(showgrid=False, tickfont=dict(size=11, color="#E2E8F0")),
                bargap=0.35,
            )
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

        cols = st.columns(3)
        cols[0].metric("🏆 내 순위", f"{my_rank}위" if my_rank else "—",
                       f"/ {total}명" if total else None, delta_color="off")
        cols[1].metric("💵 보유 현금", format_korean_money(int(st.session_state.get('global_cash', 0))))
        cols[2].metric("💳 대출", format_korean_money(loan))
