"""Narrow text-workspace regressions; ROMs/releases remain read-only."""

def main():
    
    from pathlib import Path
    from copy import deepcopy
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    import sys,json,re,contextlib
    root=Path(__file__).resolve().parents[3]
    sys.path.insert(0,str(root/'Pipeline'/'tools'))
    from text import workspace,field_edits,review,kernel,chocobo
    from font import field_runtime
    from common.disc import Disc,image_path
    edited=root/'Pipeline'/'편집할 파일'
    def pair(relative):
     path=edited/relative
     if path.parent==edited/'FIELD':
      path=workspace.field_path(path.parent,path.stem)
     return path,workspace.read_view(path),workspace.read_view(workspace.metadata_path(path))
    def rejected(action):
     try: action()
     except ValueError: return True
     raise AssertionError('invalid edit was accepted')
    results={}
    p,view,meta=pair('FIELD/NIVGATE.DAT.json')
    target=next(key for key,info in meta['rows'].items() if info['seed']['string_id']==3)
    changed=deepcopy(view)
    changed[target]['번역문']=re.sub('[가-힣]',lambda m:'나' if m.group()=='가' else '가',changed[target]['번역문'],count=1)
    compiled=workspace.compile_view(changed,meta,p.name)
    with patch.object(field_edits,'read_manifest',return_value=compiled): plan=field_edits.load_manifest(p)
    with workspace.Sources(root) as sources:
     jp,ko,_,_,reading,lookup,_=sources.disc(1)
     actual_font=field_edits.with_japanese_capitals(sources.font,jp.file('INIT','WINDOW.BIN')[1])
     data,_=field_edits.add_field(1,'NIVGATE.DAT',jp.file('FIELD','NIVGATE.DAT')[1],ko.file('FIELD','NIVGATE.DAT')[1],actual_font,plan[1]['NIVGATE.DAT'],
                                field_edits.native_codes(ko.file('INIT','WINDOW.BIN')[1],jp.file('INIT','WINDOW.BIN')[1],sources.font))
     layout=review.read_field(data)
     visible=review.render(layout.strings[3],reading|field_runtime.read_field_glyphs(layout.raw,lookup))
     assert visible==changed[target]['번역문']
     results['field_changed_text_encoded']=True
     # Actual mixed Japanese/English kernel source, checked at the workspace adapter.
     jp_chunks=kernel.archive(jp.file('INIT','KERNEL.BIN')[1]);ko_chunks=kernel.archive(ko.file('INIT','KERNEL.BIN')[1])
     found=None
     for table,(block,count) in kernel.TABLES.items():
      if table=='command': continue
      for i,(first,second) in enumerate(zip(kernel.strings(jp_chunks[block].data,count),kernel.strings(ko_chunks[block].data,count),strict=True)):
       ja=kernel.original_text(first);kr=kernel.show(second,reading)
       if (ja and kr and review.JAPANESE.search(ja) and 'HP' in workspace._latin_words(ja)
           and 'HP' in workspace._latin_words(kr) and not workspace.UNMAPPED.search(kr)):
        found={'table':table,'index':i,'discs':[1],'japanese_hex':first.raw.hex(' '),'patched_hex':second.raw.hex(' '),'text':kr}
        break
      if found: break
     assert found is not None
     info=workspace._scalar_info(found,'kernel',sources)
     mixed={'version':1,'kind':'kernel','rows':{'sample':info}}
     user=workspace._view(mixed)
     original=user['sample']['번역문']
     user['sample']['번역문']=original+'가'
     assert workspace.compile_view(user,mixed)[0]['text'].endswith('가')
     user['sample']['번역문']=original.replace('HP','100HP 100MP')
     assert '100HP 100MP' in workspace.compile_view(user,mixed)[0]['text']
     results['mixed_hp_with_digits']=True
     protected=deepcopy(mixed)
     protected['rows']['sample']['editable']=False
     results['protected_row_rejected']=rejected(lambda:workspace.compile_view(user,protected))
     patched=deepcopy(found);patched['text']+=' QUICK'
     inf=workspace._scalar_info(patched,'kernel',sources)
     m={'version':1,'kind':'kernel','rows':{'sample':inf}};v=workspace._view(m)
     v['sample']['번역문']=v['sample']['번역문'].replace('QUICK','SLOW')
     assert 'SLOW' in workspace.compile_view(v,m)[0]['text']
     results['patch_added_english_editable']=True
     # A concurrent user creation must never be overwritten by add_field.
     with TemporaryDirectory(prefix='ff7-text-concurrent-') as folder:
      fake=Path(folder);user_path=fake/'Pipeline'/'편집할 파일'/'FIELD'/'4SBWY_22.DAT.toml'
      class Concurrent:
       written=False
       def __getattr__(self,name): return getattr(sources,name)
       def field(self,number,name):
        if not self.written:
         self.written=True;user_path.parent.mkdir(parents=True);user_path.write_text('user is editing',encoding='utf-8')
        return sources.field(number,name)
      results['concurrent_edit_rejected']=rejected(lambda:workspace.add_field(fake,'4SBWY_22.DAT',Concurrent()))
      assert user_path.read_text(encoding='utf-8')=='user is editing'
    
     # Baseline-only preparation and rejected actor/script mismatches use disposable workspaces.
     with TemporaryDirectory(prefix='ff7-text-baseline-') as folder:
      temporary=Path(folder)
      prepared=workspace.add_field(temporary,'4SBWY_22.DAT',sources)
      prepared_path=temporary/'Pipeline'/'편집할 파일'/'FIELD'/'4SBWY_22.DAT.toml'
      assert prepared['added_rows']>0
      assert workspace.read_manifest(prepared_path)==[]
      assert not field_edits.load_manifest(prepared_path)
      results['baseline_only_preparation_is_noop']=True
     with TemporaryDirectory(prefix='ff7-text-reference-') as folder:
      temporary=Path(folder)
      prepared=workspace.add_field(temporary,'MD1STIN.DAT',sources)
      assert prepared['skipped'].get('different_actor_script_reference')==2
      prepared_path=temporary/'Pipeline'/'편집할 파일'/'FIELD'/'MD1STIN.DAT.toml'
      meta=json.loads(workspace.metadata_path(prepared_path).read_text(encoding='utf-8'))
      assert not any(info['seed']['string_id']==30 and set(info['seed']['discs'])&{2,3}
                     for info in meta['rows'].values())
      results['unconfirmed_actor_script_rows_excluded']=True
     source=sources.field(1,'4SBWY_22.DAT')[0]
     signatures=workspace._reference_keys(source)
     index=next(index for index,value in signatures.items() if value and all(key[2] for key in value))
     signature=signatures[index]
     actor=next(iter(signature))[2][0][0]
     altered=deepcopy(source)
     altered.raw[60+actor*8]^=1
     assert altered.references==source.references
     assert workspace._reference_keys(altered)[index]!=signature
     results['actor_identity_checked_beyond_window_count']=True
    
     # Existing Chocobo prefix/suffix and statistics stay intact.
     cp,cv,cm=pair('MINI/CHOCOBO.BIN.json')
     key=next(key for key,info in cm['rows'].items() if info['seed']['index']==0)
     desired=deepcopy(cv);first,_=desired[key]['번역문'].split('｜');desired[key]['번역문']=first+'｜ 바'
     compiled=workspace.compile_view(desired,cm,cp.name)
     with patch.object(chocobo,'read_manifest',return_value=compiled): cplan=chocobo.load_manifest(cp)
     base=chocobo.overlay(ko.file(*chocobo.ASSET)[1]);reference=chocobo.overlay(jp.file(*chocobo.ASSET)[1])
     out=bytearray(base);chocobo.edit_racers(out,reference,sources.disc(1)[3],cplan)
     _,start,count,stride,length=chocobo.RACERS
     assert out[start+length:start+stride]==base[start+length:start+stride]
     assert chocobo.render(out[start:start+length],reading)==(first+' 바').strip()
     results['chocobo_parts_and_stats_preserved']=True
     bad=deepcopy(cv);bad[key]['번역문']=bad[key]['번역문'].replace('｜','')
     results['chocobo_boundary_rejected']=rejected(lambda:workspace.compile_view(bad,cm,cp.name))
    for rel,index,bad_token in [('FIELD/4SBWY_3.DAT.json',33,('{CLOUD}','{BARRET}')),('FIELD/4SBWY_6.DAT.json',3,('{PURPLE}','{BLUE}')),('FIELD/CHRIN_2.DAT.json',12,('{WAIT 30}','{WAIT 31}'))]:
     path,v,m=pair(rel);key=next(k for k,info in m['rows'].items() if info['seed']['string_id']==index)
     if bad_token[0] not in v[key]['번역문']: raise AssertionError((rel,bad_token))
     b=deepcopy(v);b[key]['번역문']=b[key]['번역문'].replace(*bad_token)
     rejected(lambda:workspace.compile_view(b,m,path.name))
    results['name_color_wait_tags_rejected']=True
    path,v,m=pair('FIELD/4SBWY_3.DAT.json');key=next(k for k,info in m['rows'].items() if info['seed']['string_id']==33)
    b=deepcopy(v);b[key]['번역문']+=' PART2'
    edits=workspace.compile_view(b,m,path.name)
    assert any(' PART2' in run for entry in edits for run in entry.get('rewrite_runs',()))
    field_edits.group_manifest(edits)
    results['field_alphanumeric_label']=True
    b=deepcopy(v);b[key]['일본어']+='x'
    results['japanese_source_rejected']=rejected(lambda:workspace.compile_view(b,m,path.name))
    b=deepcopy(v);b[key+'new']=b.pop(key)
    results['source_id_rejected']=rejected(lambda:workspace.compile_view(b,m,path.name))
    with TemporaryDirectory(prefix='ff7-legacy-empty-') as folder:
     path=Path(folder)/'empty.json';path.write_text('[]',encoding='utf-8')
     results['empty_legacy_rejected']=rejected(lambda:field_edits.load_manifest(path))
    print(json.dumps({'checks':results,'mixed_source':{key:found[key] for key in ['table','index']}}))
    

if __name__ == "__main__":
    main()
