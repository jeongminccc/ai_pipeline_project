# 문제 3 코드 리뷰 (review-diff · fixed-2 기준)

비교 기준은 `fixed-2`(문제 2를 고친 커밋)다. 테스트는 `baseline-3`에 커밋한 그대로다.

**필수 수정 없음** (필수 0건 · 참고 1건)

문제 3의 수정은 `reservations/views.py` 한 파일에 7줄 추가, 2줄 삭제다. 리뷰어는 `harness/check.py 3`을 `--label` 없이 한 번 돌렸다. `--label after --base fixed-2`와 `check.py all`은 메인 대화에서 돌렸다.

## 확인한 결과

| 확인 항목 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 | `git status --short`는 ` M reservations/views.py`만 보여 준다. `git diff fixed-2 --stat`도 `reservations/views.py | 9 +++++++--`뿐이다. 승인된 수정 파일과 같고, 테스트 · `harness/` · seed · `bakery/diagnostics.py`는 바뀌지 않았다. |
| 범위 (테스트 데이터에 맞춘 코드) | 통과 | 바뀐 줄은 요일 비교와 한도 합산 쿼리뿐이다. 안내 문구, 확인 순서, 저장, 알림 코드는 그대로다. 특정 값에 맞춘 상수나 분기는 없다. |
| 기능 유지 | 통과 | `[영향 범위] 바꿀 코드 5곳 → 영향을 받는 기능 5개 · 그중 테스트가 없는 기능 0개` |
| 기능 유지 | 통과 | `[회귀 테스트] 7개 중 7개 통과`. 규칙을 모두 지킨 예약 저장, 영업시간, 2시간 뒤, 7일 이내, 1~10개, 하루 한도, 안내 우선순위가 모두 통과다. |
| 기능 유지 | 통과 | `[그 밖의 테스트] test_3_ids.py 3개 중 3개 통과` |
| 요청 완료 | 통과 | `[재현 테스트] 2개 중 2개 통과`. 휴무 요일 판단과 하루 한도 판단이 모두 통과다. |
| 요청 완료 (코드) | 통과 | 휴무 판단은 `pickup_date.weekday() == setting.closed_weekday`로 바뀌었고, 이는 `closed_weekday`의 0=월요일 체계와 같다. 한도 합산은 서울 시각 기준 그날 0시 이상 ~ 다음 날 0시 미만 범위(`pickup_at__gte`/`__lt`)로 바뀌었다. 업무 규칙 RP1과 RP6의 "픽업 시각이 달라도 같은 날이면 더한다"와 맞고, `settings.py`는 `TIME_ZONE = "Asia/Seoul"`, `USE_TZ = True`다. |
| 제약 사항 | 통과 | 확인 순서(수량 → 날짜 범위 → 휴무 → 영업시간 → 2시간 → 한도)는 if/elif 사슬 그대로다. 문구와 숫자도 그대로고, 저장과 알림은 `message`가 없을 때만 일어나는 기존 구조다. |

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/views.py:65-66` | 하루 범위를 `timezone.make_aware(...)`로 만든다. 서울 시간대는 서머타임이 없어 지금은 문제없다. 시간대 설정을 서머타임이 있는 곳으로 바꾸면 모호한 시각 예외가 날 수 있다(추측, 실행해 보지 않음). | 지금은 고칠 필요 없다. 시간대를 바꿀 일이 생기면 `pickup_at__date=pickup_date` 쪽을 검토한다. |

## 직접 확인하지 못한 것(추측)

- 「예약 현황」 표의 「한도 초과」 표시는 영향 범위 표에 테스트가 없다고 적혀 있다. 그래서 이 항목은 RP6 · C2의 화면 결과로 간접히 지킬 뿐이다.

---

# 두 번째 리뷰 (code-review · fixed-2 ... HEAD)

담당 서브에이전트가 `.claude/skills/code-review/SKILL.md`의 두 축(Standards · Spec)을 직접 따라 읽었다. 명세는 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 규칙은 `CLAUDE.md`다. 서브에이전트는 파일을 쓰지 못해 메인 대화가 보고를 옮겨 적었다.

**결론: 필수 수정 0건 · 참고 2건** (리뷰어가 돌린 `check.py 3`: 회귀 7/7 · 재현 2/2 · 그 밖의 테스트 3/3 통과)

범위: `git log fixed-2..HEAD`는 a594e47 한 건이다. 바뀐 파일은 `reservations/views.py`(7줄 추가, 2줄 삭제)와 `notes/review-3.md`뿐이다. 승인된 수정 파일(`harness/CONTRACT-3.md:39`)과 일치하고 tests · harness · seed · diagnostics · docs는 diff에 없다.

## Standards

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 (smell, 판단 영역) | views.py:65-67 | Duplicated Code 가능성: `pickup_at`(views.py:41)과 `day_start`/`day_end`가 모두 `make_aware(combine(...))` 모양이다. 줄이 길고 `day_end`는 한 줄이 140자쯤이다. | 필요하면 하루 범위를 작은 도우미로 묶는다. 안 해도 된다. |
| 참고 (문서화 규칙 점검, 위반 아님) | notes/FEATURE_MAP.md:42 | F-PICKUP-006 이름이 「같은 시각에 몰린 예약이…」라서 이제 「그날 합계」 의미와 어긋난다. 코드 칸(`reservation_new`)은 실제와 맞다. 테스트 이름 test_rp6_same_time_...도 마찬가지다. | 베이스라인 뒤 테스트는 고치지 않는다. 매핑 설명 문구는 메인 대화가 판단한다. |

규칙 준수 확인: 수정 파일 일치 · 건드리지 않을 곳 무변경 · 테스트 값에 맞춘 상수나 분기 없음 · 제약 3(문구와 숫자 그대로) · 바뀐 파일이 F-PICKUP-001~009 코드 칸에 이미 있음. 편집 도구로 고쳤는지는 git 기록만으로는 알 수 없다(추측).

## Spec

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | views.py:65-66 | `make_aware`는 `TIME_ZONE = "Asia/Seoul"`, `USE_TZ = True`(settings.py:59-61)에서 서머타임이 없어 안전하다. 시간대를 바꾸면 모호한 시각 문제가 생길 수 있다(추측). | 조치 불필요. |

명세 대조: RP1(`weekday()`가 0=월 … 6=일이라 `closed_weekday`와 모든 요일에서 맞음, E2 거절 · E3 완료) · RP6(서울 시각 그날 00:00 이상 ~ 다음 날 00:00 미만, 같은 매장 · 상품만, E8 거절 남은 수량 2개 · E9 통과) · 「예약 현황」 표(`status.py`)와 같은 기준 · 제약 1(확인 순서 그대로) · 제약 2(저장 · 알림 코드는 diff에 없음). 범위 초과 동작 없음. 휴무 없음 설정은 모델을 열어 보지 않았다(추측).

**요약:** Standards 필수 0 · 참고 2 (가장 큰 것은 하루 범위 계산 코드 모양의 중복 가능성), Spec 필수 0 · 참고 1 (시간대 변경 시 `make_aware` 모호성, 조치 불필요).
