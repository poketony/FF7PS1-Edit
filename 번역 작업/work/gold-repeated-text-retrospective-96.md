# 골드 소서 반복 문구 재검토 · 96

같은 원문을 다르게 옮긴 네 위치만 수정했다. 신규 번역 ID는0개다. 기존 수동 계획·제안JSON·검토표·출력본을 동기화하고,88·91번의 설명도 실제 같은 절과 다른 첫 질문을 구별하도록 보완했다.

| 위치 | 이전 제안 | 수정 제안 | 근거 |
|---|---|---|---|
| 80 · GLDST.DAT/40 | `␠현재 소지한 GP↵␠{RNUM} GP` | `␠현재 보유 GP↵␠{RNUM} GP` | 88번 GHOTIN_1/15·91번 BIGWHEEL/36과 일본어·바이트가 같은 잔액 표시. 현재 보유 GP로 연결하고 두 줄 앞1칸·{RNUM}·GP를 보존. |
| 81 · COLOIN1.DAT/34 | `␠현재 소지한 GP↵␠{RNUM} GP` | `␠현재 보유 GP↵␠{RNUM} GP` | 80번 GLDST/40·88번 GHOTIN_1/15와 일본어·바이트가 같은 잔액 표시. 같은 현재 보유 GP로 연결하고 원래 공백·제어를 보존. |
| 88 · GHOTIN_1.DAT/12 | `{YUFFIE}↵「그렇게, 느긋하게 있어도 돼〜?↵␠{CAIT SITH}를 쫓는 거 아니었어?」` | `{YUFFIE}↵「그렇게, 느긋하게 있어도 돼〜?↵␠{CAIT SITH}를 쫓아야 하잖아?」` | 유피의 놀리듯 재촉하는 말투와 첫 질문의 물결표를 유지. 둘째 문장은80·81·91번과 실제 일본어·바이트가 같아 기존 쫓아야 하잖아?로 연결. |
| 91 · BIGWHEEL.DAT/33 | `{YUFFIE}↵「그렇게, 느긋하게 있어도 돼?↵␠{CAIT SITH}를 쫓는 거 아니었어?」` | `{YUFFIE}↵「그렇게, 느긋하게 있어도 돼?↵␠{CAIT SITH}를 쫓아야 하잖아?」` | 80번 GLDST/15·GAMES/43,81번 COLOIN1/77과 전체 일본어·바이트가 같아 같은 한국어로 연결.88번 호텔의 첫 질문 장단 차이는 보존하고 동일 둘째 문장도 같게 옮김. |

GP 안내의 소지한과 보유는 모두 의미가 맞지만, 같은 잔액창에 이유 없이 두 표현을 섞지 않고88·91번의 현재 보유 GP로 맞췄다. 원래 두 줄 앞 공백1칸·RNUM·GP를 보존했다.

유피는 캐트시를 쫓기로 한 일을 상기시키며 따진다.80·81번의 쫓아야 하잖아?가 이미 자연스러워91번을 그 표현에 맞췄다.88번 첫 질문은 い〜の라서 원작 장단과 한국어물결표를 유지했다. 하지만 둘째 문장 {CAIT SITH}を追うんじゃないのか?는 실제 글자와 바이트가 같아 같은 한국어로 연결했다. 전체 문자열의 차이를 같은 절을 다르게 쓰는 이유로 삼지 않았다.

원본 추출9파일의 해당 줄을 세 디스크에서 대조했다. 일본어·hex·참조·현재 한글·제어는 수정 전후 동일하며 다른 제안의 내용도 보호했다. 출력과 검토표의 바이트가 같고,실제 수동 계획도 같은 제안이다.80번 GP는 현행 유지에서 수정으로 바뀌므로 해당 배치의 수정/유지 통계만120/20으로 바로잡았다. 전체 커버리지·진행률·원본·파이프라인·패치는 수정하지 않았다. 새 폭 추정·ROM 빌드·게임 실행은 하지 않았다.

## 변경 파일의 해시

