"""Extract the native 8px byte/physical-tile map using real MIPS SDK routines.

Unicode readings cover all 256 logical inputs; UI-only physical texture cells
are classified separately. Original/current grammar differences and display
aliases are explicit. Source analysis reads assets without modifying them.
"""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from

from common.disc import Disc, PatchedDisc, image_path
from font import small_latin
from text import command_font, kernel
from text.ff7tools.ff7text import normalCharsJP

BASE, GP = 0x80000000, 0x80062B94
BUFFER, SOURCE, OT = 0x80090000, 0x80094000, 0x80098000
STOP, STACK = 0x801F0000, 0x801FE000
# Read from the actual Korean atlas, not the unrelated large-font codebook.
PREFIX_CODES = {"레": 0xDC, "벨": 0xA4, "다": 0x79, "음": 0x92,
                " ": 0x3F, "까": 0x5D, "지": 0x9B, ":": 0xD5}


# Original Korean command strings are one-byte small-font text, not the large
# table's byte values. These exact words were checked against the atlas/context.
COMMAND_WORDS = ("잔여", "전투", "마법", "소환", "아이템", "훔치다", "간파하다",
                 "돈던지기", "던지기", "변화", "일격", "조종하다", "흉내내기", "적의기술",
                 "전체:", "", "", "강탈", "전환", "방어", "리미트 ", "W마법", "W소환",
                 "W아이템", "전체베기", "연속베기", "일섬", "마구베기", "", "", "", "")
COMMAND_HEX = ("6D7F", "95AD", "5A77", "84DB", "EB6CD9", "D79E79", "1508A579",
               "BE759B71", "759B71", "BCAC", "90CA", "C4CCA579", "866F6F71", "65FC71EF",
               "95BDD5", "", "", "BAB9", "95DB", "8349", "887E663F", "675A77", "6784DB",
               "67EB6CD9", "95BDD871", "CB74D871", "90CD", "5A22D871", "", "", "", "")
STAT_WORDS = {"E3": "힘", "E9A3": "민첩", "BDE0": "체력", "5AE0": "마력",
              "98CF": "정신", "8F": "운", "E8CAE0": "공격력", "5EEE69": "명중률",
              "8349E0": "방어력", "D276A1": "회피율", "5A77E8CAE0": "마법공격력",
              "5A778349E0": "마법방어력", "5A77D276A1": "마법회피율"}
# (asset, getter call, battle row, native draw call). Native addresses, not US.
KERNEL_SMALL_CALLS = (("ROOT", 0x8002289C, 43, 0x800228B0),
                      ("ROOT", 0x800228C0, 44, 0x800228D4),
                      ("FORMMENU.MNU", 0x801D082C, 44, 0x801D0840),
                      ("STATMENU.MNU", 0x801D1164, 44, 0x801D1178),
                      ("EQIPMENU.MNU", 0x801D268C, 45, 0x801D26A0))
KERNEL_LARGE_ROWS = (9, 10, 11, 16, 19, 20, 21, 22, 24, 25, 26, 27, 28, 29, 40, 41)


