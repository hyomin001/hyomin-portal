# HYOMIN PORTAL

게임형 경제 시뮬레이션 포털 (Streamlit + MongoDB Atlas).
주식·코인·부동산·은행·미니게임·커뮤니티를 한 계정으로 이용하고, 시즌(기본 30일)마다
순자산 랭킹과 게임 기록이 초기화된다.

- 실서비스: https://hyomin-app-2gv2xbsxqhrftspwcpgqqw.streamlit.app

## 구조

```
app.py                 라우팅 + 포털/로그인/유니버스 화면
utils/config.py        설정값, 시즌/주식/코인/부동산/강화 데이터, get_secret()
utils/core.py          비밀번호 해시·검증, 순자산 계산, 세션 동기화
utils/database.py      MongoDB 접근, 원자적 현금 연산, 시즌 자동 초기화
utils/market_sync.py   10초 단위 주가/코인 시뮬레이션, 뉴스/로또/이자
utils/css.py           전역 다크 테마 + 모바일 반응형 CSS
components/            프로모션 팝업, 자산 대시보드
pages/                 유니버스 메뉴별 화면 (경제·미니게임·스포츠·커뮤니티·관리)
tests/                 pytest (mongomock으로 앱 전체 렌더링 검사)
tools/                 개발용 점검 스크립트 (마크다운/버튼 스모크)
```

## 실행에 필요한 Secrets

Streamlit Cloud → App settings → Secrets (또는 로컬 `.streamlit/secrets.toml`):

```toml
MONGO_URI     = "mongodb+srv://..."   # 필수
ADMIN_HASH    = "<관리자 비밀번호의 sha256 hex>"  # 없으면 관리자 로그인만 비활성
GOOGLE_API_KEY = "..."                # AI 아카데미 / 펫 대화 기능
PROMO_SEASON  = "3"                   # 홍보 팝업을 띄울 시즌 번호(현재 시즌과 같을 때만 노출)
```

`.streamlit/secrets.toml`은 `.gitignore`에 포함되어 있다. 절대 커밋하지 않는다.

## 로컬 실행 / 테스트

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
pytest -q            # 55개 테스트 (실제 MongoDB에는 접속하지 않음)
streamlit run app.py
```

`setup.py`는 프로젝트 골격 생성용이며 **기존 파일은 절대 덮어쓰지 않는다.**
