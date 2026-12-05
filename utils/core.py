# utils/core.py
import hashlib
import hmac
import time
import random
import streamlit as st
import os

try:
    import bcrypt
except ImportError:  # bcrypt 미설치 환경에서도 앱이 죽지 않게
    bcrypt = None

from utils.config import (
    KST, USERS_FILE, MARKET_FILE, estate_config,
    stock_config, FORGE_DATA, MINE_ITEMS, CRYPTO_CONFIG, DAILY_QUESTS_CONFIG,
    get_secret,
)
from utils.database import load_db, save_db, load_clan_db

# 🛡️ [보안 설정] 하드코딩된 해시값 제거 및 환경변수(Secrets) 강제
#   · 값이 없으면 앱을 중단시키지 않고 '관리자 로그인만' 비활성화한다.
#   · (이전 동작: 미설정 시 사이트 전체가 ValueError로 다운)
ADMIN_HASH = get_secret("ADMIN_HASH", "")
ADMIN_LOGIN_ENABLED = bool(ADMIN_HASH)

PASSWORD_MIN_LEN = 4
PASSWORD_MAX_BYTES = 72  # bcrypt 입력 제한


def password_problem(pw: str) -> str:
    """가입/변경 시 쓸 비밀번호 검증. 문제가 있으면 안내 문구, 없으면 ''."""
    pw = pw or ""
    if len(pw) < PASSWORD_MIN_LEN:
        return f"비밀번호는 최소 {PASSWORD_MIN_LEN}자 이상이어야 합니다."
    if len(pw.encode("utf-8")) > PASSWORD_MAX_BYTES:
        return f"비밀번호가 너무 깁니다 (최대 {PASSWORD_MAX_BYTES}바이트)."
    if pw.strip() == "":
        return "공백만으로는 비밀번호를 만들 수 없습니다."
    return ""


def verify_admin_password(pw: str) -> bool:
    """관리자 비밀번호 검증 (타이밍 공격 방어). ADMIN_HASH 미설정 시 항상 False."""
    if not ADMIN_LOGIN_ENABLED:
        return False
    return hmac.compare_digest(hash_pw(pw or ""), ADMIN_HASH)


# ── 비밀번호 해싱 (bcrypt + 레거시 SHA-256 호환) ────────────────────────────

def hash_pw(pw: str) -> str:
    """레거시 SHA-256 해시 — 관리자 비교 및 레거시 판별 전용."""
    return hashlib.sha256(pw.encode('utf-8')).hexdigest()

def hash_pw_bcrypt(pw: str) -> str:
    """신규 bcrypt 해시 생성 (회원가입·비밀번호 변경 시 사용)."""
    if bcrypt is None:
        # bcrypt 미설치 환경 폴백 — 배포 환경에는 requirements로 항상 설치된다.
        return "sha256:" + hash_pw(pw)
    return bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt(rounds=12)).decode('utf-8')

def is_legacy_hash(h: str) -> bool:
    """SHA-256 해시(64자 hex)인지 판별."""
    return len(h) == 64 and all(c in '0123456789abcdef' for c in h.lower())

def verify_pw(pw: str, stored_hash: str) -> bool:
    """저장된 해시가 bcrypt든 SHA-256이든 자동으로 검증."""
    if not stored_hash or not isinstance(stored_hash, str):
        return False
    try:
        if stored_hash.startswith("sha256:"):
            return hmac.compare_digest(hash_pw(pw), stored_hash.split(":", 1)[1])
        if is_legacy_hash(stored_hash):
            # ⚠️ [BUG FIX] hashlib.compare_digest 는 존재하지 않는다 → 항상 예외 → 레거시 계정 로그인 불가
            return hmac.compare_digest(hash_pw(pw), stored_hash)
        if bcrypt is None:
            return False
        return bcrypt.checkpw(pw.encode('utf-8'), stored_hash.encode('utf-8'))
    except Exception:
        return False


# ── 유틸리티 ─────────────────────────────────────────────────────────────────

def format_korean_money(num):
    try:
        if num is None or num != num or num == 0: return "0원"
    except TypeError: return "0원"
    is_neg = num < 0
    num = abs(int(num))
    jo, eok, man, won = num // 10**12, (num % 10**12) // 10**8, (num % 10**8) // 10**4, num % 10**4
    parts = []
    if jo > 0: parts.append(f"{jo:,}조")
    if eok > 0: parts.append(f"{eok:,}억")
    if man > 0: parts.append(f"{man:,}만")
    if won > 0 or not parts: parts.append(f"{won:,}")
    res = " ".join(parts) + "원"
    return f"-{res}" if is_neg else res

