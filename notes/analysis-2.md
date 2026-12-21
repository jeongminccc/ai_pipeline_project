# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

기준: 원인으로 든 계산으로 상세 3,910원과 장바구니 3,920원이 나와야 원인으로 본다. 코드는 고치지 않았다. 절차는 `.claude/skills/analyze-cause/SKILL.md`를 따랐다(문제 2 담당 서브에이전트가 작성, 메인 대화가 기록).

## 1. 요청 길 (주소 → 뷰 → 템플릿 → 설정)

| 화면 | 주소 | 뷰 (파일:줄) | 템플릿 (파일:줄) | 할인율을 얻는 법 |
|---|---|---|---|---|
| 목록 | `/products/` | `catalog/views.py:product_list` | `templates/catalog/product_list.html:22` `{{ product.price\|member_price:member_tier\|won }}` | 필터 `catalog/templatetags/member.py:16-18`이 `settings.MEMBER_DISCOUNT_RATES[tier]`를 읽고 `price*(100-rate)//100`에서 `discounted - discounted % 10`(버림) |
| 상세 | `/products/<slug>/` (`catalog/urls.py:10`) | `catalog/shop_views.py:14-28` — 17행 설정을 읽고, 18-19행 같은 식(버림) | `templates/catalog/product_detail.html:9` | 설정 읽음 |
| 장바구니 | `/cart/` (`catalog/urls.py:12`) | `catalog/shop_views.py:59-75` — 68-70행 `if tier == "gold"`, `Decimal(product.price * 0.9).quantize(Decimal("1E1"), rounding=ROUND_HALF_UP)` | `templates/catalog/cart.html:13,15,20` | 설정을 읽지 않고 `0.9`를 직접 적음, 10원 단위 반올림 |
| 주문 | `POST /order/` (`catalog/urls.py:15`) | `catalog/shop_views.py:78-101` — 91-92행 `int(product.price * 0.9) // 10 * 10` | 저장 후 `/order/<번호>/` → `templates/catalog/order_complete.html:12,14,19` | 설정을 읽지 않고 `0.9`를 직접 적음, 버림 |
| 헤더 배너 | 모든 화면 | `catalog/context_processors.py:6-13`은 등급만 넘긴다 | `templates/partials/header_extra.html:11` 「골드 회원 10% 할인」 글자 | 설정과 무관한 직접 적은 글자 |

설정값은 `bakery/settings.py:69`의 `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`이다.

## 2. 계산과 잰 값 대조 (호두 깜빠뉴 4,350원, 골드, 2개)

| 후보 계산 | 코드에서 읽은 대로 계산 | 잰 값 | 맞나 |
|---|---|---|---|
| 상세 `4350*(100-10)//100 = 3915` → `3915-3915%10` | 3,910원 | 상세 3,910원 (목록도 3,910원) | 맞음 |
| 장바구니 `4350*0.9 = 3915.0` → `Decimal(3915.0).quantize(Decimal("1E1"), ROUND_HALF_UP)`: 일의 자리 5는 올림이라 3,920 → `int` | 단가 3,920원, 줄 금액 3,920×2 = 7,840원, 합계 7,840원 | 단가 3,920원 / 합계 7,840원 | 맞음 |
| 주문 `int(4350*0.9) = 3915` → `3915//10*10 = 3910` | 단가 3,910원, 합계 3,910×2 = 7,820원 | 주문 7,820원 | 맞음 |
| 배너: 글자 「골드 회원 10% 할인」 | 설정이 15여도 그대로 10% | 15%로 덮어써도 배너 「10% 할인」 | 맞음 |
| 15%로 덮어쓴 값(`screens_15`): 상세 `4350*85//100 = 3697` → 3,690원 | 목록 · 상세 3,690원 | 목록 3,690원 / 상세 3,690원 | 맞음 |
| 위와 같은 조건에서 장바구니 · 주문 | 설정을 읽지 않으니 여전히 `0.9` → 장바구니 3,920원 · 주문 3,910원 | 장바구니 3,920원 / 주문 3,910원 | 맞음 |