# Additional physical tiles read directly from the original 8px atlas. These
# labels are separate from the supplied 12px TBL; no nearest-glyph guess is used.
MANUAL_SMALL_PHYSICAL = {
    0x3D: "과", 0x3E: "메", 0x42: "드", 0x43: "비", 0x47: "티", 0x4A: "카",
    0x4C: "독", 0x4E: "크", 0x4F: "고", 0x50: "빈", 0x52: "케", 0x54: "서",
    0x58: "스", 0x59: "면", 0x5B: "석", 0x5F: "노", 0x63: "도", 0x68: "우",
    0x6E: "에", 0x7B: "보", 0x7C: "류", 0x82: "성", 0x89: "분", 0x8A: "코",
    0x8E: "로", 0x93: "한", 0x94: "윈", 0x96: "난", 0x9C: "쪽", 0x9F: "자",
    0xA7: "바", 0xA8: "라", 0xA9: "유", 0xAA: "네", 0xAB: "터", 0xAF: "가",
    0xB0: "시", 0xB1: "필", 0xBB: "수", 0xC2: "란", 0xC5: "묵", 0xC7: "암",
    0xD1: "호", 0xDA: "누", 0xDD: "감", 0xDE: "동", 0xDF: "효", 0xE2: "흡",
    0xE5: "짐", 0xE7: "개", 0xEC: "추", 0xED: "키", 0xF1: "거", 0xF5: "량",
    0xF6: "선", 0xF7: "인", 0xF8: "산", 0xF9: "후", 0xFA: "금", 0xFB: "액",
    0xFD: "매", 0xFE: "판", 0xFF: "!",
    0x41: "클", 0x45: "렛", 0x46: "헤", 0x51: "센", 0x5C: "길", 0x78: "실",
    0x7D: "플", 0x97: "장", 0xA0: "쵸", 0xA2: "출", 0xBF: "슬", 0xC0: "픔",
    0xC1: "혼", 0xC6: "톱", 0xC8: "흑", 0xC9: "침", 0xE4: "없", 0xF4: "현",
}
# CE's exact Unicode name is not determined by its single pixel; this is a
# representative reading, with the supplied table's spelling retained as alias.
PRESENTATION_ALIASES = {0xCE: {"reading": "·", "table_alias": "˙", "kind": "dot mark"},
                        0xE6: {"reading": "XIII", "kind": "one-cell Roman numeral 13"}}
UNCERTAIN_SMALL_PHYSICAL = {}
# Exact 64-pixel (foreground + shadow) equality against the copied reference,
# not a style-based inference. These replace the earlier manual readings.
REFERENCE_PIXEL_CORRECTIONS = {
    0x4C: ("두", "독"),
    0x7C: ("뉴", "류"),
    0x7D: ("흘", "플"),
    0x94: ("원", "윈"),
    0x96: ("단", "난"),
    0x9F: ("작", "자"),
    0xB1: ("못", "필"),
    0xDE: ("둠", "동"),
    0xE5: ("림", "짐"),
    0xF7: ("업", "인"),
    0xF9: ("츄", "후"),
    0xFB: ("썩", "액"),
}



CONTEXT_PIXEL_CORRECTIONS = {
    0x41: {"previous_manual_reading": "글", "reading": "클",
           "source": "NAMEMENU.MNU default Cloud; the name is also used by the original 8px save preview",
           "source_offset": 0x8E34, "source_bytes": "41A86802", "source_text": "클라우드",
           "pixel_evidence": "upper consonant has an extra horizontal stroke (ㅋ), above ㅡ and final ㄹ"},
    0xE2: {"previous_manual_reading": "휴", "reading": "흡",
           "source": "STATMENU.MNU absorption; MGICMENU.MNU MP/HP absorption use the same E2 BB",
           "source_offset": 0x16A8, "source_bytes": "E2BB", "source_text": "흡수",
           "pixel_evidence": "complete foreground differs by one pixel from reference 흡; Japanese 吸収 disambiguates the equally close 숍"},
    0xE7: {"previous_manual_reading": "기", "reading": "개",
           "source": "SHOPMENU.MNU learned count (おぼえたかず)",
           "source_offset": 0x6054, "source_bytes": "718C933FE7BB3F3F3FD43537", "source_text": "기억한 개수   /24",
           "pixel_evidence": "complete foreground differs by one pixel from reference 개, versus 17 pixels from 기"},
}


