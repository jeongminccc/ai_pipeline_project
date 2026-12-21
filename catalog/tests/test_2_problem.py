"""문제 2 회원가 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤에는 통과해야 한다.

통과 조건은 harness/CONTRACT-2.md 「재현 테스트」 표(C1 · G1 · G2)다. 맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class ProblemTests(TestCase):
    def setUp(self):
        # Given: 골드 회원이 정가 4,350원 호두 깜빠뉴를 본다
        make_product("호두 깜빠뉴", make_category("케이크", "cake"), price=4350, slug="walnut-campagne")

    # 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        # When: 골드로 호두 깜빠뉴 2개를 담아 주문까지 간다
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
        self.assertEqual(seen["cart_unit"], seen["detail"], "장바구니 단가가 상세 회원가와 다르다")
        self.assertEqual(seen["cart_total"], seen["order_total"], "장바구니 합계가 주문 금액과 다르다")

    # 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_rate_setting(self):
        # When: 테스트 안에서만 할인율을 15%로 덮어쓰고 다섯 화면을 본다
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳이 모두 15% 값(3,690원 · 「골드 회원 15% 할인」)을 따른다
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, 5, describe_follow(report))

    # 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_setting_only(self):
        # When: 앱 코드에서 설정 참조와 할인 숫자 · 문구 위치를 찾는다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩 {found['literals']}")
