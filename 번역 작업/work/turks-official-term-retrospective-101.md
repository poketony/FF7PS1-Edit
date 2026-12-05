# 턱스 공식 표기 정정 검토 101

GONJUN2/98의 올바른 기존 표기 **턱스**를 **터크스**로 바꾸고 이를 정식 표기라고 설명한 것은 잘못이었다. 원시 대조표의 정식 조직명으로 되돌렸다. 번역 맥락은 그대로 계승하고 용어만 교정했다.

## 실제 대조 근거

Remake의 タークス 포함38행 중 한국어 조직명은37행에서 턱스다. 나머지1행은 빈 번역이 아니라 공식 영어 음악 제목 `7. Turks' Theme`로, 그대로 보존했다. Rebirth61행은 모두 턱스다. 터크스는 두 대조표에0행이다. 집계99행을 전부 새로 정독했다고 주장하지 않으며, 아래 원시5행을 별도로 읽어 저장했다. 정규화한 후보만으로 같은 문구라고 판정하지 않았다.

| 판본 | 파일/행ID | 일본어 원시 | 한국어 원시 |
|---|---|---|---|
| Remake | 030-SLUM7_TxtRes.csv / `$ev_slum7_8010_0040_cld_0` | `タークス` | `턱스` |
| Remake | Resident_TxtRes.csv / `$bt_Reno_TrinityBall` | `タークス光線` | `턱스 광선` |
| Remake | Resident_TxtRes.csv / `$jukebox_item_bgm007_title` | `07 タークスのテーマ` | `7. Turks' Theme` |
| Rebirth | 8100-GRASE_TxtRes.csv / `$C2110_MAIN_1600_0610_00_lud` | `俺たちタークスにとっては　それがすべて` | `우리 턱스에게는 그게 전부야` |
| Rebirth | 8100-GRASE_TxtRes.csv / `$C2110_MAIN_1600_1600_00_eln` | `わたしはタークス期待の新人　イリーナ` | `난 턱스의 촉망받는 신입, 이리나` |

## 정정 범위

- 발행본100개를 검사한 결과, 실제 잘못된 제안은100번 GONJUN2/98 한 곳이었다. 원문과 현행 칸은 바꾸지 않았다.
- 이전09번 CHURCH/4·6 발행본은 이미 턱스가 맞았으나, 실제 오래된 작업 입력07-church-tail의 두 제안과5번 설명에 오기가 남아 있어 동기화했다.09번 발행본은 건드리지 않았다.
- 100번의 대응TXT·제안JSON·intro·review·출력 본문 및 공식근거표를 맞췄다.100 빌더만 최소 수정·재실행했으며 과거 빌더와 퍼블리셔는 재실행하지 않았다.
- GONJUN2/98의 추정폭은200→188px, 현행 창188px이다. 경고는 보수적 여백 기준 때문에 남아 전체24개는 같다. 새 글리프 인코딩과 실제 화면은 미확인이다.
- 79개 중 다른78개 제안, 전체916개 보류, 원문·원문hex·원본참조·디스크·ID·현행·이름삽입·제어·진행분기를 보존했다. 새 번역 커버리지는0이다.

## 변경 파일의 실제 바이트 해시

| 파일 | 변경 전 SHA256 | 변경 후 SHA256 |
|---|---|---|
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\outputs\100-공가가-터크스와-마황로-촌장의-물음.md | af6b43beb447ea019e471371362d65109bb5e6019db47547b71a0d0379245e16 | 25ff72769e8bf3f191d5f00aa7bc6efac572093f907c68040ee8f143e954c99e |
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\work\events-batch-100-review.md | af6b43beb447ea019e471371362d65109bb5e6019db47547b71a0d0379245e16 | 25ff72769e8bf3f191d5f00aa7bc6efac572093f907c68040ee8f143e954c99e |
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\work\events-batch-100-intro.md | b00a6515dc39d4848a292065073160fd1aabf9a879c8f132f81f4d2164ce736c | e18fb2656385befaf4fce1b2ecb563234c4bf4f50a7b58705bd07d1049f45cef |
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\work\events-batch-100.txt | 011c63a9b800abd225dbb3075d95a2db362502e0bdd0ac3bd3d59bb54f2d9517 | f2a2c4371c7f857eb1bafddd8d2e5da651f94219cf15fface79c67134b858e2e |
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\work\events-batch-100-proposals.json | 0e53cd050172a1e36dc2d4b5a85853361134a26031024ebd59a9f457dc0e9a14 | ecf359bddbd556811909e4a2930982e1fee7e6821258d4b1879988365a0b07d9 |
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\work\events-batch-100-checks.json | 69a74bb21b09d432da12bab51ef74a32eabecadab78d4320948a668a49324787 | e70a97db22a80707d64ce7fee8146f0d5bd3c3abe7429dc235d39b7b94d4d783 |
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\work\build-events-batch100.py | 5646b55189ed3b27583e0685e4a27391c55a04325b1cbe856e37e010a27b019a | 656f8f465f668923a88cc46b50ad6a54b70005eb243d1f7e80f13403f27dda97 |
| C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업\work\events-batch-07-church-tail.txt | b8162dbc8b44916a0c5ddac6e87fa898ec5dcfeb3973864e2caab5debc03f2c9 | b59e2aec073c8f34dca6992ea72a4e7cbbeb5ec43d344ce9cf28538b6c63f353 |

## 부모가 이어서 맞출 항목

파일명 변경과 progress/audit의100 파일명 키·출력 해시는 부모가 처리한다. 이 자식은 파일을 rename하지 않았고 event-translation-progress.json 및 translation-progress-audit.json도 수정하지 않았다. 부모 소유의 역사적 퍼블리셔와 후속 메타 문자열은 자동 일괄 치환하지 않았다. 새 정정 JSON에는 보호 항목과 실제 파일 해시를 함께 남겼다. 원시자료·ROM·Pipeline·패치 변경 및 게임 실행은 하지 않았다.
