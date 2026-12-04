"""모든 화면을 AppTest 헤드리스 렌더링으로 훑어 예외를 찾는 스모크 스크립트."""
import os
import sys
import hashlib
import traceback
from pathlib import Path

import mongomock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["ADMIN_HASH"] = hashlib.sha256(b"testadmin").hexdigest()

import utils.database as dbmod  # noqa: E402

_CLIENT = mongomock.MongoClient()


def _seed(client):
    users = client["hyomin_universe"]["users"]
    users.replace_one({"_id": "main"}, {
        "_id": "main",
        "tester": {
            "pw": "$2b$12$" + "x" * 53,
            "cash": 700_000_000,
            "inventory": ["🌱 신규시민"],
            "equipped_title": "🌱 신규시민",
            "portfolio": {"NDX": {"qty": 10, "avg": 90_000}},
            "real_estate": {"E1": 1},
            "rent_time": 0,
            "loan": 0,
            "loan_time": 0,
            "crypto_portfolio": {"BTC": {"qty": 0.01, "avg": 1}},
            "daily_quests": {},
            "weapon_level": 2,
            "garage": {"cars": {}, "active_tier": None},
            "game_records": {},
            "last_seen": 0,
        },
        "rival": {"pw": "x" * 64, "cash": 900_000_000, "inventory": [], "equipped_title": "🌱 신규시민",
                  "portfolio": {}, "real_estate": {}, "loan": 0, "last_seen": 0},
    }, upsert=True)


_seed(_CLIENT)
dbmod.get_mongo_client = lambda: _CLIENT

from streamlit.testing.v1 import AppTest  # noqa: E402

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


def run_case(label, setup):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    try:
        setup(at)
        at.run()
    except Exception:
        print(f"✗ {label}: CRASH\n{traceback.format_exc()[-1500:]}")
        return False
    if at.exception:
        msg = "\n".join(str(e.value) for e in at.exception)[:900]
        print(f"✗ {label}: EXCEPTION {msg}")
        return False
    print(f"✓ {label}")
    return True


def main():
    ok = fail = 0
    for view in VIEWS:
        def setup(at, view=view):
            st = at.session_state
            st["logged_in_user"] = "tester"
            st["page_view"] = view
            if view == "login":
                st["logged_in_user"] = ""
        if run_case(f"view={view}", setup):
            ok += 1
        else:
            fail += 1
    for m in MENUS:
        def setup(at, m=m):
            st = at.session_state
            st["logged_in_user"] = "tester"
            st["page_view"] = "universe"
            st["current_page"] = m
        if run_case(f"menu={m}", setup):
            ok += 1
        else:
            fail += 1
    print(f"\nOK {ok} / FAIL {fail}")


if __name__ == "__main__":
    main()
