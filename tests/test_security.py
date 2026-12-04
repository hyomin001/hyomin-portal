# -*- coding: utf-8 -*-
"""보안 회귀 테스트 — 비밀번호 검증, 관리자 인증, 점수 파라미터 위조."""
import hashlib
import os

from utils.core import (
    hash_pw, hash_pw_bcrypt, verify_pw, is_legacy_hash, password_problem,
    verify_admin_password, ADMIN_LOGIN_ENABLED,
)


def test_legacy_sha256_login_works():
    """회귀: hashlib.compare_digest() 는 존재하지 않아 레거시 계정 로그인이 항상 실패했다."""
    legacy = hashlib.sha256("hello123".encode()).hexdigest()
    assert is_legacy_hash(legacy)
    assert verify_pw("hello123", legacy) is True
    assert verify_pw("wrong", legacy) is False


def test_bcrypt_roundtrip():
    h = hash_pw_bcrypt("s3cret!")
    assert not is_legacy_hash(h)
    assert verify_pw("s3cret!", h) is True
    assert verify_pw("s3cret", h) is False


def test_empty_or_garbage_hash_is_rejected():
    assert verify_pw("x", "") is False
    assert verify_pw("x", None) is False
    assert verify_pw("x", "not-a-hash") is False


def test_password_policy():
    assert password_problem("") != ""
    assert password_problem("a") != ""
    assert password_problem("    ") != ""
    assert password_problem("abcd") == ""
    assert password_problem("가" * 40) != ""  # 120바이트 > 72


def test_admin_verification():
    assert ADMIN_LOGIN_ENABLED is True
    assert verify_admin_password("testadmin") is True
    assert verify_admin_password("testadmin2") is False
    assert verify_admin_password("") is False


def test_game_score_param_cannot_target_other_user(app_at, fake_client):
    """?racing_score=...&_gr_uid=피해자 요청이 남의 기록을 바꾸지 못해야 한다."""
    at = app_at(page_view="portal", user="")
    at.query_params["racing_score"] = "999999"
    at.query_params["_gr_uid"] = "rival"
    at.run()
    doc = fake_client["hyomin_universe"]["users"].find_one({"_id": "main"})
    rival = doc.get("rival", {})
    assert rival.get("game_records", {}).get("racing", {}).get("score", 0) == 0


def test_game_score_param_saves_for_logged_in_user(app_at, fake_client):
    at = app_at(page_view="portal")
    at.query_params["racing_score"] = "1234"
    at.query_params["racing_dist"] = "1.5"
    at.run()
    doc = fake_client["hyomin_universe"]["users"].find_one({"_id": "main"})
    rec = doc["tester"]["game_records"]["racing"]
    assert rec["score"] == 1234


def test_profile_status_message_cannot_break_out_of_script(app_at, fake_client):
    """상태 메시지에 </script> 를 넣어도 프로필 카드 스크립트를 빠져나가지 못해야 한다."""
    users = fake_client["hyomin_universe"]["users"]
    doc = users.find_one({"_id": "main"})
    doc["tester"]["status_msg"] = "</script><script>alert(1)</script>"
    users.replace_one({"_id": "main"}, doc)

    at = app_at(page_view="universe", current_page="👤 내 프로필")
    at.run()
    assert not at.exception
    html = " ".join(str(m.value) for m in at.markdown if "STATUS_MSG" in str(m.value))
    assert "</script><script>alert(1)" not in html
