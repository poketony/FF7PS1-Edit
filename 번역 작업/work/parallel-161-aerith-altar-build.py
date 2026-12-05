from pathlib import Path
from collections import Counter
from hashlib import sha256
import csv,json,re,sys,copy
w=Path('work');prefix='parallel-161-aerith-altar-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(prefix+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
S=L('forgotten-altar-scope-161.json')['maps'];D=[L(f'events-extraction-forgotten-altar-disc{d}.json')for d in[1,2,3]]
inputs=[f'events-extraction-forgotten-altar-disc{d}.json'for d in[1,2,3]]+[f'forgotten-altar-topology-disc{d}-161.json'for d in[1,2,3]]+[f'forgotten-altar-event-scripts-disc{d}-161.json'for d in[1,2,3]]
hashes={n:sha256((w/n).read_bytes()).hexdigest()for n in inputs}
P={}
def add(m,i,text,reason,checks=None):P[m,i]=(text,reason,checks or[])
add('ANCNT1.DAT',5,'잊혀진 도시','Rebirth의 같은 원시 지명 忘らるる都와 정식 한국어 잊혀진 도시를 직접 확인. WHITEIN/5와 같은 원문 표제도 같게 유지.')
add('ANCNT1.DAT',6,'【세이브 포인트】\n메뉴를 열고{PURPLE}「세이브」{WHITE}를 선택하면\n게임의 상태를 저장할 수 있습니다.','같은 원작 저장 안내의 기발행 정본을 그대로 적용. 메뉴/세이브 색상과 원래 두 줄 전환을 유지하고 현재의 줄 중간 선택/하면 분리와 표기를 복원.')
add('ANCNT1.DAT',77,'{CLOUD}\n「{AERITH}?」','상대를 알아보고 이름을 되묻는 짧은 호명. 원문의 이름 삽입과 물음표 그대로 유지.')
for m,i in[('ANCNT2.DAT',4),('ANCNT4.DAT',4)]:add(m,i,'물의 제단','水の祭壇의 뜻과 현행 D1 표제를 잠정 유지. 두 CSV에서 같은 지명 전체의 직접 한국어 근거는 찾지 못했으며 大空洞 등 다른 장소와 합치지 않음. 두 맵의 같은 표제를 같게 유지.',['정식 발매작의 같은 물의 제단 지명 한국어 직접 표기는 미확인.'])
for i,actor in[(78,'BARRET'),(79,'TIFA'),(80,'RED XIII'),(81,'CAIT SITH'),(82,'YUFFIE'),(83,'CID'),(84,'VINCENT')]:add('ANCNT2.DAT',i,'{'+actor+'}\n「{CLOUD}!」','해당 파티원이 클라우드를 다급히 부르는 같은 짧은 발화. 이름 삽입과 느낌표를 그대로 유지. 서로 다른 선택 인물의 대사여서 연속 발화로 합치지 않음.')
add('ANCNT2.DAT',85,'{BARRET}\n「멈춰!!」','바레트의 거친 제지에 맞는 현재 문구와 두 느낌표 유지.')
add('ANCNT2.DAT',86,'{TIFA}\n「안 돼!」','급박하게 막으려는 티파의 현재 발화 유지. Rebirth의 같은 인물 やめて！→안 돼!는 부호만 다른 말투 참고이며 같은 사건의 통째 이식으로 세지 않음.')
add('ANCNT2.DAT',87,'{RED XIII}\n「뭘 하는 거야!」','어린 레드가 행동을 보고 놀라며 따지는 현재 말투를 살리고 뭘 하는 띄어쓰기만 정리.')
add('ANCNT2.DAT',88,'{CAIT SITH}\n「뭐 하는 거예요!!」','원작 JTEMPLB/57의 なにしとんや!!와 같은 핵심 제지 문구를 같은 한국어로 유지. 상대 이름이 없는 원문에 씨 호칭을 새로 넣지 않고 구어 존대와 두 느낌표를 살림.')
add('ANCNT2.DAT',89,'{YUFFIE}\n「스토ーー옵!」','ストーーップ의 외래어를 길게 외치는 유피의 말맛 유지. 현행 ASCII 하이픈 두 개를 원문의 장음표 두 개로 복원하고 스톱의 늘인 발성을 스토옵으로 살림.')
add('ANCNT2.DAT',90,'{CID}\n「멍청아!」','시드가 즉각 내뱉는 거친 욕설의 현재 문구 유지. 원문의 작은 ッ를 새 감탄사로 덧붙이지 않음.')
add('ANCNT2.DAT',91,'{VINCENT}\n「멈춰라!」','빈센트의 절제된 명령형 현재 표현 유지. 바레트와 같은 일본어 핵심 동사지만 인물별 어조와 느낌표 개수는 구별.')
add('ANCNT2.DAT',92,'{CLOUD}\n「큭……나한테 무슨 짓을 시키려는 거야」','자신의 의지와 몸의 행동 사이를 가로막는 클라우드의 저항. させる気의 강제를 무슨 짓을 시키려는 거야로 자연스럽게 옮기고 원문에 없는 물음표를 추가하지 않음. 신음 뒤의 공백 없는 끊김 유지.')
add('ANCNT3.DAT',94,'{CLOUD}\n「……{AERITH}」','이름 앞 침묵과 짧은 호명 유지.')
add('ANCNT3.DAT',95,'{CLOUD}\n「……거짓말이지?」','사실을 받아들이지 못해 되묻는 현재 말과 침묵 유지. 새로 부정 설명이나 단정적인 죽음 해설을 붙이지 않음.')
add('ANCNT3.DAT',96,'세피로스\n「신경 쓸 필요는 없다.\n 머지않아 이 아가씨도 별을 순환하는\n 에너지가 될 테지」{NEW}\n「내가 딴 데 들를 일은 이미 끝났다.\n 이제는 북쪽을 향할 뿐.\n 설원 너머에서 기다리는『약속의 땅』」','세피로스는 죽음을 별의 에너지 순환으로 축소하며 일행의 슬픔을 일축한다. 에너지가 되는 대상은 이 아가씨이고 별을 순환하는은 에너지의 수식이므로 현행의 아가씨가 별을 맴돌아라는 호응을 바로잡음. 寄り道는 남은 경유지 목록을 정리했다는 뜻이 아니라 본행에서 벗어나 들른 일을 대수롭지 않게 끝내는 말. 北を目指す/雪原の向こう는 LOST2/144의 북쪽을 향함/설원 너머와 어휘를 맞춤. 될 테지는 단호한 예고이며 가능성만 남긴다는 의도로 쓰지 않음.',['LOST2/144 인용은 북쪽을 향한다/설원 너머. 원문에서 のみ는 인용 범위 밖이므로 본문은 향할 뿐, 인용은 향한다로 필요한 한국어 어형만 다름.','娘는 뒤97 및 잠의 숲167·168과 같은 아가씨 계열. 실제 나이나 세피로스와의 사적 관계를 추가하지 않음.'])
add('ANCNT3.DAT',97,'세피로스\n「나는 그곳에서 새로운 존재로서\n 별과 하나가 될 것이다.\n 그때는 그 아가씨도…」','一体化를 별과 하나가 됨으로 읽어 신전에서 내세운 자기 확대의 주장과 연결. 마지막 그 아가씨도는 끝맺지 않은 말이므로 내 일부가 된다는 목적어나 행위를 대사에 완성하지 않음.')
add('ANCNT3.DAT',98,'{CLOUD}\n「……닥쳐」','세피로스의 설명을 낮게 끊는 현재 말과 선행 침묵 유지.')
add('ANCNT3.DAT',99,'{CLOUD}\n「자연의 순환도\n 네 터무니없는 계획도 알 게 뭐야」','サイクル는 자연의 순환. 섭리라는 규범적 질서로 넓히지 않는다. 関係ない는 친구의 상실 앞에서 추상적인 해명을 거부하는 절규여서 흥미가 없다는 시그니처로 평준화하지 않고 알 게 뭐야로 살림. 두 も의 병렬은 도/도로 유지. 원문에 없는 물음표는 넣지 않음.')
add('ANCNT3.DAT',100,'{CLOUD}\n「{AERITH}가 없어져 버려」{NEW}\n「{AERITH}는, 이제 말을 하지 않아\n 이제……웃지도 않아\n 울지도 않아……화내지도 않아……」','いなくなってしまう의 돌이킬 수 없는 부재를 받아들이지 못하는 현재 표현을 유지. 몸이 문자 그대로 소멸한다는 설정으로 설명하지 않음. 네 행위를 더는 볼 수 없다는 ない의 병렬을 능력 부정 못 해로 늘리지 않고 하지 않아/웃지도 않아/울지도 않아/화내지도 않아로 이어감. 같은 부정의 되풀이와 두 번 もう는 의도된 상실의 누적이므로 끝말을 억지로 흩어 놓지 않음.')
add('ANCNT3.DAT',101,'{CLOUD}\n「우리는……어떻게 해야 하지?」','남겨진 우리를 주제로 던지는 질문. 다음102와 같은 どうしたらいい?의 의도적 되풀이를 같은 어떻게 해야 하지?로 연결하고 침묵을 보존.')
add('ANCNT3.DAT',102,'{CLOUD}\n「이 아픔은 어떻게 해야 하지?」','101에서 우리에게 묻던 질문이 지금의 아픔으로 좁혀진다. 같은 원문 どうしたらいい?의 반복을 같은 어미로 유지. 통증을 해결할 실제 방법이나 진단 설명을 보태지 않음.')
add('ANCNT3.DAT',103,'{CLOUD}\n「손끝이 찌릿찌릿해.\n 입안은 바싹 말랐어.\n 눈 안쪽이 뜨거워!」','지금 몸에서 벌어지는 감각을 낯설게 나열하는 클라우드의 짧은 구어. 손끝의 찌릿함/입안의 마름/눈 안쪽의 열감을 모두 유지하고 슬픔·눈물·분노라는 해설로 대신하지 않음. 카라카라의 중복된 바싹바싹을 자연스러운 상태 부사로 옮겼고 세 문장 끝을 해/말랐어/뜨거워로 달리하되 감각의 병렬 호흡과 마지막 느낌표는 유지. 두 CSV에서 이 유명한 세 문장의 직접 대응은 찾지 못함.')
add('ANCNT3.DAT',104,'세피로스\n「무슨 소리를 하는 거지?\n 너에게 감정이라도\n 있다는 말인가?」','とでもいうのか의 믿지 않는 반문을 감정이라도 있다는 말인가로 살림. 말하고 싶은 건가라는 욕구 설명으로 좁히지 않음. 이는 세피로스가 클라우드의 감정을 부정하는 말이지 감정이 없다는 객관 설정이 아님. 두 질문과 세 줄 유지.')
add('ANCNT3.DAT',105,'{CLOUD}\n「당연하지!\n 내가 대체 뭐라는 건데!」','감정이 있다는 반박과 자신의 존재를 낮춰 보는 상대에게 따지는 두 외침. 현행 내가 뭐라 생각하는 거냐의 어색한 호응을 바로잡고 俺がなんだというんだ의 나 자신에 대한 도전을 살림. 상대의 말을 내가 무슨 말을 했다는 질문으로 오해하지 않도록 대체/거라는 건데의 구어를 사용.')
add('ANCNT3.DAT',106,'세피로스\n「크크크……\n 슬퍼하는 척은 그만해라」{NEW}\n「분노에 떠는\n 연기도 필요 없다」','クックックッ는 신전152·154에서 정렬한 같은 웃음 어휘 크크크를 유지. 悲しむふりはやめろ는 Rebirth의 같은 세피로스 시그니처 핵심 문구와 같아 정식 슬퍼하는 척은 그만해라를 참고하되 현대의 추가 호명 클라우드는 넣지 않음. 뒤의 怒りにふるえる演技も必要ない는 현대의 怒るふりもやめろ와 실제 표현이 다르므로 원작의 분노에 떨기/연기/불필요함을 보존.',['Rebirth C3330의 신전 맥락과 C3510의 제단 맥락을 별도로 읽음. 같은 사건의 원시 전체 문장 완전 일치나 통째 이식이라고 주장하지 않음.'])
add('ANCNT3.DAT',107,'세피로스\n「왜냐하면, {CLOUD}.\n 너는……」','なぜなら와 이름 호명 사이 쉼표·마침표, 멈춘 말끝 유지. 다음 제노바108의 왜냐하면으로 이어지는 같은 원작의 반복을 그대로 둠.')
add('ANCNT4.DAT',108,'제노바\n「왜냐하면, 너는……인형이니까」','원문 헤더 ジェノバ를 정식 제노바로 보존. なぜなら의 이유 연결을 한국어 인형이니까로 자연스럽게 끝맺는다. Rebirth おまえは人形だ→넌 인형이니까는 같은 핵심 어휘 참고지만 현대 화자는 세피로스이고 원작에는 なぜなら/쉼과 제노바 헤더가 있어 동일 발화 전체를 복사한 것으로 세지 않음. 두 존재의 실제 의지 관계는 대사에 덧붙이지 않음.')
add('ANCNT4.DAT',110,'{CLOUD}\n「내가……인형?」','되받는 자기 지칭과 인형이라는 낱말을 원문의 미완 질문으로 유지. 실제 정체가 인형이라는 번역자 단정은 하지 않음.')
add('WHITEIN.DAT',5,'잊혀진 도시','ANCNT1/5와 같은 원시 지명·같은 정식 표기 유지.')
expected={(m,i)for m,ids in S.items()for i in ids};assert set(P)==expected and len(P)==37
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
modern=[]
for edition in['Remake','Rebirth']:
 for num,r in enumerate(csv.DictReader((pipeline/'원본자료/리메이크-리버스'/f'{edition}.csv').open(encoding='utf-8-sig',newline='')),2):modern.append({'edition':edition,'csv_row':num,**r})
