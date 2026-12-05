from pathlib import Path
import json
w=Path('work');pre='parallel-182-memory-return-';maps=['WHITE1.DAT','WHITE2.DAT','WHITEBG3.DAT'];out={}
for d in[1,2,3]:
 t=json.loads((w/(pre+f'topology-disc{d}.json')).read_text(encoding='utf-8-sig'));out[str(d)]={}
 for m in maps:
  r=t[m];out[str(d)][m]={'original_field_sha256':r['original_field_sha256'],'current_field_sha256':r['current_field_sha256'],'full_FIELD_bytes_identical':r['original_field_sha256']==r['current_field_sha256'],'original_event_sha256':r['original_event_sha256'],'original_string_count':r['original_string_count'],'current_string_count':r['current_string_count']}
r={'checked_maps':maps,'discs':out,'method':'각 디스크의 동일 FIELD 파일 전체를 읽은 전용 추출 topology의 original/current SHA-256을 직접 비교. 글리프 해독문 유사성으로 판정하지 않음.','current_basis_recommendation':'D1이 일본어 원본과 전체 바이트 동일하고 D2/3는 다를 경우, 한글 대조용 표의 current_basis_disc는2가 읽기 좋음. 세 장의 원문/현행/hex/window는 모두 보존. 기존 초안 text와 기준값은 이 별도 확인에서 수정하지 않음.','no_ROM_or_patch_write':True}
(w/(pre+'field-byte-equality.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(out,ensure_ascii=False,indent=2))
