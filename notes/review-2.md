# 문제 2 코드 리뷰 (review-diff · baseline-2 기준)

**결론: 필수 수정 없음 · 참고 1건**

## 확인한 결과

| 확인 항목 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 | `git diff baseline-2`와 `git status`에서 바뀐 앱 파일은 `catalog/shop_views.py`, `catalog/templatetags/member.py`, `templates/partials/header_extra.html` 셋뿐이다. 검증 기준의 「수정 파일」과 같다. |
| 범위 | 통과 | 새 파일이 없다. 테스트, `harness/`, seed, `bakery/diagnostics.py`, `bakery/settings.py`는 diff에 없다. |
| 범위 | 통과 | 테스트 데이터에 맞춘 분기나 상수는 없다. |
| 기능 유지 | 통과 | `[영향 범위] 바꿀 코드 6곳 → 영향을 받는 기능 8개 · 그중 테스트가 없는 기능 0개` |
| 기능 유지 | 통과 | `[회귀 테스트] 5개 중 5개 통과`. P1~P4와 H1 모두 ★로 통과했다. |
| 기능 유지 | 통과 | `[그 밖의 테스트] test_2_ids.py 3개 중 3개 통과` |
| 기능 유지 | 통과 | 업무 규칙의 제약 1~4를 지켰다. 할인율을 읽는 곳은 `member.py`의 `discount_rate`(`settings.MEMBER_DISCOUNT_RATES`) 한 곳이다. 뷰와 템플릿에서 `0.9`, `10%`, 반올림 코드를 없앴다. 설정값은 그대로이고, 금액 형식과 화면 구성도 그대로다. |
| 요청 완료 | 통과 | `[재현 테스트] 3개 중 3개 통과`. C1 · G1 · G2 모두 통과했다. |
| 요청 완료 | 통과 | `shop_views.py:17,63,82`가 모두 `price_for_tier`를 쓰고, 배너는 `header_extra.html:12`에서 `{% discount_rate %}`를 쓴다. `catalog/`와 `templates/`에서 `10%`, `0.9`를 다시 검색했을 때 테스트 밖에는 남은 곳이 없다. |

리뷰어는 `--label` 없이 `check.py 2`만 돌려서 `[범위]` 줄은 보지 못하고 git diff로 범위를 확인했다. `[범위]`는 메인 대화의 `check.py 2 --label after`에서 확인했다.

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/templatetags/member.py:23` | `if rate == 0: return price`가 「일반 등급은 정가」(P1)를 등급이 아니라 할인율 값 0에 기대어 처리한다. 운영팀이 골드 할인율을 0으로 두면 골드도 10원 미만 버림 없이 정가가 나온다. 이 분기가 없으면 일반 등급의 2,995원이 2,990원으로 깎이므로 분기 자체는 필요하다. 현재 설정(일반 0, 골드 10)과 요청한 15%에서는 규칙과 맞다. | 지금 그대로 둬도 된다. 골드 0%를 쓸 가능성이 있으면 `rate == 0`을 「할인이 없는 등급」으로 읽는 한 줄 주석으로 남긴다. |