ids={'$C3510_MAIN_2200_0110_00_vin','$C3510_MAIN_2300_0300_00_red','$ev_sbil0_4010_0020_art_0','$ev_sbil0_1890_0010_hjo_0','$C2520_MAIN_0600_0400_00_tif','$C3330_MAIN_4100_0100_00_sep','$C3330_MAIN_4100_0200_00_sep','$C3510_MAIN_3100_0700_00_sep','$C3510_MAIN_3100_0800_00_sep','$C3510_MAIN_3100_0900_00_sep','$C3510_MAIN_3100_2200_00_cld','$C3510_MAIN_3100_2300_00_sep','$C3510_MAIN_3100_2400_00_sep'}
refs=[{k:r.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for r in modern if r['id']in ids];assert{r['id']for r in refs}==ids and len(refs)==13
refindex={r['id']:r for r in refs};refids={}
for loc in[('ANCNT1.DAT',5),('WHITEIN.DAT',5)]:refids[loc]=['$C3510_MAIN_2200_0110_00_vin','$C3510_MAIN_2300_0300_00_red']
refids['ANCNT2.DAT',86]=['$C2520_MAIN_0600_0400_00_tif'];refids['ANCNT3.DAT',96]=['$ev_sbil0_1890_0010_hjo_0'];refids['ANCNT3.DAT',104]=['$C3330_MAIN_4100_0100_00_sep','$C3510_MAIN_3100_0900_00_sep'];refids['ANCNT3.DAT',106]=['$C3330_MAIN_4100_0200_00_sep','$C3510_MAIN_3100_0700_00_sep','$C3510_MAIN_3100_0800_00_sep'];refids['ANCNT3.DAT',107]=['$C3510_MAIN_3100_2300_00_sep'];refids['ANCNT4.DAT',108]=['$ev_sbil0_4010_0020_art_0','$C3510_MAIN_3100_2300_00_sep','$C3510_MAIN_3100_2400_00_sep']
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));rows=[];stats=Counter();warn=[];var=[];hexonly=[];rawexact=[]
for m,indices in S.items():
 for i in indices:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,reason,checks=copy.deepcopy(P[m,i])
  for key in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[key],ensure_ascii=False,sort_keys=True)for v in by.values()})==1,(m,i,key)
  assert not any(v['unmapped_korean_glyphs']for v in by.values())and not r['ask']
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'control/punctuation/literal')
  for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert jp.count('〜')==ko.count('〜')
  if(m,i)==('ANCNT2.DAT',89):assert jp.count('ー')==ko.count('ー')==2
  if len({v['korean']for v in by.values()})>1:var.append([m,i]);checks.append('현재 한글 디스크 변이와 원시 hex를 모두 보존. 해독 문자열만으로 실제 게임 화면의 오류를 단정하지 않음.')
  elif len({v['patched_hex']for v in by.values()})>1:hexonly.append([m,i])
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warn.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 현행 세 디스크 최소 창 {win}px. 조사·대사 호흡을 자르지 않고 폭 확인 필요.')
  bodies=re.findall('「([^「」]*)」',jp)
  for q in modern:
   if q['jp_text']==jp or q['jp_text']in bodies:rawexact.append({'field':m,'string_id':i,'edition':q['edition'],'id':q['id'],'jp_text':q['jp_text'],'kr_text':q['kr_text'],'whole_record_equal':q['jp_text']==jp})
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[refindex[q]for q in refids.get((m,i),[])],'status':'draft-provisional-place-name'if(m,i)in[('ANCNT2.DAT',4),('ANCNT4.DAT',4)]else'draft','final_wording_held':False,'apply':False})
  stats['keep'if ko==r['korean']else'edit']+=1
