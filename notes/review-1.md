# 문제 1 코드 리뷰 — baseline-1 이후 (review-diff 방식, 이 대화를 모르는 Explore 서브에이전트)

**결론: 필수 수정 없음 · 참고 2건**

## 확인한 결과

| 확인 항목 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 | `git diff baseline-1 --stat`: 바뀐 추적 파일은 `catalog/views.py` 하나(57줄 추가, 3줄 삭제) = 「수정 파일」의 유일한 파일. 테스트 · `harness/` · 제공 테스트 도구 · seed · `bakery/diagnostics.py` · 모델 · 템플릿은 diff에 없다. `git status`의 새 파일 `.claude/skills/fix-issue/` · `review-diff/`는 앱 코드가 아니라 참여자의 스킬이다. |
| 범위: 테스트 데이터에 맞춘 코드 | 없음 | 새 코드(`product_rows`)는 상품 id로 묶어 계산하는 일반 코드다. 특정 값이나 slug로 가르는 분기 · 상수가 없다. |
| 기능 유지 | 통과 | `[회귀 테스트] 13개 중 13개 통과`. 영향 범위 표의 R1~R13이 모두 ★로 통과, `[영향 범위] … 그중 테스트가 없는 기능 0개`. |
| 기능 유지: 제약 사항 | 통과 | 제약 1: `product_rows(products)`로 판매 중인 상품 전부를 넘긴다. 제약 2: 캐시 데코레이터 · 모듈 수준 저장소가 없고 요청마다 `defaultdict`를 새로 만든다. R7 통과. |
| 기능 유지: 회원가 칸 | 통과 | dict에 `price`가 있어 `member_price` 필터가 그대로 동작. R12 통과. |
| 요청 완료: 쿼리 수가 상품 수와 무관 | 통과 | `[재현 테스트] 1개 중 1개 통과`(G1). 코드로 세어도 재료 · 재고 · 리뷰 3개 + 상품 목록 + 종류 필터로 고정 개수다. |
| 요청 완료: 값과 형식이 R1~R7 그대로 | 통과 | R1~R7 통과. R5는 `Decimal.quantize(Decimal("0.1"), ROUND_HALF_UP)`(4.25 → 4.3). R3 · R4 · R5가 `catalog/models.py`와 같은 규칙. |

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/views.py` `product_rows` 전체 | R3 · R4 · R5 계산이 `catalog/models.py`와 뷰 두 곳에 있다(방법 A의 알려진 단점, docstring에도 적음). 상세 화면은 모델 속성을 쓰므로 한쪽만 고치면 화면마다 값이 달라질 수 있다. R8 테스트가 일부 지킨다. | 지금은 고칠 필요 없음. 규칙이 바뀌면 두 곳을 함께 고친다. |
| 참고 | `catalog/views.py` `names = sorted(ingredients[product.pk])` | 재료 가나다순을 DB 정렬(`order_by("name")`) 대신 Python `sorted`로 한다. 한글만이면 결과가 같지만, 한글 · 영문이 섞이거나 DB 정렬 규칙이 다르면 순서가 달라질 수 있다(추측: 그런 데이터로는 실행해 보지 못했다). | 재료 이름이 한글뿐이면 그대로 둔다. 섞이면 같은 입력으로 비교하는 테스트를 더한다. |

비고: 검사는 `check.py 1`을 `--label` 없이 한 번 돌렸다(`--label after`는 기록 파일을 남기므로 돌리지 않았다). 범위는 `git diff baseline-1 --stat`로 확인했다.