def small_reading():
    """Confirmed decode-only Unicode map; does not modify the saved-name map."""
    result = {}
    def word(raw, text):
        if len(raw) != len(text):
            raise ValueError("small-font word evidence has different cell counts")
        for value, character in zip(raw, text, strict=True):
            key = bytes((value,))
            if key in result and result[key] != character:
                raise ValueError("two small-font word sources disagree")
            result[key] = character
    for raw, text in zip(COMMAND_HEX, COMMAND_WORDS, strict=True):
        word(bytes.fromhex(raw), text)
    for raw, text in STAT_WORDS.items():
        word(bytes.fromhex(raw), text)
    word(bytes.fromhex("DCA43F"), "레벨 ")
    word(bytes.fromhex("79923FDCA45D9BD53F3F3F"), "다음 레벨까지:   ")
    word(bytes.fromhex("9060"), "일반")
    word(bytes.fromhex("A654"), "커서")
    word(bytes.fromhex("718C"), "기억")
    word(bytes.fromhex("EA64"), "사용")
    word(bytes.fromhex("6C6A"), "이름")
    word(bytes.fromhex("ECAF3F49728847"), "추가 어빌리티")
    for code, text in command_font.READING.items():
        if code != b"\x44":
            word(code, text)
    for text in ("무기:", "방어구:", "악세사리:", "정리", "퀵", "전체해제", "버리다"):
        raw = {"무기:": "8071D5", "방어구:": "834962D5", "악세사리:": "8B6BEA88D5",
               "정리": "9888", "퀵": "F0", "전체해제": "95BDD656", "버리다": "408879"}[text]
        word(bytes.fromhex(raw), text)
    for value in range(256):
        slot = value + 0x40 if value < 0x29 else value + 0x17 if value < 0x33 else value
        if slot in MANUAL_SMALL_PHYSICAL:
            word(bytes((value,)), MANUAL_SMALL_PHYSICAL[slot])
    for value, info in PRESENTATION_ALIASES.items():
        result[bytes((value,))] = info["reading"]
    for character in small_latin.KO_CODES | small_latin.ESSENTIAL_SYMBOLS:
        result[small_latin.encode_latin(character)] = character
    # The original physical44 is blank. The existing fight-glyph patch makes
    # these three aliases 싸 in the current atlas; the versioned report records it.
    for value in (0x04, 0x2D, 0x44):
        result[bytes((value,))] = " "
    result[b"\x81"] = "무"  # Bitmap-exact duplicate of physical80.
    result[b"\xD0"] = "-"   # Bitmap-exact duplicate of physicalE1.
    physical = {}
    for code, character in result.items():
        if len(code) == 1:
            value = code[0]
            slot = value + 0x40 if value < 0x29 else value + 0x17 if value < 0x33 else value
            if slot in physical and physical[slot] != character:
                raise ValueError("small logical aliases disagree about their physical tile")
            physical[slot] = character
    for value in range(256):
        slot = value + 0x40 if value < 0x29 else value + 0x17 if value < 0x33 else value
        result[bytes((value,))] = physical[slot]
    return result


def decode_small(raw, strict=False, current=False):
    reading, result, offset = small_reading(), [], 0
    while offset < len(raw):
        if raw[offset] == 255:
            break
        width = 2 if current and raw[offset:offset + 2] == small_latin.J_ESCAPE else 1
        code = raw[offset:offset + width]
        if code not in reading and strict:
            raise ValueError(f"unassigned small-font input {code.hex().upper()}")
        text = reading.get(code, f"<{code.hex().upper()}>")
        if current and code in (b"\x04", b"\x2D", b"\x44"):
            text = "싸"
        result.append(text)
        offset += width
    return "".join(result)


