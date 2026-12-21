# 문제 1 원인 분석 — 상품 목록이 상품 수에 비례해 느려진다

코드는 고치지 않았다. 읽은 코드: `bakery/urls.py` → `catalog/urls.py` → `catalog/views.py` → `templates/catalog/product_list.html` → `catalog/models.py`(+ `catalog/context_processors.py`).
(추측 표시가 없는 내용은 모두 위 파일을 직접 읽은 것이다.)

## 1. 왜 느린가

### 요청이 코드를 지나가는 길

| 순서 | 위치 | 하는 일 | 쿼리 |
|---|---|---|---|
| 1 | `bakery/urls.py:4` → `catalog/urls.py:9` | `/products/`를 `views.product_list`로 보낸다 | |
| 2 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by(...)` — 상품 목록을 만든다(R1 · R2). 지연 평가라 템플릿에서 처음 읽을 때 실행된다 | 1 |
| 3 | `catalog/views.py:31-34` | `?category=`가 있으면 `get_object_or_404(Category, slug=...)` | 종류를 고를 때만 1 |
| 4 | `catalog/views.py:37` → `:9-13` | `category_nav()` — 종류 필터와 종류별 판매 중 상품 수(annotate) | 1 |
| 5 | `catalog/context_processors.py:6-13` | 세션에서 회원 등급 · 장바구니 읽기(상품 쿼리 없음) | 0 |
| 6 | `templates/catalog/product_list.html:5` | `products|length` — 상품 목록을 한 번 불러와 캐시한다 | (2번에 포함) |
| 7 | `product_list.html:17-31` | 상품마다 한 줄씩 그린다. **여기서 상품마다 쿼리가 나간다** | 상품당 5 |

### 상품마다 나가는 쿼리 5개

| 템플릿 줄 | 읽는 것 | 코드 | 쿼리 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 종류를 `select_related` 없이 읽는다 → 상품마다 종류 조회 (`views.py:29`에 `select_related("category")` 없음) | 1 |
| `product_list.html:23` | `product.ingredient_names` | `models.py:54` `self.ingredients.order_by("name")` — 상품마다 재료 조회 | 1 |
| `product_list.html:24` | `product.stock_total` | `models.py:62` `self.stocks.filter(store__is_open=True).aggregate(...)` — 상품마다 재고 합계 | 1 |
| `product_list.html:27` (`if` 조건) | `product.rating_summary` | `models.py:68` `self.reviews.filter(...).aggregate(...)` | 1 |
| `product_list.html:27` (본문) | `product.rating_summary` | **같은 속성을 한 줄에서 또 읽는다.** 속성은 값을 기억하지 않아 다시 쿼리한다 | 1 |

### 계산한 쿼리 수와 잰 숫자 대조

식: 쿼리 = 상품 수 × 5 + 상품 목록 1 + 종류 필터 1 + (종류를 골랐을 때 종류 조회 1)

| 화면 | 상품 수 | 계산 | 계산값 | 잰 값(`harness/CONTRACT-1.md` 재현 표) |
|---|---|---|---|---|
| 케이크 `?category=cake` | 20 | 20×5 + 1 + 1 + 1 | 103 | 103 ✓ |
| 식빵·하드빵 `?category=bread` | 120 | 120×5 + 1 + 1 + 1 | 603 | 603 ✓ |
| 전체 `/products/` | 600 | 600×5 + 1 + 1 | 3,002 | 3,002 ✓ |

세 화면이 모두 맞는다. 이전 재현 표에 적어 둔 「약 5개 + 고정 2~3개」가 이렇게 풀린다. 원인으로 본다.

원인 한 줄: **상품 600개 각각이 템플릿에서 종류 · 재료 · 재고 · 별점(두 번)을 따로 조회하는 N+1** (`catalog/views.py:29`가 미리 불러오지 않고, `catalog/models.py:52-72`의 속성이 호출마다 쿼리한다). 시간이 쿼리 수와 함께 느는 것도 같은 이유다.

## 2. 어떻게 고치나 — 두 방법 비교

공통: 화면의 값 · 형식(R1~R7)을 그대로 두고, 판매 중 상품 전체를 한 화면에 보인다(제약 1), 화면 결과를 저장해 두지 않는다(제약 2 · R7).

| | 방법 A — 뷰에서 한꺼번에 불러와 계산 | 방법 B — 모델 속성이 미리 불러온 값을 쓰게 |
|---|---|---|
| 바꾸는 파일 | `catalog/views.py` **1개** | `catalog/views.py` + `catalog/models.py` **2개** |
| 방법 | `select_related("category")` + 재료 · 재고(매장 포함) · 리뷰를 `prefetch_related`로 각각 1번에 불러온 뒤, 뷰에서 상품마다 R3 · R4 · R5 값을 계산해 템플릿이 쓰는 이름(`ingredient_names` · `stock_total` · `rating_summary` 등)으로 넘긴다 | 뷰에서 같은 prefetch를 하고, 모델 속성 세 개를 `.all()`을 읽고 파이썬에서 계산하게 바꾼다 |
| 템플릿 | 그대로 | 그대로 |
| 예상 쿼리 | 상품 수와 무관하게 5개(종류를 고르면 6개) | 같음 |
| 장점 | 파일 1개. 상품 상세 · 장바구니 · 예약 화면이 쓰는 모델을 안 건드린다 | R3 · R4 · R5 계산이 모델 한 곳에만 있다 |
| 단점 | R3 · R4 · R5 계산이 뷰에도 생겨 모델과 두 곳이 된다(한쪽만 고치면 화면마다 값이 달라질 수 있다) | 상품 상세의 별점(`product_detail.html:21`)도 같은 속성을 쓰므로 영향이 번진다 |
| 쓸 수 없는 것 | 페이지 나누기, 결과 저장(제약 1 · 2) | 같음 |

참고: 모델 속성이 `.order_by()` · `.filter()`를 부르면 `prefetch_related`가 미리 불러둔 값을 쓰지 않고 쿼리를 새로 만든다. 그래서 prefetch만 붙이고 속성을 그대로 두는 방법은 쿼리가 줄지 않는다(`models.py:54 · 62 · 68`).

**추천: 방법 A** — 바꾸는 파일이 1개로 가장 적고, 목록 화면 밖의 모델 · 화면을 건드리지 않는다. 단점은 R3 · R4 · R5 계산이 뷰에 중복되는 것이라 3단계 테스트로 지킨다. 한 곳에만 두고 싶으면 방법 B를 고르면 된다(파일 2개).

(추측) 뷰가 넘기는 값의 모양이 바뀌므로, `harness/check.py` · 테스트가 `context["products"]`를 직접 읽는지는 확인하지 못했다. 제공 도구 `catalog/tests/pages.py`는 화면 HTML 표를 읽는다고 적혀 있다.

## 3. 영향 범위 — 방법 A로 고치면

바꾸는 코드: `catalog/views.py`의 `product_list`(`:27-40`). `category_nav()`(`:9-13`)는 홈(`views.py:22`)도 쓰므로 바꾸지 않는다.

### 함께 영향받는 화면
- `/products/`와 `/products/?category=<slug>` — 같은 뷰 · 같은 템플릿(`product_list.html`).
- 다른 화면은 영향이 없다. 홈(`home.html`)은 `category_nav()`만 쓰고 안 바꾼다. 상품 상세(`shop_views.product_detail`), 장바구니, 예약 화면(`reservations/views.py:21`은 자기 쿼리를 따로 만든다)은 이 뷰와 모델 속성을 쓰지 않는다.
- (방법 B를 고르면 `product_detail.html:21`의 별점 줄도 영향권에 든다.)

### 함께 확인할 기능(테스트로 지킬 기능 후보)

| 기능 (화면의 말) | 업무 규칙 | 근거(파일:줄) | `notes/keep-1.md`에 있나 |
|---|---|---|---|
| 판매 중지 상품이 목록에 안 보인다 | R1 | `views.py:29` | 없음 — 추가 필요 |
| 종류 순서대로, 같은 종류 안에서는 상품명 가나다순 | R2 | `views.py:29` | 없음 — 추가 필요 |
| 주요 재료가 가나다순 3개까지, 더 있으면 「외 N개」 | R3 | `models.py:52-57`, `product_list.html:23` | 없음 — 추가 필요 (★ 3개와 4개 경계) |
| 재고는 영업 매장만 더하고 0이면 「품절」 | R4 | `models.py:59-63`, `product_list.html:24-26` | 예시로 있음(★) — 휴업 매장 재고 제외 경계 추가 필요 |
| 별점은 숨김 리뷰를 뺀 평균(둘째 자리 반올림)과 리뷰 수, 없으면 「리뷰 없음」 | R5 | `models.py:65-72`, `product_list.html:27` | 없음 — 추가 필요 (★ 4.25 → 4.3 경계) |
| 상품명을 누르면 그 상품 상세로 간다 | R6 | `product_list.html:19` | 없음 — 추가 필요 |
| 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | R7 | 제약 2 · `views.py` | 없음 — 추가 필요 (★ 미리 불러온 값을 요청 사이에 남기지 않는지) |
| 제목 옆 「N개」가 보이는 상품 수와 같다 | (새 기능) | `product_list.html:5` | 없음 |
| 종류 필터 링크와 종류별 판매 중 상품 수, 고른 종류 강조 | (새 기능) | `views.py:37` · `product_list.html:6-10` | 없음 |
| 없는 종류 주소는 404 | (새 기능) | `views.py:33` | 없음 |
| 회원 등급이 골드일 때만 회원가 칸이 보인다 | (새 기능 — 이번 요청 제외 범위) | `product_list.html:14 · 22` | 없음 |
| 상품이 없으면 「판매 중인 상품이 없습니다」 | (새 기능) | `product_list.html:29-30` | 없음 |

★ = 이번 수정으로 깨지기 쉬운 것: R3(재료 3개/4개), R4(휴업 재고), R5(반올림 · 숨김 리뷰), R7(요청 사이에 값을 남기지 않기).
회원가 칸은 요청 2의 영역이라 값을 고치지 않고, 줄만 그대로 나오는지(칸이 사라지지 않는지) 지킨다.

## 4. 사람이 판단할 것
- 방법 A(파일 1개, 계산 중복) vs 방법 B(파일 2개, 계산 한 곳).
- 위 「keep-1.md에 없는 기능」을 체크리스트에 더할지(내가 쓰는 파일이라 고치지 않았다).
