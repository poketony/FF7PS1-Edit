"""Verified Japanese menu strings, Korean UI terms and guarded draw plans."""

from dataclasses import dataclass, replace
from hashlib import sha256
import csv
import json
from pathlib import Path
import re
from struct import pack, pack_into, unpack_from
from unicodedata import normalize

from font.psx_test import Program
from text.ff7tools.ff7text import decodeKernel


SMALL_DRAW = 0x80027300
LARGE_DRAW = 0x80026EF0

COIN_CAPTION = "ぜになげご"
COIN_PROMPT, COIN_UNIT, COIN_REMAINING, COIN_POOL_END = 0x538C0, 0x538D0, 0x538D4, 0x538DC
COIN_CAPTION_CALL = 0x447E8

FORM_START, FORM_START_TARGET, FORM_LIMIT = 0x1CFC, 0x1EB4, 0x1E96
ARENA_PROMPT, ARENA_LUCKY, ARENA_RECOVERY, ARENA_END = 0x53A24, 0x53C0B, 0x53C1C, 0x53C2D

# Reuse the existing 36-byte pool: sadness8, learned12, born16.
# The two notice pointers move four bytes; the following pointer table stays put.
ROOT_NOTICE_START, ROOT_NOTICE_END = 0x39988, 0x399AC
ROOT_NOTICE_LAYOUT = {
    0x39988: (0x39988, 8),
    0x39994: (0x39990, 12),
    0x399A0: (0x3999C, 16),
}
ROOT_NOTICE_POINTERS = (
    (0x80021E70, 0x80049194, 0x80049190),
    (0x80021DD0, 0x800491A0, 0x8004919C),
)


def mixed_draw_program(address, current_small_draw):
    """Known large-coded effect captions render at8px; native8 data stays native."""
    p = Program()
    p.constant(2, 0x801D8574)
    p.reg(0x23, 2, 6, 2)
    p.imm(0x0B, 3, 2, 0xB0)
    p.branch(3, 0, "effect", equal=False)
    p.imm(9, 2, 2, 0x23A0)  # Reuse the EQIP-relative offset for SHOP.
    p.imm(0x0B, 3, 2, 0xB0)
    p.branch(3, 0, "native")
    p.label("effect")
    p.imm(0x0E, 3, 2, 0x10)  # GIL UP is already encoded for native8.
    p.branch(3, 0, "native")
    p.emit(0x08000000 | (current_small_draw >> 2 & 0x03FFFFFF), 0)
    p.label("native")
    p.emit(0x08000000 | (SMALL_DRAW >> 2 & 0x03FFFFFF), 0)
    return p.binary(address)


def custom_button_draw_program(address, current_small_draw):
    """Every custom-button label, including PAUSE, now has an editable row."""
    p = Program()
    p.emit(0x08000000 | (current_small_draw >> 2 & 0x03FFFFFF), 0)
    return p.binary(address)


@dataclass(frozen=True)
class Slot:
    asset: str
    source_offset: int
    source_size: int
    offset: int
    size: int
    japanese: str
    korean: str
    font: str
    pixels: int


def canonical(text):
    return " ".join(normalize("NFKC", text).split())


def _slot(row):
    asset, at, size = row["asset"], row["offset"], row["size"]
    source_at, source_size = at, size
    pixels, font = 352, "large"
    japanese = row["jp"]
    if asset == "ROOT":
        pixels = 72 if 0x39880 <= at <= 0x398EC else 168
        if source_at in ROOT_NOTICE_LAYOUT:
            at, size = ROOT_NOTICE_LAYOUT[source_at]
        if japanese == "LEVEL UP":
            font = "keep"
        if japanese == "ギル":
            font = "small"
    elif asset == "CNFGMENU.MNU":
        index = (at - 0x1A60) // 28
        pixels = 125 if index < 9 else 100
        if 9 <= index <= 14 or 43 <= index <= 47:
            pixels = 60
        if index >= 48:
            pixels = 344
        if japanese in ("RED", "GREEN", "BLUE"):
            font = "keep"  # The original RGB UI reads only the first native8 byte.
    elif asset == "ITEMMENU.MNU":
        pixels = 56
        if at in (0x3ED8, 0x3EE0, 0x3EE8):
            at, size, pixels = {0x3ED8: (0x3ED8, 4, 56), 0x3EE0: (0x3EDC, 4, 56),
                                0x3EE8: (0x3EE0, 16, 210)}[at]
    elif asset == "STATMENU.MNU":
        pixels = 104
        if 0x16D0 <= at <= 0x1748:
            font, pixels = "small", 80
        if 0x1752 <= at <= 0x1766:
            pixels = 72
    elif asset in ("EQIPMENU.MNU", "SHOPMENU.MNU"):
        pixels = 112
        if asset == "EQIPMENU.MNU" and 0x81D0 <= at <= 0x81EC:
            pixels = 72
        if asset == "SHOPMENU.MNU" and at < 0x6000:
            pixels = 216
        if (asset == "EQIPMENU.MNU" and 0x84D4 <= at <= 0x8564
                or asset == "SHOPMENU.MNU" and 0x6134 <= at <= 0x61C4):
            # Eight possible rows at 11px spacing; a 12px font would overflow.
            font, pixels = "small", 64
        if (asset == "EQIPMENU.MNU" and at in (0x8484, 0x8494, 0x84A4, 0x84B4, 0x8554, 0x8564)
                or asset == "SHOPMENU.MNU" and at in (0x60E4, 0x60F4, 0x6104, 0x6114, 0x61B4, 0x61C4)):
            pixels = 94  # x18..112, before the right-hand equipment panel.
        if japanese in ("ギル", "ギルUP"):
            font = "small"
        if asset == "SHOPMENU.MNU" and 0x63F8 <= at <= 0x6488:
            pixels = 168
    elif asset == "MGICMENU.MNU":
        pixels = 180
    elif asset == "LIMTMENU.MNU":
        pixels = 48 if at <= 0x21E2 else 352
    elif asset == "FORMMENU.MNU":
        pixels = 72 if at >= 0x1E69 else 320
    elif asset == "NAMEMENU.MNU":
        pixels = 80
    elif asset == "SAVEMENU.MNU":
        if not re.search("[ぁ-ヶ一-龯]", japanese):
            font = "keep"  # Original English/numeric labels retain their original codec.
        pixels = 52 if at == 0x13690 else 352
        if at == 0x13690:
            font = "small"
    return Slot(asset, source_at, source_size, at, size, japanese, row["ko"], font, pixels)