def get_net_worth(uid, market_data):
    users = load_db(USERS_FILE, {})
    if uid not in users: return 0
    u = users[uid]
    w = u.get('cash', 0) - u.get('loan', 0)
    prices = {k: v['price'] for k, v in market_data.get('stock_data', {}).items()}
    for sid, p_data in u.get('portfolio', {}).items():
        if sid in prices: w += p_data.get('qty', 0) * prices[sid]
    for cid, cinfo in u.get('crypto_portfolio', {}).items():
        price = market_data.get('crypto_data', {}).get(cid, {}).get('price', 0)
        w += cinfo.get('qty', 0) * price
    for eid, count in u.get('real_estate', {}).items():
        if eid in estate_config: w += estate_config[eid]['base_price'] * count * 0.8
    w_lv = u.get('weapon_level', 0)
    if w_lv > 0 and w_lv in FORGE_DATA: w += FORGE_DATA[w_lv]['sell']
    return w

def _default_marble_stats():
    return {'wins': 0, 'losses': 0, 'games_played': 0, 'best_net_worth': 0}

def _default_dungeon_stats():
    return {'best_score': 0, 'best_kills': 0, 'clears': 0, 'games_played': 0}

def _default_game_records():
    """각 standalone 게임의 최고 점수 레코드 기본값"""
    return {
        'racing':  {'score': 0, 'dist': 0.0},
        'zombie':  {'wave': 0, 'score': 0, 'kills': 0},
        'fighter': {'score': 0, 'perfects': 0},
        'sniper':  {'score': 0, 'grade': ''},
        'terminal': {'score': 0, 'stage': 0},
        'soccer11': {'score': 0, 'wins': 0, 'matches': 0},
        'academy': {'score': 0},
    }

def sync_user_data():
    """세션이 소유한 필드만 해당 유저 문서에 $set으로 저장한다.

    이전 구현은 users 도큐먼트 전체를 읽어 통째로 덮어썼다. 그 사이에 다른 세션
    (게임 결과 저장 등)이 써 둔 값이 사라질 수 있어, 게임 최고기록이 저장 직후
    유실되는 원인이 됐다. 이제는 내 필드만 갱신하고, 게임 기록처럼 각 페이지가
    직접 DB에 쓰는 필드(game_records·dungeon_stats·marble_stats)는 건드리지 않는다.
    """
    if 'logged_in_user' not in st.session_state: return
    uid = st.session_state.get('logged_in_user', '') if hasattr(st.session_state, 'get') else st.session_state['logged_in_user']
    if not uid: return
    try:
        from utils.database import _get_col
        col = _get_col(USERS_FILE)
        if col is None: return
        doc = col.find_one({"_id": "main"}, {uid: 1})
        if not doc or uid not in doc: return
        fields = {
            'cash': st.session_state.get('global_cash', 0),
            'inventory': st.session_state.get('inventory', []),
            'equipped_title': st.session_state.get('equipped_title', '🌱 신규시민'),
            'portfolio': st.session_state.get('portfolio', {}),
            'real_estate': st.session_state.get('real_estate', {}),
            'rent_time': st.session_state.get('rent_time', 0),
            'loan': st.session_state.get('loan', 0),
            'loan_time': st.session_state.get('loan_time', 0),
            'crypto_portfolio': st.session_state.get('crypto_portfolio', {}),
            'daily_quests': st.session_state.get('daily_quests', {}),
            'weapon_level': st.session_state.get('weapon_level', 0),
            'bulk_trade_date': st.session_state.get('bulk_trade_date', ''),
            'bulk_trade_count': st.session_state.get('bulk_trade_count', 0),
            'last_estate_reset': st.session_state.get('last_estate_reset', 0),
            'terminal_cleared': sorted(str(x) for x in st.session_state.get('terminal_cleared', set())),
            'gacha_pity': st.session_state.get('gacha_pity', 0),
        }
        col.update_one({"_id": "main"}, {"$set": {f"{uid}.{k}": v for k, v in fields.items()}})
    except Exception as e:
        import logging
        logging.error(f"[sync_user_data] {uid} 저장 실패: {e}")


def pull_user_data():
    """DB의 최신 상태를 강제로 현재 세션으로 불러옵니다."""
    if 'logged_in_user' not in st.session_state:
        return

    users = load_db(USERS_FILE, {})
    uid = st.session_state.logged_in_user

    if uid in users:
        u = users[uid]
        st.session_state.global_cash = u.get('cash', 0)
        st.session_state.inventory = u.get('inventory', [])
        st.session_state.equipped_title = u.get('equipped_title', '')
        st.session_state.portfolio = u.get('portfolio', {})
        st.session_state.real_estate = u.get('real_estate', {})
        st.session_state.rent_time = u.get('rent_time', 0)
        st.session_state.loan = u.get('loan', 0)
        st.session_state.loan_time = u.get('loan_time', 0)
        st.session_state.crypto_portfolio = u.get('crypto_portfolio', {})
        st.session_state.daily_quests = u.get('daily_quests', {})
        st.session_state.weapon_level = u.get('weapon_level', 0)
        st.session_state.bulk_trade_date = u.get('bulk_trade_date', '')
        st.session_state.bulk_trade_count = u.get('bulk_trade_count', 0)
        st.session_state.last_estate_reset = u.get('last_estate_reset', 0)
        st.session_state.terminal_cleared = set(u.get('terminal_cleared', []))
        st.session_state.gacha_pity = u.get('gacha_pity', 0)
        st.session_state.dungeon_stats = u.get('dungeon_stats', _default_dungeon_stats())
        # ✅ [BUG FIX] marble_stats pull 추가
        st.session_state.marble_stats = u.get('marble_stats', _default_marble_stats())
        # ✅ [NEW] standalone 게임 최고기록 pull
        st.session_state.game_records = u.get('game_records', _default_game_records())

