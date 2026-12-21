"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능). 고치기 전에도 고친 뒤에도 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 화면은 flow.reserve가 돌려주는 결과 문구로 읽는다.
기능 번호(OK · RP2 …)는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토요일로 잡는다 — 월요일 · 일요일은 휴무 요일 판단(재현 테스트 C1)이 걸려 있다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_LIMIT = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class FeatureTests(TestCase):
    # 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_saves_one_reservation_and_one_notification(self):
        # Given: 본점 · 호두 깜빠뉴
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        # When: 수요일 11:00, 2개를 예약한다
        with frozen_now(NOW):
            result = reserve(self.client, store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 완료 문구와 저장된 수
        self.assertEqual(result["message"], "예약 완료: 확인 번호 P00001")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30min_before_close(self):
        # Given: 본점 · 호두 깜빠뉴, 정답 데이터셋 한 줄 = 한 행(받는 값과 한 칸 넘은 값)
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        rows = [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]
        with frozen_now(NOW):
            for pickup_time, expected in rows:
                with self.subTest(pickup_time=pickup_time):
                    before = saved_counts()["reservations"]
                    # When: 12-02(수) 그 시각에 2개를 예약한다
                    result = reserve(self.client, store, SLUG, 2, "2026-12-02", pickup_time)
                    # Then: 안내 문구와 저장된 수(거절이면 늘지 않는다)
                    self.assertTrue(result["message"].startswith(expected), result["message"])
                    self.assertEqual(saved_counts()["reservations"] - before, 1 if expected == DONE else 0)

    # 픽업은 지금부터 2시간 뒤부터 받는다 · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_later(self):
        # Given: 본점 · 호두 깜빠뉴, 지금 14:00
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        rows = [("16:00", DONE), ("15:59", MSG_LEAD)]
        with frozen_now(NOW):
            for pickup_time, expected in rows:
                with self.subTest(pickup_time=pickup_time):
                    before = saved_counts()["reservations"]
                    # When: 오늘(12-01 화) 그 시각에 2개를 예약한다
                    result = reserve(self.client, store, SLUG, 2, "2026-12-01", pickup_time)
                    # Then: 안내 문구와 저장된 수
                    self.assertTrue(result["message"].startswith(expected), result["message"])
                    self.assertEqual(saved_counts()["reservations"] - before, 1 if expected == DONE else 0)

    # 픽업 날짜는 오늘부터 7일 이내만 받는다 · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # Given: 본점 · 호두 깜빠뉴, 오늘 12-01
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        rows = [("2026-12-08", DONE), ("2026-12-09", MSG_DAYS)]  # 7일째(화) / 8일째(수)
        with frozen_now(NOW):
            for pickup_date, expected in rows:
                with self.subTest(pickup_date=pickup_date):
                    before = saved_counts()["reservations"]
                    # When: 그 날짜 11:00에 2개를 예약한다
                    result = reserve(self.client, store, SLUG, 2, pickup_date, "11:00")
                    # Then: 안내 문구와 저장된 수
                    self.assertTrue(result["message"].startswith(expected), result["message"])
                    self.assertEqual(saved_counts()["reservations"] - before, 1 if expected == DONE else 0)

    # 한 번에 1~10개만 받는다 · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        # Given: 본점 · 호두 깜빠뉴(한도 20), 받는 값 1 · 10과 한 칸 넘은 값 0 · 11
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        rows = [(10, DONE), (11, MSG_QTY), (1, DONE), (0, MSG_QTY)]
        with frozen_now(NOW):
            for quantity, expected in rows:
                with self.subTest(quantity=quantity):
                    before = saved_counts()["reservations"]
                    # When: 12-02(수) 11:00에 그 수량을 예약한다
                    result = reserve(self.client, store, SLUG, quantity, "2026-12-02", "11:00")
                    # Then: 안내 문구와 저장된 수
                    self.assertTrue(result["message"].startswith(expected), result["message"])
                    self.assertEqual(saved_counts()["reservations"] - before, 1 if expected == DONE else 0)

    # 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_is_rejected(self):
        # Given: 하루 한도 12개, 11:00에 이미 10개
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=store, product=walnut, daily_limit=12)
        with frozen_now(NOW):
            reserve(self.client, store, SLUG, 10, "2026-12-02", "11:00")
            rows = [(3, MSG_LIMIT), (2, DONE)]  # 1개 넘음 / 한도를 딱 채움
            for quantity, expected in rows:
                with self.subTest(quantity=quantity):
                    before = saved_counts()["reservations"]
                    # When: 같은 11:00에 그 수량을 예약한다
                    result = reserve(self.client, store, SLUG, quantity, "2026-12-02", "11:00")
                    # Then: 안내 문구와 저장된 수
                    self.assertTrue(result["message"].startswith(expected), result["message"])
                    self.assertEqual(saved_counts()["reservations"] - before, 1 if expected == DONE else 0)

    # 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 · F-PICKUP-006 · T-PICKUP-006-FUNC-002
    def test_rp6_other_day_reservations_are_not_counted(self):
        # Given: 하루 한도 12개, 다음 날(12-03) 11:00에 이미 10개
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=store, product=walnut, daily_limit=12)
        with frozen_now(NOW):
            reserve(self.client, store, SLUG, 10, "2026-12-03", "11:00")
            # When: 12-02(수) 12:00에 10개를 예약한다
            result = reserve(self.client, store, SLUG, 10, "2026-12-02", "12:00")
        # Then: 다른 날 예약은 세지 않으니 예약 완료, 저장은 2건
        self.assertTrue(result["message"].startswith(DONE), result["message"])
        self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 2})

    # 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_is_shown(self):
        # Given: 하루 한도 12개, 오늘 16:00에 이미 10개. 우선순위 수량 → 날짜 범위 → 휴무 → 영업시간 → 2시간 → 한도
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=store, product=walnut, daily_limit=12)
        rows = [
            # (날짜, 시각, 수량, 어긴 규칙, 보여야 하는 안내)
            ("2026-12-09", "11:00", 11, "수량+날짜 범위", MSG_QTY),
            ("2026-12-02", "07:00", 11, "수량+영업시간", MSG_QTY),
            ("2026-12-09", "07:00", 2, "날짜 범위+영업시간", MSG_DAYS),
            ("2026-12-01", "07:00", 2, "영업시간+2시간", MSG_HOURS),
            ("2026-12-01", "15:00", 3, "2시간+한도", MSG_LEAD),
        ]
        with frozen_now(NOW):
            reserve(self.client, store, SLUG, 10, "2026-12-01", "16:00")
            for pickup_date, pickup_time, quantity, broken, expected in rows:
                with self.subTest(broken=broken):
                    before = saved_counts()
                    # When: 그 날짜 · 시각 · 수량으로 예약한다
                    result = reserve(self.client, store, SLUG, quantity, pickup_date, pickup_time)
                    # Then: 우선순위가 높은 안내 하나만 보이고 저장은 늘지 않는다
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved_counts(), before)