# These offsets were read from the Japanese International ROM, not guessed from
# arbitrary byte sequences. Human editing views expose only Japanese/Korean.
SLOTS = tuple(_slot(row) for row in json.loads(r'''[
    {"asset": "ROOT", "offset": 235648, "size": 12, "jp": "アイテム", "ko": "아이템"},
    {"asset": "ROOT", "offset": 235660, "size": 12, "jp": "まほう", "ko": "마법"},
    {"asset": "ROOT", "offset": 235672, "size": 12, "jp": "マテリア", "ko": "마테리아"},
    {"asset": "ROOT", "offset": 235684, "size": 12, "jp": "そうび", "ko": "장비"},
    {"asset": "ROOT", "offset": 235696, "size": 12, "jp": "ステータス", "ko": "스테이터스"},
    {"asset": "ROOT", "offset": 235708, "size": 12, "jp": "たいけい", "ko": "대열"},
    {"asset": "ROOT", "offset": 235720, "size": 12, "jp": "リミット", "ko": "리미트기"},
    {"asset": "ROOT", "offset": 235732, "size": 12, "jp": "コンフィグ", "ko": "설정"},
    {"asset": "ROOT", "offset": 235744, "size": 12, "jp": "PHS", "ko": "PHS"},
    {"asset": "ROOT", "offset": 235756, "size": 12, "jp": "セーブ", "ko": "저장"},
    {"asset": "ROOT", "offset": 235816, "size": 12, "jp": "じかん", "ko": "시간"},
    {"asset": "ROOT", "offset": 235828, "size": 12, "jp": "ギル", "ko": "길"},
    {"asset": "ROOT", "offset": 235840, "size": 12, "jp": "つぎのレベルまであと", "ko": "다음 레벨까지"},
    {"asset": "ROOT", "offset": 235852, "size": 12, "jp": "リミットレベル", "ko": "리미트 레벨"},
    {"asset": "ROOT", "offset": 235864, "size": 12, "jp": "チュートリアル", "ko": "튜토리얼"},
    {"asset": "ROOT", "offset": 235888, "size": 12, "jp": "LEVEL UP", "ko": "LEVEL UP"},
    {"asset": "ROOT", "offset": 235900, "size": 12, "jp": "いかり", "ko": "분노"},
    {"asset": "ROOT", "offset": 235912, "size": 12, "jp": "かなしい", "ko": "슬픔"},
    {"asset": "ROOT", "offset": 235924, "size": 12, "jp": "をあみだした。", "ko": " 습득했다!"},
    {"asset": "ROOT", "offset": 235936, "size": 12, "jp": "がうまれた。", "ko": " 탄생했다!"},
    {"asset": "CNFGMENU.MNU", "offset": 6752, "size": 28, "jp": "ウィンドウカラー", "ko": "창 색상"},
    {"asset": "CNFGMENU.MNU", "offset": 6780, "size": 28, "jp": "サウンド", "ko": "사운드"},
    {"asset": "CNFGMENU.MNU", "offset": 6808, "size": 28, "jp": "コントローラ", "ko": "컨트롤러"},
    {"asset": "CNFGMENU.MNU", "offset": 6836, "size": 28, "jp": "カーソル", "ko": "커서"},
    {"asset": "CNFGMENU.MNU", "offset": 6864, "size": 28, "jp": "ATB", "ko": "ATB"},
    {"asset": "CNFGMENU.MNU", "offset": 6948, "size": 28, "jp": "フィールドメッセージ", "ko": "필드 메시지"},
    {"asset": "CNFGMENU.MNU", "offset": 6976, "size": 28, "jp": "カメラアングル", "ko": "카메라 앵글"},
    {"asset": "CNFGMENU.MNU", "offset": 7004, "size": 28, "jp": "けってい", "ko": "결정"},
    {"asset": "CNFGMENU.MNU", "offset": 7032, "size": 28, "jp": "キャンセル", "ko": "취소"},
    {"asset": "CNFGMENU.MNU", "offset": 7060, "size": 28, "jp": "メニュー", "ko": "메뉴"},
    {"asset": "CNFGMENU.MNU", "offset": 7088, "size": 28, "jp": "ウィンドウOFF", "ko": "창 OFF"},
    {"asset": "CNFGMENU.MNU", "offset": 7116, "size": 28, "jp": "ポーズ", "ko": "일시 정지"},
    {"asset": "CNFGMENU.MNU", "offset": 7172, "size": 28, "jp": "モノラル", "ko": "모노"},
    {"asset": "CNFGMENU.MNU", "offset": 7200, "size": 28, "jp": "ステレオ", "ko": "스테레오"},
    {"asset": "CNFGMENU.MNU", "offset": 7228, "size": 28, "jp": "ワイド", "ko": "와이드"},
    {"asset": "CNFGMENU.MNU", "offset": 7256, "size": 28, "jp": "ノーマル", "ko": "기본"},
    {"asset": "CNFGMENU.MNU", "offset": 7284, "size": 28, "jp": "カスタム", "ko": "사용자 지정"},
    {"asset": "CNFGMENU.MNU", "offset": 7312, "size": 28, "jp": "しょき", "ko": "초기 위치"},
    {"asset": "CNFGMENU.MNU", "offset": 7340, "size": 28, "jp": "きおく", "ko": "위치 기억"},
    {"asset": "CNFGMENU.MNU", "offset": 7368, "size": 28, "jp": "アクティブ", "ko": "액티브"},
    {"asset": "CNFGMENU.MNU", "offset": 7396, "size": 28, "jp": "おすすめ", "ko": "추천"},
    {"asset": "CNFGMENU.MNU", "offset": 7424, "size": 28, "jp": "ウェイト", "ko": "웨이트"},
    {"asset": "CNFGMENU.MNU", "offset": 7452, "size": 28, "jp": "オート", "ko": "자동"},
    {"asset": "CNFGMENU.MNU", "offset": 7480, "size": 28, "jp": "こてい", "ko": "고정"},
    {"asset": "CNFGMENU.MNU", "offset": 7508, "size": 28, "jp": "げきしゃ", "ko": "사진"},
    {"asset": "CNFGMENU.MNU", "offset": 7536, "size": 28, "jp": "おそい", "ko": "느림"},
    {"asset": "CNFGMENU.MNU", "offset": 7564, "size": 28, "jp": "はやい", "ko": "빠름"},
    {"asset": "CNFGMENU.MNU", "offset": 7592, "size": 28, "jp": "RED", "ko": "RED"},
    {"asset": "CNFGMENU.MNU", "offset": 7620, "size": 28, "jp": "GREEN", "ko": "GREEN"},
    {"asset": "CNFGMENU.MNU", "offset": 7648, "size": 28, "jp": "BLUE", "ko": "BLUE"},
    {"asset": "CNFGMENU.MNU", "offset": 7676, "size": 28, "jp": "まほうのならびかた", "ko": "마법 정렬 방식"},
    {"asset": "CNFGMENU.MNU", "offset": 7704, "size": 28, "jp": "かいふく", "ko": "회복"},
    {"asset": "CNFGMENU.MNU", "offset": 7732, "size": 28, "jp": "こうげき", "ko": "공격"},
    {"asset": "CNFGMENU.MNU", "offset": 7760, "size": 28, "jp": "かんせつ", "ko": "보조"},
    {"asset": "CNFGMENU.MNU", "offset": 7788, "size": 28, "jp": "きんだん", "ko": "금단"},
    {"asset": "CNFGMENU.MNU", "offset": 7816, "size": 28, "jp": "NO．", "ko": "NO."},
    {"asset": "CNFGMENU.MNU", "offset": 7844, "size": 28, "jp": "ひだり2", "ko": "L2"},
    {"asset": "CNFGMENU.MNU", "offset": 7872, "size": 28, "jp": "みぎ2", "ko": "R2"},
    {"asset": "CNFGMENU.MNU", "offset": 7900, "size": 28, "jp": "ひだり1", "ko": "L1"},
    {"asset": "CNFGMENU.MNU", "offset": 7928, "size": 28, "jp": "みぎ1", "ko": "R1"},
    {"asset": "CNFGMENU.MNU", "offset": 7956, "size": 28, "jp": "メニュー", "ko": "메뉴"},
    {"asset": "CNFGMENU.MNU", "offset": 7984, "size": 28, "jp": "けってい", "ko": "결정"},
    {"asset": "CNFGMENU.MNU", "offset": 8012, "size": 28, "jp": "キャンセル", "ko": "취소"},
    {"asset": "CNFGMENU.MNU", "offset": 8040, "size": 28, "jp": "EXT", "ko": "EXT"},
    {"asset": "CNFGMENU.MNU", "offset": 8068, "size": 28, "jp": "ヘルプ", "ko": "도움말"},
    {"asset": "CNFGMENU.MNU", "offset": 8096, "size": 28, "jp": "STARTボタンでカスタマイズをはじめる。", "ko": "START 버튼으로 설정합니다."},
    {"asset": "CNFGMENU.MNU", "offset": 8124, "size": 28, "jp": "ほうこうキーの「みぎ」「ひだり」でおわる。", "ko": "방향키 좌우로 종료합니다."},
    {"asset": "ITEMMENU.MNU", "offset": 16088, "size": 8, "jp": "つかう", "ko": "사용"},
    {"asset": "ITEMMENU.MNU", "offset": 16096, "size": 8, "jp": "せいとん", "ko": "정렬"},
    {"asset": "ITEMMENU.MNU", "offset": 16104, "size": 8, "jp": "キーアイテム", "ko": "중요한 물건"},
    {"asset": "ITEMMENU.MNU", "offset": 16112, "size": 8, "jp": "じぶんで", "ko": "직접"},
    {"asset": "ITEMMENU.MNU", "offset": 16120, "size": 8, "jp": "フィールド", "ko": "필드용"},
    {"asset": "ITEMMENU.MNU", "offset": 16136, "size": 8, "jp": "なげる", "ko": "던지기"},
    {"asset": "ITEMMENU.MNU", "offset": 16144, "size": 8, "jp": "しゅるい", "ko": "종류순"},
    {"asset": "ITEMMENU.MNU", "offset": 16152, "size": 8, "jp": "なまえ", "ko": "이름순"},
    {"asset": "ITEMMENU.MNU", "offset": 16160, "size": 8, "jp": "おおい", "ko": "많은 순"},
    {"asset": "ITEMMENU.MNU", "offset": 16168, "size": 8, "jp": "すくない", "ko": "적은 순"},
    {"asset": "STATMENU.MNU", "offset": 5740, "size": 10, "jp": "ぞくせい", "ko": "속성"},
    {"asset": "STATMENU.MNU", "offset": 5750, "size": 10, "jp": "ついか", "ko": "추가"},
    {"asset": "STATMENU.MNU", "offset": 5760, "size": 10, "jp": "こうげき", "ko": "공격"},
    {"asset": "STATMENU.MNU", "offset": 5770, "size": 10, "jp": "ぼうぎょ", "ko": "방어"},
    {"asset": "STATMENU.MNU", "offset": 5780, "size": 10, "jp": "はんげん", "ko": "반감"},
    {"asset": "STATMENU.MNU", "offset": 5790, "size": 10, "jp": "むこう", "ko": "무효"},
    {"asset": "STATMENU.MNU", "offset": 5800, "size": 10, "jp": "きゅうしゅう", "ko": "흡수"},
    {"asset": "STATMENU.MNU", "offset": 5840, "size": 10, "jp": "ちから", "ko": "힘"},
    {"asset": "STATMENU.MNU", "offset": 5850, "size": 10, "jp": "すばやさ", "ko": "민첩"},
    {"asset": "STATMENU.MNU", "offset": 5860, "size": 10, "jp": "たいりょく", "ko": "체력"},
    {"asset": "STATMENU.MNU", "offset": 5870, "size": 10, "jp": "まりょく", "ko": "마력"},
    {"asset": "STATMENU.MNU", "offset": 5880, "size": 10, "jp": "せいしん", "ko": "정신"},
    {"asset": "STATMENU.MNU", "offset": 5890, "size": 10, "jp": "うん", "ko": "운"},
    {"asset": "STATMENU.MNU", "offset": 5900, "size": 10, "jp": "こうげきりょく", "ko": "공격력"},
    {"asset": "STATMENU.MNU", "offset": 5910, "size": 10, "jp": "めいちゅうりつ", "ko": "명중률"},
    {"asset": "STATMENU.MNU", "offset": 5920, "size": 10, "jp": "ぼうぎょりょく", "ko": "방어력"},
    {"asset": "STATMENU.MNU", "offset": 5930, "size": 10, "jp": "かいひりつ", "ko": "회피율"},
    {"asset": "STATMENU.MNU", "offset": 5940, "size": 10, "jp": "まほうこうげき", "ko": "마법 공격력"},
    {"asset": "STATMENU.MNU", "offset": 5950, "size": 10, "jp": "まほうぼうぎょ", "ko": "마법 방어력"},
    {"asset": "STATMENU.MNU", "offset": 5960, "size": 10, "jp": "まほうかいひりつ", "ko": "마법 회피율"},
    {"asset": "STATMENU.MNU", "offset": 5970, "size": 10, "jp": "ぶ き:", "ko": "무기:"},
    {"asset": "STATMENU.MNU", "offset": 5980, "size": 10, "jp": "ぼうぐ:", "ko": "방어구:"},
    {"asset": "STATMENU.MNU", "offset": 5990, "size": 10, "jp": "アクセサリ:", "ko": "액세서리:"},
    {"asset": "STATMENU.MNU", "offset": 6000, "size": 10, "jp": "リミットレベル", "ko": "리미트 레벨"},
    {"asset": "MGICMENU.MNU", "offset": 10448, "size": 20, "jp": "まほう", "ko": "마법"},
    {"asset": "MGICMENU.MNU", "offset": 10468, "size": 20, "jp": "しょうかん", "ko": "소환"},
    {"asset": "MGICMENU.MNU", "offset": 10488, "size": 20, "jp": "てきのわざ", "ko": "적의 기술"},
    {"asset": "MGICMENU.MNU", "offset": 10508, "size": 20, "jp": "ついかアビリティ", "ko": "추가 어빌리티"},
    {"asset": "MGICMENU.MNU", "offset": 10528, "size": 20, "jp": "ぜんたい", "ko": "전체화"},
    {"asset": "MGICMENU.MNU", "offset": 10548, "size": 20, "jp": "みだれ", "ko": "난무"},
    {"asset": "MGICMENU.MNU", "offset": 10568, "size": 20, "jp": "MPきゅうしゅう", "ko": "MP 흡수"},
    {"asset": "MGICMENU.MNU", "offset": 10588, "size": 20, "jp": "HPきゅうしゅう", "ko": "HP 흡수"},
    {"asset": "MGICMENU.MNU", "offset": 10628, "size": 20, "jp": "ついでにぬすむ", "ko": "추가 훔치기"},
    {"asset": "MGICMENU.MNU", "offset": 10648, "size": 20, "jp": "ついかぎり", "ko": "추가 베기"},
    {"asset": "MGICMENU.MNU", "offset": 10668, "size": 20, "jp": "MPターボ", "ko": "MP 터보"},
    {"asset": "MGICMENU.MNU", "offset": 10688, "size": 20, "jp": "なし", "ko": "없음"},
    {"asset": "LIMTMENU.MNU", "offset": 8649, "size": 25, "jp": "セット", "ko": "설정"},
    {"asset": "LIMTMENU.MNU", "offset": 8674, "size": 25, "jp": "チェック", "ko": "확인"},
    {"asset": "LIMTMENU.MNU", "offset": 8699, "size": 25, "jp": "BREAK LEVELをかえると、", "ko": "BREAK LEVEL을 바꾸면"},
    {"asset": "LIMTMENU.MNU", "offset": 8724, "size": 25, "jp": "リミットポイントが0からになります", "ko": "리미트 게이지가 0이 됩니다."},
    {"asset": "LIMTMENU.MNU", "offset": 8749, "size": 25, "jp": "BREAK LEVELをかえますか?", "ko": "BREAK LEVEL을 바꿉니까?"},
    {"asset": "LIMTMENU.MNU", "offset": 8774, "size": 25, "jp": "はい", "ko": "예"},
    {"asset": "LIMTMENU.MNU", "offset": 8799, "size": 25, "jp": "いいえ", "ko": "아니요"},
    {"asset": "SHOPMENU.MNU", "offset": 16600, "size": 20, "jp": "アイテムショップ", "ko": "아이템 상점"},
    {"asset": "SHOPMENU.MNU", "offset": 16620, "size": 20, "jp": "武器屋", "ko": "무기 상점"},
    {"asset": "SHOPMENU.MNU", "offset": 16640, "size": 20, "jp": "アイテム屋", "ko": "아이템 상점"},
    {"asset": "SHOPMENU.MNU", "offset": 16660, "size": 20, "jp": "マテリア屋", "ko": "마테리아 상점"},
    {"asset": "SHOPMENU.MNU", "offset": 16680, "size": 20, "jp": "よろず屋", "ko": "만물상"},
    {"asset": "SHOPMENU.MNU", "offset": 16700, "size": 20, "jp": "やおや", "ko": "채소 가게"},
    {"asset": "SHOPMENU.MNU", "offset": 16720, "size": 20, "jp": "アクセサリー屋", "ko": "액세서리 상점"},
    {"asset": "SHOPMENU.MNU", "offset": 16740, "size": 20, "jp": "どうぐ屋", "ko": "도구 상점"},
    {"asset": "SHOPMENU.MNU", "offset": 16760, "size": 20, "jp": "ホテルショップ", "ko": "호텔 상점"},
    {"asset": "SHOPMENU.MNU", "offset": 16780, "size": 20, "jp": "いらっしゃいませ!", "ko": "어서 오세요!"},
    {"asset": "SHOPMENU.MNU", "offset": 16800, "size": 20, "jp": "なにをかいますか?!", "ko": "무엇을 구매하겠습니까?"},
    {"asset": "SHOPMENU.MNU", "offset": 16820, "size": 20, "jp": "いくつかいますか?!", "ko": "몇 개를 구매하겠습니까?"},
    {"asset": "SHOPMENU.MNU", "offset": 16840, "size": 20, "jp": "なにをうりますか?!", "ko": "무엇을 판매하겠습니까?"},
    {"asset": "SHOPMENU.MNU", "offset": 16860, "size": 20, "jp": "いくつうりますか?!", "ko": "몇 개를 판매하겠습니까?"},
    {"asset": "SHOPMENU.MNU", "offset": 16880, "size": 20, "jp": "まいど どーも!", "ko": "감사합니다!"},
    {"asset": "SHOPMENU.MNU", "offset": 24596, "size": 16, "jp": "アビリティリスト", "ko": "어빌리티 목록"},
    {"asset": "SHOPMENU.MNU", "offset": 24612, "size": 16, "jp": "そうびこうか", "ko": "장비 효과"},
    {"asset": "SHOPMENU.MNU", "offset": 24628, "size": 16, "jp": "チェック", "ko": "확인"},
    {"asset": "SHOPMENU.MNU", "offset": 24644, "size": 16, "jp": "せいとん", "ko": "정렬"},
    {"asset": "SHOPMENU.MNU", "offset": 24660, "size": 16, "jp": "おぼえたかず   /24", "ko": "습득 수 /24"},
    {"asset": "SHOPMENU.MNU", "offset": 24676, "size": 16, "jp": "AP", "ko": "AP"},
    {"asset": "SHOPMENU.MNU", "offset": 24692, "size": 16, "jp": "つぎのレベルまであと", "ko": "다음 레벨까지"},
    {"asset": "SHOPMENU.MNU", "offset": 24708, "size": 16, "jp": "MASTER", "ko": "MASTER"},
    {"asset": "SHOPMENU.MNU", "offset": 24724, "size": 16, "jp": "せいとん", "ko": "정렬"},
    {"asset": "SHOPMENU.MNU", "offset": 24740, "size": 16, "jp": "クイック", "ko": "퀵"},
    {"asset": "SHOPMENU.MNU", "offset": 24756, "size": 16, "jp": "すべてはずす", "ko": "모두 해제"},
    {"asset": "SHOPMENU.MNU", "offset": 24772, "size": 16, "jp": "すてる", "ko": "버리기"},
    {"asset": "SHOPMENU.MNU", "offset": 24804, "size": 16, "jp": "すばやさ   %UP", "ko": "민첩 %UP"},
    {"asset": "SHOPMENU.MNU", "offset": 24820, "size": 16, "jp": "かばう   %UP", "ko": "감싸기 %UP"},
    {"asset": "SHOPMENU.MNU", "offset": 24836, "size": 16, "jp": "まりょく   %UP", "ko": "마력 %UP"},
    {"asset": "SHOPMENU.MNU", "offset": 24852, "size": 16, "jp": "うん   %UP", "ko": "운 %UP"},
    {"asset": "SHOPMENU.MNU", "offset": 24868, "size": 16, "jp": "MASTER", "ko": "MASTER"},
    {"asset": "SHOPMENU.MNU", "offset": 24884, "size": 16, "jp": "ちから", "ko": "힘"},
    {"asset": "SHOPMENU.MNU", "offset": 24900, "size": 16, "jp": "たいりょく", "ko": "체력"},
    {"asset": "SHOPMENU.MNU", "offset": 24916, "size": 16, "jp": "まりょく", "ko": "마력"},
    {"asset": "SHOPMENU.MNU", "offset": 24932, "size": 16, "jp": "まほうぼうぎょ", "ko": "마법 방어력"},
    {"asset": "SHOPMENU.MNU", "offset": 24948, "size": 16, "jp": "すばやさ", "ko": "민첩"},
    {"asset": "SHOPMENU.MNU", "offset": 24964, "size": 16, "jp": "うん", "ko": "운"},
    {"asset": "SHOPMENU.MNU", "offset": 24980, "size": 16, "jp": "MAXHP", "ko": "MAXHP"},
    {"asset": "SHOPMENU.MNU", "offset": 24996, "size": 16, "jp": "MAXMP", "ko": "MAXMP"},
    {"asset": "SHOPMENU.MNU", "offset": 25012, "size": 16, "jp": "MAXHP   %UP", "ko": "MAXHP   %UP"},
    {"asset": "SHOPMENU.MNU", "offset": 25028, "size": 16, "jp": "MAXMP   %UP", "ko": "MAXMP   %UP"},
    {"asset": "SHOPMENU.MNU", "offset": 25044, "size": 16, "jp": "けいけんちUP", "ko": "경험치 UP"},
    {"asset": "SHOPMENU.MNU", "offset": 25060, "size": 16, "jp": "ギルUP", "ko": "GIL UP"},
    {"asset": "SHOPMENU.MNU", "offset": 25076, "size": 16, "jp": "エンカウントりつDOWN", "ko": "조우율 DOWN"},
    {"asset": "SHOPMENU.MNU", "offset": 25092, "size": 16, "jp": "エンカウントりつUP", "ko": "조우율 UP"},
    {"asset": "SHOPMENU.MNU", "offset": 25108, "size": 16, "jp": "チョコボにあえる", "ko": "초코보 조우율"},
    {"asset": "SHOPMENU.MNU", "offset": 25124, "size": 16, "jp": "せんせいりつUP", "ko": "선제 확률 UP"},
    {"asset": "SHOPMENU.MNU", "offset": 25140, "size": 16, "jp": "えんきょりこうげき", "ko": "원거리 공격"},
    {"asset": "SHOPMENU.MNU", "offset": 25156, "size": 16, "jp": "ぜんたいこうげき", "ko": "전체 공격"},
    {"asset": "SHOPMENU.MNU", "offset": 25172, "size": 16, "jp": "たたかうカウンター", "ko": "싸우기 카운터"},
    {"asset": "SHOPMENU.MNU", "offset": 25188, "size": 16, "jp": "ぜんたいこうげき", "ko": "전체 공격"},
    {"asset": "SHOPMENU.MNU", "offset": 25204, "size": 16, "jp": "れんぞくこうげき", "ko": "연속 공격"},
    {"asset": "SHOPMENU.MNU", "offset": 25220, "size": 16, "jp": "HPMPチェンジ", "ko": "HPMP 교환"},
    {"asset": "SHOPMENU.MNU", "offset": 25592, "size": 16, "jp": "かう うる でる", "ko": "구매 판매 나가기"},
    {"asset": "SHOPMENU.MNU", "offset": 25608, "size": 16, "jp": "ギル", "ko": "GIL"},
    {"asset": "SHOPMENU.MNU", "offset": 25624, "size": 16, "jp": "もっているかず", "ko": "소지 수"},
    {"asset": "SHOPMENU.MNU", "offset": 25640, "size": 16, "jp": "そうびしてるかず", "ko": "장비 수"},
    {"asset": "SHOPMENU.MNU", "offset": 25656, "size": 16, "jp": "ごうけい", "ko": "합계"},
    {"asset": "SHOPMENU.MNU", "offset": 25672, "size": 16, "jp": "いくつ", "ko": "수량"},
    {"asset": "SHOPMENU.MNU", "offset": 25688, "size": 16, "jp": "アイテム マテリア", "ko": "아이템 마테리아"},
    {"asset": "SHOPMENU.MNU", "offset": 25704, "size": 16, "jp": "ばいきゃくごのギル", "ko": "판매 후 GIL"},
    {"asset": "SHOPMENU.MNU", "offset": 25720, "size": 16, "jp": "MASTERのかいとりがく", "ko": "MASTER 매입가"},
    {"asset": "SHOPMENU.MNU", "offset": 27808, "size": 8, "jp": "こうげきりょく", "ko": "공격력"},
    {"asset": "SHOPMENU.MNU", "offset": 27816, "size": 8, "jp": "ぼうぎょりょく", "ko": "방어력"},
    {"asset": "EQIPMENU.MNU", "offset": 33232, "size": 14, "jp": "ぶ き:", "ko": "무기:"},
    {"asset": "EQIPMENU.MNU", "offset": 33246, "size": 14, "jp": "ぼうぐ:", "ko": "방어구:"},
    {"asset": "EQIPMENU.MNU", "offset": 33260, "size": 14, "jp": "アクセサリ:", "ko": "액세서리:"},
    {"asset": "EQIPMENU.MNU", "offset": 33372, "size": 14, "jp": "こうげきりょく", "ko": "공격력"},
    {"asset": "EQIPMENU.MNU", "offset": 33386, "size": 14, "jp": "めいちゅうりつ", "ko": "명중률"},
    {"asset": "EQIPMENU.MNU", "offset": 33400, "size": 14, "jp": "ぼうぎょりょく", "ko": "방어력"},
    {"asset": "EQIPMENU.MNU", "offset": 33414, "size": 14, "jp": "かいひりつ", "ko": "회피율"},
    {"asset": "EQIPMENU.MNU", "offset": 33428, "size": 14, "jp": "まほうこうげき", "ko": "마법 공격력"},
    {"asset": "EQIPMENU.MNU", "offset": 33442, "size": 14, "jp": "まほうぼうぎょ", "ko": "마법 방어력"},
    {"asset": "EQIPMENU.MNU", "offset": 33456, "size": 14, "jp": "まほうかいひりつ", "ko": "마법 회피율"},
    {"asset": "EQIPMENU.MNU", "offset": 33620, "size": 16, "jp": "ほんとうに、すてていいですか?", "ko": "정말 버리겠습니까?"},
    {"asset": "EQIPMENU.MNU", "offset": 33636, "size": 16, "jp": "はい", "ko": "예"},
    {"asset": "EQIPMENU.MNU", "offset": 33652, "size": 16, "jp": "いいえ", "ko": "아니요"},
    {"asset": "EQIPMENU.MNU", "offset": 33684, "size": 16, "jp": "ぶ き:", "ko": "무기:"},
    {"asset": "EQIPMENU.MNU", "offset": 33700, "size": 16, "jp": "ぼうぐ:", "ko": "방어구:"},
    {"asset": "EQIPMENU.MNU", "offset": 33716, "size": 16, "jp": "アビリティリスト", "ko": "어빌리티 목록"},
    {"asset": "EQIPMENU.MNU", "offset": 33732, "size": 16, "jp": "そうびこうか", "ko": "장비 효과"},
    {"asset": "EQIPMENU.MNU", "offset": 33748, "size": 16, "jp": "チェック", "ko": "확인"},
    {"asset": "EQIPMENU.MNU", "offset": 33764, "size": 16, "jp": "せいとん", "ko": "정렬"},
    {"asset": "EQIPMENU.MNU", "offset": 33780, "size": 16, "jp": "おぼえたかず   /24", "ko": "습득 수 /24"},
    {"asset": "EQIPMENU.MNU", "offset": 33796, "size": 16, "jp": "AP", "ko": "AP"},
    {"asset": "EQIPMENU.MNU", "offset": 33812, "size": 16, "jp": "つぎのレベルまであと", "ko": "다음 레벨까지"},
    {"asset": "EQIPMENU.MNU", "offset": 33828, "size": 16, "jp": "MASTER", "ko": "MASTER"},
    {"asset": "EQIPMENU.MNU", "offset": 33844, "size": 16, "jp": "せいとん", "ko": "정렬"},
    {"asset": "EQIPMENU.MNU", "offset": 33860, "size": 16, "jp": "クイック", "ko": "퀵"},
    {"asset": "EQIPMENU.MNU", "offset": 33876, "size": 16, "jp": "すべてはずす", "ko": "모두 해제"},
    {"asset": "EQIPMENU.MNU", "offset": 33892, "size": 16, "jp": "すてる", "ko": "버리기"},
    {"asset": "EQIPMENU.MNU", "offset": 33924, "size": 16, "jp": "すばやさ   %UP", "ko": "민첩 %UP"},
    {"asset": "EQIPMENU.MNU", "offset": 33940, "size": 16, "jp": "かばう   %UP", "ko": "감싸기 %UP"},
    {"asset": "EQIPMENU.MNU", "offset": 33956, "size": 16, "jp": "まりょく   %UP", "ko": "마력 %UP"},
    {"asset": "EQIPMENU.MNU", "offset": 33972, "size": 16, "jp": "うん   %UP", "ko": "운 %UP"},
    {"asset": "EQIPMENU.MNU", "offset": 33988, "size": 16, "jp": "MASTER", "ko": "MASTER"},
    {"asset": "EQIPMENU.MNU", "offset": 34004, "size": 16, "jp": "ちから", "ko": "힘"},
    {"asset": "EQIPMENU.MNU", "offset": 34020, "size": 16, "jp": "たいりょく", "ko": "체력"},
    {"asset": "EQIPMENU.MNU", "offset": 34036, "size": 16, "jp": "まりょく", "ko": "마력"},
    {"asset": "EQIPMENU.MNU", "offset": 34052, "size": 16, "jp": "まほうぼうぎょ", "ko": "마법 방어력"},
    {"asset": "EQIPMENU.MNU", "offset": 34068, "size": 16, "jp": "すばやさ", "ko": "민첩"},
    {"asset": "EQIPMENU.MNU", "offset": 34084, "size": 16, "jp": "うん", "ko": "운"},
    {"asset": "EQIPMENU.MNU", "offset": 34100, "size": 16, "jp": "MAXHP", "ko": "MAXHP"},
    {"asset": "EQIPMENU.MNU", "offset": 34116, "size": 16, "jp": "MAXMP", "ko": "MAXMP"},
    {"asset": "EQIPMENU.MNU", "offset": 34132, "size": 16, "jp": "MAXHP   %UP", "ko": "MAXHP   %UP"},
    {"asset": "EQIPMENU.MNU", "offset": 34148, "size": 16, "jp": "MAXMP   %UP", "ko": "MAXMP   %UP"},
    {"asset": "EQIPMENU.MNU", "offset": 34164, "size": 16, "jp": "けいけんちUP", "ko": "경험치 UP"},
    {"asset": "EQIPMENU.MNU", "offset": 34180, "size": 16, "jp": "ギルUP", "ko": "GIL UP"},
    {"asset": "EQIPMENU.MNU", "offset": 34196, "size": 16, "jp": "エンカウントりつDOWN", "ko": "조우율 DOWN"},
    {"asset": "EQIPMENU.MNU", "offset": 34212, "size": 16, "jp": "エンカウントりつUP", "ko": "조우율 UP"},
    {"asset": "EQIPMENU.MNU", "offset": 34228, "size": 16, "jp": "チョコボにあえる", "ko": "초코보 조우율"},
    {"asset": "EQIPMENU.MNU", "offset": 34244, "size": 16, "jp": "せんせいりつUP", "ko": "선제 확률 UP"},
    {"asset": "EQIPMENU.MNU", "offset": 34260, "size": 16, "jp": "えんきょりこうげき", "ko": "원거리 공격"},
    {"asset": "EQIPMENU.MNU", "offset": 34276, "size": 16, "jp": "ぜんたいこうげき", "ko": "전체 공격"},
    {"asset": "EQIPMENU.MNU", "offset": 34292, "size": 16, "jp": "たたかうカウンター", "ko": "싸우기 카운터"},
    {"asset": "EQIPMENU.MNU", "offset": 34308, "size": 16, "jp": "ぜんたいこうげき", "ko": "전체 공격"},
    {"asset": "EQIPMENU.MNU", "offset": 34324, "size": 16, "jp": "れんぞくこうげき", "ko": "연속 공격"},
    {"asset": "EQIPMENU.MNU", "offset": 34340, "size": 16, "jp": "HPMPチェンジ", "ko": "HPMP 교환"},
    {"asset": "FORMMENU.MNU", "offset": 7320, "size": 20, "jp": "へんせい", "ko": "편성"},
    {"asset": "FORMMENU.MNU", "offset": 7360, "size": 20, "jp": "なかまを3つのパーティにわけます。", "ko": "파티를 3개로 편성합니다."},
    {"asset": "FORMMENU.MNU", "offset": 7400, "size": 20, "jp": "3にんパーティーをつくってください。", "ko": "3인 파티를 편성하십시오."},
    {"asset": "FORMMENU.MNU", "offset": 7785, "size": 15, "jp": "ぶ き:", "ko": "무기:"},
    {"asset": "FORMMENU.MNU", "offset": 7800, "size": 15, "jp": "ぼうぐ:", "ko": "방어구:"},
    {"asset": "FORMMENU.MNU", "offset": 7815, "size": 15, "jp": "アクセサリ:", "ko": "액세서리:"},
    {"asset": "NAMEMENU.MNU", "offset": 36548, "size": 8, "jp": "スペース", "ko": "공백"},
    {"asset": "NAMEMENU.MNU", "offset": 36556, "size": 8, "jp": "さくじょ", "ko": "지우기"},
    {"asset": "NAMEMENU.MNU", "offset": 36564, "size": 8, "jp": "けってい", "ko": "확인"},
    {"asset": "NAMEMENU.MNU", "offset": 36572, "size": 8, "jp": "デフォルト", "ko": "기본값"},
    {"asset": "SAVEMENU.MNU", "offset": 61552, "size": 8, "jp": "セーブ", "ko": "저장"},
    {"asset": "SAVEMENU.MNU", "offset": 77464, "size": 34, "jp": "ロード", "ko": "불러오기"},
    {"asset": "SAVEMENU.MNU", "offset": 77498, "size": 34, "jp": "スロットをえらんでください。", "ko": "슬롯을 선택하십시오."},
    {"asset": "SAVEMENU.MNU", "offset": 77532, "size": 34, "jp": "ファイルをえらんでください。", "ko": "파일을 선택하십시오."},
    {"asset": "SAVEMENU.MNU", "offset": 77566, "size": 34, "jp": "SLOT 1", "ko": "SLOT 1"},
    {"asset": "SAVEMENU.MNU", "offset": 77600, "size": 34, "jp": "SLOT 2", "ko": "SLOT 2"},
    {"asset": "SAVEMENU.MNU", "offset": 77634, "size": 34, "jp": "これでいいですか?", "ko": "이대로 하겠습니까?"},
    {"asset": "SAVEMENU.MNU", "offset": 77668, "size": 34, "jp": "ロードしています。カードをぬかないでください。", "ko": "불러오는 중입니다. 카드를 빼지 마십시오."},
    {"asset": "SAVEMENU.MNU", "offset": 77702, "size": 34, "jp": "セーブしています。カードをぬかないでください。", "ko": "저장 중입니다. 카드를 빼지 마십시오."},
    {"asset": "SAVEMENU.MNU", "offset": 77736, "size": 34, "jp": "EMPTY", "ko": "EMPTY"},
    {"asset": "SAVEMENU.MNU", "offset": 77770, "size": 34, "jp": "ファイル", "ko": "파일"},
    {"asset": "SAVEMENU.MNU", "offset": 77804, "size": 34, "jp": "つづきから", "ko": "이어서"},
    {"asset": "SAVEMENU.MNU", "offset": 77838, "size": 34, "jp": "/15", "ko": "/15"},
    {"asset": "SAVEMENU.MNU", "offset": 77872, "size": 34, "jp": "ファイルをけんさくしています・・・", "ko": "파일을 찾는 중입니다…"},
    {"asset": "SAVEMENU.MNU", "offset": 77906, "size": 34, "jp": "01", "ko": "01"},
    {"asset": "SAVEMENU.MNU", "offset": 77940, "size": 34, "jp": "02", "ko": "02"},
    {"asset": "SAVEMENU.MNU", "offset": 77974, "size": 34, "jp": "03", "ko": "03"},
    {"asset": "SAVEMENU.MNU", "offset": 78008, "size": 34, "jp": "04", "ko": "04"},
    {"asset": "SAVEMENU.MNU", "offset": 78042, "size": 34, "jp": "05", "ko": "05"},
    {"asset": "SAVEMENU.MNU", "offset": 78076, "size": 34, "jp": "06", "ko": "06"},
    {"asset": "SAVEMENU.MNU", "offset": 78110, "size": 34, "jp": "07", "ko": "07"},
    {"asset": "SAVEMENU.MNU", "offset": 78144, "size": 34, "jp": "08", "ko": "08"},
    {"asset": "SAVEMENU.MNU", "offset": 78178, "size": 34, "jp": "09", "ko": "09"},
    {"asset": "SAVEMENU.MNU", "offset": 78212, "size": 34, "jp": "10", "ko": "10"},
    {"asset": "SAVEMENU.MNU", "offset": 78246, "size": 34, "jp": "11", "ko": "11"},
    {"asset": "SAVEMENU.MNU", "offset": 78280, "size": 34, "jp": "12", "ko": "12"},
    {"asset": "SAVEMENU.MNU", "offset": 78314, "size": 34, "jp": "13", "ko": "13"},
    {"asset": "SAVEMENU.MNU", "offset": 78348, "size": 34, "jp": "14", "ko": "14"},
    {"asset": "SAVEMENU.MNU", "offset": 78382, "size": 34, "jp": "15", "ko": "15"},
    {"asset": "SAVEMENU.MNU", "offset": 78416, "size": 34, "jp": "セーブしました。", "ko": "저장했습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78450, "size": 34, "jp": "セーブできませんでした。", "ko": "저장하지 못했습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78484, "size": 34, "jp": "ロードできませんでした。", "ko": "불러오지 못했습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78518, "size": 34, "jp": "ファイルがこわれています。", "ko": "파일이 손상되었습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78552, "size": 34, "jp": "NEW GAME", "ko": "NEW GAME"},
    {"asset": "SAVEMENU.MNU", "offset": 78586, "size": 34, "jp": "ほんとうにセーブしますか?", "ko": "정말 저장하겠습니까?"},
    {"asset": "SAVEMENU.MNU", "offset": 78620, "size": 34, "jp": "はい", "ko": "예"},
    {"asset": "SAVEMENU.MNU", "offset": 78654, "size": 34, "jp": "いいえ", "ko": "아니요"},
    {"asset": "SAVEMENU.MNU", "offset": 78688, "size": 34, "jp": "この旧ファイルに上書するとFF7インターナショナルでしか", "ko": "덮어쓰면 FF7 인터내셔널에서만"},
    {"asset": "SAVEMENU.MNU", "offset": 78722, "size": 34, "jp": "使えなくなります。ほんとうにセーブしますか?", "ko": "사용할 수 있습니다. 저장하겠습니까?"},
    {"asset": "SAVEMENU.MNU", "offset": 78756, "size": 34, "jp": "しょりかんりょう", "ko": "처리 완료"},
    {"asset": "SAVEMENU.MNU", "offset": 78846, "size": 30, "jp": "フォーマットしました。", "ko": "메모리 카드를 초기화했습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78876, "size": 30, "jp": "フォーマットできませんでした。", "ko": "메모리 카드를 초기화하지 못했습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78906, "size": 30, "jp": "フォーマットされていません。", "ko": "메모리 카드가 초기화되지 않았습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78936, "size": 30, "jp": "フォーマットしますか?", "ko": "메모리 카드를 초기화하겠습니까?"},
    {"asset": "SAVEMENU.MNU", "offset": 78966, "size": 30, "jp": "メモリーカードにんしきちゅうです。", "ko": "메모리 카드를 인식하는 중입니다."},
    {"asset": "SAVEMENU.MNU", "offset": 78996, "size": 30, "jp": "メモリーカードがありません。", "ko": "메모리 카드가 없습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 79026, "size": 30, "jp": "メモリーカードふりょうです、このカードはつかえません。", "ko": "불량 메모리 카드는 사용할 수 없습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 79056, "size": 30, "jp": "べつなメモリーカードとこうかんしてください。", "ko": "다른 메모리 카드로 바꾸십시오."},
    {"asset": "SAVEMENU.MNU", "offset": 79086, "size": 30, "jp": "メモリーカードのあきブロックがたりません。", "ko": "메모리 카드의 빈 블록이 부족합니다."},
    {"asset": "SAVEMENU.MNU", "offset": 79116, "size": 30, "jp": "べつなメモリーカードとこうかんするか", "ko": "다른 메모리 카드로 바꾸거나"},
    {"asset": "SAVEMENU.MNU", "offset": 79146, "size": 30, "jp": "1ブロックぶんのセーブデータをけしてください。", "ko": "저장 데이터 1블록을 삭제하십시오."},
    {"asset": "SAVEMENU.MNU", "offset": 79236, "size": 30, "jp": "にんしきできませんでした。", "ko": "인식하지 못했습니다."},
    {"asset": "SAVEMENU.MNU", "offset": 79266, "size": 30, "jp": "それでもゲームをはじめますか?", "ko": "그래도 게임을 시작하겠습니까?"},
    {"asset": "SAVEMENU.MNU", "offset": 79504, "size": 8, "jp": "レベル", "ko": "레벨"},
    {"asset": "CNFGMENU.MNU", "offset": 6892, "size": 28, "jp": "バトルスピード", "ko": "배틀 속도"},
    {"asset": "CNFGMENU.MNU", "offset": 6920, "size": 28, "jp": "バトルメッセージ", "ko": "배틀 메시지"},
    {"asset": "CNFGMENU.MNU", "offset": 7144, "size": 28, "jp": "バトルヘルプ", "ko": "배틀 도움"},
    {"asset": "ITEMMENU.MNU", "offset": 16128, "size": 8, "jp": "バトル", "ko": "배틀용"},
    {"asset": "SHOPMENU.MNU", "offset": 25736, "size": 16, "jp": "APによるかいとりがく", "ko": "AP별 매입가"},
    {"asset": "FORMMENU.MNU", "offset": 7340, "size": 20, "jp": "なかまを2つのパーティにわけます。", "ko": "파티를 2개로 편성합니다."},
    {"asset": "FORMMENU.MNU", "offset": 7380, "size": 20, "jp": "ふたりパーティーをつくってください。", "ko": "2인 파티를 편성하십시오."},
    {"asset": "BGINMENU.MNU", "offset": 2052, "size": 8, "jp": "こうじちゅう", "ko": "작업 중"},
    {"asset": "CHNGMENU.MNU", "offset": 472, "size": 8, "jp": "こうじちゅう", "ko": "작업 중"}
]'''))

