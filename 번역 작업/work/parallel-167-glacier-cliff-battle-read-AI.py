from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import json,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,image_path
from common import scene_data
from text import scene
w=Path('work');scope=json.loads((w/'parallel-167-glacier-cliff-battle-source-evidence.json').read_text('utf-8'));forms=scope['selected_formations'];numbers=sorted({f//4 for f in forms});archives=[]
for d in [1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as h:archives.append(scene_data.archive(Disc(h).file('BATTLE','SCENE.BIN')[1])[2])
proof={'selected_formations':forms,'source_scenes_all3_equal':True,'scenes':{},'technical_references':['https://wiki.ffrtt.ru/index.php/FF7/Battle/Battle_Scenes','https://wiki.ffrtt.ru/index.php/FF7/Battle/Battle_Scenes/Battle_Script'],'source_read_only':True,'runtime_checked':False}
for n in numbers:
 raw=archives[0][n];assert raw==archives[1][n]==archives[2][n]
 enemies,abilities=scene.formation_members(raw,[f for f in forms if f//4==n]);ids=unpack_from('<3H',raw);names=scene.lines(raw)
 info={'original_sha256':sha256(raw).hexdigest(),'selected_enemy_ids':sorted(enemies),'selected_actor_indices':[i for i,v in enumerate(ids)if v in enemies],'enemy_records':[],'scripts':[],'formation_scripts':[]}
 for actor,eid in enumerate(ids):
  if eid not in enemies:continue
  at=0x298+actor*0xb8;stored=[v for v in unpack_from('<16H',raw,at+0x48)if v!=65535];manip=[v for v in unpack_from('<3H',raw,at+0x94)if v!=65535]
  info['enemy_records'].append({'actor':actor,'entity_id':eid,'stored_attack_ids':stored,'manipulate_berserk_attack_ids':manip,'manipulate_table_bytes':raw[at+0x94:at+0x9a].hex(' ').upper()})
 for kind,start,end,count,key in [('enemy',0xe80,0x1e80,3,'scripts'),('formation',0xc80,0xe80,4,'formation_scripts')]:
  scripts,_=scene_data.script_bank(raw[start:end],count)
  for sc in scripts:
   entries=[e for e in sc.entries if (e[0]in info['selected_actor_indices']if kind=='enemy'else n*4+e[0]in forms)]
   if not entries:continue
   body=list(sc.body.items());calls=[]
   for j,(at,code)in enumerate(body):
    if code[0]!=0x92:continue
    before=body[max(0,j-7):j];short=before[-2:];immediate=None
    if len(short)==2 and all(b[0]in [0x60,0x61,0x62]for _,b in short):immediate={'mode':int.from_bytes(short[0][1][1:],'little'),'value':int.from_bytes(short[1][1][1:],'little')}
    calls.append({'at':f'0x{at:04x}','offset_in_scene':f'0x{start+at:04x}','previous_instructions':{f'0x{q:04x}':b.hex(' ').upper()for q,b in before},'immediate_last_two_pushes':immediate})
   item={'entries':entries,'start_in_bank':f'0x{sc.start:04x}','instructions':{f'0x{q:04x}':b.hex(' ').upper()for q,b in body},'calls_92':calls,'message_93_count':sum(b[0]==0x93 for _,b in body)};info[key].append(item)
 proof['scenes'][str(n)]=info
(w/'parallel-167-glacier-cliff-battle-AI-evidence.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

for n,info in proof['scenes'].items():
 print('장면',n,'적목록',info['enemy_records'])
 for key in ['scripts','formation_scripts']:
  for sc in info[key]:
   if sc['calls_92']or sc['message_93_count']:
    print(key,sc['entries'],'92호출',len(sc['calls_92']),'93메시지',sc['message_93_count'],'값',sorted({(c['immediate_last_two_pushes']['mode'],c['immediate_last_two_pushes']['value'])for c in sc['calls_92']if c['immediate_last_two_pushes']is not None}),'비즉시',sum(c['immediate_last_two_pushes']is None for c in sc['calls_92']))
