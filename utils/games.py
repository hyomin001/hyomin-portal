# -*- coding: utf-8 -*-
"""포털 미니게임 레지스트리 — 시즌 챔피언·랭킹 집계의 단일 기준.

이전에는 게임별 1위를 전역 리더보드(leaderboard_db)에서만 모았기 때문에,
리더보드에 한 번도 기록되지 않은 게임(좀비 아포칼립스 등)은 시즌 챔피언에서
통째로 빠졌다. 이제는 유저별 게임 기록(game_records·dungeon_stats·marble_stats)을
정본으로 삼아 모든 게임을 빠짐없이 집계한다.

게임을 추가할 때는 GAME_ORDER에 키를 넣고 GAMES에 정의만 추가하면
시즌 챔피언, 명예의 전당, 랭킹 페이지에 자동으로 반영된다.
"""
from __future__ import annotations

# 화면 노출 순서 = 시즌 챔피언 표시 순서
GAME_ORDER = [
    "racing", "zombie", "fighter", "sniper",
    "invest_marble", "dungeon", "terminal", "soccer11", "academy",
]


def _get(udata: dict, *path, default=0):
    cur = udata
    for p in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(p, None)
        if cur is None:
            return default
    return cur


def _num(v):
    try:
        if isinstance(v, bool):
            return 0
        return int(v)
    except (TypeError, ValueError):
        return 0


def _score_racing(u):
    return _num(_get(u, "game_records", "racing", "score"))


def _score_zombie(u):
    return _num(_get(u, "game_records", "zombie", "wave"))


def _score_fighter(u):
    return _num(_get(u, "game_records", "fighter", "score"))


def _score_sniper(u):
    return _num(_get(u, "game_records", "sniper", "score"))


def _score_marble(u):
    return max(_num(_get(u, "marble_stats", "best_net_worth")),
               _num(_get(u, "game_records", "invest_marble", "score")))


def _score_dungeon(u):
    return _num(_get(u, "dungeon_stats", "best_score"))


def _score_terminal(u):
    cleared = _get(u, "terminal_cleared", default=[])
    n_cleared = len(cleared) if isinstance(cleared, (list, set, tuple)) else 0
    return max(_num(_get(u, "game_records", "terminal", "score")), n_cleared)


def _score_soccer11(u):
    return _num(_get(u, "game_records", "soccer11", "score"))


def _score_academy(u):
    return _num(_get(u, "game_records", "academy", "score"))


def _sub_racing(u, v):
    return f"거리 {float(_get(u, 'game_records', 'racing', 'dist')):.1f}km"


def _sub_zombie(u, v):
    return f"점수 {_num(_get(u, 'game_records', 'zombie', 'score')):,} · 킬 {_num(_get(u, 'game_records', 'zombie', 'kills')):,}"


def _sub_fighter(u, v):
    return f"퍼펙트 {_num(_get(u, 'game_records', 'fighter', 'perfects'))}회"


def _sub_sniper(u, v):
    return f"킬 {_num(_get(u, 'game_records', 'sniper', 'kills')):,} · Wave {_num(_get(u, 'game_records', 'sniper', 'wave'))}"


def _sub_marble(u, v):
    return f"승리 {_num(_get(u, 'marble_stats', 'wins'))}회"


def _sub_dungeon(u, v):
    return f"클리어 {_num(_get(u, 'dungeon_stats', 'clears'))}회"


def _sub_terminal(u, v):
    return f"최고 스테이지 {_num(_get(u, 'game_records', 'terminal', 'stage'))}"


def _sub_soccer11(u, v):
    return f"승리 {_num(_get(u, 'game_records', 'soccer11', 'wins'))}경기"


def _sub_academy(u, v):
    return "AI 모의고사 최고 점수"


def _fmt_points(v):
    return f"{v:,}점"


def _fmt_wave(v):
    return f"{v:,}웨이브"


def _fmt_goals(v):
    return f"{v:,}골"


def _fmt_stage(v):
    return f"STAGE {v}/20"


def _fmt_money(v):
    # utils.core → utils.database 순환 임포트를 피하려고 호출 시점에 가져온다
    from utils.core import format_korean_money
    return format_korean_money(v)