EXTRA_TABLES = json.loads((Path(__file__).parent / "metadata/executable_tables.json").read_text(encoding="utf-8"))


def _extra_slot(row):
    slot = _slot(row)
    pixels = slot.pixels
    if row["asset"] == "ITEMMENU.MNU":
        pixels = 288  # The Lv4 manual reply is a dialog, separate from the 56px tabs.
    elif row["asset"] == "LIMTMENU.MNU" and row["offset"] == 0x21B0:
        pixels = 288  # Full-width help at x24, not the 48px Set/Check tab.
    elif row["asset"] == "EQIPMENU.MNU" and row["offset"] == 0x8384:
        pixels = 288  # Sephiroth's refusal is a dialog, separate from attribute labels.
    elif row["asset"] == "FORMMENU.MNU" and row["offset"] == 0x1E96:
        pixels = 104
        # The next, unused row starts with FF; share that terminator while
        # retaining its empty-string value. The physical row itself is 15B.
        slot = replace(slot, source_size=16, size=16)
    if row["asset"] == "FORMMENU.MNU" and row["offset"] == FORM_START:
        return replace(slot, offset=FORM_START_TARGET, size=30)
    if row["asset"] == "BATTLE.X" and row["offset"] == ARENA_LUCKY:
        slot = replace(slot, size=18)
    elif row["asset"] == "BATTLE.X" and row["offset"] == ARENA_RECOVERY:
        slot = replace(slot, offset=ARENA_RECOVERY + 1, size=16)
    if row["asset"] == "BATTLE.X" and row["offset"] == COIN_REMAINING:
        # Two extra bytes can come from padding after the preceding prompt.
        return replace(slot, size=10, font="large", pixels=48)
    return replace(slot, font="small" if row["native_small"] else "large", pixels=pixels)


