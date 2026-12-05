# -*- coding: utf-8 -*-
"""화면 스모크 테스트 — 모든 뷰/메뉴가 예외 없이 렌더링되는지 확인한다.

이 테스트는 앱 전체를 헤드리스로 실행하므로 실제 사용자가 밟는 렌더 경로를
그대로 검사한다. (예: plotly titlefont, FORGE_DATA KeyError 같은 사고 방지)
"""
import pytest

VIEWS = ["portal", "login", "universe", "project_a", "project_b", "project_c",
         "project_d", "project_e", "project_f", "project_g", "project_h",
         "project_i", "project_j"]

MENUS = [
    "🏠 홈 광장 (튜토리얼)", "📈 주식 트레이딩", "🪙 코인 거래소", "🏢 부동산 거래소",
    "🏦 은행 (대출/상환)", "📜 내 거래 기록", "👤 내 프로필", "🐾 펫 키우기",
    "📅 일일 퀘스트", "👑 칭호 상점", "🏅 랭킹 & 게시판", "✉️ 개인 쪽지함", "🏰 길드/클랜",
    "🎰 럭키 슬롯", "🃏 블랙잭 카지노", "🃏 텍사스 홀덤", "⛏️ 광산 (노가다)", "💻 사주팔자",
    "⚔️ 글로벌 로또", "🗡️ 전설의 명검 강화", "🎴 가챠 뽑기", "⚽ 구단주 시뮬레이터",
    "⚽ 조기축구 승부차기", "🏎️ 하이퍼카 레이싱", "🛠️ 커스텀 튜닝 차고지", "💎 VIP 라운지",
    "🛠️ 창조주 통제소",
]


@pytest.mark.parametrize("view", VIEWS)
def test_view_renders(app_at, view):
    at = app_at(page_view=view, user="" if view == "login" else "tester")
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]


@pytest.mark.parametrize("menu", MENUS)
def test_menu_renders(app_at, menu):
    at = app_at(page_view="universe", current_page=menu)
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]


def test_portal_shows_season_and_login_button(app_at):
    at = app_at(page_view="portal", user="")
    at.run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "HYOMIN PORTAL" in text
    assert any("로그인" in b.label for b in at.button)


def test_portal_hud_shows_total_registered_users(app_at):
    """메인 HUD에 라이브 접속자와 함께 총 가입자 수가 표시된다 (admin 제외)."""
    at = app_at(page_view="portal", user="")
    at.run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "LIVE · 접속자" in text
    assert "총 가입자 2명" in text          # 시드 유저: tester, rival
    assert "누적 가입자" in text          # 하단 통계 카드와 같은 숫자
    assert "총 가입자 3명" not in text     # admin 은 집계에서 제외


def test_home_dashboard_renders_for_logged_in_user(app_at):
    at = app_at(page_view="universe", current_page="🏠 홈 광장 (튜토리얼)")
    at.run()
    assert not at.exception
    assert "내 자산 대시보드" in " ".join(m.value for m in at.markdown)
