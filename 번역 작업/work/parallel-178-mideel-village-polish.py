from pathlib import Path
p=Path('work/parallel-178-mideel-village-plan.txt');s=p.read_text(encoding='utf-8-sig').replace('희망을 버려 버린다면','희망을 버린다면').replace('제가 봐 버렸거든요','봐 버렸거든요, 제가').replace('아잉, 잠깐만!','아, 잠깐만!');p.write_text(s,encoding='utf-8')
from pathlib import Path
p=Path('work/parallel-178-mideel-village-plan.txt');s=p.read_text(encoding='utf-8-sig')
s=s.replace('그럴 만도 하지, 그것도……','그 지경이 돼도, 이상할 게 없지……').replace('마지막 それも의 뒤늦은 화제를 남기고 상태를 가볍게 웃어넘기는 말로 바꾸지 않음.','それも가 가리키는 상태를 한국어에서는 먼저 놓아 자연스럽게 이음. 상태를 가볍게 웃어넘기거나 일본어 도치를 그대로 옮기지 않음.')
s=s.replace('「헤이, 어서 옵쇼!↵ 언제나 웃으면서 현금 결제!','「예, 어서 옵쇼!↵ 언제나 기분 좋게 현금 결제!').replace('뭐니 뭐니 해도, 사정이 이래서','워낙에, 사정이 이렇다 보니').replace('이런, 또, 놀랄 일이군…….','이거, 정말, 놀라운 일이군…….');p.write_text(s,encoding='utf8')
from pathlib import Path
p=Path('work/parallel-178-mideel-village-plan.txt');s=p.read_text(encoding='utf-8-sig').replace('또 와 주세요, 네','또 와 주세요ー, 네');p.write_text(s,encoding='utf8')
from pathlib import Path
p=Path('work/parallel-178-mideel-village-plan.txt');s=p.read_text(encoding='utf-8-sig').replace('아니, 내가 찾은 게 아니야.','아니, 내가 찾은 건 아니었어.').replace('뭐니 뭐니 해도, 그 있잖아……','왜냐면, 그 있잖아……');p.write_text(s,encoding='utf8')
from pathlib import Path
p=Path('work/parallel-178-mideel-village-plan.txt');s=p.read_text(encoding='utf-8-sig').replace('항상 고맙다, 그 말이에요!','항상 고마워요, 네!').replace('のことね·アルね의 특이한 장사말을 짧은 구조와 네 표지로 연결했다. ちょー의 늘이는 소리를 보존했다. 5와 함께 한국어 말투를 최종 검토해야 한다.','のことね·アルね는 부자연스러운 뜻풀이 대신 네 표지로 약하게 살렸다. ちょー의 늘이는 소리를 보존하고 181 담당과 ITOWN_M/6의 같은 인사를 연결했다. 반복하는 네는 같은 상인의 의도된 말버릇이며 재현 수위는 잠정이다.');p.write_text(s,encoding='utf8')
from pathlib import Path
p=Path('work/parallel-178-mideel-village-finalize.py');s=p.read_text(encoding='utf-8-sig').replace('리메이크 ゲン 후보','리메이크 グエン(그웬) 후보');p.write_text(s,encoding='utf8')