GAMES = {
    "racing": {
        "icon": "🏎️", "name": "네온 도주 레이싱", "score_label": "점수",
        "score": _score_racing, "fmt": _fmt_points, "sub": _sub_racing,
    },
    "zombie": {
        "icon": "🧟", "name": "좀비 아포칼립스", "score_label": "최고 웨이브",
        "score": _score_zombie, "fmt": _fmt_wave, "sub": _sub_zombie,
    },
    "fighter": {
        "icon": "🥊", "name": "스트리트 파이터 EX", "score_label": "점수",
        "score": _score_fighter, "fmt": _fmt_points, "sub": _sub_fighter,
    },
    "sniper": {
        "icon": "🎯", "name": "라인 배틀 저격전", "score_label": "점수",
        "score": _score_sniper, "fmt": _fmt_points, "sub": _sub_sniper,
    },
    "invest_marble": {
        "icon": "🌍", "name": "인베스트 마블 ULTRA", "score_label": "최고 순자산",
        "score": _score_marble, "fmt": _fmt_money, "sub": _sub_marble,
    },
    "dungeon": {
        "icon": "⚔️", "name": "던전 런 REBORN", "score_label": "최고 점수",
        "score": _score_dungeon, "fmt": _fmt_points, "sub": _sub_dungeon,
    },
    "terminal": {
        "icon": "💻", "name": "THE TERMINAL", "score_label": "클리어 스테이지",
        "score": _score_terminal, "fmt": _fmt_stage, "sub": _sub_terminal,
    },
    "soccer11": {
        "icon": "⚽", "name": "얼티밋 사커 11", "score_label": "한 경기 최다 득점",
        "score": _score_soccer11, "fmt": _fmt_goals, "sub": _sub_soccer11,
    },
    "academy": {
        "icon": "🧠", "name": "AI 아카데미", "score_label": "최고 점수",
        "score": _score_academy, "fmt": _fmt_points, "sub": _sub_academy,
    },
}

# 예전 시즌 스냅샷에만 남아 있는 레거시 키 (표시용)
LEGACY_GAMES = {
    "zombie_war": {"icon": "🧟", "name": "좀비 전쟁 (레거시)", "fmt": _fmt_points},
}


def game_meta(game_id: str) -> dict:
    return GAMES.get(game_id) or LEGACY_GAMES.get(game_id) or {
        "icon": "🎮", "name": game_id, "fmt": _fmt_points,
    }


def game_name(game_id: str) -> str:
    return game_meta(game_id)["name"]


def game_score(udata: dict, game_id: str) -> int:
    """유저 도큐먼트에서 해당 게임의 대표 기록(최고 점수)을 꺼낸다."""
    g = GAMES.get(game_id)
    if not g or not isinstance(udata, dict):
        return 0
    try:
        return max(0, _num(g["score"](udata)))
    except Exception:
        return 0


def format_game_score(game_id: str, value) -> str:
    fmt = game_meta(game_id).get("fmt", _fmt_points)
    try:
        return fmt(_num(value))
    except Exception:
        return f"{_num(value):,}"


def game_sub_text(udata: dict, game_id: str) -> str:
    g = GAMES.get(game_id)
    if not g or not isinstance(udata, dict):
        return ""
    try:
        return g["sub"](udata, game_score(udata, game_id))
    except Exception:
        return ""


def all_game_ids(extra: dict | None = None) -> list[str]:
    """레지스트리 순서 + (있으면) 알 수 없는 레거시 키를 뒤에 붙인 목록."""
    ids = list(GAME_ORDER)
    if extra:
        ids += [k for k in extra.keys() if k not in GAME_ORDER]
    return ids


def collect_game_champions(users_db: dict, date: str = "") -> dict:
    """유저 도큐먼트 전체에서 게임별 1위를 계산한다.

    반환: {game_id: {"top_user": uid, "top_score": int, "date": str}}
    기록이 없는 게임은 넣지 않는다(화면에서는 '기록 없음'으로 표시).
    """
    champions: dict[str, dict] = {}
    if not isinstance(users_db, dict):
        return champions
    for gid in GAME_ORDER:
        best_uid, best_val = "", 0
        for uid, udata in users_db.items():
            if uid in ("_id", "admin", "") or not isinstance(udata, dict):
                continue
            v = game_score(udata, gid)
            if v > best_val:
                best_uid, best_val = uid, v
        if best_val > 0:
            champions[gid] = {"top_user": best_uid, "top_score": best_val, "date": date}
    return champions
