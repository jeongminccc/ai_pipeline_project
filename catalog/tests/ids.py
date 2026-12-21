"""기능 · 테스트 ID 검사의 공통 로직.

`notes/FEATURE_MAP.md`(매핑)와 테스트 파일 주석의 ID가 규칙(CLAUDE.md 「이름 규칙」의 ID 규칙)대로인지 본다.
세 가지를 본다 — 형식 · 중복 · 어긋남(매핑 ↔ 테스트 주석). 검사 결과는 오류 문장의 목록이고, 비어 있으면 통과다.

    from catalog.tests import ids
    ids.format_errors(problems=(0, 1, 2))

problems: 검사할 범위. 매핑 행의 「검증 기준 번호」 칸(`문제N …` → N, `공통` → 0)과 테스트 파일 이름(`test_N_*.py` → N,
그 밖 → 0)이 이 범위에 드는 것만 본다. 중복은 저장소 전체를 본다.

테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
문제 1 · 공통의 테스트 파일(LEGACY_FILES)은 베이스라인 뒤 고치지 않으므로 주석에 ID가 없어도 된다
(주석에 ID가 있으면 매핑과 맞는지 본다).
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"
TEST_DIRS = [APP / "catalog" / "tests", APP / "reservations" / "tests"]
LEGACY_FILES = {"test_smoke", "test_1_features", "test_1_problem"}

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
TYPES = "FUNC|REG|INT|PERF"
FEATURE_ID = re.compile(rf"F-(?:{DOMAINS})-\d{{3}}")
TEST_ID = re.compile(rf"T-(?:{DOMAINS})-\d{{3}}-(?:{TYPES})-\d{{3}}")
TEST_ENTRY = re.compile(r"^(\S+)\s*→\s*(\S+)$")
EMPTY_CELLS = {"", "-", "—", "(없음)"}
COMMENT_IDS = re.compile(r"·\s*(F-\S+)\s*·\s*(T-\S+)\s*$")
DEF_LINE = re.compile(r"^\s*def (test_\w+)\(")


def _problem_of_criterion(text):
    found = re.match(r"문제(\d)", text.strip())
    return int(found.group(1)) if found else 0


def _problem_of_file(stem):
    found = re.match(r"test_(\d)_", stem)
    return int(found.group(1)) if found else 0


def load_rows():
    """매핑의 기능 행 목록. 첫 칸이 F-로 시작하는 표 행만 읽는다."""
    rows = []
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("F-"):
            continue
        entries = []
        if cells[3] not in EMPTY_CELLS and not cells[3].startswith("(없음"):  # 「(없음 — 사유)」는 테스트가 없는 기능
            entries = [part.strip() for part in cells[3].split("<br>") if part.strip()]
        rows.append(
            {
                "id": cells[0],
                "name": cells[1],
                "code": cells[2],
                "entries": entries,
                "criterion": cells[4],
                "problem": _problem_of_criterion(cells[4]),
            }
        )
    return rows


def load_tests():
    """테스트 파일의 테스트 함수 목록 [{name, file, problem, feature, test}]. 주석에 ID가 없으면 feature · test는 None."""
    found = []
    for folder in TEST_DIRS:
        for path in sorted(folder.glob("test_*.py")):
            lines = path.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                match = DEF_LINE.match(line)
                if not match:
                    continue
                feature = test = None
                previous = next((x.strip() for x in reversed(lines[:index]) if x.strip()), "")
                if previous.startswith("#"):
                    ids = COMMENT_IDS.search(previous)
                    if ids:
                        feature, test = ids.groups()
                found.append(
                    {
                        "name": match.group(1),
                        "file": path.stem,
                        "problem": _problem_of_file(path.stem),
                        "feature": feature,
                        "test": test,
                    }
                )
    return found


def _parse_entry(entry):
    match = TEST_ENTRY.match(entry)
    return match.groups() if match else (None, None)


def format_errors(problems):
    """ID 형식과 칸이 맞는가: 기능 ID · 테스트 ID 형식, 테스트 ID가 자기 기능의 번호를 따르는가, 코드 칸이 비지 않았는가."""
    errors = []
    for row in load_rows():
        if row["problem"] not in problems:
            continue
        if not FEATURE_ID.fullmatch(row["id"]):
            errors.append(f"기능 ID 형식이 아니다: {row['id']} (F-{{DOMAIN}}-{{NNN}})")
        if row["code"] in EMPTY_CELLS:
            errors.append(f"{row['id']}: 코드 칸이 비어 있다")
        for entry in row["entries"]:
            test_id, name = _parse_entry(entry)
            if test_id is None:
                errors.append(f"{row['id']}: 테스트 칸 형식이 아니다 「{entry}」 (테스트 ID → 이름)")
                continue
            if not TEST_ID.fullmatch(test_id):
                errors.append(f"{row['id']}: 테스트 ID 형식이 아니다: {test_id} (T-{{DOMAIN}}-{{NNN}}-{{TYPE}}-{{NNN}})")
            elif test_id[2:].rsplit("-", 2)[0] != row["id"][2:]:
                errors.append(f"{row['id']}: 테스트 ID {test_id}의 영역 · 번호가 기능 ID와 다르다")
    for test in load_tests():
        if test["problem"] not in problems:
            continue
        if test["feature"] and not FEATURE_ID.fullmatch(test["feature"]):
            errors.append(f"{test['file']}.{test['name']}: 주석의 기능 ID 형식이 아니다: {test['feature']}")
        if test["test"] and not TEST_ID.fullmatch(test["test"]):
            errors.append(f"{test['file']}.{test['name']}: 주석의 테스트 ID 형식이 아니다: {test['test']}")
    return errors


def duplicate_errors():
    """ID가 겹치지 않는가(저장소 전체): 기능 ID, 테스트 ID(매핑 안 · 주석 안), 한 테스트 이름이 두 ID에 걸리는 것."""
    errors = []
    rows = load_rows()
    seen = {}
    for row in rows:
        seen.setdefault(row["id"], []).append(row["name"])
    errors += [f"기능 ID가 겹친다: {key}" for key, names in seen.items() if len(names) > 1]

    mapped = {}
    by_name = {}
    for row in rows:
        for entry in row["entries"]:
            test_id, name = _parse_entry(entry)
            if test_id is None:
                continue
            mapped.setdefault(test_id, []).append(name)
            by_name.setdefault(name, set()).add(test_id)
    errors += [f"테스트 ID가 매핑에서 겹친다: {key}" for key, names in mapped.items() if len(names) > 1]
    errors += [f"테스트 {name}이 매핑에서 ID 둘에 걸린다: {' · '.join(sorted(tids))}" for name, tids in by_name.items() if len(tids) > 1]

    commented = {}
    for test in load_tests():
        if test["test"]:
            commented.setdefault(test["test"], []).append(f"{test['file']}.{test['name']}")
    errors += [f"테스트 ID가 주석에서 겹친다: {key} ({' · '.join(names)})" for key, names in commented.items() if len(names) > 1]
    return errors


def mismatch_errors(problems):
    """매핑과 테스트 주석이 어긋나는 곳: 매핑이 가리키는 테스트가 없다 · 주석의 ID가 매핑과 다르다 · 주석의 ID가 매핑에 없다."""
    errors = []
    tests = load_tests()
    by_name = {}
    for test in tests:
        by_name.setdefault(test["name"], []).append(test)
    mapped_ids = set()

    for row in load_rows():
        for entry in row["entries"]:
            test_id, name = _parse_entry(entry)
            if test_id is None:
                continue
            mapped_ids.add(test_id)
            if row["problem"] not in problems:
                continue
            candidates = by_name.get(name)
            if not candidates:
                errors.append(f"{row['id']}: 매핑의 테스트 {name}이 테스트 파일에 없다(끊어진 참조)")
                continue
            for test in candidates:
                if test["feature"] is None:
                    if test["file"] not in LEGACY_FILES:
                        errors.append(f"{test['file']}.{name}: 주석 끝에 「· {row['id']} · {test_id}」가 없다")
                elif (test["feature"], test["test"]) != (row["id"], test_id):
                    errors.append(
                        f"{test['file']}.{name}: 주석 {test['feature']} · {test['test']} ≠ 매핑 {row['id']} · {test_id}"
                    )

    for test in tests:
        if test["problem"] in problems and test["test"] and test["test"] not in mapped_ids:
            errors.append(f"{test['file']}.{test['name']}: 주석의 {test['test']}가 매핑에 없다")
    return errors
