# -*- coding: utf-8 -*-
"""HYOMIN PORTAL 프로젝트 골격 생성 스크립트.

⚠️ 주의: 예전 버전은 app.py / pages/*.py 를 무조건 열어 빈 파일로 덮어썼다.
   실수로 `python setup.py` 를 실행하면 사이트 전체 코드가 날아갔다.
   이제는 '없는 파일만' 만들고, 이미 있는 파일은 절대 건드리지 않는다.
"""
import os
import sys

FOLDERS = [
    "utils",
    "pages", "pages/games", "pages/sports", "pages/admin",
]

FILES = [
    "utils/__init__.py", "utils/css.py", "utils/database.py", "utils/config.py",
    "pages/__init__.py", "pages/home.py", "pages/vip.py", "pages/stock.py",
    "pages/crypto.py", "pages/real_estate.py", "pages/bank.py", "pages/txlog.py",
    "pages/quest.py", "pages/title_shop.py", "pages/ranking.py", "pages/dm.py",
    "pages/games/__init__.py", "pages/games/slot.py", "pages/games/blackjack.py",
    "pages/games/mine.py", "pages/games/quiz.py", "pages/games/lotto.py",
    "pages/games/forge.py", "pages/games/gacha.py",
    "pages/sports/__init__.py", "pages/sports/soccer_sim.py", "pages/sports/penalty.py",
    "pages/sports/racing.py", "pages/sports/garage.py",
    "pages/admin/__init__.py", "pages/admin/panel.py",
]

PROTECTED = {"app.py"}


def main() -> int:
    if not sys.stdin.isatty():
        print("ℹ️  비대화형 실행 — 아무것도 만들지 않고 종료합니다.")
        return 0

    for folder in FOLDERS:
        os.makedirs(folder, exist_ok=True)

    created, skipped = [], []
    for path in FILES:
        if path in PROTECTED or os.path.exists(path):
            skipped.append(path)
            continue
        with open(path, "x", encoding="utf-8"):
            pass
        created.append(path)

    print(f"✅ 새로 만든 파일 {len(created)}개 / 건너뛴 파일 {len(skipped)}개 (기존 파일은 절대 덮어쓰지 않음)")
    for p in created:
        print("  +", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