세 가지 모두 잰 값과 맞는다. 상세와 장바구니가 3,910원과 3,920원으로 갈리는 이유는 끝자리 처리 하나다. 상세는 버림, 장바구니는 반올림이다.

버린 후보:
- 「설정값 자체가 두 가지다」: 설정은 `bakery/settings.py:69` 한 곳이라 버렸다.
- 「목록과 상세도 틀리다」: 둘 다 3,910원이라 버렸다.
- 「장바구니는 설정을 읽는데 반올림만 다르다」: 15%에서도 장바구니가 3,920원이라 설정을 읽지 않는다는 것과 맞아 버렸다.

추측: `product.price * 0.9`가 float이라 일부 정가에서는 `int(price*0.9)`가 규칙값보다 1 작게 나올 수 있다. 4,350원에서는 3915.0으로 정확해서 확인되지 않았다.

## 3. 15%로 바꿀 때 고칠 곳

잰 값 `15%로 바꿀 곳 = 4`는 「설정 1 + 설정을 따르지 않는 화면 3」이다(`harness/problems/p2_member_price.py:106`). 설정을 읽는 곳은 2곳(`shop_views.py:17` · `templatetags/member.py:16`)이고 직접 적은 곳은 3곳이다.

| # | 곳 | 파일:줄 | 15%로 바꾸려면 |
|---|---|---|---|
| 1 | 설정 | `bakery/settings.py:69` | `"gold": 10`을 15로. 운영팀이 바꾼다(제약 3) |
| 2 | 장바구니 단가 | `catalog/shop_views.py:70` | `0.9`를 직접 적었고 계산도 설정과 따로다 |
| 3 | 주문 단가 | `catalog/shop_views.py:92` | `0.9`를 직접 적었다 |
| 4 | 헤더 배너 | `templates/partials/header_extra.html:11` | 「10%」 글자를 직접 적었다 |

개발이 고칠 곳은 3곳(2~4번)이다. 설정은 1곳(1번)만 바꾸면 되어야 하고, 이것이 완료 조건이다.

## 4. 고칠 방법 두 가지 (화면 값 · 제약 1~4 · 설정값을 그대로 두는 것만)

| 구분 | 방법 A — 기존 `member.py` 한 곳에 모은다 | 방법 B — 새 `catalog/pricing.py`에 모은다 |
|---|---|---|
| 내용 | `member.py`에 할인율을 돌려주는 함수를 더한다(설정 읽는 곳은 이 파일 한 곳). `member_price`가 그것을 쓴다. 상세 · 장바구니 · 주문 뷰는 `member_price`를 불러 쓴다. 배너는 템플릿 태그로 할인율을 받아 「골드 회원 N% 할인」으로 쓴다 | 새 `pricing.py`에 할인율 · 회원가 함수를 둔다. `member.py` 필터는 이 함수를 부른다. 뷰도 부른다. 배너 할인율은 `context_processors.py`(모든 화면 공용)로 넘기거나 태그로 부른다 |
| 바꾸는 파일 | 3개 — `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` | 4~5개 — 새 `catalog/pricing.py` + `shop_views.py` + `member.py` + `header_extra.html` (+ 배너를 컨텍스트로 넘기면 `context_processors.py`) |
| 장점 | 파일이 적고 새 파일이 없다. 설정 참조 1곳 · 하드코딩 0곳(G2)이 된다 | 뷰가 템플릿 태그 모듈을 불러오지 않아 의존이 깔끔하다. 새 파일이라 겹침이 적다 |
| 단점 | 뷰가 `templatetags` 모듈에서 가져온다(구조가 다소 어색) | 파일이 하나 더 많다. `context_processors.py`는 공용이라 바뀌면 전부 테스트해야 한다 |
| 쓸 수 없는 것 | 설정값 변경(제약 3) · 화면 글자 · 형식 변경(제약 4) · 뷰 · 템플릿에 숫자 · 버림 규칙을 직접 적는 것(제약 2) · 설정을 두 곳 이상에서 읽는 것(제약 1, G2) | 같음 |