SLOTS += tuple(_extra_slot(row) for row in EXTRA_TABLES["extra_slots"])


def asset_path(asset, number):
    if asset == "ROOT":
        return None, f"SLPS_010.{56 + number}"
    return ("BATTLE" if asset == "BATTLE.X" else "MENU"), asset


def edit_path(asset):
    folder, name = asset_path(asset, 1)
    return "ROOT/SLPS.json" if folder is None else f"{folder}/{name}.json"


CALLS = {
    "ROOT": (0x80020AA0, 0x80020AD4, 0x80020F8C, 0x80020FC0,
             0x80024494, 0x8002481C, 0x80024834),
    "CNFGMENU.MNU": (0x0210, 0x0224, 0x0264, 0x02A4, 0x02FC, 0x0354, 0x03AC,
                     0x0404, 0x0478, 0x049C, 0x057C, 0x0590, 0x0E18),
    "ITEMMENU.MNU": (0x1398, 0x14A8),
    "STATMENU.MNU": (0x0604, 0x0620, 0x0634, 0x0648, 0x065C, 0x0674, 0x0688,
                     0x069C, 0x09E0, 0x09F4, 0x0A08, 0x1190),
    "EQIPMENU.MNU": (0x06BC, 0x11B4, 0x1F2C, 0x1F6C, 0x1F88, 0x1F9C, 0x1FB0,
                     0x2198, 0x21B8, 0x21D8, 0x21F8,
                     0x421C, 0x596C, 0x5980, 0x6D74, 0x6D88, 0x6D9C, 0x6DB8),
    "SHOPMENU.MNU": (0x04F8, 0x0538, 0x0554, 0x0568, 0x057C,
                     0x0764, 0x0784, 0x07A4, 0x07C4, 0x13D8, 0x145C,
                     0x21B0, 0x2230, 0x229C, 0x230C, 0x2350, 0x238C,
                     0x2544, 0x2560, 0x281C, 0x2868, 0x28AC,
                     0x2F44, 0x2F58, 0x2F6C, 0x3000, 0x302C),
    "MGICMENU.MNU": (0x0944, 0x0A30, 0x0B40, 0x0F10, 0x0FFC, 0x10EC, 0x1434, 0x1464),
    "LIMTMENU.MNU": (0x02E4, 0x02F8, 0x0310),  # 0310 reads ROOT's limit-level label.
    "FORMMENU.MNU": (0x062C, 0x0640, 0x0654),
    "NAMEMENU.MNU": (0x0FF0,),
    "SAVEMENU.MNU": (0x444C,),
}

