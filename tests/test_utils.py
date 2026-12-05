# -*- coding: utf-8 -*-
"""유틸리티 단위 테스트 (금액 포맷 · 순자산 · 원자적 현금 연산 · 리더보드)."""
import time

from utils.core import format_korean_money, get_net_worth, count_registered_users
from utils.database import (
    atomic_deduct_cash, atomic_add_cash, load_db, save_db,
    update_leaderboard, load_leaderboard, format_leaderboard_score,
)
from utils.config import USERS_FILE, LEADERBOARD_FILE, MARKET_FILE


def test_format_korean_money():
    assert format_korean_money(0) == "0원"
    assert format_korean_money(500_000_000) == "5억원"
    assert format_korean_money(1_234_567) == "123만 4,567원"
    assert format_korean_money(-500_000_000) == "-5억원"
    assert format_korean_money(None) == "0원"
    assert format_korean_money(1_000_000_000_000) == "1조원"


def test_atomic_deduct_respects_balance(fake_client):
    assert atomic_deduct_cash("tester", 400_000_000) is True
    users = load_db(USERS_FILE, {})
    assert users["tester"]["cash"] == 600_000_000
    # 잔액보다 큰 요청은 거부되고 잔액이 그대로여야 한다
    assert atomic_deduct_cash("tester", 10_000_000_000) is False
    users = load_db(USERS_FILE, {})
    assert users["tester"]["cash"] == 600_000_000


def test_atomic_add_cash(fake_client):
    assert atomic_add_cash("tester", 50_000_000) is True
    assert load_db(USERS_FILE, {})["tester"]["cash"] == 1_050_000_000


def test_net_worth_counts_assets(fake_client):
    market = load_db(MARKET_FILE, {})
    # 현금 10억 + 주식 10주*10만 + 부동산(100억*0.8) + 무기(+2: 3.5억)
    expected = 1_000_000_000 + 1_000_000 + int(10_000_000_000 * 0.8) + 350_000_000
    assert get_net_worth("tester", market) == expected


def test_leaderboard_only_accepts_higher_score(fake_client):
    assert update_leaderboard("racing", "tester", 5000) is True
    assert update_leaderboard("racing", "rival", 4000) is False
    lb = load_leaderboard()
    assert lb["racing"]["top_user"] == "tester"
    assert lb["racing"]["top_score"] == 5000
    assert format_leaderboard_score("racing", 5000) == "5,000점"


def test_save_db_list_roundtrip(fake_client):
    save_db("comments_db.json", [{"a": 1}])
    assert load_db("comments_db.json", []) == [{"a": 1}]


def test_count_registered_users_excludes_admin_and_meta():
    users = {"_id": "main", "admin": {"pw": "x"}, "tester": {"cash": 1}, "rival": {}}
    assert count_registered_users(users) == 2


def test_count_registered_users_safe_fallback():
    assert count_registered_users(None) == 0
    assert count_registered_users([]) == 0
    assert count_registered_users("broken") == 0
    # 값이 꼬인 항목(문자열 등)은 가입자로 세지 않는다
    assert count_registered_users({"tester": {}, "junk": "oops"}) == 1


def test_count_registered_users_on_seeded_db(fake_client):
    assert count_registered_users(load_db(USERS_FILE, {})) == 2
