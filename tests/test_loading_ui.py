# -*- coding: utf-8 -*-
"""전역 로딩 UI(오버레이) 테스트.

핵심 계약:
  · 버튼/탭/메뉴/폼 제출 같은 상호작용에만 반응하고, 입력창 클릭·타이핑에는 반응하지 않는다.
  · 120~150ms 안에 끝나는 초단기 갱신은 깜빡임 방지를 위해 넘긴다.
  · 실행이 끝나면 즉시 해제되고, 15초 안전 타임아웃이 있다.
  · CSS 는 markdown(unsafe_allow_html)으로, JS 는 components.html(iframe)로 들어가
    HTML/JS 코드가 화면에 글자로 노출되지 않는다.
"""
from utils import loading_ui as L


def test_timing_contract():
    assert 120 <= L.SHOW_DELAY_MS <= 150      # 초단기 갱신 무시 구간
    assert L.SAFETY_TIMEOUT_MS == 15_000      # 안전 타임아웃 15초
    assert L.LONG_RUN_DELAY_MS >= L.SHOW_DELAY_MS


def test_css_has_overlay_spinner_and_fallback():
    css = L.loading_css()
    assert css.startswith("<style>") and css.rstrip().endswith("</style>")
    assert L.LOADING_MARKER in css
    assert "hml-loading-spin" in css          # 도는 스피너
    assert "position: fixed" in css            # 화면 전체 덮개
    assert L.LOADING_TEXT in css
    # JS 가 부모 문서에 못 붙는 환경에서도 동작하는 CSS 폴백
    assert "html:not(.hml-js)" in css
    assert "data-test-script-state" in css


def test_css_accent_is_configurable():
    assert "#123456" in L.loading_css("#123456")


def test_script_watches_streamlit_run_state():
    js = L.loading_script()
    assert "window.parent" in js              # 부모 문서에 오버레이 설치
    assert "data-test-script-state" in js      # 서버 실행 중 감지(1차)
    assert "stStatusWidget" in js              # 서버 실행 중 감지(보조)
    assert "MutationObserver" in js
    assert "setInterval" in js                 # 버전 차이 대비 주기 확인
    assert L.LOADING_MARKER in js
    assert L.LOADING_TEXT in js


def test_script_ignores_typing_but_catches_clicks():
    js = L.loading_script()
    assert "isTextEntry" in js
    assert "TEXTAREA" in js
    assert '"checkbox"' in js                  # 체크박스·라디오는 클릭으로 처리
    assert "pointerdown" in js
    assert "stFormSubmitButton" in js
    assert '[role="tab"]' in js
    assert "a[href]" in js


def test_script_has_all_three_timers():
    js = L.loading_script()
    assert "SHOW_DELAY = 140" in js
    assert "SAFETY_MS = 15000" in js
    assert "hideOverlay" in js                 # 실행 종료 시 즉시 해제


def test_injection_keeps_css_in_markdown_and_js_in_iframe(app_at):
    """실제 렌더 경로에서 CSS 는 markdown, JS 는 iframe 으로만 들어가는지 확인."""
    at = app_at(page_view="portal", user="")
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]

    markdowns = [m.value or "" for m in at.markdown]
    srcdocs = [getattr(e.proto, "srcdoc", "") for e in at.get("iframe")]

    assert any(L.LOADING_MARKER in s and "<script>" in s for s in srcdocs)
    assert any("<style>" in m and L.LOADING_MARKER in m for m in markdowns)
    # 로딩 JS 가 markdown 으로 들어가면 코드가 화면에 글자로 노출된다 → 금지
    assert not any(L.LOADING_MARKER in m and "<script" in m for m in markdowns)


def test_overlay_renders_on_view_with_buttons(app_at):
    """버튼이 있는 유니버스 화면에서도 오버레이 스크립트가 함께 실린다."""
    at = app_at(page_view="universe", current_page="🏠 홈 광장 (튜토리얼)")
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    srcdocs = [getattr(e.proto, "srcdoc", "") for e in at.get("iframe")]
    assert any(L.LOADING_MARKER in s for s in srcdocs)