def source_inventory(project):
    """Audit confirmed text spans only; never search arbitrary binary bytes."""
    from text import field_edits, menu_catalog, menu_ui, translation_tables
    from font.psx_pages import dialogue_source, read_glyph_source

    reading, corpus, proofs = small_reading(), [], []
    with image_path(project / "OriginalROM", 1).open("rb") as stream, image_path(project / "OriginalROM-JP", 1).open("rb") as jp:
        disc, japanese = Disc(stream), Disc(jp)
        chunks = kernel.archive(disc.file("INIT", "KERNEL.BIN")[1])
        block, count = kernel.TABLES["command"]
        commands = kernel.strings(chunks[block].data, count, small=True)
        for index, (entry, text, raw) in enumerate(zip(commands, COMMAND_WORDS, COMMAND_HEX, strict=True)):
            if entry.raw != bytes.fromhex(raw) or decode_small(entry.raw, True) != text:
                raise AssertionError(f"original command {index}: the source word changed")
            corpus.append({"source": f"KERNEL.command[{index}]", "raw": entry.raw.hex().upper(), "text": text})
        for asset in dict.fromkeys(slot.asset for slot in menu_catalog.SLOTS):
            raw = disc.file(None, "SLPS_010.57")[1] if asset == "ROOT" else disc.file("MENU", asset)[1]
            for slot in menu_catalog.slots(asset):
                if slot.font not in ("small", "keep"):
                    continue
                data = raw[slot.source_offset:slot.source_offset + slot.source_size].split(b"\xFF")[0]
                if slot.font == "keep":
                    try:
                        same = data == small_latin.encode_latin(slot.japanese)
                    except ValueError:
                        same = False
                    if not same:
                        proofs.append({"source": f"{asset}:{slot.source_offset:04X}",
                                       "japanese": slot.japanese, "raw": data.hex().upper(),
                                       "classification": "keep flag does not establish small codec"})
                        continue
                corpus.append({"source": f"{asset}:{slot.source_offset:04X}", "raw": data.hex().upper(),
                               "text": decode_small(data), "japanese": slot.japanese})
        for (directory, asset), labels in menu_ui.label_entries(1, project / "Pipeline" / "편집할 파일").items():
            raw = disc.file(directory, asset)[1]
            for label in labels:
                if not label.small_hex:
                    continue
                data = raw[label.offset:label.offset + label.size].split(b"\xFF")[0]
                corpus.append({"source": f"{asset}:{label.offset:04X}", "raw": data.hex().upper(),
                               "text": decode_small(data), "declared_original_korean": label.current})
        block, count = kernel.TABLES["battle"]
        battle = kernel.strings(chunks[block].data, count)
        for asset, offset, expected, text in (
                ("CNFGMENU.MNU", 0x1C58, "9060", "일반"),
                ("CNFGMENU.MNU", 0x1AB4, "A654", "커서"),
                ("CNFGMENU.MNU", 0x1CAC, "718C", "기억"),
                ("ITEMMENU.MNU", 0x3ED8, "EA64", "사용"),
                ("ITEMMENU.MNU", 0x3F18, "6C6A", "이름"),
                ("MGICMENU.MNU", 0x290C, "ECAF3F49728847", "추가 어빌리티"),
                ("SHOPMENU.MNU", 0x6024, "97433FDF3D", "장비 효과"),
                ("SHOPMENU.MNU", 0x61E4, "5C3F4BC3", "길 UP"),
                ("SHOPMENU.MNU", 0x6428, "9743933FBBF5", "장비한 수량"),
                ("SHOPMENU.MNU", 0x6214, "A08A7B3FA2F4A1", "쵸코보 출현율"),
                ("MGICMENU.MNU", 0x29C0, "E492", "없음"),
                ("ROOT", 0x39988, "BFC0", "슬픔")):
            data = disc.file(None, "SLPS_010.57")[1] if asset == "ROOT" else disc.file("MENU", asset)[1]
            data = data[offset:offset + 34].split(b"\xFF")[0]
            if data.rstrip(b"\x3F") != bytes.fromhex(expected) or decode_small(data).rstrip() != text:
                raise AssertionError(f"{asset}:{offset:04X}: small word evidence changed")
            corpus.append({"source": f"{asset}:{offset:04X}", "raw": data.hex().upper(),
                           "text": decode_small(data), "proof": "original byte span, atlas, source-word context"})
        for index in (43, 44, 45):
            data = battle[index].raw
            corpus.append({"source": f"KERNEL.battle[{index}]", "raw": data.hex().upper(),
                           "text": decode_small(data, True)})
        # These are semantic confirmations from original text spans plus their
        # actual foreground strokes, not exact-64-pixel reference matches.
        context_proofs = {}
        for code, info in CONTEXT_PIXEL_CORRECTIONS.items():
            asset = info["source"].split()[0].rstrip(";")
            data = disc.file("MENU", asset)[1]
            raw = data[info["source_offset"]:info["source_offset"] + 34].split(b"\xFF")[0]
            if raw.rstrip(b"\x3F") != bytes.fromhex(info["source_bytes"]) or decode_small(raw).rstrip() != info["source_text"]:
                raise AssertionError(f"{asset}: semantic small-font proof changed")
            context_proofs[f"{code:02X}"] = dict(info)
        # Read the unchanged large font only to compare this source's supplied TBL.
        font = read_glyph_source(dialogue_source(project / "Pipeline"))
        large = field_edits.native_codes(disc.file(*small_latin.ASSET)[1], japanese.file(*small_latin.ASSET)[1], font)[1]
        table = translation_tables.read_table(project / "Pipeline" / "원본자료" / "한글패치-인코딩" / "ff7K(PS).tbl")
        groups = {"matched": [], "different": [], "unmatched": []}
        for code, value in table.entries.items():
            if len(value) != 1 or not "가" <= value <= "힣":
                continue
            actual = large.get(code)
            key = "matched" if actual == value else "different" if actual else "unmatched"
            groups[key].append({"code": code.hex().upper(), "table": value, "actual": actual,
                                "line": table.lines[code]})
    alias_uses = [{"source": row["source"], "bytes": [f"{code:02X}" for code in (4, 0x2D, 0x44)
                    if code in bytes.fromhex(row["raw"])]}
                  for row in corpus if any(code in bytes.fromhex(row["raw"]) for code in (4, 0x2D, 0x44))]
    j_escape_uses = [
        {"source": row["source"], "byte_offsets": [offset for offset in range(len(data) - 1)
                                                 if data[offset:offset + 2] == small_latin.J_ESCAPE]}
        for row in corpus for data in (bytes.fromhex(row["raw"]),) if small_latin.J_ESCAPE in data]
    unknown = sorted({code for row in corpus for code in bytes.fromhex(row["raw"])
                      if bytes((code,)) not in reading})
    small_calls = [{"asset": asset, "getter": f"{getter:08X}", "table": "battle", "index": index,
                    "draw": f"{draw:08X}", "codec": "8px"}
                   for asset, getter, index, draw in KERNEL_SMALL_CALLS]
    return {"decode_only": True, "name_charset_modified": False,
            "confirmed_unicode_inputs": {code.hex().upper(): text for code, text in reading.items()},
            "context_pixel_corrections": context_proofs,
            "total_manual_reading_corrections": len(REFERENCE_PIXEL_CORRECTIONS) + len(CONTEXT_PIXEL_CORRECTIONS),
            "reference_pixel_corrections": {f"{code:02X}": {"previous_manual_reading": old, "reading": new}
                                            for code, (old, new) in REFERENCE_PIXEL_CORRECTIONS.items()},
            "reference_pixel_correction_proof": {"file": "Pipeline/원본자료/소형글꼴-참고/font0_korean.png",
                                                "sha256": "56146bb45ad786f1e77795ee7f36f815d3832c1012e5aa8112266696bdb2ce2f",
                                                "cell": [16, 16], "crop": [0, 4, 8, 8],
                                                "comparison": "all 64 indexed pixels, including shadow"},
            "manual_physical_labels": {f"{code:02X}": text for code, text in MANUAL_SMALL_PHYSICAL.items()},
            "presentation_aliases": {f"{code:02X}": info for code, info in PRESENTATION_ALIASES.items()},
            "confirmed_hangul_syllables": len({text for text in reading.values() if len(text) == 1 and "가" <= text <= "힣"}),
            "used_small_strings": corpus, "small_string_count": len(corpus),
            "unknown_used_small_bytes": [f"{code:02X}" for code in unknown],
            "fight_tile_44_alias_inputs": ["04", "2D", "44"], "fight_alias_uses_in_confirmed_corpus": alias_uses,
            "j_escape_reservation": {"bytes": "F1 F1", "original_reading": "거거", "current_reading": "J",
                                     "source_spans_checked": len(corpus),
                                     "collision_count": sum(len(row["byte_offsets"]) for row in j_escape_uses),
                                     "collisions": j_escape_uses,
                                     "scope": "the same confirmed source corpus as the fight-tile alias check"},
            "coverage_limit": "confirmed command32 + source small menu labels + byte-exact source-word proofs + native battle43/44/45; dynamic/debug/unresolved calls are not a whole-game absence proof",
            "byte_version_differences": {"original": "04/2D/44 blank; F1 F1 is two 거 cells",
                                         "current": "04/2D/44 fight-glyph 싸; F1 F1 is one J cell",
                                         "api": "decode_small defaults to original; current=True selects current extension",
                                         "all_two_byte_sequences_preserved": False,
                                         "reservation_scope": "F1 F1 deliberately changes meaning; zero corpus collisions is not whole-game or all-pairs preservation"},
            "keep_rows_requiring_consumer_context": proofs,
            "kernel_codec_inventory": {"command": {"all_rows": list(range(32)), "codec": "8px", "getter_enum": 5,
                                                    "draw_examples": ["801D2E9C", "801D1304", "800DD7C0", "800DD7EC", "800E3364", "800E33C4", "800E3DDC"]},
                                       "battle": {"small_consumers": small_calls, "large_rows_observed": list(KERNEL_LARGE_ROWS),
                                                  "remaining_rows": "not individually proven by this inventory"},
                                       "other_tables": "variable-index 12px consumers exist; no claim that every row was reached"},
            "large_table_comparison": {"source": table.summary(), "matched_count": len(groups["matched"]),
                                       "different": groups["different"], "unmatched": groups["unmatched"],
                                       "manual_verified_unmatched_reading": {row["code"]: row["table"] for row in groups["unmatched"]},
                                       "manual_verified_unmatched_provenance": "all 26 compared with enlarged original glyph strokes; 23 h-jamo variants and 3 non-KS syllables 쟛/봣/깄",
                                       "name_v1_map_is_not_rebuilt": True}}