def get_market():
    def init_m():
        return {
            "version": 6,
            "stock_data": {s['id']: {"name": s['name'], "icon": s['icon'], "price": random.randint(50_000, 150_000), "history": [80_000, 80_000]} for s in stock_config},
            "news": "🌌 DOPAHYOMIN UNIVERSE 시즌 1 시작!", "news_time": time.time(), "last_tick": time.time(),
            "admin_msg": "", "admin_color": "#FF4B4B", "lotto_pool": 5_000_000_000, "lotto_tickets": {}, "lotto_last_draw": time.time(),
            "next_news_target": random.choice(stock_config)['id'], "next_news_impact": random.uniform(-0.2, 0.2), "event_active": False,
        }
    d = load_db(MARKET_FILE, {})
    if not d or d.get("version") != 6:
        lp, lt, ll = d.get("lotto_pool", 5_000_000_000), d.get("lotto_tickets", {}), d.get("lotto_last_draw", time.time())
        d = init_m()
        d["lotto_pool"], d["lotto_tickets"], d["lotto_last_draw"] = lp, lt, ll
        save_db(MARKET_FILE, d); return d
    return d

def get_clan_total_nw(cname, market_data, users_db=None):
    clans = load_clan_db()
    if cname not in clans: return 0
    if users_db is None: users_db = load_db(USERS_FILE, {})
    total = clans[cname].get('bank', 0)
    for uid in clans[cname].get('members', []): total += get_net_worth(uid, market_data)
    return total

def claim_hidden_title(title_id, title_name):
    uid = st.session_state.logged_in_user
    market = get_market()
    if "hidden_titles" not in market: market["hidden_titles"] = {}
    if title_id not in market["hidden_titles"]:
        market["hidden_titles"][title_id] = uid
        us = load_db(USERS_FILE, {})
        if uid in us:
            if title_name not in us[uid].get('inventory', []):
                us[uid].setdefault('inventory', []).append(title_name)
            us[uid]['equipped_title'] = title_name
            save_db(USERS_FILE, us)
        st.session_state.equipped_title = title_name
        if title_name not in st.session_state.inventory: st.session_state.inventory.append(title_name)
        market['news'] = f"👑 [서버 최초 달성] {uid}님이 전설적인 칭호 '{title_name}'을(를) 거머쥐었습니다!!"
        from utils.database import save_market
        save_market(market)
        st.toast(f"🎉 서버 최초! [{title_name}] 칭호를 획득했습니다!", icon="👑")
        st.balloons(); return True
    return False

def set_cooldown(key: str): st.session_state[f"_cd_{key}"] = time.time()
def cooldown_remaining(key: str, cooldown_sec: float = 2.0) -> float:
    return max(0.0, cooldown_sec - (time.time() - st.session_state.get(f"_cd_{key}", 0)))

def get_online_users() -> int:
    """last_seen 타임스탬프 기준 5분 이내 활동한 유저 수 반환"""
    try:
        users = load_db(USERS_FILE, {})
        now = time.time()
        return sum(1 for k, u in users.items()
                   if k not in ("_id", "admin", "") and isinstance(u, dict)
                   and now - u.get('last_seen', 0) < 300)
    except Exception:
        return 0


def count_registered_users(users_db) -> int:
    """users 도큐먼트에서 운영 계정(admin)을 뺀 실제 가입자 수.

    이미 메모리에 올라온 유저 도큐먼트를 그대로 세므로 추가 DB 조회가 없다.
    (메인 화면은 랭킹 집계를 위해 users 도큐먼트를 한 번 로드해 두고 재사용한다.)
    도큐먼트 형식이 깨졌거나(None·리스트 등) 값이 이상하면 0으로 안전 폴백한다.
    """
    if not isinstance(users_db, dict):
        return 0
    try:
        return sum(1 for uid, ud in users_db.items()
                   if uid not in ("_id", "admin", "") and isinstance(ud, dict))
    except Exception:
        return 0

