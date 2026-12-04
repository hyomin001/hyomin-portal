"""페이지의 버튼을 하나씩 눌러 보며 예외를 찾는 인터랙션 스모크 테스터.

사용:  python tools/fuzz_buttons.py "📈 주식 트레이딩" [최대버튼수]
결과:  콘솔 + /tmp/fuzz_<메뉴>.log
"""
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


def seed():
    client = mongomock.MongoClient()
    client["hyomin_universe"]["users"].replace_one({"_id": "main"}, {
        "_id": "main",
        "tester": {
            "pw": "$2b$12$" + "x" * 53, "cash": 5_000_000_000,
            "inventory": ["🌱 신규시민", "파괴방지권"], "equipped_title": "🌱 신규시민",
            "portfolio": {"NDX": {"qty": 10, "avg": 90_000}}, "real_estate": {"E1": 1},
            "rent_time": 0, "loan": 100_000_000, "loan_time": 0,
            "crypto_portfolio": {"BTC": {"qty": 0.01, "avg": 1}}, "daily_quests": {},
            "weapon_level": 2, "garage": {"cars": {}, "active_tier": None},
            "game_records": {}, "last_seen": 0, "gacha_pity": 10,
            "dungeon_stats": {}, "marble_stats": {}, "terminal_cleared": [],
        },
        "rival": {"pw": "x" * 64, "cash": 900_000_000, "inventory": [], "equipped_title": "🌱 신규시민",
                  "portfolio": {}, "real_estate": {}, "loan": 0, "last_seen": 0,
                  "game_records": {"racing": {"score": 1000}, "zombie": {"wave": 3},
                                   "fighter": {"score": 500}, "sniper": {"score": 300}}},
    }, upsert=True)
    return client


from streamlit.testing.v1 import AppTest  # noqa: E402


def labels(at):
    out = []
    for b in at.button:
        out.append(b.label)
    return out


def main():
    menu = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    log = Path("/tmp") / f"fuzz_{abs(hash(menu))}.log"
    fails = 0
    n_btn = 0
    for idx in range(limit):
        dbmod._CLIENT = seed()
        dbmod.get_mongo_client = lambda: dbmod._CLIENT
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
        st = at.session_state
        st["logged_in_user"] = "tester"
        st["page_view"] = "universe"
        st["current_page"] = menu
        try:
            at.run()
        except Exception:
            print(f"[{menu}] 초기 렌더 실패\n{traceback.format_exc()[-800:]}")
            return 1
        if at.exception:
            print(f"[{menu}] 초기 렌더 예외: {at.exception[0].value}")
            return 1
        if idx >= len(at.button):
            break
        label = at.button[idx].label
        n_btn += 1
        try:
            at.button[idx].click().run()
        except Exception:
            fails += 1
            print(f"✗ [{menu}] '{label}' 클릭 → CRASH\n{traceback.format_exc()[-900:]}")
            continue
        if at.exception:
            fails += 1
            print(f"✗ [{menu}] '{label}' → {at.exception[0].value[:300]}")
        else:
            print(f"✓ [{menu}] '{label}'")
    print(f"\n[{menu}] 클릭 {n_btn}개 / 실패 {fails}개")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