| 파일 | 변경 전 SHA-256 | 변경 후 SHA-256 |
|---|---|---|
| outputs\80-골드-소서의-환대와-캐트시의-점괘.md | 41a2e93c157cde45189656f1927f4bd8385e50dd7a4635331811f7eea5812423 | 2a7664998c90931c8c486cb5d96d09ea4e681a0b3c1c82ac97cd6fb44ec308f7 |
| outputs\81-투기장-사건의-증언과-경품표.md | 871e41da2ac649070e416497d3df799958ebcaf8aada254db8f8f4fbd992685b | 89be4fa2e4cd2b0a5cb8125fc489e18e3d0144f07fd98ac434e240ea68944fa0 |
| outputs\88-승강기의-에스트와-고스트-호텔.md | 1efb2a118843d570491c7e38e7844a4b10b1764afd9b671cd0f7bde580165dd2 | b7035033426ff4f80ac273722d813661998ed3dfb052f260a1f4a348546913e7 |
| outputs\91-큰관람차-승강장과-돌아오는-길.md | f456877b583083f8e9ac176cde959e0be57c22c0fd24b85a41c262e232825ebf | 1cc17cd8ad24b09c304f489ab9034037ac57f47b29df0957a46c5ce02295690e |
| work\events-batch-80-checks.json | 4556addca9e81ba9a294168b1ff69dceb64bf89e73580964fb8a8e10394cffa0 | b92d6f70f6dae7e525beb6a354dce7df8ea07170494592a44c9a76c0b43d8082 |
| work\events-batch-80-proposals.json | 5e71308b76e5af6062f234e1ea5301ce469b53f80de9b09010caec80fd50e434 | 646aa7bbc503e8fd656603954b128cc94f4237ee53c1087494d18ce5e4ebc189 |
| work\events-batch-80-review.md | 41a2e93c157cde45189656f1927f4bd8385e50dd7a4635331811f7eea5812423 | 2a7664998c90931c8c486cb5d96d09ea4e681a0b3c1c82ac97cd6fb44ec308f7 |
| work\events-batch-80.txt | 9126510055951a58b88b6f7e6e71013fec472a706b599f7c45d63260e892e40b | dc729fe7536e2cb9b7e2505c0e8140d325160d3ccc9db7e6e5b23ba6d145508e |
| work\events-batch-81-proposals.json | c719cb9c7aa6809d2b8cf7b776f9352c65b1c27680ccc9f34a35c459d862696e | 8d207ff0030c99be3951e5cfa91400ae90b012eca61c3b2aab2c4b34b6bb2909 |
| work\events-batch-81-review.md | 871e41da2ac649070e416497d3df799958ebcaf8aada254db8f8f4fbd992685b | 89be4fa2e4cd2b0a5cb8125fc489e18e3d0144f07fd98ac434e240ea68944fa0 |
| work\events-batch-81.txt | 57732ef1093fefcd176b0e942791d17748690a155f9a89899a4d25de300f6613 | be629f4cc15f8c9dcdd7dd47e767542db0847aaf9b249955288501f2ae3401a8 |
| work\events-batch-88-intro.md | dd64dda5f745abe5e7ec7343e279ec3deabfff65a8951f2db9446b030bc7639d | a18abe2578ea5c8ef1decadbdd26aad70b2314221f72a686db83edff9e2f2518 |
| work\events-batch-88-proposals.json | 4fb15df9c8eacf03ff092979453c6388c9d5770ca4eae19def0a21878272c8f9 | 7f73efdace47594b3f71a8bfe3fbd0f4ee0ed4a3c6d98b48153fe2a6c922937b |
| work\events-batch-88-review.md | 1efb2a118843d570491c7e38e7844a4b10b1764afd9b671cd0f7bde580165dd2 | b7035033426ff4f80ac273722d813661998ed3dfb052f260a1f4a348546913e7 |
| work\events-batch-88.txt | 222cfe78c62f54dbcb376054414f11fee8aa3807eca060b22f7f190581d1c86f | 7ef98c17912db7d972c62c719d4f206d820ef6cd3fd4ec66a1632723b8cf99eb |
| work\events-batch-91-intro.md | 002dd99b0939be723c04ad23bfc3baa15cb4c738a4544dd4899b5aa498e1e5f7 | 31523d0700ae590c2fb46a3cb305487e9681e5a2d1b8e10c4cdf3b3e264744f4 |
| work\events-batch-91-proposals.json | e2803de222eb7812e8a294a85f5cfa06e985893172e88e4771cf23b3aeb00d23 | cc348a501d9624e0a1e5ef91313b5fa88a922cc228d4b26100c0d5fbf486213e |
| work\events-batch-91-review.md | f456877b583083f8e9ac176cde959e0be57c22c0fd24b85a41c262e232825ebf | 1cc17cd8ad24b09c304f489ab9034037ac57f47b29df0957a46c5ce02295690e |
| work\events-batch-91.txt | 093d277ca8659b261e1451195495c16c1bb4af60f142341017e348897a79c6c4 | e21ecc9d4bb09b4a02d1b9535d80d8bc6007cf89fb30777e71a5f4a20a18ca95 |

## 부모가 진행률 파일에서 반영할 기록

진행률 파일은 이 분신이 수정하지 않았다. 다음 기록만 부모가96번 발행 때 동기화하면 된다.

- `outputs[79].description`: 수정119유지21 → 수정120유지20
- `gold_entry_review`: 119수정21유지 → 120수정20유지
- `hotel_elevator_review_88.output_sha256`: 변경된 `outputs\88-승강기의-에스트와-고스트-호텔.md`의 SHA-256을 `b7035033426ff4f80ac273722d813661998ed3dfb052f260a1f4a348546913e7`로 갱신.
- `gondola_platform_review_91.output_sha256`: 변경된 `outputs\91-큰관람차-승강장과-돌아오는-길.md`의 SHA-256을 `1cc17cd8ad24b09c304f489ab9034037ac57f47b29df0957a46c5ce02295690e`로 갱신.
