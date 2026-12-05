# -*- coding: utf-8 -*-
"""시즌 게임 챔피언 집계 회귀 테스트.

배경: 시즌 6 명예의 전당 '게임 챔피언'에 좀비 아포칼립스가 빠져 있었다.
원인은 ① 챔피언을 전역 리더보드에서만 모아 리더보드에 기록이 없는 게임이
통째로 누락되고, ② 리더보드 갱신이 도큐먼트 전체를 덮어써 다른 게임 기록이
사라질 수 있었기 때문이다. 아래 테스트는 전 미니게임이 빠짐없이 집계되는지,
그리고 저장 과정에서 다른 기록이 유실되지 않는지를 고정한다.
"""
import pytest

from utils.games import GAME_ORDER, collect_game_champions, format_game_score
from utils.database import (
    _save_season_snapshot, load_db, save_db, load_leaderboard,
    update_leaderboard, _get_col,
)
from utils.config import USERS_FILE, MARKET_FILE, LEADERBOARD_FILE


FULL_RECORDS = {
    "racing": {"score": 88_784, "dist": 12.5},
    "zombie": {"wave": 17, "score": 52_300, "kills": 1_240},
    "fighter": {"score": 4_500, "perfects": 3},
    "sniper": {"score": 3_100, "kills": 220, "wave": 9},
    "invest_marble": {"score": 120_000_000_000, "wins": 7},
    "terminal": {"score": 14, "stage": 14},
    "soccer11": {"score": 6, "wins": 4},
    "academy": {"score": 95},
}


def _seed_all_games(client, uid="tester"):
    col = client["hyomin_universe"]["users"]
    col.update_one({"_id": "main"}, {"$set": {
        f"{uid}.game_records": FULL_RECORDS,
        f"{uid}.dungeon_stats": {"best_score": 9_900, "best_kills": 300, "clears": 2, "games_played": 3},
        f"{uid}.marble_stats": {"wins": 7, "losses": 1, "games_played": 8,
                                "best_net_worth": 120_000_000_000},
        f"{uid}.terminal_cleared": ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10",
                                    "11", "12", "13", "14"],
    }})


def test_collect_game_champions_covers_every_game(fake_client):
    _seed_all_games(fake_client)
    users = load_db(USERS_FILE, {})
    champs = collect_game_champions(users)
    assert set(GAME_ORDER) <= set(champs), f"누락: {set(GAME_ORDER) - set(champs)}"
    assert champs["zombie"]["top_user"] == "tester"
    assert champs["zombie"]["top_score"] == 17
    assert champs["racing"]["top_score"] == 88_784
    assert champs["terminal"]["top_score"] == 14
    assert champs["soccer11"]["top_score"] == 6
    assert champs["academy"]["top_score"] == 95


def test_collect_game_champions_skips_admin_blank_and_junk():
    users = {
        "_id": "main",
        "admin": {"game_records": {"zombie": {"wave": 999}}},
        "": {"game_records": {"zombie": {"wave": 12344}}},
        "junk": "not-a-dict",
        "tester": {"game_records": {"zombie": {"wave": 5}}},
    }
    champs = collect_game_champions(users)
    assert champs["zombie"]["top_user"] == "tester"
    assert champs["zombie"]["top_score"] == 5


def test_season_snapshot_includes_games_missing_from_leaderboard(fake_client):
    """리더보드에 아무 기록이 없어도 유저 기록에서 전 게임 챔피언을 채운다."""
    _seed_all_games(fake_client)
    save_db(LEADERBOARD_FILE, {})          # 시즌 6 당시처럼 리더보드가 비어 있는 상황
    market = load_db(MARKET_FILE, {})
    _save_season_snapshot(market)
    rec = market["season_records"]["7"]
    champs = rec["game_champions"]
    assert set(GAME_ORDER) <= set(champs), f"누락: {set(GAME_ORDER) - set(champs)}"
    assert champs["zombie"] == {"top_user": "tester", "top_score": 17, "date": champs["zombie"]["date"]}
    assert rec.get("game_champions_all_games") is True


