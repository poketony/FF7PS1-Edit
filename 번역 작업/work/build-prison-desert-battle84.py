from pathlib import Path
from collections import defaultdict,Counter
import json,re,sys
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline");sys.path.insert(0,str(p/"tools"))
from common.disc import Disc,image_path
from common import scene_data
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene
w=Path("work");data=[json.loads(l)for l in(w/"prison-desert-battle-84/scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
groups=defaultdict(list)
for r in data:groups[tuple(r[k]for k in ['scene','kind','slot','actor','script'])].append(r)
choices=json.loads((w/'prison-desert-battle-decisions-84.json').read_text(encoding='utf-8'));font=read_glyph_source(dialogue_source(p))
with image_path(p.parent/'OriginalROM-JP',2).open('rb')as j,image_path(p.parent/'OriginalROM',2).open('rb')as k:
 codes,_=scene.battle_codes(Disc(k).file('INIT','WINDOW.BIN')[1],Disc(j).file('INIT','WINDOW.BIN')[1],font)
exports=[];held=[];cap=[];counts=Counter();by_entity=defaultdict(list)
provisional={'サポテンダー','トゥーサイド','バンディット','デスクロー','アースクエイク','サンドストーム','ニードルガン','Sマイン','モロトフカクテル'}
for key,rs in groups.items():
 for f in ['japanese','korean','japanese_hex','patched_hex','entity_id','formations','status']:assert all(r[f]==rs[0][f]for r in rs),(key,f)
 r=dict(rs[0]);r['discs']=sorted({d for q in rs for d in q['discs']});assert r['discs']==[1,2,3]
 r.update(apply=False,same_selected_source_current_all3=True,current_basis_disc=2)
 if r['status']=='debug_text':
  r.update(text='',review_status='held_developer_diagnostic_name',reason='開発用のこの字を見たらレポート文字列を含む。原文・現行・バイトを保全し本文翻訳への適用を保留。対応攻撃の不使用や非表示を名前だけで断定しない。');held.append(r);continue
 assert r['status']=='editable'or(r['status']=='protected_latin'and r['japanese']=='Sマイン'),(key,r['status'])
 ko,note=choices[r['japanese']]
 assert re.findall(r'[A-Za-z]+',r['japanese'])==re.findall(r'[A-Za-z]+',ko),(key,'Latin')
 assert re.findall(r'\{[^}]+\}',r['japanese'])==re.findall(r'\{[^}]+\}',ko)
 punct=lambda t:re.findall(r'[「」!?()…]',t)
 assert punct(r['japanese'])==punct(ko),(key,'punctuation')
 item={'scene':r['scene'],'kind':r['kind'],'slot':r['slot']}
 try:
  n=len(scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(key)))
  item['encoded_bytes']=n
  if r['kind']in ['enemy','ability']:assert n<32,(key,n)
 except ValueError as e:item['error']=str(e)
 cap.append(item)
 r.update(text=ko,reason=note,review_status='draft_needs_official_term_confirmation'if r['japanese']in provisional else'draft',new_coverage=True,checks=[])
 if'error'in item:r['checks'].append(item['error']);r['review_status']='draft_needs_glyph_mapping_and_term_confirmation'if r['japanese']in provisional else'draft_needs_glyph_mapping'
 exports.append(r);counts['edit'if ko!=r['korean']else'keep']+=1;counts[r['kind']]+=1
 by_entity[r['kind'],r['entity_id']].append(r)
for key,rs in by_entity.items():
 if key[0]in ['enemy','ability']:assert len({r['japanese_hex']for r in rs})==len({r['text']for r in rs})==1,key
assert len(groups)==36 and len(exports)==33 and len(held)==3
assert counts['enemy']==8 and counts['ability']==24 and counts['enemy_message']==1
proof=[]
for d in [1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as h:s=scene_data.archive(Disc(h).file('BATTLE','SCENE.BIN')[1])[2][131]
 scripts,_=scene_data.script_bank(s[0xe80:0x1e80],3);a=next(a for a in scripts if(2,3)in a.entries)
 assert a.start==0x26f and a.body[0x284][0]==0x93
 proof.append({'disc':d,'scene':131,'actor':2,'enemy_id':111,'script_slot':3,'script_start':'0x026f','message_offset_in_enemy_AI_bank':'0x0284','message_bytes':a.body[0x284].hex(' ').upper(),'instructions':{f'0x{at:04x}':b.hex(' ').upper()for at,b in a.body.items()}})
checks={'selected_locations':36,'reviewed_locations':33,'held_developer_names':3,'new_locations':33,'raw_variant_rows':len(data),'kinds':{k:counts[k]for k in ['enemy','ability','enemy_message']},'stats':{k:counts[k]for k in ['edit','keep']},'source_current_hex_formations_all3_identical':True,'same_entity_names_consistent':True,'english_variables_punctuation_preserved':True,'mixed_S_mine_reviewed':True,'name_capacity':cap,'native_glyph_errors':[x for x in cap if'error'in x],'provisional_term_rows':sum(r['japanese']in provisional for r in exports),'official_raw_rows_read':26,'defeat_AI_utterance_all3':proof,'technical_sources':['https://ff7-mods.github.io/ff7-flat-wiki/FF7/Battle/Battle_Scenes.html','https://ff7-mods.github.io/ff7-flat-wiki/FF7/Battle/Battle_Scenes/Battle_Script'],'formations':[256,*range(516,525),527],'new_battle_total_after_publish':598,'field_unique_unchanged':5680,'no_build_or_runtime':True}
for name,obj in [('prison-desert-battle-proposals-84.json',exports),('prison-desert-battle-held-84.json',held),('prison-desert-battle-checks-84.json',checks)]:
 (w/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('REVIEWED',len(exports),dict(counts),'HELD',len(held),'PROVISIONAL',checks['provisional_term_rows'],'GLYPH_ERRORS',checks['native_glyph_errors'])
for r in exports:print(r['scene'],r['kind'],r['slot'],r['japanese'],'=>',r['text'],r['review_status'])