class NativeSmall:
    """Run the original SDK, including AddPrim's real register side effects."""
    def __init__(self, executable):
        from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
        from unicorn import mips_const

        self.reg = mips_const
        self.cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        self.cpu.mem_map(0, 0x200000)
        load, size = unpack_from("<II", executable, 0x18)
        self.cpu.mem_write(load - BASE, executable[0x800:0x800 + size])
        at = 0x800 + 0x80011140 - load
        if executable[at:at + 8] != pack("<II", 0x3C1C8006, 0x279C2B94):
            raise ValueError("the native GP bootstrap changed")

    def draw(self, value, *, single=False, reset=True, limit=255, color=7, x=100, y=120):
        cpu, reg = self.cpu, self.reg
        if reset:
            cpu.mem_write(BUFFER - BASE, bytes(0x4000))
            cpu.mem_write(OT - BASE, pack("<I", 0xFFFFFF))
            cpu.mem_write(0x80062DA4 - BASE, pack("<I", BUFFER))
        cpu.mem_write(GP + 0x2C0 - BASE, pack("<I", OT))
        cpu.mem_write(GP + 0xB8 - BASE, bytes((limit,)))
        if isinstance(value, bytes):
            cpu.mem_write(SOURCE - BASE, value + bytes(512))
            value = SOURCE
        preserved = tuple(getattr(reg, "UC_MIPS_REG_" + name) for name in
                          ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP"))
        canaries = {register: 0x13570000 + index for index, register in enumerate(preserved)}
        for register, setting in canaries.items():
            cpu.reg_write(register, setting)
        for name, setting in (("A0", x), ("A1", y), ("A2", value), ("A3", color),
                              ("GP", GP), ("SP", STACK), ("RA", STOP)):
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name), setting & 0xFFFFFFFF)
        cpu.emu_start(small_latin.SINGLE_LETTER if single else small_latin.STRING_DRAW,
                      STOP, count=1_000_000)
        if (cpu.reg_read(reg.UC_MIPS_REG_PC) != STOP or
                cpu.reg_read(reg.UC_MIPS_REG_SP) != STACK or
                cpu.reg_read(reg.UC_MIPS_REG_GP) != GP or
                any(cpu.reg_read(register) != setting for register, setting in canaries.items())):
            raise AssertionError("the small renderer changed its preserved ABI")
        end = unpack_from("<I", cpu.mem_read(0x80062DA4 - BASE, 4))[0]
        if not BUFFER <= end <= BUFFER + 0x4000 or (end - BUFFER) % 16:
            raise AssertionError("small-font sprite allocation escaped its test buffer")
        return bytes(cpu.mem_read(BUFFER - BASE, end - BUFFER)), bytes(cpu.mem_read(OT - BASE, 4))


