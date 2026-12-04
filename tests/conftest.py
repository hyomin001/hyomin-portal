# -*- coding: utf-8 -*-
"""pytest 공통 픽스처 — 실제 MongoDB 없이 mongomock으로 앱 전체를 돌린다.

운영 DB에는 절대 접속하지 않는다: utils.database.get_mongo_client 를
mongomock 클라이언트로 바꿔치기한다.
"""
import hashlib
import os
import sys
from pathlib import Path

import mongomock
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# utils.core 가 임포트 시점에 읽는 관리자 해시 (테스트 고정값)
os.environ.setdefault("ADMIN_HASH", hashlib.sha256(b"testadmin").hexdigest())
os.environ.setdefault("PROMO_SEASON", "3")

import utils.database as dbmod  # noqa: E402

TEST_USER = "tester"


def _seed_users():
    return {
        "_id": "main",
        TEST_USER: {
            "pw": "$2b$12$" + "x" * 53,
            "cash": 1_000_000_000,
            "inventory": ["🌱 신규시민", "파괴방지권"],
            "equipped_title": "🌱 신규시민",
            "portfolio": {"NDX": {"qty": 10, "avg": 90_000}},
            "real_estate": {"E1": 1},
            "rent_time": 0,
            "loan": 0,
            "loan_time": 0,
            "crypto_portfolio": {},
            "daily_quests": {},
            "weapon_level": 2,
            "garage": {"cars": {}, "active_tier": None},
            "game_records": {},
            "last_seen": 0,
        },
        "rival": {
            "pw": "x" * 64,
            "cash": 500_000_000,
            "inventory": [],
            "equipped_title": "🌱 신규시민",
            "portfolio": {},
            "real_estate": {},
            "loan": 0,
            "last_seen": 0,
        },
    }


@pytest.fixture
def fake_client(monkeypatch):
    """빈 mongomock 클라이언트 + 유저/시즌 시드. 테스트마다 새로 만든다."""
    from utils.config import stock_config, CRYPTO_CONFIG

    client = mongomock.MongoClient()
    client["hyomin_universe"]["users"].replace_one({"_id": "main"}, _seed_users(), upsert=True)
    client["hyomin_universe"]["market"].replace_one({"_id": "main"}, {
        "_id": "main", "version": 6, "season_num": 7,
        "season_end": 0, "season_start": 0,
        "news": "테스트 시즌", "news_time": 0, "last_tick": 0,
        "stock_data": {
            s["id"]: {"name": s["name"], "icon": s["icon"], "price": 100_000,
                      "history": [100_000, 100_000]}
            for s in stock_config
        },
        "crypto_data": {
            c["id"]: {"name": c["name"], "icon": c["icon"],
                      "price": float(c["base_price"]),
                      "history": [float(c["base_price"]), float(c["base_price"])]}
            for c in CRYPTO_CONFIG
        },
        "lotto_pool": 5_000_000_000, "lotto_tickets": {}, "lotto_last_draw": 0,
    }, upsert=True)
    monkeypatch.setattr(dbmod, "get_mongo_client", lambda: client)
    return client


@pytest.fixture
def app_at(fake_client):
    """AppTest 인스턴스를 만들어 주는 팩토리."""
    from streamlit.testing.v1 import AppTest

    def _make(page_view="portal", user=TEST_USER, **session):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
        st = at.session_state
        if user:
            st["logged_in_user"] = user
        st["page_view"] = page_view
        for k, v in session.items():
            st[k] = v
        return at

    return _make
