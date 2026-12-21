"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전에도 고친 뒤에도 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면은 read_rows로 보이는 글자 그대로 읽는다.
기능 번호(R1 …)는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    found = DETAIL_RATING.search(client.get(f"/products/{slug}/").content.decode("utf-8"))
    return " ".join(found.group(1).split()) if found else None


class FeatureTests(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 상품{i}", cake)
        make_product("중지 상품", cake, is_active=False)
        shown = names(list_rows(self.client))
        self.assertEqual(len(shown), 5, f"판매 중 5개 + 판매 중지 1개 → 목록 {len(shown)}줄(5줄이어야 한다)")
        self.assertNotIn("중지 상품", shown, "판매 중지 상품이 목록에 보인다")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order_by_category_then_name(self):
        bread = make_category("식빵", "bread", 2)  # 종류를 순서와 다르게 먼저 등록
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("가래떡 식빵", bread)  # 이름순으로만 정렬하면 맨 앞에 오는 이름
        make_product("호두 롤", cake)  # 「녹차 롤」보다 먼저 등록
        make_product("녹차 롤", cake)
        self.assertEqual(
            names(list_rows(self.client)),
            ["녹차 롤", "호두 롤", "가래떡 식빵", "우유 식빵"],
            "종류 순서(케이크 → 식빵), 같은 종류 안에서 상품명 가나다순이어야 한다",
        )

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_three_and_four(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 셋", cake, ingredients=["호두", "버터", "밀가루"])  # 이름순과 다르게 넣는다
        make_product("재료 넷", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재료 셋"]["ingredients"], "밀가루, 버터, 호두", "재료 3개 → 3개 모두, 가나다순, 「외 N개」 없이")
        self.assertEqual(rows["재료 넷"]["ingredients"], "밀가루, 버터, 설탕 외 1개", "재료 4개 → 가나다순 3개 + 「외 1개」")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_five_rule_example(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        row = by_name(list_rows(self.client))["재료 다섯"]
        self.assertEqual(row["ingredients"], "달걀, 밀가루, 버터 외 2개", "재료 5개 → 가나다순 3개 + 「외 2개」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_zero_and_one(self):
        cake = make_category("케이크", "cake", 1)
        store = make_store()
        make_product("재고 영", cake, stocks=[(store, 0)])
        make_product("재고 하나", cake, stocks=[(store, 1)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재고 영"]["stock"], "품절", "영업 매장 재고 0개 → 「품절」")
        self.assertEqual(rows["재고 하나"]["stock"], "1개", "영업 매장 재고 1개 → 「1개」(품절이 아니다)")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_only_open_stores(self):
        cake = make_category("케이크", "cake", 1)
        open1, open2, closed = make_store(), make_store(), make_store(is_open=False)
        make_product("재고 합산", cake, stocks=[(open1, 3), (open2, 4), (closed, 10)], reviews=[4, 5])  # 리뷰가 있어도 합이 부풀면 안 된다
        make_product("휴업만", cake, stocks=[(closed, 5)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재고 합산"]["stock"], "7개", "영업 3개 + 4개, 휴업 10개 → 「7개」")
        self.assertEqual(rows["휴업만"]["stock"], "품절", "휴업 매장에만 재고 5개 → 「품절」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_hidden_excluded_and_half_up(self):
        cake = make_category("케이크", "cake", 1)
        make_product("별점 상품", cake, reviews=[4, 4, 5, 4, (1, True)])
        row = by_name(list_rows(self.client))["별점 상품"]
        self.assertEqual(row["rating"], "4.3 (4)", "보이는 리뷰 4·4·5·4점 + 숨김 1점 → 평균 4.25 → 「4.3 (4)」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_no_reviews(self):
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 없는 상품", cake)
        make_product("숨김만 있는 상품", cake, reviews=[(2, True)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["리뷰 없는 상품"]["rating"], "리뷰 없음", "리뷰 0개 → 「리뷰 없음」")
        self.assertEqual(rows["숨김만 있는 상품"]["rating"], "리뷰 없음", "보이는 리뷰 없음(숨김 1개) → 「리뷰 없음」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_single_review(self):
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 하나", cake, reviews=[5])
        row = by_name(list_rows(self.client))["리뷰 하나"]
        self.assertEqual(row["rating"], "5.0 (1)", "리뷰 1개(5점) → 「5.0 (1)」")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("링크 상품", cake, slug="cake-001")
        row = by_name(list_rows(self.client))["링크 상품"]
        self.assertEqual(row["href"], "/products/cake-001/", "slug가 cake-001이면 상품명 링크는 /products/cake-001/")
        detail = self.client.get(row["href"])
        self.assertEqual(detail.status_code, 200, "링크를 따라가면 상세 화면이 열린다")
        self.assertIn(product.name, detail.content.decode("utf-8"), "상세 화면에 그 상품의 이름이 보인다")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("변경 상품", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        before = by_name(list_rows(self.client))["변경 상품"]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (1)"), "바꾸기 전 화면")
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        product.reviews.create(rating=5)
        after = by_name(list_rows(self.client))["변경 상품"]
        self.assertEqual(after["stock"], "12개", "본점 재고 3 → 8로 바꾼 뒤 새로 고침 → 「12개」(8 + 4)")
        self.assertEqual(after["rating"], "4.5 (2)", "리뷰 5점을 더한 뒤 새로 고침 → 「4.5 (2)」")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_same_as_list(self):
        cake = make_category("케이크", "cake", 1)
        with_reviews = make_product("상세 별점", cake, reviews=[4, 4, 5, 4, (1, True)])
        no_reviews = make_product("상세 리뷰 없음", cake)
        rows = by_name(list_rows(self.client))
        for product, expected in ((with_reviews, "4.3 (4)"), (no_reviews, "리뷰 없음")):
            with self.subTest(product=product.name):
                self.assertEqual(rows[product.name]["rating"], expected, f"목록의 별점이 「{expected}」이어야 한다")
                self.assertEqual(detail_rating(self.client, product.slug), expected, f"상세의 별점도 「{expected}」이어야 한다")

    # 제목 옆 상품 수가 보이는 상품 수와 같다
    def test_r9_row_count_in_heading(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"상품{i}", cake)
        make_product("중지", cake, is_active=False)
        html = self.client.get("/products/").content.decode("utf-8")
        found = re.search(r'id="row-count">\s*(\d+)개', html)
        self.assertIsNotNone(found, "제목 옆 「N개」가 보이지 않는다")
        self.assertEqual(found.group(1), "5", "판매 중 5개 + 판매 중지 1개 → 제목 옆 「5개」")

    # 종류 필터에서 종류를 고르면 그 종류만 보이고, 종류별 판매 중 상품 수가 보인다
    def test_r10_category_filter_and_counts(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("케이크 하나", cake)
        make_product("케이크 둘", cake)
        make_product("케이크 중지", cake, is_active=False)
        make_product("식빵 하나", bread)
        only_cake = self.client.get("/products/?category=cake").content.decode("utf-8")
        self.assertEqual(names(read_rows(only_cake)), ["케이크 둘", "케이크 하나"], "케이크를 고르면 케이크(판매 중)만 가나다순")
        self.assertRegex(only_cake, r'href="/products/\?category=cake" class="on">\s*케이크 \(2\)</a>', "고른 종류가 강조되고 판매 중 2개로 센다")
        self.assertRegex(only_cake, r'href="/products/\?category=bread" class="">\s*식빵 \(1\)</a>', "고르지 않은 식빵은 강조 없이 (1)")
        whole = self.client.get("/products/").content.decode("utf-8")
        self.assertRegex(whole, r'href="/products/" class="on">\s*전체</a>', "종류를 고르지 않으면 「전체」가 강조된다")
        self.assertEqual(len(read_rows(whole)), 3, "전체 목록은 판매 중 3개")

    # 없는 종류를 고르면 404다
    def test_r11_unknown_category_is_404(self):
        make_category("케이크", "cake", 1)
        self.assertEqual(self.client.get("/products/?category=nothing").status_code, 404, "없는 종류 주소는 404")

    # 골드 회원일 때만 회원가 칸이 보인다
    def test_r12_member_price_column_for_gold_only(self):
        cake = make_category("케이크", "cake", 1)
        make_product("회원가 상품", cake, price=4350)
        basic = self.client.get("/products/").content.decode("utf-8")
        self.assertNotIn('data-col="member_price"', basic, "일반 등급에는 회원가 칸이 없다")
        self.client.post("/member/tier/", {"tier": "gold"})  # 머리글의 등급 선택과 같은 요청(세션은 서명 쿠키)
        gold = self.client.get("/products/").content.decode("utf-8")
        self.assertEqual(gold.count('data-col="member_price"'), 1, "골드 등급에는 상품마다 회원가 칸이 있다")
        self.assertIn("골드 회원가", gold, "골드 등급의 머리글 「골드 회원가」")

    # 판매 중인 상품이 없으면 안내 문구가 보인다
    def test_r13_empty_list_message(self):
        cake = make_category("케이크", "cake", 1)
        make_product("중지 상품", cake, is_active=False)
        html = self.client.get("/products/").content.decode("utf-8")
        self.assertEqual(read_rows(html), [], "판매 중인 상품이 없으면 표에 줄이 없다")
        self.assertIn("판매 중인 상품이 없습니다.", html, "빈 목록 안내 문구")
