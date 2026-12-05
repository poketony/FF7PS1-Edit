
from pathlib import Path
from collections import Counter
import csv, json, re, sys

root = Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
review = root / "Work/Text-Review"
mode, *args = sys.argv[1:]
def rows(path):
    return (json.loads(line) for line in path.open(encoding="utf-8-sig"))
def refs(row):
    return "/".join(
        f"{r['opcode']}@{r['script_offset']}({','.join(f'{s}:{i}' for s,i in r['preceding_entries'][:3])})"
        for r in row['original_references'])
def fld(row):
    text = row["japanese"].replace("\n","↵")
    return f"{row['field']}/{row['string_id']} d{row['discs']} {refs(row)} | {text}"
if mode in {"overview", "fields", "find"}:
    data = rows(review / "field-lines.jsonl")
    if mode == "overview":
        total, active, blanks, disks = Counter(), Counter(), Counter(), Counter()
        disc_maps = {1:set(),2:set(),3:set()}
        for row in data:
            f = row['field']
            total[f] += 1
            disks[tuple(row['discs'])] += 1
            for d in row['discs']: disc_maps[d].add(f)
            if row['original_references']:
                active[f] += 1
                if not row['japanese']: blanks[f] += 1
        s=json.loads((review/"summary.json").read_text(encoding="utf-8"))
        print("disc groups", disks, "maps/disc", {d:len(m) for d,m in disc_maps.items()})
        print("unread", len(s['unread_fields']), [r['field'] for r in s['unread_fields'] if not re.fullmatch(r"WM\d+\.DAT",r['field'])],sum(1 for r in s['unread_fields'] if re.fullmatch(r"WM\d+\.DAT",r['field'])))
        print("blanks",sum(blanks.values()),"maps",len(blanks))
        for f in total:
            if re.search(args[0],f,re.I): print(f,total[f],active[f],blanks[f])
    else:
        pattern=args[0]
        selection=(set(int(x) for x in args[1].split(",")) if len(args)>1 and args[1] != "all" else None)
        for row in data:
            if (mode=="fields" and re.fullmatch(pattern,row["field"],re.I) or mode=="find" and row['original_references'] and re.search(pattern,row["japanese"])) and (selection is None or row["string_id"] in selection):
                print(fld(row))
                if "detail" in args: print(row['japanese_hex'], row['status'],row['patched_display_partial'],row['modern_candidates'][:2],row['original_references'])
elif mode in {"modern", "modernstats"}:
    for kind in ["Remake","Rebirth"]:
        with (root/f"text/Reference/{kind}.csv").open(encoding="utf-8-sig",newline="") as stream:
            data=list(csv.DictReader(stream))
        act=Counter((r['jp_actor'],r['kr_actor']) for r in data if r['jp_actor'])
        print(kind,len(data),"blank ko",sum(not r['kr_text'] for r in data),"files",len({r['file'] for r in data}),"multiset",len(act),"match",Counter(r.get("match_status","") for r in data))
        if mode=="modernstats": print(act.most_common(45))
        else:
            for r in data:
                content="\t".join(r.get(k,"") for k in ("file","id","jp_actor","kr_actor","jp_text","kr_text"))
                if re.search(args[0], content,re.I): print(content.replace("\n","↵"))
elif mode=="scene":
    for row in rows(root/"Work/Scene-Review/scene-lines.jsonl"):
        if re.search(args[0],json.dumps(row,ensure_ascii=False)):
            print(json.dumps(row,ensure_ascii=False)[:1800])

