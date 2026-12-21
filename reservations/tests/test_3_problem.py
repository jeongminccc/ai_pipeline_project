"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

통과 조건은 harness/CONTRACT-3.md 「재현 테스트」 표(C1 · C2)다. 지금 화면의 결과를 정답으로 옮겨 적지 않는다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class ProblemTests(TestCase):
    # 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_weekday_accepted(self):
        # Given: 본점(월요일 휴무) · 호두 깜빠뉴
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        # 정답 데이터셋 한 줄 = 한 행 (설명, 날짜, 규칙대로 보이는 안내, 저장되는 예약 수)
        rows = [
            ("월요일(휴무)", "2026-12-07", "선택한 날(월요일)은 본점 휴무일입니다.", 0),
            ("일요일(휴무 아님)", "2026-12-06", "예약 완료", 1),
        ]
        with frozen_now(NOW):
            for case, pickup_date, expected, saved in rows:
                with self.subTest(case=case):
                    before = saved_counts()["reservations"]
                    # When: 그 날짜 11:00, 2개를 예약한다
                    result = reserve(self.client, store, SLUG, 2, pickup_date, "11:00")
                    # Then: 안내 문구와 저장된 수
                    self.assertTrue(result["message"].startswith(expected), result["message"])
                    self.assertEqual(saved_counts()["reservations"] - before, saved)

    # 하루 한도는 시각이 달라도 그날 합계로 센다 · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        # Given: 한도 12개, 12-02 11:00에 이미 10개
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=store, product=walnut, daily_limit=12)
        with frozen_now(NOW):
            reserve(self.client, store, SLUG, 10, "2026-12-02", "11:00")
            rows = [(3, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."), (2, "예약 완료")]  # 1개 넘음 / 딱 채움
            for quantity, expected in rows:
                with self.subTest(quantity=quantity):
                    before = saved_counts()["reservations"]
                    # When: 같은 날 12:00에 그 수량을 예약한다
                    result = reserve(self.client, store, SLUG, quantity, "2026-12-02", "12:00")
                    # Then: 안내 문구와 저장된 수
                    self.assertTrue(result["message"].startswith(expected), result["message"])
                    self.assertEqual(saved_counts()["reservations"] - before, 1 if expected == "예약 완료" else 0)
