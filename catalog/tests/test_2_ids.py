"""문제 2 ID 검사 — 기능 · 테스트 ID가 규칙대로인지 본다(문제 1 · 공통의 매핑 행과 문제 2의 행·테스트까지).

검사 로직은 catalog/tests/ids.py. 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

PROBLEMS = (0, 1, 2)  # 공통(0) · 문제 1 · 문제 2


class IdChecks(SimpleTestCase):
    def test_ids_format(self):
        errors = ids.format_errors(PROBLEMS)
        self.assertEqual(errors, [], "ID 형식 오류:\n" + "\n".join(errors))

    def test_ids_unique(self):
        errors = ids.duplicate_errors()
        self.assertEqual(errors, [], "ID 중복:\n" + "\n".join(errors))

    def test_ids_match_mapping(self):
        errors = ids.mismatch_errors(PROBLEMS)
        self.assertEqual(errors, [], "매핑과 테스트 주석이 어긋남:\n" + "\n".join(errors))