# Original closing SysMenuSetDrawMode for each group. 12px calls must restore
# this page before earlier queued 8px labels, numbers, or gauges execute.
CALLS["BATTLE.X"] = (0x42554, COIN_CAPTION_CALL, 0x46018)

RESTORE_PAGES = {
    "ROOT": {0x3F: (0x8002481C, 0x80024834)},
    "STATMENU.MNU": {0x3F: CALLS["STATMENU.MNU"]},
    "EQIPMENU.MNU": {0x1F: (0x1F2C, 0x1F6C, 0x1F88, 0x1F9C, 0x1FB0,
                            0x2198, 0x21B8, 0x21D8, 0x21F8)},
    "SHOPMENU.MNU": {0x1F: (0x04F8, 0x0538, 0x0554, 0x0568, 0x057C,
                            0x0764, 0x0784, 0x07A4, 0x07C4)},
    "CNFGMENU.MNU": {0x1F: CALLS["CNFGMENU.MNU"]},
    "LIMTMENU.MNU": {0x3F: CALLS["LIMTMENU.MNU"]},
}


def restore_page(asset, address):
    if address not in CALLS.get(asset, ()):
        raise ValueError("only audited original 8px string calls may be converted")
    for page, addresses in RESTORE_PAGES.get(asset, {}).items():
        if address in addresses:
            return page
    return 0x3F if asset == "SHOPMENU.MNU" else 0x7F

LINE_ANCHORS = {
    "CNFGMENU.MNU": ((0x0E00, 0x26B50012, 18, 12),),
    "ITEMMENU.MNU": ((0x13A8, 0x2631000C, 12, 12),),
    "STATMENU.MNU": ((0x0B18, 0x2610000C, 12, 12),),
    "EQIPMENU.MNU": ((0x06E8, 0x2610000C, 12, 12), (0x1CFC, 0x2631000B, 11, 8)),
    "SHOPMENU.MNU": ((0x02C8, 0x2631000B, 11, 8),),
    "NAMEMENU.MNU": ((0x1008, 0x2610000E, 14, 12),),
}
SMALL_HANGUL = dict(zip("힘체력마법방어민첩운", (0xE3, 0xBD, 0xE0, 0x5A, 0x77, 0x83, 0x49, 0xE9, 0xA3, 0x8F)))
SMALL_HANGUL.update(dict(zip("정신공격명중률회피율", (0x98, 0xCF, 0xE8, 0xCA, 0x5E, 0xEE, 0x69, 0xD2, 0x76, 0xA1))))
SMALL_HANGUL.update(dict(zip("레벨다음까지", (0xDC, 0xA4, 0x79, 0x92, 0x5D, 0x9B))))
SMALL_HANGUL["길"] = 0x5C
SMALL_HANGUL[" "] = 0x3F
SMALL_HANGUL["・"] = SMALL_HANGUL["ㆍ"] = 0xCE


def slots(asset):
    return tuple(slot for slot in SLOTS if slot.asset == asset)


def default_view(asset):
    result = {}
    for slot in slots(asset):
        row = {"일본어": slot.japanese, "번역문": slot.korean}
        if slot.japanese in result and result[slot.japanese] != row:
            raise ValueError("one menu phrase has conflicting concept translations")
        result[slot.japanese] = row
    return result


