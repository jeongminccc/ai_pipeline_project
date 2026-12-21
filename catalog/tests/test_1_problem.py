"""문제 1 상품 목록 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤에는 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


def queries_for_list(client):
    with CaptureQueriesContext(connection) as captured:
        response = client.get("/products/")
    assert response.status_code == 200
    return len(captured.captured_queries)


class ProblemTests(TestCase):
    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        category = make_category("대량", "bulk", 99)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        few = queries_for_list(self.client)
        make_products(20, category, stores)  # 합쳐서 상품 25개
        many = queries_for_list(self.client)
        self.assertEqual(
            few,
            many,
            f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)",
        )
        self.assertLessEqual(many, MAX_QUERIES, f"상품 25개 → 쿼리 {many}개(기준 {MAX_QUERIES}개 이하)")