assert len(rows)==37 and len(rawexact)==2 and len(var)==6 and hexonly==[]
assert next(r['text']for r in rows if(r['field'],r['string_id'])==('ANCNT3.DAT',101)).split('……')[1].removesuffix('」')==next(r['text']for r in rows if(r['field'],r['string_id'])==('ANCNT3.DAT',102)).split('아픔은 ')[1].removesuffix('」')=='어떻게 해야 하지?'
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in hashes.items())
checks={'selected_rows':37,'selected_maps':5,'stats':dict(stats),'source_full_text_read37':True,'current_all3_full_text_read37':True,'source_JP_hex_refs_all3_equal':True,'current_text_variants':var,'current_same_decoded_hex_variants':hexonly,'current_unmapped_glyphs':0,'source_controls_newlines_pages_names_colors':True,'punctuation_spaces_original_English_numbers_waves_preserved':True,'Yuffie89_original_two_long_marks_preserved':True,'ask_calls':0,'acquisitions':0,'same_question101_102_same_Korean':True,'negative_repetition100_intentional':True,'Cloud99_not_interest_signature':True,'Sephiroth_laugh_matches_temple':True,'Jenova108_original_name_header_preserved':True,'raw_exact_candidates':rawexact,'raw_exact_count':2,'raw_exact_whole_field_count':2,'raw_exact_meaningful_speech_count':0,'same_event_official_full_utterances_copied':0,'official_rows_saved':13,'official_signature_core_106_lexical_reference_only':True,'normalization_as_sole_match_proof':False,'width_warnings':warn,'width_warning_count':len(warn),'width_over_count':sum(z[2]>z[3]for z in warn),'input_source_cache_hashes':hashes,'input_source_cache_hashes_unchanged':True,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
save('suggestions.json',rows);save('checks.json',checks)
region={}
for m,rs in D[0].items():
 valid=[r['string_id']for r in rs if r['original_slot_exists']];selected=S[m];region[m]={'cache_rows':len(rs),'valid_original_slots':len(valid),'source_read_ids':selected,'current_all3_read_ids':selected,'source_unread_valid_ids':sorted(set(valid)-set(selected)),'current_unread_cache_ids':sorted(set(r['string_id']for r in rs)-set(selected))}
scripts=L('forgotten-altar-event-scripts-disc1-161.json');scriptevidence={}
for m,lo,hi in[('ANCNT2.DAT',0x02f0,0x0610),('ANCNT3.DAT',0x0290,0x0465),('ANCNT4.DAT',0x03c0,0x0444)]:
 keep=[]
 for line in scripts[m].splitlines():
  try:at=int(line.split(':')[0],16)
  except ValueError:continue
  if lo<=at<=hi:keep.append(line)
 scriptevidence[m]=keep
related=[{k:q.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for q in modern if q['edition']=='Rebirth'and any(a in q['id']for a in['C3330_MAIN_4100_','C3510_MAIN_3100_'])]
reprise=next(r for r in L('parallel-159-forgotten-paths-suggestions.json')if(r['field'],r['string_id'])==('LOST2.DAT',144))
evidence={'selection':S,'original_and_current_full_text_read':37,'reference_tables_scanned':{'Remake':29868,'Rebirth':22322},'reading_by_map':region,'whole_extracted_region_stored_rows':sum(len(v)for v in D[0].values()),'unread_original_slots':sum(len(v['source_unread_valid_ids'])for v in region.values()),'unread_current_slots':sum(len(v['current_unread_cache_ids'])for v in region.values()),'official_rows':refs,'raw_exact_candidates':rawexact,'normalization_as_sole_match_proof':False,'modern_related_scene_context':related,'comparison_notes':[{'source':'ANCNT3/106','modern_id':'$C3330_MAIN_4100_0200_00_sep','difference':'현대에는 원작의 웃음과 뒤의 연기 문장이 없고 クラウド 호명이 추가됨. C3330의 신전 맥락과 원작의 사망 직후는 다름. 같은 핵심 悲しむふりはやめろ의 공식 어휘는 참고하되 raw 전체 동일/같은 사건 전문 이식이라고 하지 않음.'},{'source':'ANCNT3/106','modern_ids':['$C3510_MAIN_3100_0700_00_sep','$C3510_MAIN_3100_0800_00_sep'],'difference':'현대 제단은 悲しむな/怒るふりもやめろ. 원작은 悲しむふりはやめろ/怒りにふるえる演技も必要ない. 원작의 슬퍼하는 척과 떨고 있는 연기를 순서·행위까지 보존.'},{'source':'ANCNT4/108','modern_id':'$C3510_MAIN_3100_2400_00_sep','difference':'현대 화자 세피로스/원작 표시 제노바. 현대는 おまえは人形だ, 원작에는 なぜなら、 및 중간 침묵. 너는/인형/이유 연결은 참조하되 같은 화자 확정이나 전체 이식 아님.'}],'linked_original_reprise':{'source_field':'ANCNT3.DAT','source_id':96,'source_MES':'0x03df','later_field':'LOST2.DAT','later_id':144,'later_MES':'0x06f0','later_source':reprise['japanese'],'later_proposal':reprise['text'],'shared_words':['북쪽을 향','설원 너머'],'inflection_difference':'원문 のみ는 인용 범위 밖, 한국어 본문 향할 뿐/후속 인용 향한다의 문법적 어형만 다름.'},'script_evidence':scriptevidence,'speaker_assessment':{'ANCNT2_78_91':'getpc와 변수50/09·50/0a 뒤의 파티 인물ID별 MES 분기로 다른 선택 인물의 호명/제지. 모두 한 사람이 연달아 하는 발화가 아님.','ANCNT3_96_107':'명시 세피로스/클라우드 헤더와 cef/cl MES참조를 우선. 감정이 없다는 세피로스의 조롱은 객관 설정으로 확정하지 않음.','ANCNT4_108':'표시명 제노바와 dir/0 MES0x0402를 보존. 실제 의지·음성 주체/세피로스와의 관계는 이것만으로 단정하지 않음.'},'primary_web_sources':[{'title':'FF30주년 이별의 이야기전 공식 소개(2018)','url':'https://member.jp.square-enix.com/article/3307/','direct_fact':'공식 회고전은 원작 에어리스의 비극적인 최후와 남긴 말을 다루는 특별전으로 소개. 특별 독백은 노지마 집필/사카모토 음성의 별도 전시 자료.','limit':'전시 독백을 직접 청취한 것이 아니며 원작 제단의 대사나 죽음의 형이상학을 대체할 근거로 쓰지 않음.'},{'title':'리버스 공식 세피로스 소개','url':'https://www.jp.square-enix.com/ffvii_rebirth/character/sephiroth.html','direct_fact':'별의 지배를 위해 클라우드를 농락하는 현대판 인물로 소개. 별로 돌아갈 뿐이라는 대사도 이미지 alt로 제시.','limit':'원작의 별을 순환하는 에너지와 원문이 다르며 원작 문장에 だけ/귀환을 보태지 않음.'},{'title':'리버스 공식 에어리스 소개','url':'https://www.jp.square-enix.com/ffvii_rebirth/character/aerith.html','direct_fact':'현대판에서 마지막 세트라 생존자이며 별의 목소리를 듣고 이야기할 능력이 있다고 소개.','limit':'원작 각 순간의 지식·의식 상태나 죽음 뒤 자아의 방식까지 확정하지 않음.'}],'input_cache_hashes':hashes,'no_existing_outputs_or_shared_ledgers_modified':True,'only_new_prefix_files_written':True,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
save('evidence.json',evidence)
print('161 drafts',len(rows),dict(stats),'variants',len(var),'hexonly',len(hexonly),'width',len(warn),'over',sum(z[2]>z[3]for z in warn),'exact2mapnames','official13')
for row in warn:print('WIDTH',row)