def compile_view(asset, view=None):
    baseline = default_view(asset)
    if view is None:
        view = baseline
    if not isinstance(view, dict) or view.keys() != baseline.keys():
        raise ValueError(f"{asset}: 원문 항목을 추가·삭제하지 마세요")
    result = {}
    for japanese, original in baseline.items():
        row = view[japanese]
        # Accept the old scalar view when migrating; new views always have two columns.
        if isinstance(row, str):
            row = {"일본어": japanese, "번역문": row}
        if (not isinstance(row, dict) or row.keys() != {"일본어", "번역문"}
                or row["일본어"] != japanese or not isinstance(row["번역문"], str)):
            raise ValueError(f"{asset}: 일본어 원문과 번역문 두 항목만 사용하세요")
        text = normalize("NFC", row["번역문"])
        if not text.strip() or any(ord(c) < 32 for c in text) or re.search(r"<[0-9A-Fa-f]{2,}>|[{}]", text):
            raise ValueError(f"{asset}: 제어 코드 없이 번역문만 입력하세요")
        result[japanese] = text
    return result


EXTENDED_MENU_GLYPHS = "튜험눕알"


def font_context(window, japanese_window, font, extra_codes=None):
    from string import ascii_uppercase
    from font.name_keyboard import LATIN_CODES, letter_glyph
    from font.stage import native_fonts
    from text import field_edits, menu_ui
    from text.ff7tools.ff7text import normalCharsJP

    codes, _ = field_edits.native_codes(window, japanese_window, font)
    if sha256(window).hexdigest() == field_edits.KOREAN_WINDOW_SHA256:
        # Verified original FC05 is ')'; do not change FIELD's established codec.
        codes[")"] = b"\xFC\x05"
    korean, japanese = native_fonts(window)[1], native_fonts(japanese_window)[1]
    for letter, code in zip(ascii_uppercase, LATIN_CODES, strict=True):
        if letter_glyph(korean, code) != letter_glyph(japanese, bytes((normalCharsJP.index(letter),))):
            raise ValueError(f"the large Latin {letter} glyph is not the original English shape")
        codes[letter] = code
    metric = menu_ui.advances(window)
    from font.name_runtime import decode_rare
    from font.rasterize import ks_hangul
    rare = {char: index for index, char in enumerate(char for char in ks_hangul() if char not in codes)}
    for character, code in (extra_codes or {}).items():
        if character not in EXTENDED_MENU_GLYPHS or decode_rare(code) != rare.get(character):
            raise ValueError("unverified extended menu glyph or ordinal")
        index = font[0].index(character)
        codes[character] = code
        metric[code] = font[2][index]
    if sha256(window).hexdigest() == field_edits.KOREAN_WINDOW_SHA256:
        # Add verified native readings after the saved-name ordinal check.
        from text.legacy_codebook import VERIFIED_EXTRA

        for encoded, character in VERIFIED_EXTRA.items():
            codes.setdefault(character, bytes.fromhex(encoded))
        codes.setdefault("함", b"\xe3")
        codes.setdefault("-", b"\xd0")
        codes.setdefault("~", b"\xd1")
    return codes, metric


# The number is drawn separately, as three 7px digits at y=152.
# Human Korean values keep one readable separator; the compiler reserves the gap.
BONUS_LAYOUTS = {
    ("SHOPMENU.MNU", 0x61B4): (0x0750, 60, 60),
    ("SHOPMENU.MNU", 0x61C4): (0x0730, 60, 60),
    ("SHOPMENU.MNU", 0x60E4): (0x0770, 52, 44),
    ("SHOPMENU.MNU", 0x6104): (0x0790, 52, 44),
    ("SHOPMENU.MNU", 0x6114): (0x07B0, 36, 36),
    ("SHOPMENU.MNU", 0x60F4): (0x07CC, 44, 56),
    ("EQIPMENU.MNU", 0x8554): (0x2184, 60, 60),
    ("EQIPMENU.MNU", 0x8564): (0x2164, 60, 60),
    ("EQIPMENU.MNU", 0x8484): (0x21A4, 52, 44),
    ("EQIPMENU.MNU", 0x84A4): (0x21C4, 52, 44),
    ("EQIPMENU.MNU", 0x84B4): (0x21E4, 36, 36),
    ("EQIPMENU.MNU", 0x8494): (0x2200, 44, 56),
}
SMALL_CALLS = {
    "ROOT": (0x800244C4,),
    "SAVEMENU.MNU": (0x3A0C,),
    "SHOPMENU.MNU": (0x02A4, 0x0724, 0x0744, 0x2FD0),
    "EQIPMENU.MNU": (0x1CD8, 0x2158, 0x2178),
    "STATMENU.MNU": (0x0B00, 0x0C94),
}



# Encoding remains large; these independently verified native8 consumers set output width.
CURRENT_SMALL_OUTPUT = {
    'ROOT': frozenset((0x39928, 0x39934, 0x39940, 0x3994C, 0x3997C, 0x39988,)),
    'CNFGMENU.MNU': frozenset((0x1A60, 0x1A7C, 0x1A98, 0x1AB4, 0x1AD0, 0x1AEC, 0x1B08, 0x1B24, 0x1B40, 0x1C04, 0x1C20, 0x1C58, 0x1C74, 0x1C90, 0x1CAC, 0x1CC8, 0x1CE4, 0x1D00, 0x1D1C, 0x1D38, 0x1D70, 0x1D8C, 0x1DFC, 0x1E18, 0x1E34, 0x1E50, 0x1E88, 0x1EA4, 0x1EC0, 0x1EDC, 0x1EF8, 0x1F14, 0x1F30, 0x1F4C, 0x1F68, 0x1F84, 0x1FD8,)),
    'ITEMMENU.MNU': frozenset((0x3ED8, 0x3EE0, 0x3EE8, 0x3EF0, 0x3EF8, 0x3F00, 0x3F08, 0x3F10, 0x3F18, 0x3F20, 0x3F28,)),
    'STATMENU.MNU': frozenset((0x166C, 0x1676, 0x1680, 0x168A, 0x1694, 0x169E, 0x16A8, 0x16D0, 0x16DA, 0x16E4, 0x16EE, 0x16F8, 0x1702, 0x170C, 0x1716, 0x1720, 0x172A, 0x1734, 0x173E, 0x1748, 0x1752, 0x175C, 0x1766, 0x1770,)),
    'MGICMENU.MNU': frozenset((0x290C, 0x2920, 0x2934, 0x2948, 0x295C, 0x2970, 0x2984, 0x2998, 0x29AC, 0x29C0,)),
    'LIMTMENU.MNU': frozenset((0x21C9, 0x21E2,)),
    'SHOPMENU.MNU': frozenset((0x6014, 0x6024, 0x6064, 0x6074, 0x6084, 0x60E4, 0x60F4, 0x6104, 0x6114, 0x6134, 0x6144, 0x6154, 0x6164, 0x6174, 0x6184, 0x61B4, 0x61C4, 0x61D4, 0x61E4, 0x61F4, 0x6204, 0x6214, 0x6224, 0x6234, 0x6244, 0x6254, 0x6264, 0x6274, 0x6408, 0x6418, 0x6428, 0x6438, 0x6448, 0x6468, 0x6478, 0x6488, 0x6CA0, 0x6CA8,)),
    'EQIPMENU.MNU': frozenset((0x81D0, 0x81DE, 0x81EC, 0x825C, 0x826A, 0x8278, 0x8286, 0x8294, 0x82A2, 0x82B0, 0x8394, 0x83A4, 0x83B4, 0x83C4, 0x83D4, 0x83E4, 0x8404, 0x8414, 0x8424, 0x8434, 0x8444, 0x8454, 0x8464, 0x8484, 0x8494, 0x84A4, 0x84B4, 0x84D4, 0x84E4, 0x84F4, 0x8504, 0x8514, 0x8524, 0x8534, 0x8544, 0x8574, 0x8584, 0x8594, 0x85A4, 0x85B4, 0x85C4, 0x85D4, 0x85E4, 0x85F4, 0x8604, 0x8614,)),
    'FORMMENU.MNU': frozenset((0x1E69, 0x1E78, 0x1E87,)),
    'NAMEMENU.MNU': frozenset((0x8EAC, 0x8EB4, 0x8EBC, 0x8EC4, 0x8ECC, 0x8ED4, 0x8EDC,)),
    'SAVEMENU.MNU': frozenset((0x12FEC, 0x13690,)),
    'BATTLE.X': frozenset((COIN_REMAINING,)),
}

# Copied/deferred captions have no verified screen rectangle; storage limits still apply.
UNVERIFIED_LAYOUT = {
    'CNFGMENU.MNU': frozenset((0x1BB0, 0x1BCC, 0x1BE8,)),
    'SHOPMENU.MNU': frozenset((0x6034, 0x6044, 0x6054, 0x6094, 0x60A4, 0x60B4, 0x60C4, 0x6284,)),
    'EQIPMENU.MNU': frozenset((0x83F4, 0x8624,)),
}


for _row in EXTRA_TABLES["extra_slots"]:
    if _row["original_small"] and not _row["native_small"]:
        CURRENT_SMALL_OUTPUT[_row["asset"]] = CURRENT_SMALL_OUTPUT.get(_row["asset"], frozenset()) | {_row["offset"]}


def small_output(slot):
    return slot.source_offset in CURRENT_SMALL_OUTPUT.get(slot.asset, ())


def output_width(asset, japanese, text, glyphs, metric):
    matching = [slot for slot in slots(asset) if slot.japanese == japanese]
    return len(text) * 8 if any(small_output(slot) for slot in matching) else sum(metric[glyph] for glyph in glyphs)

def bonus_layout(slot, text, codes, metric):
    layout = BONUS_LAYOUTS.get((slot.asset, slot.source_offset))
    if layout is None:
        return text, None
    if slot.font == "small":
        if text != slot.japanese:
            raise ValueError("original English bonus labels retain their three-space numeric gap")
        return text, layout[1]
    match = re.fullmatch(r"(.+?)\s+%UP", text)
    if match is None:
        raise ValueError(f"{slot.asset}: {slot.japanese}: 숫자 뒤의 %UP 표기를 유지하세요")
    prefix = match.group(1).rstrip()
    if small_output(slot):
        prefix_end, number_x, space = 18 + len(prefix) * 8, layout[1], 8
        if prefix_end + 2 > number_x:
            raise ValueError(f"{slot.asset}: 8px 보너스 제목과 원래 숫자 칸이 겹칩니다")
    else:
        prefix_end = 18 + sum(metric[codes[char]] for char in prefix)
        number_x = max(layout[2], prefix_end + 2)
        space = metric[codes[" "]]
    count = (number_x + 21 + 1 - prefix_end + space - 1) // space
    return prefix + " " * count + "%UP", number_x


def encode(slot, text, codes, metric):
    if slot.font == "keep":
        return None, 0
    if slot.font == "small":
        text, _ = bonus_layout(slot, text, codes, metric)
        from font.small_latin import encode_latin
        from font.small_font_codebook import small_reading

        native = {value: raw[0] for raw, value in reversed(list(small_reading().items()))
                  if len(raw) == 1 and len(value) == 1 and "가" <= value <= "힣"}
        native.update(SMALL_HANGUL)
        result = bytearray()
        for char in text:
            if char in native:
                result.append(native[char])
            else:
                result.extend(encode_latin(char))
        data, width = bytes(result) + b"\xFF", len(text) * 8
    else:
        missing = sorted(set(text) - codes.keys())
        if missing:
            raise ValueError(f"{slot.asset}: {slot.japanese}: 지원되지 않는 글자 {''.join(missing)}")
        text, _ = bonus_layout(slot, text, codes, metric)
        if slot.asset == "SHOPMENU.MNU" and not small_output(slot) and "엇" in text:
            from font.dialogue import SHOP_EOT_ALIAS, SHOP_EOT_SOURCE

            if codes["엇"] != SHOP_EOT_SOURCE:
                raise ValueError("the original shop glyph code for 엇 changed")
            codes = codes | {"엇": SHOP_EOT_ALIAS}
        data = b"".join(codes[char] for char in text) + b"\xFF"
        width = len(text) * 8 if small_output(slot) else sum(metric[codes[char]] for char in text)
    unknown_layout = slot.source_offset in UNVERIFIED_LAYOUT.get(slot.asset, ())
    if len(data) > slot.size or (not unknown_layout and width > slot.pixels):
        raise ValueError(f"{slot.asset}: {slot.japanese}: 번역문이 글자 수·화면 폭을 초과합니다 "
                         f"({len(data)}/{slot.size} bytes, {width}/{slot.pixels}px)")
    return data, width