def sprite_tiles(packets, y=120):
    result = []
    for start in range(0, len(packets), 16):
        packet = packets[start:start + 16]
        u, v = packet[12:14]
        if not 128 <= u < 256 or not 128 <= v < 256 or (u | v) & 7:
            raise AssertionError("the sprite UV is outside the 8px physical atlas")
        result.append({"physical_tile": f"{(v - 128) // 8 * 16 + (u - 128) // 8:02X}",
                       "uv": [u, v], "relative_y": unpack_from("<h", packet, 10)[0] - y})
    return result


def _assets(project, number):
    result = {}
    for key, folder in (("korean", "OriginalROM"), ("japanese", "OriginalROM-JP"),
                        ("current", "OriginalROM")):
        with image_path(project / folder, number).open("rb") as stream:
            disc = (PatchedDisc(stream, (project / "빌드 결과" /
                    f"FF7-Korean-Revision-Disc{number}.ppf").read_bytes())
                    if key == "current" else Disc(stream))
            result[key] = (disc.file(None, f"SLPS_010.{56 + number}")[1],
                           disc.file(*small_latin.ASSET)[1],
                           disc.file("INIT", "KERNEL.BIN")[1])
    return result


def audit(project):
    project = Path(project)
    book, reports = [], []
    for number in (1, 2, 3):
        assets = _assets(project, number)
        runners = {key: NativeSmall(data[0]) for key, data in assets.items()}
        pixels = {key: small_latin.atlas(data[1])[0] for key, data in assets.items()}
        palettes = {key: small_latin.atlas(data[1])[1] for key, data in assets.items()}
        if palettes["korean"] != palettes["current"]:
            raise AssertionError("the small-font palettes changed")
        mappings = []
        for value in range(256):
            outputs = {key: runner.draw(value, single=True) for key, runner in runners.items()}
            if outputs["korean"] != outputs["japanese"] or outputs["korean"] != outputs["current"]:
                raise AssertionError(f"Disc {number}: small byte {value:02X} changed its native packets/OT")
            mappings.append(sprite_tiles(outputs["korean"][0]))
        sequences = [bytes(range(255)) + b"\xFF", b"\x00\x29\x32\x33\xB4\x00\xFF",
                     small_latin.encode_latin("TIME 99:99:99") + b"\xFF",
                     small_latin.encode_latin("HP 9999/9999 MP 999/999") + b"\xFF",
                     bytes((0xE3, 0xBD, 0xE0, 0x5A, 0x77, 0x83, 0x49, 0xE9, 0xA3, 0x8F, 255)),
                     b"\xF1\xFF", b"\xF1\x00\xFF"]
        source_rows = {}
        block, count = kernel.TABLES["battle"]
        for key, data in assets.items():
            entries = kernel.strings(kernel.archive(data[2])[block].data, count)
            source_rows[key] = {str(index): entries[index].raw.hex(" ").upper() for index in (43, 44)}
        for row in source_rows["korean"].values():
            sequences.append(bytes.fromhex(row) + b"\xFF")
        for raw in sequences:
            outputs = {key: runner.draw(raw) for key, runner in runners.items()}
            if outputs["korean"] != outputs["japanese"] or outputs["korean"] != outputs["current"]:
                raise AssertionError(f"Disc {number}: a native small-font string changed")
            following = {key: runner.draw(small_latin.encode_latin("NEXT 123") + b"\xFF", reset=False)
                         for key, runner in runners.items()}
            if following["korean"] != following["current"]:
                raise AssertionError(f"Disc {number}: consecutive draw state changed")
        sentinel = sprite_tiles(runners["current"].draw(small_latin.J_SENTINEL, single=True)[0])
        escaped = sprite_tiles(runners["current"].draw(small_latin.J_ESCAPE + b"\xFF")[0])
        if sentinel != escaped or [row["physical_tile"] for row in sentinel] != ["2D"]:
            raise AssertionError("the dedicated J escape did not select exactly physical 2D")
        if (small_latin.tile(pixels["korean"], 0x81) != small_latin.tile(pixels["korean"], 0x80)
                or small_latin.tile(pixels["korean"], 0xD0) != small_latin.tile(pixels["korean"], 0xE1)
                or any(small_latin.tile(pixels["korean"], 0x44))):
            raise AssertionError("the original bitmap-exact aliases or blank fight tile changed")
        changed = [f"{slot:02X}" for slot in range(256) if
                   small_latin.tile(pixels["korean"], slot) != small_latin.tile(pixels["current"], slot)]
        reports.append({"disc": number, "native_single_inputs_equal": 256,
                        "native_string_sequences_equal": len(sequences),
                        "consecutive_draw_sequences_equal": len(sequences),
                        "sdk_stubs": 0, "preserved_abi": True,
                        "changed_physical_tiles_vs_korean": changed,
                        "kernel_source_rows": source_rows})
        if number != 1:
            continue
        known = {code[0]: char for code, char in small_reading().items() if len(code) == 1}
        labels = {}
        for value, character in known.items():
            labels.setdefault(int(mappings[value][-1]["physical_tile"], 16), set()).add(character)
        labels[small_latin.J_TILE] = {"J"}
        if any(small_latin.tile(pixels["current"], 0x44)):
            labels[0x44] = {"싸"}  # Constructed by the existing command_font patch.
        # Duplicate bitmaps are exact aliases, not OCR guesses.
        for slot in range(256):
            if slot not in labels:
                same = [known for known in labels if small_latin.tile(pixels["current"], slot) == small_latin.tile(pixels["current"], known)]
                if same:
                    labels[slot] = set().union(*(labels[known] for known in same))
        for slot in range(256):
            aliases = [{"byte": f"{value:02X}", "part": index, "relative_y": part["relative_y"]}
                       for value, parts in enumerate(mappings) for index, part in enumerate(parts)
                       if int(part["physical_tile"], 16) == slot]
            book.append({"physical_tile": f"{slot:02X}",
                         "uv": [128 + slot % 16 * 8, 128 + slot // 16 * 8],
                         "known_current_labels": sorted(labels.get(slot, ())),
                         "uncertain_candidate_only": UNCERTAIN_SMALL_PHYSICAL.get(slot),
                         "classification": "blank" if not any(small_latin.tile(pixels["current"], slot)) else "verified glyph" if slot in labels else "other UI texture; not addressed by this font renderer" if slot < 0x33 else "unassigned bitmap",
                         "current_blank": not any(small_latin.tile(pixels["current"], slot)),
                         "bitmap_sha256": {key: sha256(small_latin.tile(bitmap, slot)).hexdigest()
                                           for key, bitmap in pixels.items()},
                         "single_byte_input_aliases": aliases,
                         "j_escape_only": slot == small_latin.J_TILE})
        input_book = [{"original_unicode": small_reading()[bytes((value,))],
                       "known_current_labels": sorted(labels.get(int(parts[-1]["physical_tile"], 16), ())),
                       "uncertain_candidate_only": UNCERTAIN_SMALL_PHYSICAL.get(int(parts[-1]["physical_tile"], 16)),
                       "original_blank": all(not any(small_latin.tile(pixels["korean"], int(part["physical_tile"], 16))) for part in parts),
                       "byte": f"{value:02X}", "japanese_reference_character": normalCharsJP[value] if value < len(normalCharsJP) else None,
                       "sprites": parts, "ff_terminates_strings": value == 255}
                      for value, parts in enumerate(mappings)]
    return {"scope": "native 8px mapping; no gameplay/device/save writes", "native_gp": f"{GP:08X}",
            "mapping": ["00..28: physical31 above + physical40..68 below",
                        "29..32: physical32 above + physical40..49 below",
                        "33..FF: physical same index; FF terminates strings",
                        "F1 F1: current string decoder consumes one cell and selects physical2D"],
            "known_small_prefix_codes": {character: f"{value:02X}" for character, value in PREFIX_CODES.items()},
            "gil_small_bytes": small_latin.encode_latin("GIL").hex(" ").upper(),
            "kernel_43_original_small_text": "레벨 ",
            "kernel_44_original_small_text": "다음 레벨까지:   ",
            "notes": ["Physical2D and input2D are different: input2D composites32+44.",
                      "Physical44 is shared by inputs04,2D,44; the existing fight-glyph patch changes all three.",
                      "All 256 logical inputs have readings; UI-only physical cells and presentation aliases are classified separately.",
                      "KERNEL43/44 use the small codec; large-font byte decoding is not their source text."],
            "discs": reports, "physical_tiles": book, "input_bytes": input_book,
            "unicode_and_source_inventory": source_inventory(project)}


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--out", type=Path)
    arguments = parser.parse_args()
    result = audit(arguments.project)
    data = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if arguments.out:
        arguments.out.write_text(data, encoding="utf-8")
        print(arguments.out)
    else:
        print(data, end="")
