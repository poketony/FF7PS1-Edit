from pathlib import Path
work=Path("work")
out=Path("outputs")
field_changes={
"그 솔저가 왜↵ 우리 아발란치를 돕는 거야?":"그 솔저가 왜↵ 우리 아발란치를 돕는데?",
"아직 이름을 못 들었네.↵ 이름이 뭐야?":"아직 네 이름을 못 들었네.↵ 좀 알려 줘",
"마황로 앞 다리에서 모여!":"마황로 앞 다리로 모여!",
"누르면 빨리 달릴 수 있다.":"누르면 빨리 달릴 수 있어.",
"미안한데, 관심 없다":"미안한데, 관심 없어",
"위아래로 오르내려":"위아래로 오르내리면 돼",
"나? 난 지켜볼 거야.↵ 네가 수상한 짓을↵ 못 하게 말이지":"나? 난 망을 볼 거야.↵ 네가 수상한 짓을↵ 못 하게 말이지",
"돈 얘긴 무사히↵ 아지트에 돌아가서 해":"돈 얘기라면 무사히↵ 아지트에 돌아가서 해"
}
battle_changes={
"「뭔진 몰라도 위험하겠는데」":"「뭔지는 몰라도 위험하겠는데」",
"「꼬리를 든 동안은 지켜볼까……」":"「꼬리를 들고 있는 동안은 지켜볼까……」",
}
def revise(path,substitutions):
    old=path.read_text(encoding="utf-8-sig")
    for a,b in substitutions.items():
        assert old.count(a)==1,(path,a,old.count(a))
        old=old.replace(a,b)
    path.write_text(old,encoding="utf-8")
draft=out/"02-1번-마황로-번역-초안.md"
revise(draft,field_changes|battle_changes)
revise(work/"02-review.md",field_changes|battle_changes)
revise(work/"field-draft.txt",field_changes)
revise(work/"battle-draft.txt",battle_changes)
verifier=work/"verify_outputs.py"
revise(verifier,{"돈 얘긴 무사히":"돈 얘기라면 무사히"})
revise(work/"events-batch-01.txt",{"아, 이거?↵ 마음에 들어?":"아, 이 꽃 말이구나.↵ 마음에 들어?","보수에서 깎을 거다":"보수에서 깎을 테니까!"})

def replace_plans(path,patches):
    t=path.read_text(encoding="utf-8-sig")
    result=[]
    done=set()
    for line in t.splitlines():
        if line.startswith("["):
            field=line[1:-1]
        elif line.strip():
            sid,ko,evidence=line.split("|",2)
            key=field,int(sid)
            if key in patches:
                updated,addition=patches[key]
                line=f"{sid}|{updated}|{evidence} {addition}"
                done.add(key)
        result.append(line)
    assert done==patches.keys(),(path,patches.keys()-done)
    path.write_text("\n".join(result)+"\n",encoding="utf-8")

patch04={
    ("TIN_1",12):("{CLOUD}↵「알아…… 누가 좋아서↵ 슬럼에 살겠어」{NEW}↵「다들 이 열차와 똑같아.↵ 깔려 있는 레일 위를 벗어날 순 없어」","첫 문장은 반문으로, 레일의 비유는 단정으로 맺는다."),
    ("TIN_1",14):("제시↵「저기, {CLOUD}.↵ 같이 볼래?」{NEW}↵「미드가르 열차 노선도야.↵ 둘이 보면 더 재밌겠지?↵ 내가 설명해 줄게」","화면을 소개하다가 상대를 끌어들이는 말로 넘어간다."),
    ("ROOTMAP",8):("{CLOUD}↵「알겠어……」{NEW}↵「꽤 잘↵ 아는군」","설명을 이해한 반응과 제시를 평하는 말끝을 구분한다."),
}
patch05={
    ("MDS7PB_1",77):("제시↵「아♥차♥차♥……↵ 나, 왠지 가슴이 두근대」{NEW}↵「왜 그럴까…?」","느낌부터 말하고 다음 창에서 혼잣말로 원인을 묻는다."),
    ("MDS7PB_1",79):("웨지↵「{CLOUD} 씨, 좀 도와주세요.↵ 저, 겁이 나서요」","웨지의 해요체 안에서 부탁과 이유의 말끝을 살린다."),
    ("MDS7PB_1",86):("{TIFA}↵「귀여운 소꿉친구 부탁도↵ 안 들어주고 가 버리다니!」","앞 문장의 ‘가 버리다’를 짓궂게 되풀이하되 말끝은 바꾼다."),
    ("MDS7PB_1",94):("{TIFA}↵「그래도 어릴 때 꿈은 이뤘지?↵ 솔저가 됐잖아」","첫 행은 확인, 둘째 행은 티파가 그리 여기는 근거다."),
    ("MDS7PB_2",36):("「{CLOUD} 씨……↵ 사실은 친구가 필요하죠?」{NEW}↵「제 말이 맞아요?」↵    농담하지 마↵    역시 관심 없어","웨지는 해요체를 유지하면서 상대에게 다시 확인한다."),
}
replace_plans(work/"events-batch-02.txt",patch04)
replace_plans(work/"events-batch-03.txt",patch05)

