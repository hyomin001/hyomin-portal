"""전 화면 × 전 버튼 인터랙션 스모크 — 예외가 나는 (화면, 버튼) 조합을 모두 찾는다.

사용: python tools/fuzz_all.py [화면당 최대 버튼수]
결과: 콘솔 요약 + /tmp/fuzz_all.log
운영 DB에는 접속하지 않는다 (mongomock).
"""
import hashlib
import os
import sys
import traceback
from pathlib import Path

import mongomock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["ADMIN_HASH"] = hashlib.sha256(b"testadmin").hexdigest()
os.environ.setdefault("PROMO_SEASON", "3")

import utils.database as dbmod  # noqa: E402

MENUS = [
    "🏠 홈 광장 (튜토리얼)", "📈 주식 트레이딩", "🪙 코인 거래소", "🏢 부동산 거래소",
    "🏦 은행 (대출/상환)", "📜 내 거래 기록", "👤 내 프로필", "🐾 펫 키우기",
    "📅 일일 퀘스트", "👑 칭호 상점", "🏅 랭킹 & 게시판", "✉️ 개인 쪽지함", "🏰 길드/클랜",
    "🎰 럭키 슬롯", "🃏 블랙잭 카지노", "🃏 텍사스 홀덤", "⛏️ 광산 (노가다)", "💻 사주팔자",
    "⚔️ 글로벌 로또", "🗡️ 전설의 명검 강화", "🎴 가챠 뽑기", "⚽ 구단주 시뮬레이터",
    "⚽ 조기축구 승부차기", "🏎️ 하이퍼카 레이싱", "🛠️ 커스텀 튜닝 차고지", "💎 VIP 라운지",
    "🛠️ 창조주 통제소",
]
VIEWS = ["portal", "login", "universe", "project_a", "project_b", "project_c", "project_d",
         "project_e", "project_f", "project_g", "project_h", "project_i", "project_j"]
VIEW_PAGES = {v: "portal" for v in VIEWS}
for v in ("project_a", "project_b", "project_c", "project_d", "project_e", "project_f",
          "project_g", "project_h", "project_i", "project_j"):
    VIEW_PAGES[v] = v


def seed():
    client = mongomock.MongoClient()
    from utils.config import stock_config, CRYPTO_CONFIG
    client["hyomin_universe"]["users"].replace_one({"_id": "main"}, {
        "_id": "main",
        "tester": {
            "pw": "$2b$12$" + "x" * 53,
            "cash": 6_000_000_000,
            "inventory": ["🌱 신규시민", "파괴방지권", "🐣 알", "🎟 전설의 입장권", "👑 VIP", "⚡ 부스터"],
            "equipped_title": "🌱 신규시민",
            "portfolio": {"NDX": {"qty": 10, "avg": 90_000}},
            "real_estate": {"E1": 1}, "rent_time": 0,
            "loan": 100_000_000, "loan_time": 0,
            "crypto_portfolio": {"BTC": {"qty": 0.01, "avg": 1_000_000}},
            "daily_quests": {}, "weapon_level": 2,
            "garage": {"cars": {"0": {"engine_lv": 1, "suspension_lv": 1, "bumper_lv": 0}},
                       "active_tier": 0, "owned": True, "tier": 0,
                       "engine_lv": 1, "suspension_lv": 1, "bumper_lv": 0},
            "game_records": {
                "racing": {"score": 1000, "dist": 3.0}, "zombie": {"wave": 3, "score": 900, "kills": 40},
                "fighter": {"score": 500, "perfects": 1}, "sniper": {"score": 300, "kills": 5, "wave": 2},
                "terminal": {"score": 2, "stage": 2}, "soccer11": {"score": 2, "wins": 1},
                "academy": {"score": 80},
            },
            "dungeon_stats": {"best_score": 5000, "best_kills": 180, "clears": 1, "games_played": 2},
            "marble_stats": {"wins": 1, "losses": 1, "games_played": 2, "best_net_worth": 700_000_000},
            "terminal_cleared": ["1", "2"],
            "gacha_pity": 10,
            "pet": {"owned": True, "name": "테스트펫", "level": 3, "exp": 10, "kind": "cat",
                    "hunger": 50, "energy": 50, "happiness": 50, "battles_won": 1,
                    "battles_total": 2, "expeditions": 1},
            "last_seen": 0,
        },
        "rival": {"pw": "x" * 64, "cash": 900_000_000, "inventory": [], "equipped_title": "🌱 신규시민",
                  "portfolio": {}, "real_estate": {}, "loan": 0, "last_seen": 0,
                  "game_records": {"racing": {"score": 2000}, "zombie": {"wave": 4},
                                   "fighter": {"score": 700}, "sniper": {"score": 350}}},
        "admin": {"pw": hashlib.sha256(b"testadmin").hexdigest(), "cash": 10**15,
                  "inventory": [], "equipped_title": "👑 절대신 창조주"},
        "minimal": {"pw": "x" * 64, "cash": 500_000_000, "inventory": [],
                    "equipped_title": "🌱 신규시민", "portfolio": {}, "real_estate": {},
                    "loan": 0, "last_seen": 0},
    }, upsert=True)
    client["hyomin_universe"]["market"].replace_one({"_id": "main"}, {
        "_id": "main", "version": 6, "season_num": 7,
        "season_end": 0, "season_start": 0, "news": "테스트", "news_time": 0, "last_tick": 0,
        "stock_data": {s["id"]: {"name": s["name"], "icon": s["icon"], "price": 100_000,
                                 "history": [100_000, 100_000]} for s in stock_config},
        "crypto_data": {c["id"]: {"name": c["name"], "icon": c["icon"],
                                  "price": float(c["base_price"]),
                                  "history": [float(c["base_price"])] * 2} for c in CRYPTO_CONFIG},
        "lotto_pool": 5_000_000_000, "lotto_tickets": {}, "lotto_last_draw": 0,
        "season_records": {str(i): {"rank1": {"uid": "tester", "net_worth": 5_000_000_000},
                                    "game_champions": {"racing": {"top_user": "tester", "top_score": 1000, "date": "2026-11-01"}}}
                           for i in range(1, 7)},
    }, upsert=True)
    client["hyomin_universe"]["comments"].replace_one({"_id": "main"},
        {"_id": "main", "_list": [{"name": "tester", "title": "🌱 신규시민", "comment": "hi", "time": "12/01 10:00"}]}, upsert=True)
    client["hyomin_universe"]["messages"].replace_one({"_id": "main"}, {
        "_id": "main", "tester": {"inbox": [{"from": "rival", "text": "안녕", "read": False, "time": "12/01 10:00"}],
                                  "sent": []}}, upsert=True)
    client["hyomin_universe"]["clan"].replace_one({"_id": "main"}, {
        "_id": "main", "테스트길드": {"leader": "rival", "members": ["tester", "rival"],
                                       "member_ranks": {"rival": "클랜장", "tester": "일반멤버"},
                                       "icon": "🏰", "desc": "테스트", "bank": 0, "created": 0}}, upsert=True)
    return client


