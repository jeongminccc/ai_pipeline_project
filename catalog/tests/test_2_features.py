"""문제 2 회원가 — 회귀 테스트(지킬 기능). 고치기 전에도 고친 뒤에도 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 화면은 pricing_flow.screen_prices가 읽어 준 글자 그대로 쓴다.
기능 번호(P1 …)는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
장바구니 단가는 지금 틀린 알려진 버그(C1)라 골드 등급의 장바구니 단가 · 줄 금액은 여기서 확인하지 않는다(test_2_problem.py).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier

ORDER_TOTAL = re.compile(r'id="order-total"[^>]*>(.*?)</', re.S)
CART_TOTAL = re.compile(r'id="cart-total"[^>]*>(.*?)</', re.S)


class FeatureTests(TestCase):
    # 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_shows_list_price_everywhere(self):
        cake = make_category("케이크", "cake")
        # Given: 정답 데이터셋 한 줄 = 한 행 (정가, 수량, 일반 등급일 때 보여야 하는 정가 글자)
        for price, quantity, shown, line in [(4350, 1, "4,350원", "4,350원"), (2995, 3, "2,995원", "8,985원")]:
            with self.subTest(price=price, quantity=quantity):
                make_product(f"빵{price}", cake, price=price, slug=f"p{price}")
                # When: 일반 등급으로 목록 → 상세 → 장바구니 → 주문을 따라 한다
                seen = screen_prices(self.client, f"p{price}", quantity=quantity, tier="basic")
                # Then: 화면에 보이는 금액은 정가이고 배너는 없다
                self.assertEqual(
                    [seen["list"], seen["detail"], seen["cart_unit"], seen["order_unit"]], [shown] * 4, f"일반 등급 정가 {price}원"
                )
                self.assertEqual(seen["cart_line"], line, "일반 등급 줄 금액 = 정가 × 수량")
                self.assertEqual(seen["banner"], "", "일반 등급에는 할인 배너가 없다")

    # 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    def test_p1_same_product_is_discounted_for_gold(self):
        cake = make_category("케이크", "cake")
        # Given: 정가 4,350원 상품 하나를 일반과 골드로 본다
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut")
        for tier, expected in [("basic", "4,350원"), ("gold", "3,910원")]:
            with self.subTest(tier=tier):
                # When: 등급을 바꿔 목록 · 상세를 연다
                seen = screen_prices(self.client, "walnut", quantity=1, tier=tier)
                # Then: 일반은 정가, 골드는 회원가
                self.assertEqual([seen["list"], seen["detail"]], [expected] * 2, f"{tier} 등급의 목록 · 상세 금액")

    # 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        cake = make_category("케이크", "cake")
        # Given: 정답 데이터셋 한 줄 = 한 행 (정가 → 규칙으로 계산한 회원가). 2,990원은 업무 규칙의 예시 값이다
        for price, expected in [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(price=price):
                make_product(f"빵{price}", cake, price=price, slug=f"p{price}")
                # When: 골드 등급으로 목록 → 상세 → 장바구니 → 주문을 따라 한다
                seen = screen_prices(self.client, f"p{price}", quantity=1, tier="gold")
                # Then: 목록 · 상세 · 주문의 회원가는 10원 미만을 버린 값이다
                self.assertEqual(
                    [seen["list"], seen["detail"], seen["order_unit"]], [expected] * 3, f"정가 {price}원의 골드 회원가"
                )

    # 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_total(self):
        cake = make_category("케이크", "cake")
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut")
        make_product("플레인 케이크", cake, price=5000, slug="plain")
        make_product("식빵", cake, price=2995, slug="loaf")
        # Given: 정답 데이터셋 한 줄 = 한 행 (설명, 등급, 담는 상품 · 수량, 장바구니 합계(골드는 C1이 맡아 None), 주문 금액)
        rows = [
            ("골드 3,910원 2개", "gold", [("walnut", 2)], None, "7,820원"),
            ("골드 3,910원 2개 + 4,500원 1개", "gold", [("walnut", 2), ("plain", 1)], None, "12,320원"),
            ("일반 2,995원 3개", "basic", [("loaf", 3)], "8,985원", "8,985원"),
        ]
        for case, tier, lines, cart_total, order_total in rows:
            with self.subTest(case=case):
                # When: 그 등급으로 장바구니에 담고 주문한다
                set_tier(self.client, tier)
                self.client.post("/cart/clear/")
                for slug, quantity in lines:
                    self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
                cart = self.client.get("/cart/").content.decode("utf-8")
                page = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then: 줄 금액 = 단가 × 수량, 합계 = 줄 금액의 합 (골드 장바구니는 알려진 버그 C1이라 보지 않는다)
                if cart_total:
                    self.assertEqual(" ".join(CART_TOTAL.search(cart).group(1).split()), cart_total, f"{case}의 장바구니 합계")
                self.assertEqual(" ".join(ORDER_TOTAL.search(page).group(1).split()), order_total, f"{case}의 주문 금액")

    # 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        cake = make_category("케이크", "cake")
        # Given: 할인율 10%인 골드 등급, 정가 5,000원 상품(적용한 금액으로 할인율 10%를 확인한다)
        make_product("플레인 케이크", cake, price=5000, slug="plain")
        # When: 골드 등급으로 상세를 연다
        seen = screen_prices(self.client, "plain", quantity=1, tier="gold")
        # Then: 배너는 「골드 회원 10% 할인」, 적용한 금액은 정가의 90%
        self.assertEqual(seen["banner"], "골드 회원 10% 할인")
        self.assertEqual(seen["detail"], "4,500원", "배너의 10%와 같은 할인율로 적용한 금액")

    # 머리글의 회원 등급 선택(일반 · 골드)이 모든 화면에서 동작한다 (H1) · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_h1_tier_select_form_on_every_screen(self):
        make_product("호두 깜빠뉴", make_category("케이크", "cake"), price=4350, slug="walnut")
        # Given: 정답 데이터셋 한 줄 = 한 행 (고른 등급, 화면, 선택된 선택지)
        rows = [("basic", "/products/", "basic"), ("gold", "/products/", "gold"), ("gold", "/cart/", "gold"), ("basic", "/reservations/new/", "basic")]
        for tier, url, selected in rows:
            with self.subTest(tier=tier, url=url):
                # When: 등급을 고른 뒤 그 화면을 연다
                set_tier(self.client, tier)
                html = self.client.get(url).content.decode("utf-8")
                # Then: 고른 등급만 선택된 채 보이고, form은 등급 선택 주소로 보낸다
                chosen = re.findall(r'<option value="(\w+)"\s+selected>', html)
                self.assertEqual(chosen, [selected], f"{url}에서 {tier} 등급을 골랐을 때 선택된 선택지")
                self.assertIn('action="/member/tier/"', html, f"{url}의 등급 선택 form")