def test_season_snapshot_merges_leaderboard_only_games(fake_client):
    """예전 리더보드에만 있던 게임(레거시 키)도 스냅샷에 남는다."""
    _seed_all_games(fake_client)
    save_db(LEADERBOARD_FILE, {"zombie_war": {"top_user": "옛날유저", "top_score": 777, "date": "2026-10-01"}})
    market = load_db(MARKET_FILE, {})
    _save_season_snapshot(market)
    champs = market["season_records"]["7"]["game_champions"]
    assert champs["zombie_war"]["top_score"] == 777
    assert champs["zombie"]["top_score"] == 17


def test_leaderboard_update_keeps_other_games(fake_client):
    """한 게임 기록을 갱신해도 다른 게임의 1위 기록이 사라지지 않는다."""
    assert update_leaderboard("racing", "tester", 5000) is True
    assert update_leaderboard("zombie", "tester", 9) is True
    assert update_leaderboard("fighter", "rival", 300) is True
    lb = load_leaderboard()
    assert set(lb) == {"racing", "zombie", "fighter"}
    assert lb["zombie"]["top_score"] == 9
    # 더 낮은 점수는 갱신하지 않는다
    assert update_leaderboard("zombie", "rival", 3) is False
    assert load_leaderboard()["zombie"]["top_user"] == "tester"


def test_leaderboard_update_handles_bad_score(fake_client):
    assert update_leaderboard("zombie", "tester", "abc") is False
    assert update_leaderboard("zombie", "tester", None) is False
    assert "zombie" not in load_leaderboard()


def test_format_game_score_units():
    assert format_game_score("zombie", 12) == "12웨이브"
    assert format_game_score("terminal", 3) == "STAGE 3/20"
    assert format_game_score("soccer11", 4) == "4골"
    assert format_game_score("racing", 1234) == "1,234점"
    assert format_game_score("invest_marble", 500_000_000) == "5억원"


def test_sync_user_data_does_not_wipe_game_records(fake_client, monkeypatch):
    """세션 동기화가 다른 페이지가 저장한 게임 기록을 덮어쓰지 않는다."""
    import utils.core as core

    _seed_all_games(fake_client)

    class _DummySt:
        session_state = {
            "logged_in_user": "tester",
            "global_cash": 777,
            "inventory": [],
            "equipped_title": "🌱 신규시민",
            "portfolio": {}, "real_estate": {}, "rent_time": 0,
            "loan": 0, "loan_time": 0, "crypto_portfolio": {},
            "daily_quests": {}, "weapon_level": 0,
            "bulk_trade_date": "", "bulk_trade_count": 0,
            "last_estate_reset": 0, "terminal_cleared": set(), "gacha_pity": 0,
            "game_records": {"zombie": {"wave": 1}},   # 낡은 세션 값
        }

    monkeypatch.setattr(core, "st", _DummySt)
    core.sync_user_data()

    users = load_db(USERS_FILE, {})
    assert users["tester"]["cash"] == 777                      # 세션 필드는 저장
    assert users["tester"]["game_records"]["zombie"]["wave"] == 17   # 게임 기록은 보존
    assert users["tester"]["dungeon_stats"]["best_score"] == 9_900


def test_count_registered_users_excludes_blank_uid():
    from utils.core import count_registered_users
    assert count_registered_users({"_id": "main", "": {}, "admin": {}, "a": {}}) == 1


# ── 화면 회귀: 명예의 전당 / 랭킹 페이지에 전 게임이 보인다 ──
def test_hall_of_fame_lists_every_game(fake_client, app_at):
    market = load_db(MARKET_FILE, {})
    market["season_records"] = {
        "6": {
            "rank1": {"uid": "tester", "net_worth": 5_000_000_000},
            "game_champions": {"racing": {"top_user": "tester", "top_score": 88_784, "date": "2026-11-18"}},
        }
    }
    save_db(MARKET_FILE, market)

    at = app_at(page_view="portal", user="")
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    text = " ".join(m.value for m in at.markdown)
    assert "게임 챔피언" in text
    for name in ["좀비 아포칼립스", "네온 도주 레이싱", "스트리트 파이터 EX",
                 "라인 배틀 저격전", "인베스트 마블 ULTRA", "던전 런 REBORN",
                 "THE TERMINAL", "얼티밋 사커 11", "AI 아카데미"]:
        assert name in text, f"명예의 전당에 {name} 없음"
    assert "기록 없음" in text
    # 과거 시즌 탭이 실제로 렌더됐고, 누락 안내가 붙는지 (시즌 6 재현)
    assert any("이 시즌은 일부 게임" in c.value for c in at.caption), [c.value for c in at.caption]


def test_ranking_page_lists_every_game(fake_client, app_at):
    _seed_all_games(fake_client)
    at = app_at(page_view="universe", current_page="🏅 랭킹 & 게시판")
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    text = " ".join(m.value for m in at.markdown)
    for name in ["좀비 아포칼립스", "얼티밋 사커 11", "던전 런 REBORN", "THE TERMINAL", "AI 아카데미"]:
        assert name in text, f"랭킹 페이지에 {name} 없음"


# ── 코인 매수/매도 저장 회귀 (예전 코드는 잘못된 update 연산자로 코인이 저장되지 않았다) ──
def test_crypto_buy_and_sell_persist(fake_client, app_at):
    at = app_at(page_view="universe", current_page="🪙 코인 거래소")
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]

    amt = [n for n in at.number_input if n.key == "coin_buy_input_safe"][0]
    amt.set_value(10_000_000).run()
    buy = [b for b in at.button if "매수하기" in b.label][0]
    buy.click().run()

    users = load_db(USERS_FILE, {})
    port = users["tester"].get("crypto_portfolio", {})
    assert port, "코인 매수 후 포트폴리오가 DB에 저장되지 않음"
    _cid, holding = next(iter(port.items()))
    assert holding.get("qty", 0) > 0
    assert users["tester"]["cash"] == 990_000_000

    sell = [b for b in at.button if "매도하기" in b.label][0]
    sell.click().run()
    users = load_db(USERS_FILE, {})
    assert not users["tester"].get("crypto_portfolio"), users["tester"].get("crypto_portfolio")
    assert users["tester"]["cash"] > 990_000_000


# ── 부동산 매입 저장 회귀 (예전 코드는 잘못된 update 연산자로 저장되지 않았다) ──
def test_real_estate_initial_purchase_persists(fake_client, app_at):
    col = fake_client["hyomin_universe"]["users"]
    col.update_one({"_id": "main"}, {"$set": {"tester.cash": 20_000_000_000}})

    at = app_at(page_view="universe", current_page="🏢 부동산 거래소")
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]

    btns = [b for b in at.button if "매입" in b.label and not b.disabled]
    assert btns, [b.label for b in at.button]
    btns[0].click().run()

    users = load_db(USERS_FILE, {})
    # 시드가 E1 1채를 이미 보유 → 매입 후 2채
    assert users["tester"].get("real_estate", {}).get("E1", 0) == 2, users["tester"].get("real_estate")
    assert users["tester"]["cash"] == 10_000_000_000


# ── 던전 결과 중복 지급 회귀 ──
def test_dungeon_result_rewarded_only_once(fake_client, app_at):
    pending = {"score": 1_000, "kills": 10, "win": False}
    at = app_at(page_view="project_e", user="tester", _dungeon_pending=dict(pending))
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    cash_after_first = load_db(USERS_FILE, {})["tester"]["cash"]
    assert cash_after_first == 1_001_000_000       # score 1,000 × 1,000원

    # market_sync 자동 새로고침처럼 같은 화면이 다시 실행돼도 재지급되지 않아야 한다
    at.run()
    assert not at.exception
    assert load_db(USERS_FILE, {})["tester"]["cash"] == cash_after_first