from streamlit.testing.v1 import AppTest  # noqa: E402

LOG = Path("/workspace/tmp/fuzz_all.log")


def make(view, menu, user):
    dbmod.get_mongo_client = lambda: dbmod._FUZZ_CLIENT
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    st = at.session_state
    if user:
        st["logged_in_user"] = user
    st["page_view"] = view
    if menu:
        st["current_page"] = menu
    return at


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 25
    fails, total = [], 0
    out = []

    def run_case(kind, name, view, menu, user):
        nonlocal total
        at = make(view, menu, user)
        try:
            at.run()
        except Exception:
            fails.append((kind, name, "<render>", traceback.format_exc()[-1200:]))
            return
        if at.exception:
            fails.append((kind, name, "<render>", str(at.exception[0].value)[:800]))
            return
        labels = [b.label for b in at.button]
        for idx in range(min(len(labels), limit)):
            at2 = make(view, menu, user)
            at2.run()
            if at2.exception:
                break
            if idx >= len(at2.button):
                break
            label = at2.button[idx].label
            total += 1
            try:
                at2.button[idx].click().run()
            except Exception:
                fails.append((kind, name, label, traceback.format_exc()[-1200:]))
                continue
            if at2.exception:
                fails.append((kind, name, label, str(at2.exception[0].value)[:800]))
        out.append(f"{kind}:{name} buttons={len(labels)}")

    for v in VIEWS:
        run_case("view", v, v, None, "tester")
    for m in MENUS:
        run_case("menu", m, "universe", m, "tester")
    for m in MENUS:
        run_case("minimal", m, "universe", m, "minimal")
    run_case("menu", "🛠️ 창조주 통제소(admin)", "universe", "🛠️ 창조주 통제소", "admin")

    print("\n".join(out))
    print(f"\n=== 클릭 {total}건 / 실패 {len(fails)}건 ===")
    for kind, name, label, err in fails:
        print(f"\n✗ [{kind}] {name} → {label}\n{err}")
    LOG.write_text("\n\n".join(f"[{k}] {n} → {l}\n{e}" for k, n, l, e in fails), encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    dbmod._FUZZ_CLIENT = seed()
    raise SystemExit(main())