def inspect_asset(asset, japanese, codes, metric, view=None, *, values=None):
    values = compile_view(asset, view) if values is None else values
    result = []
    for slot in slots(asset):
        data, width = inspect_slot(slot, japanese, codes, metric, values[slot.japanese])
        result.append((slot, data, width))
    return result


def inspect_slot(slot, japanese, codes, metric, value):
    block = japanese[slot.source_offset:slot.source_offset + slot.source_size]
    if not block or 255 not in block or canonical(decodeKernel(block, japanese=True)) != canonical(slot.japanese):
        raise ValueError(f"{slot.asset}: the declared menu source is not Japanese text at {slot.source_offset:#x}")
    return encode(slot, value, codes, metric)


def _call_offset(asset, address, raw):
    return address - unpack_from("<I", raw, 0x18)[0] + 0x800 if asset == "ROOT" else address


def patch_coin_captions(raw, stock, changed, entries):
    # Prompt, currency unit, and remaining currency are individual FF strings.
    # Borrow only prompt padding; the next caption and the slot arrays keep their addresses.
    prompt, unit, caption = (entries[at] for at in (COIN_PROMPT, COIN_UNIT, COIN_REMAINING))
    extra = max(0, len(caption) - (COIN_POOL_END - COIN_REMAINING))
    unit_at, caption_at = COIN_UNIT - extra, COIN_REMAINING - extra
    prompt_capacity = unit_at - COIN_PROMPT
    if len(prompt) > prompt_capacity:
        raise ValueError(f"BATTLE.X: 돈 던지기 안내와 잔액 문구가 저장 공간을 초과합니다 "
                         f"({len(prompt)}/{prompt_capacity} bytes for the prompt)")
    start, end = COIN_PROMPT, COIN_POOL_END
    original = bytes.fromhex("FB925A283D75FC0D3227AFFFFFFF0000FBBBFF006DBEFFFFFFFF0000")
    pool = prompt.ljust(prompt_capacity, b"\0") + unit.ljust(caption_at - unit_at, b"\0")
    pool += caption.ljust(end - caption_at, b"\0")
    if stock[start:end] != original or raw[start:end] not in (original, pool):
        raise ValueError("BATTLE.X: the original coin caption pool changed")
    changed[start:end] = pool
    for at, source, target in ((0x447CC, COIN_UNIT, unit_at),
                               (COIN_CAPTION_CALL - 4, COIN_REMAINING, caption_at)):
        old, new = (pack("<I", 0x24C60000 | (where & 0xFFFF)) for where in (source, target))
        lui = pack("<I", 0x3C06800F)
        if (stock[at - 4:at + 4] != lui + old or raw[at - 4:at] != lui
                or raw[at:at + 4] not in (old, new)):
            raise ValueError("BATTLE.X: the original coin caption pointer changed")
        changed[at:at + 4] = new


def patch_form_captions(raw, stock, changed, entries):
    # form1 is indexed in 20-byte rows. Its START branch is the single
    # s0+100 consumer at 12C4, not a direct 1CFC pointer. Reuse two unused
    # form2 rows, without changing either live table's stride or font.
    start, end = 0x1EA5, 0x1ED2
    original = (b"\xFF" + bytes(14)) * 3
    label = entries[FORM_START]
    pool = original[:15] + label.ljust(end - FORM_START_TARGET, b"\0")
    if stock[start:end] != original or raw[start:end] not in (original, pool):
        raise ValueError("FORMMENU.MNU: the unused caption rows changed")
    changed[start:end] = pool
    before, after = 0x26060064, 0x26060000 | (FORM_START_TARGET - 0x1C98)
    if (unpack_from("<I", stock, 0x12C4)[0] != before
            or unpack_from("<I", raw, 0x12C4)[0] not in (before, after)
            or stock[0x1230:0x1234] != pack("<I", 0x26101C98)
            or stock[0x12C0:0x12C4] != pack("<I", 0x080744BA)):
        raise ValueError("FORMMENU.MNU: the START caption consumer changed")
    pack_into("<I", changed, 0x12C4, after)


def patch_arena_captions(raw, stock, changed, entries):
    # This fixed 16-byte arena1 record contains an obsolete AF FF after
    # its first FF in the Korean patch. Confirm the complete source and
    # direct draw consumer, rather than relax the generic padding guard.
    source = next(row for row in EXTRA_TABLES["extra_slots"]
                  if row["asset"] == "BATTLE.X" and row["offset"] == ARENA_PROMPT)
    original = bytes.fromhex(source["padding_source_hex"])
    prompt = entries[ARENA_PROMPT].ljust(16, b"\0")
    consumer = pack("<10I", 0x3C06800F, 0x24C63A24, 0x3C028016, 0x90423A00, 0,
                    0x24420001, 0x3C01800A, 0xA022C94C, 0x0C009BBC, 0x34070007)
    if (len(original) != 16 or stock[ARENA_PROMPT:ARENA_PROMPT + 16] != original
            or raw[ARENA_PROMPT:ARENA_PROMPT + 16] not in (original, prompt)
            or stock[0x45F90:0x45FB8] != consumer or raw[0x45F90:0x45FB8] != consumer):
        raise ValueError("BATTLE.X: the fixed arena prompt source/padding consumer changed")
    changed[ARENA_PROMPT:ARENA_PROMPT + 16] = prompt
    # Only the final two rows share their original 34 bytes as 18+16.
    # All earlier 17-byte rows keep their addresses and index values.
    original = bytes.fromhex("DDFA9BFC53AEE45FE4FC78FA4E07AEDEFF"
                             "DDDAC3FCA6FB30DEFF0000000000000000")
    pool = entries[ARENA_LUCKY].ljust(18, b"\0") + entries[ARENA_RECOVERY].ljust(16, b"\0")
    if stock[ARENA_LUCKY:ARENA_END] != original or raw[ARENA_LUCKY:ARENA_END] not in (original, pool):
        raise ValueError("BATTLE.X: the last two arena caption rows changed")
    changed[ARENA_LUCKY:ARENA_END] = pool
    before = pack("<10I", 0x3C01800F, 0x24215B77, 0x00230821, 0x80220000,
                  0x30E70007, 0x00023100, 0x00C23021, 0x26020011, 0x0803992B, 0x00C23021)
    # Fold the table's address addition into LB's displacement. Its load
    # delay computes the base; move color masking into the unused draw
    # delay slot. This makes room for index23's extra byte, with no cave.
    after = pack("<10I", 0x3C01800F, 0x00230821, 0x80225B77, 0x26080012,
                 0x00023100, 0x00C23021, 0x28420017, 0x00C23023, 0x0803992B, 0x00C83021)
    if (stock[0x4644C:0x46474] != before or raw[0x4644C:0x46474] not in (before, after)
            or unpack_from("<I", stock, 0x464AC)[0] != 0x0C009BBC
            or unpack_from("<I", raw, 0x464AC)[0] != 0x0C009BBC
            or unpack_from("<I", stock, 0x464B0)[0] != 0
            or unpack_from("<I", raw, 0x464B0)[0] not in (0, 0x30E70007)):
        raise ValueError("BATTLE.X: the arena caption index/draw instructions changed")
    changed[0x4644C:0x46474] = after
    pack_into("<I", changed, 0x464B0, 0x30E70007)


