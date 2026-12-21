# 기능 – 코드 – 테스트 매핑

파일을 고쳤을 때 그 영향 범위의 테스트만 골라 먼저 돌리기 위한 표다. 한 행 = 기능 하나. 규칙은 CLAUDE.md 「공통 규칙」의 선별 규칙 · 매핑 유지 규칙과 「이름 규칙」의 ID 규칙을 따른다.

- 코드 칸: `파일:함수`(템플릿은 파일만). 모든 화면이 실행하는 파일에는 「공용」을 붙인다(아래 「공용 코드」 표).
- 테스트 칸: `테스트 ID → 테스트 이름`. 한 칸에 여러 개면 `<br>`로 나눈다. 아직 테스트를 만들기 전인 기능은 비워 둔다(ID 검사가 건너뛴다).
- 검증 기준 번호 칸: `문제N 번호`(`harness/CONTRACT-N.md`). 업무 규칙이 없는 공통 기능은 `공통`.
- 문제 1의 테스트(`catalog/tests/test_1_*.py`)와 기존 화면 열림 테스트(`test_smoke.py`)는 베이스라인 뒤 고치지 않는 파일이라 주석에 ID를 달지 않았다. 문제 1 · 공통 행은 이 매핑이 ID와 테스트 이름을 잇는다. 문제 2 · 3 테스트는 주석 끝에도 ID를 단다.