추천: 방법 A. 바꾸는 파일이 3개로 적다. 방법 B는 구조가 더 깔끔하다는 장점이 있어 사람이 고를 수 있다. 참고로 `harness/problems/p2_member_price.py:26-27`의 `APP_CODE`에는 `catalog/pricing.py`가 들어 있다. 이 하네스의 수정 범위 목록이 방법 B의 새 파일까지 허용한다는 뜻이다.

## 5. 영향 범위

| 바꿀 코드 | 쓰는 곳 | 영향받는 화면 · 기능 |
|---|---|---|
| `shop_views.py:product_detail` | `catalog/urls.py:10` → `product_detail.html:9` | 상세 회원가 (P1 · P2) |
| `shop_views.py:cart_view` | `urls.py:12` → `cart.html:13,15,20` | 장바구니 단가 · 줄 금액 · 합계 (P1 · P2 · P3, C1) |
| `shop_views.py:order_create` | `urls.py:15-16` → `order_complete.html:12,14,19` | 주문 단가 · 금액 · 주문 완료 (P1 · P2 · P3) |
| `member.py:member_price` | `product_list.html:22` (고친 뒤 뷰도) | 목록 골드 회원가 칸 (P2) — 문제 1의 「골드 회원일 때만 회원가 칸이 보인다」(`test_r12_member_price_column_for_gold_only`)도 같은 필터를 탄다 |
| `member.py`의 새 할인율 함수 | `header_extra.html:11` | 배너 (P4), 15% 덮어쓰기 다섯 화면 (G1) |
| `header_extra.html` | `templates/base.html`이 모든 화면에 포함 | 모든 화면의 머리글 배너와 등급 선택 form |

- 건드리지 않을 곳: `bakery/settings.py`(값 — 제약 3) · `templates/catalog/*.html`(금액 형식 — 제약 4) · `context_processors.py` · `models.py` · 테스트 · harness.
- ★ 이번 수정으로 깨지기 쉬운 것: 골드 회원가의 10원 미만 버림 경계. 3,915처럼 끝자리가 있는 정가와 5,000처럼 없는 정가의 양쪽, 일반 등급 정가(P1)가 깨지기 쉽다.
- 지킬 기능 체크리스트(`notes/keep-2.md`)에 없는 기능(이 기능도 테스트로 지켜야 한다):
  - 상품 목록의 골드 회원가 칸이 보이는 것(문제 1의 기능, 매핑의 F-PRICING-008).
  - 헤더 회원 등급 선택(같은 `header_extra.html`을 쓴다).
  - 주문 완료 화면의 줄 금액과 주문 금액(P3, `order_complete`).

## 6. 사람이 판단할 것

1. 방법 A(3개 파일)로 갈지, 방법 B(새 `pricing.py`, 4~5개)로 갈지 고른다.
2. 방법 A는 뷰가 `templatetags/member.py`에서 가져온다. 이 구조를 받아들일지 판단한다.
3. 배너를 어떻게 쓸지(`header_extra.html`은 공용): 템플릿 태그로 할인율을 받는다. 문구는 「골드 회원 N% 할인」(N은 정수 할인율)이고, 템플릿에 `10%`를 적지 않는다(제약 2).
4. (해결됨) `notes/keep-2.md`는 P1~P4를 `F-PRICING-001~004`로 적었고 매핑은 처음에 002부터 매겼다. 사람이 keep-2.md의 번호를 따르기로 해서, 매핑을 P1=001 … P4=004, C1=005 · G1=006 · G2=007로 고치고 문제 1의 회원가 칸(R12)은 `F-PRICING-008`로 옮겼다.