def apply_asset(asset, raw, japanese, stock, codes, metric, view=None, mixed_draw_address=None, extras_only=False, page_wrappers=None, current_small_draw=None, custom_button_draw_address=None, *, values=None):
    """Return one composed asset; never write user files, PPFs or ROMs."""
    values = compile_view(asset, view) if values is None else values
    entries = inspect_asset(asset, japanese, codes, metric, values=values)
    if extras_only:
        owned = legacy_offsets(asset)
        entries = [row for row in entries if row[0].source_offset not in owned]
    changed = bytearray(raw)
    if asset == "ROOT":
        notices = [row for row in entries if row[0].source_offset in ROOT_NOTICE_LAYOUT]
        if len(notices) != len(ROOT_NOTICE_LAYOUT):
            raise ValueError("the complete original ROOT notice pool is required")
        pool = bytearray(ROOT_NOTICE_END - ROOT_NOTICE_START)
        for slot, data, _ in notices:
            at = slot.offset - ROOT_NOTICE_START
            pool[at:at + len(data)] = data
        old = raw[ROOT_NOTICE_START:ROOT_NOTICE_END]
        if old not in (stock[ROOT_NOTICE_START:ROOT_NOTICE_END], bytes(pool)):
            raise ValueError("the ROOT notice pool changed outside its edit view")
        changed[ROOT_NOTICE_START:ROOT_NOTICE_END] = pool
        for address, source, target in ROOT_NOTICE_POINTERS:
            at = _call_offset(asset, address, raw)
            before = pack("<2I", 0x3C068005, 0x24C60000 | (source & 0xFFFF))
            after = pack("<2I", 0x3C068005, 0x24C60000 | (target & 0xFFFF))
            if stock[at:at + 8] != before or raw[at:at + 8] not in (before, after):
                raise ValueError("the ROOT notice pointer no longer matches the original code")
            changed[at:at + 8] = after
    item_tabs = asset == "ITEMMENU.MNU" and not extras_only
    if item_tabs:
        tabs = b"".join(data.ljust(slot.size, b"\0") for slot, data, _ in entries
                        if slot.source_offset in (0x3ED8, 0x3EE0, 0x3EE8))
        if len(tabs) != 24:
            raise ValueError("the three item tabs must occupy the original 24 bytes")
        if raw[0x3ED8:0x3EF0] not in (stock[0x3ED8:0x3EF0], tabs):
            raise ValueError("the existing item tabs changed outside their edit view")
        changed[0x3ED8:0x3EF0] = tabs
    coin = (COIN_PROMPT, COIN_UNIT, COIN_REMAINING) if asset == "BATTLE.X" else ()
    if coin:
        patch_coin_captions(raw, stock, changed, {slot.source_offset: data for slot, data, _ in entries
                                                 if slot.source_offset in coin})
        patch_arena_captions(raw, stock, changed, {slot.source_offset: data for slot, data, _ in entries
                                                  if slot.source_offset in (ARENA_PROMPT, ARENA_LUCKY, ARENA_RECOVERY)})
    if asset == "FORMMENU.MNU":
        patch_form_captions(raw, stock, changed, {slot.source_offset: data for slot, data, _ in entries
                                                 if slot.source_offset == FORM_START})
    for slot, data, _ in entries:
        if slot.source_offset in coin:
            continue
        if ((asset == "BATTLE.X" and slot.source_offset in (ARENA_PROMPT, ARENA_LUCKY, ARENA_RECOVERY))
                or (asset == "FORMMENU.MNU" and slot.source_offset == FORM_START)):
            continue
        if asset == "ROOT" and slot.source_offset in ROOT_NOTICE_LAYOUT:
            continue
        if data is None:
            if asset == "CNFGMENU.MNU" and slot.japanese in ("RED", "GREEN", "BLUE"):
                original = stock[slot.source_offset:slot.source_offset + slot.source_size]
                former = b"".join(codes[char] for char in slot.japanese) + b"\xFF"
                legacy = bytearray(original)
                used = max(original.index(255) + 1, len(former))
                legacy[:used] = former.ljust(used, b"\0")
                if raw[slot.offset:slot.offset + slot.size] not in (original, bytes(legacy)):
                    raise ValueError("the original RGB first-byte source changed")
                changed[slot.offset:slot.offset + slot.size] = original
            continue
        if item_tabs and slot.source_offset in (0x3ED8, 0x3EE0, 0x3EE8):
            continue
        at, size = slot.offset, slot.size
        original = stock[slot.source_offset:slot.source_offset + slot.source_size]
        old = raw[at:at + size]
        repair = any(row["asset"] == asset and row["offset"] == slot.source_offset
                     and row.get("missing_terminator") for row in EXTRA_TABLES["extra_slots"])
        if (255 not in old and not repair) or not (old == original or old.startswith(data)):
            raise ValueError(f"{asset}: the current menu text differs from its source at {at:#x}")
        terminator = old.index(255) + 1 if 255 in old else size
        used = max(terminator, len(data))
        if any(value not in (0, 255) for value in old[terminator:used]):
            raise ValueError(f"{asset}: the replacement would overwrite live data")
        changed[at:at + used] = data.ljust(used, b"\0")
    if asset == "NAMEMENU.MNU":
        for at, label in zip((0x8EAC, 0x8EB4, 0x8EBC), ("이전", "다음", "영숫자"), strict=True):
            expected = b"".join(codes[char] for char in label) + b"\xFF"
            if not raw[at:at + 8].startswith(expected):
                raise ValueError("apply name-menu labels after the extended page buttons use the large font")
    for address in CALLS.get(asset, ()):
        at = _call_offset(asset, address, raw)
        if asset == "SHOPMENU.MNU" and address in (0x230C, 0x281C):
            target = SMALL_DRAW  # GIL slot6408 already uses native8 codes.
        elif asset == "CNFGMENU.MNU" and address == 0x0E18:
            target = custom_button_draw_address
        else:
            target = current_small_draw
        if not isinstance(target, int) or target & 3:
            raise ValueError("current small-font renderer/dispatch is not ready")
        old, new = (0x0C000000 | (target >> 2 & 0x03FFFFFF) for target in (SMALL_DRAW, target))
        if unpack_from("<I", stock, at)[0] != old:
            raise ValueError(f"{asset}: original call is not an 8px string draw at {at:#x}")
        accepted = {old, new, 0x0C000000 | (LARGE_DRAW >> 2 & 0x03FFFFFF)}
        if page_wrappers is not None:
            accepted.update(0x0C000000 | (value >> 2 & 0x03FFFFFF)
                            for key, value in page_wrappers.items() if key.startswith("large_"))
        if unpack_from("<I", raw, at)[0] not in accepted:
            raise ValueError(f"{asset}: unexpected menu draw call at {at:#x}")
        pack_into("<I", changed, at, new)
    for address in SMALL_CALLS.get(asset, ()):
        at = _call_offset(asset, address, raw)
        if unpack_from("<I", raw, at)[0] != (0x0C000000 | (SMALL_DRAW >> 2 & 0x03FFFFFF)):
            raise ValueError(f"{asset}: the preserved 8px label renderer changed")
    values = compile_view(asset, view)
    for slot, _, _ in entries:
        layout = BONUS_LAYOUTS.get((asset, slot.source_offset))
        if layout is not None:
            at, original_x, _ = layout
            _, number_x = bonus_layout(slot, values[slot.japanese], codes, metric)
            old, new = 0x34040000 | original_x, 0x34040000 | number_x
            if unpack_from("<I", raw, at)[0] not in (old, new):
                raise ValueError(f"{asset}: the bonus-number position instruction changed")
            pack_into("<I", changed, at, new)
    if asset in ("EQIPMENU.MNU", "SHOPMENU.MNU"):
        mixed_at = 0x225C if asset == "EQIPMENU.MNU" else 0x0828
        if mixed_draw_address is None:
            raise ValueError("the equipment effects need the resident mixed-font dispatch address")
        old = unpack_from("<I", raw, mixed_at)[0]
        new = 0x0C000000 | (mixed_draw_address >> 2 & 0x03FFFFFF)
        if old not in (0x0C000000 | (SMALL_DRAW >> 2 & 0x03FFFFFF), new):
            raise ValueError("the mixed equipment label/name call changed")
        pack_into("<I", changed, mixed_at, new)
    for at, word, spacing, height in LINE_ANCHORS.get(asset, ()):
        if unpack_from("<I", raw, at)[0] != word or spacing < height:
            raise ValueError(f"{asset}: menu row spacing no longer matches its font")
    if asset in ("STATMENU.MNU", "FORMMENU.MNU"):
        at = 0x09FC if asset == "STATMENU.MNU" else 0x0648
        if unpack_from("<I", raw, at)[0] not in (0x02802021, 0x26840008):
            raise ValueError("the accessory label indentation changed")
        pack_into("<I", changed, at, 0x26840008)
    if item_tabs:
        if unpack_from("<I", raw, 0x14B0)[0] not in (0x26310008, 0x26310004):
            raise ValueError("the item-tab source stride changed")
        pack_into("<I", changed, 0x14B0, 0x26310004)
    return bytes(changed)


# UI-only KERNEL follow-up. These are proposed exact rows, not substring rules.
KERNEL_UI_PLAN = (
    (9, "経験値:", "경험치:"),
    (10, "名前を決めてください。", "이름을 정하십시오."),
    (40, "マテリア穴", "마테리아 슬롯"),
    (41, "マテリア成長", "마테리아 성장"),
    (43, "レベル", "레벨"),
    (44, "つぎのレベルまであと:", "다음 레벨까지:"),
)
KNOWN_LIMITS = (
    "KERNEL UI plan must audit every 8px consumer before installing F8 experience text.",
    "PATYMENU's displayed names/status values are dynamic; no verified static Japanese label was found.",
    "BGIN/CHNG contain construction placeholders; normal-game reachability is not claimed.",
)


def legacy_phrases(asset):
    """Existing menu_ui rows stay owned by its current verified patch path."""
    from text import menu_ui
    groups = {
        "ROOT": menu_ui.MAIN,
        "SAVEMENU.MNU": menu_ui.SAVE,
        "ITEMMENU.MNU": menu_ui.ITEM,
        "EQIPMENU.MNU": menu_ui.equipment_labels(0x81D0, 14) + menu_ui.EQUIPMENT_ACTIONS,
        "STATMENU.MNU": menu_ui.equipment_labels(0x1752, 10, True),
        "FORMMENU.MNU": menu_ui.equipment_labels(0x1E69, 15, True),
    }
    return {label.japanese for label in groups.get(asset, ())}


def upgrade_view(asset, existing=None):
    """Prepare paired JP/KR rows in memory, preserving supplied user values."""
    result = default_view(asset)
    for japanese, row in (existing or {}).items():
        if japanese not in result:
            raise ValueError(f"{asset}: unknown existing menu row")
        if isinstance(row, str):
            result[japanese]["번역문"] = row
        elif isinstance(row, dict) and row.keys() == {"일본어", "번역문"} and row["일본어"] == japanese:
            result[japanese] = dict(row)
        else:
            raise ValueError(f"{asset}: unknown existing menu row format")
    compile_view(asset, result)
    return result


# Exact supplied Remake script keys provide terminology evidence. These are
# references, never substring replacement rules for descriptions or dialogue.
EVIDENCE = (
    ("$help_message_0003_0006", "マテリア穴を選択してください。", "마테리아 슬롯을 선택하십시오."),
    ("$menu_save_load_0005_0003", "セーブをしています。<br>完了までしばらくお待ちください。", "저장 중입니다.<br>완료될 때까지 잠시 기다려 주십시오."),
    ("$menu_save_load_0005_0004", "セーブできませんでした。", "저장하지 못했습니다."),
    ("$menu_save_load_0005_0005", "ロードできませんでした。", "불러오지 못했습니다."),
    ("$menu_DlcMenu_Category_Item", "アイテム", "아이템"),
    ("$menu_Loading_Tips_Magic_Title", "魔法", "마법"),
    ("$menu_Loading_Tips_Materia_Title", "マテリア", "마테리아"),
    ("$menu_Manual_Base_Status_Title", "ステータス", "스테이터스"),
    ("$menu_mainmenu_0007_0004", "リミット技", "리미트기"),
    ("$menu_mainmenu_0007_0005", "てきのわざ", "적의 기술"),
    ("$menu_mainmenu_0007_0006", "召喚", "소환"),
    ("$menu_shop_0005_0001", "武器", "무기"),
    ("$menu_shop_0005_0002", "防具", "방어구"),
    ("$menu_shop_0005_0003", "アクセサリ", "액세서리"),
    ("$menu_mainmenu_0003_0001", "だいじなもの", "중요한 물건"),
    ("$menu_mainmenu_0005_0000", "並び替え", "정렬"),
    ("$menu_mainmenu_0004_0003", "デフォルト", "기본값"),
    ("$menu_mainmenu_0011_0000", "はずす", "해제"),
    ("$menu_mainmenu_0008_0002", "キャンセル", "취소"),
    ("$menu_shop_0003_0001", "はい", "예"),
    ("$menu_shop_0003_0002", "いいえ", "아니요"),
    ("$menu_shop_0002_0000", "所持金", "소지금"),
    ("$menu_shop_0002_0001", "合計", "합계"),
    ("$menu_shop_0010_0005", "ギル", "GIL"),
    ("$Item_M_SUP_004", "ＨＰきゅうしゅう", "HP 흡수"),
    ("$Item_M_SUP_005", "ＭＰきゅうしゅう", "MP 흡수"),
    ("$Item_M_IND_009", "せんせいこうげき", "선제 공격"),
    ("$bt_Cripshay_Cover", "かばう", "감싸기"),
    ("$menu_commandmenu_0001_0005", "たたかう", "싸우기"),
    ("$menu_condor_0020_0000", "すばやさ", "민첩"),
)


def verify_evidence(project):
    path = Path(project) / "Pipeline" / "원본자료" / "리메이크-리버스" / "Remake.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [(number, row) for number, row in enumerate(csv.DictReader(stream), 2)]
    result = {}
    for key, japanese, korean in EVIDENCE:
        matches = [(number, row) for number, row in rows if row["id"] == key
                   and canonical(row["jp_text"]) == canonical(japanese) and row["kr_text"] == korean]
        if len(matches) != 1:
            raise ValueError(f"official UI evidence differs for {key}")
        number, row = matches[0]
        result[key] = {"csv_line": number, "source": row["file"],
                       "japanese": japanese, "korean": korean}
    return result


def legacy_offsets(asset):
    from text import menu_ui
    if asset == "ITEMMENU.MNU":
        return {0x3ED8, 0x3EE0, 0x3EE8}
    groups = {
        "ROOT": menu_ui.MAIN, "SAVEMENU.MNU": menu_ui.SAVE,
        "EQIPMENU.MNU": menu_ui.equipment_labels(0x81D0, 14) + menu_ui.EQUIPMENT_ACTIONS,
        "STATMENU.MNU": menu_ui.equipment_labels(0x1752, 10, True),
        "FORMMENU.MNU": menu_ui.equipment_labels(0x1E69, 15, True),
    }
    return {label.offset for label in groups.get(asset, ())}