## 기능 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products | 문제1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_order_by_category_then_name | 문제1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/views.py:product_rows<br>templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_ingredients_three_and_four<br>T-CATALOG-003-FUNC-002 → test_r3_ingredients_five_rule_example | 문제1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/views.py:product_rows<br>templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_stock_zero_and_one<br>T-CATALOG-004-FUNC-002 → test_r4_stock_only_open_stores | 문제1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/views.py:product_rows<br>templates/catalog/product_list.html | T-CATALOG-005-FUNC-001 → test_r5_rating_hidden_excluded_and_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_rating_no_reviews<br>T-CATALOG-005-FUNC-003 → test_r5_rating_single_review | 문제1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html<br>catalog/urls.py<br>catalog/shop_views.py:product_detail | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 문제1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list<br>catalog/views.py:product_rows | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request | 문제1 R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | catalog/models.py:Product.rating_summary<br>catalog/shop_views.py:product_detail<br>templates/catalog/product_detail.html<br>catalog/views.py:product_rows | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_same_as_list | 문제1 R8 |
| F-CATALOG-009 | 제목 옆 상품 수가 보이는 상품 수와 같다 | templates/catalog/product_list.html | T-CATALOG-009-FUNC-001 → test_r9_row_count_in_heading | 문제1 R9 |
| F-CATALOG-010 | 종류 필터에서 종류를 고르면 그 종류만 보이고, 종류별 판매 중 상품 수가 보인다 | catalog/views.py:category_nav<br>catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-010-FUNC-001 → test_r10_category_filter_and_counts | 문제1 R10 |
| F-PRICING-008 | 골드 회원일 때만 회원가 칸이 보인다 | catalog/templatetags/member.py:member_price<br>catalog/shop_views.py:set_tier<br>templates/catalog/product_list.html<br>catalog/context_processors.py:member (공용) | T-PRICING-008-FUNC-001 → test_r12_member_price_column_for_gold_only | 문제1 R12 |
| F-CATALOG-011 | 없는 종류를 고르면 404다 | catalog/views.py:product_list | T-CATALOG-011-FUNC-001 → test_r11_unknown_category_is_404 | 문제1 R11 |
| F-CATALOG-012 | 판매 중인 상품이 없으면 안내 문구가 보인다 | templates/catalog/product_list.html | T-CATALOG-012-FUNC-001 → test_r13_empty_list_message | 문제1 R13 |
| F-CATALOG-013 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list<br>catalog/views.py:product_rows | T-CATALOG-013-REG-001 → test_g1_query_count_independent_of_product_count | 문제1 G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 종류 선택 · 상품 상세 화면이 열린다 | catalog/views.py:home<br>catalog/views.py:product_list<br>catalog/shop_views.py:product_detail<br>bakery/urls.py (공용) | T-COMMON-001-FUNC-001 → test_pages_open | 공통 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>templates/catalog/product_list.html | T-PRICING-001-FUNC-001 → test_p1_basic_shows_list_price_everywhere<br>T-PRICING-001-FUNC-002 → test_p1_same_product_is_discounted_for_gold | 문제2 P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>templates/catalog/product_list.html<br>bakery/settings.py (공용) | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | 문제2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/shop_views.py:order_complete<br>catalog/templatetags/member.py:member_price<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_line_amount_and_total | 문제2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | catalog/templatetags/member.py:discount_rate<br>templates/partials/header_extra.html (공용)<br>bakery/settings.py (공용) | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | 문제2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>templates/catalog/cart.html | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | 문제2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>catalog/templatetags/member.py:discount_rate<br>templates/partials/header_extra.html (공용)<br>bakery/settings.py (공용) | T-PRICING-006-REG-001 → test_g1_all_screens_follow_rate_setting | 문제2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/templatetags/member.py:member_price<br>catalog/templatetags/member.py:discount_rate<br>templates/partials/header_extra.html (공용)<br>bakery/settings.py (공용) | T-PRICING-007-REG-001 → test_g2_rate_read_from_setting_only | 문제2 G2 |
| F-PRICING-009 | 머리글의 회원 등급 선택(일반 · 골드)이 모든 화면에서 동작한다 | templates/partials/header_extra.html (공용)<br>catalog/templatetags/member.py:discount_rate<br>catalog/shop_views.py:set_tier | T-PRICING-009-FUNC-001 → test_h1_tier_select_form_on_every_screen | 문제2 H1 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new<br>reservations/models.py:Reservation<br>reservations/models.py:Notification<br>templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_saves_one_reservation_and_one_notification | 문제3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new<br>reservations/models.py:PickupSetting | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30min_before_close | 문제3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_later | 문제3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | 문제3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 문제3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new<br>reservations/models.py:DailyCapacity | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_is_rejected<br>T-PICKUP-006-FUNC-002 → test_rp6_other_day_reservations_are_not_counted | 문제3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message_is_shown | 문제3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new<br>reservations/models.py:PickupSetting | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_weekday_accepted | 문제3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new<br>reservations/models.py:Reservation<br>reservations/models.py:DailyCapacity | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day | 문제3 C2 |
| F-PICKUP-010 | 예약 현황 표가 날짜별 합계와 「한도 초과」 표시를 보여 준다 | reservations/status.py:daily_status<br>templates/reservations/_status.html | (없음 — 제공 도구에 예약 현황 표를 읽는 함수가 없어 RP6 · C2가 저장된 예약 수로 간접히 지킨다) | 문제3 (새 기능) |

## 공용 코드 — 모든 화면이 실행한다

아래 파일이 바뀌면 영향 범위를 가를 수 없으므로 테스트를 전부 돌린다. 기능 행의 코드 칸에는 「(공용)」으로 표시한다.

| 파일:함수 | 왜 공용인가 |
|---|---|
| templates/base.html | 모든 화면 템플릿의 바탕(머리글 · 메뉴 · 디버그 바 자리) |
| templates/partials/header_extra.html | 모든 화면의 머리글 — 회원 등급 선택 · 골드 배너 |
| templates/partials/nav_extra.html | 모든 화면의 메뉴 — 장바구니 · 픽업 예약 |
| catalog/context_processors.py:member | 모든 화면에 회원 등급 · 장바구니 수를 넘긴다 |
| bakery/settings.py | 설정 전체(할인율 · 예약 규칙의 숫자 · 미들웨어 · 템플릿 설정) |
| bakery/urls.py | 모든 주소의 진입점 |
| bakery/diagnostics.py | 모든 요청을 거치는 미들웨어(디버그 바) |
