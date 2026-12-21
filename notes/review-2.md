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

---

# 두 번째 리뷰 (code-review · baseline-2 ... fixed-2)

담당 서브에이전트가 `.claude/skills/code-review/SKILL.md`의 두 축(Standards · Spec)을 직접 따라 읽었다. 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 규칙은 `CLAUDE.md`다. 서브에이전트는 파일을 쓰지 못해 메인 대화가 보고를 옮겨 적었다.

**결론: 필수 수정 0건 · 참고 5건** (리뷰어가 돌린 `check.py 2`: 회귀 5/5 · 재현 3/3 통과)

범위: `baseline-2...fixed-2`는 커밋 a3400e8 한 건이다. 앱 변경은 `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`로 「수정 파일」과 같다. 테스트 · harness · seed · diagnostics · settings는 바뀌지 않았다.

## Standards

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | notes/FEATURE_MAP.md F-PRICING-005 행 | CLAUDE.md 「매핑 유지 규칙」. 장바구니 단가 기능(F-PRICING-005)의 코드 칸에 `member.py:member_price`가 없다. 장바구니 단가를 이제 이 함수가 계산한다. 001 · 003 · 006 · 007 · 009 행은 갱신했는데 이 행만 빠졌다. 선별 실행에서 member.py가 바뀌어도 이 기능의 테스트가 선택되지 않는다(`all`이 마지막에 잡아 준다). | 그 행에 `catalog/templatetags/member.py:member_price`를 더한다. |
| 참고 | catalog/templatetags/member.py:1-5 | 모듈 docstring이 「상품 목록 표의 회원가 칸에 쓰는 템플릿 필터」인데, 이제 뷰 3곳과 배너 태그도 쓴다. 판단 영역(Mysterious Name 성격). | docstring을 갱신한다. |
| 참고 | catalog/shop_views.py:7 | 뷰가 템플릿 태그 모듈의 필터를 `member_price as price_for_tier`로 가져온다. 판단 영역(Middle Man / 이름 두 개). 계산은 한 곳이 되었지만 뷰가 templatetags에 기대고 이름이 둘이다. 방법 B(`catalog/pricing.py`)를 고르지 않은 대가다. | 승인된 설계라 그대로 둬도 된다. |
| 참고 | catalog/templatetags/member.py:25-26 | `if rate == 0: return price`는 일반 등급이 정가를 받게 하는 분기다. 판단 영역. 테스트 값에 맞춘 분기는 아니다. | 아래 Spec 참고 항목과 같이 본다. |

제약 2: 뷰와 템플릿에서 `0.9`, `10%`, 버림 규칙이 모두 사라졌다. 남은 것은 `member.py`의 `% 10` 버림 한 곳이다. 테스트 데이터에 맞춘 상수나 분기는 보이지 않았다.

## Spec

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | catalog/templatetags/member.py:23-27 | 골드 할인율을 0으로 두면 `rate == 0` 때문에 2,995원이 2,995원으로 나온다. rules-2 P2 「10원 미만 버림」을 글자 그대로 적용하면 2,990원이다. 일반(0%)은 P1 「정가」라서 반드시 정가여야 한다. 골드 0%는 업무 규칙에 없는 경우라 현재 요구에는 영향이 없다. 직접 실행하지 않고 계산으로만 확인했다(추측). | 필수 아님. 필요하면 등급이 일반일 때 정가를 돌려주도록 분기 기준을 바꾼다. |

명세 대조: P1 · P2 · P3(4,350 → 3,910 · 5,000 → 4,500 · 2,990 → 2,690, 정수 연산) · P4(배너가 `{% discount_rate %}`로 N을 읽음: 10일 때 「골드 회원 10% 할인」, 15일 때 「골드 회원 15% 할인」) · 제약 1(할인율을 읽는 곳은 `discount_rate` 하나) · 제약 3(settings.py 값 10 그대로) · 제약 4(표시 형식 그대로) · 완료 조건 두 가지(C1 · G1 통과) 모두 충족. 범위 초과 없음, 누락 없음.

**요약:** Standards 필수 0 · 참고 4 (가장 큰 것은 FEATURE_MAP의 F-PRICING-005 행 누락), Spec 필수 0 · 참고 1 (가장 큰 것은 골드 할인율 0일 때의 경계 동작).
