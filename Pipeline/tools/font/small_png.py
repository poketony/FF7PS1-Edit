"""Editable 8px PNG glyphs; original ROMs and reference fonts stay read-only."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
from struct import unpack_from
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageDraw, ImageFont

from common.disc import Disc, PatchedDisc, image_path
from font import small_latin
from font.stage import replace_window_sections, window_sections

EDIT = Path("Pipeline/편집할 파일/INIT/WINDOW.BIN/작은 글꼴")
SHEET = EDIT.with_suffix(".png")
META = Path("Pipeline/tools/font/metadata/small_png.json")
COLORS = ((0, 0, 0, 0), (255, 255, 255, 255), (0, 0, 0, 255))
VALUES = (0, 1, 15)
# Identification colors, not replacement game CLUTs. All 16 entries are unique.
PALETTE = ((255, 0, 255), (255, 255, 255), (24, 32, 48), (80, 96, 120),
           (232, 48, 48), (255, 144, 32), (255, 224, 32), (160, 224, 32),
           (32, 176, 64), (32, 160, 144), (32, 224, 240), (64, 112, 240),
           (144, 80, 224), (240, 112, 176), (176, 184, 192), (0, 0, 0))
COLUMNS, CELL_WIDTH, CELL_HEIGHT, HEADER = 32, 32, 30, 128


def png_bytes(pixels, size=(8, 8)):
    if len(pixels) != size[0] * size[1] or any(value not in VALUES for value in pixels):
        raise ValueError("small PNG pixels must be transparent, foreground or shadow")
    image = Image.new("RGBA", size)
    image.putdata([COLORS[VALUES.index(value)] for value in pixels])
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def read_png(path):
    with Image.open(path) as image:
        if image.format != "PNG" or image.size != (8, 8):
            raise ValueError(f"{path}: 작은 글꼴 PNG는 8×8 픽셀이어야 합니다")
        result = bytearray()
        for pixel in image.convert("RGBA").getdata():
            if pixel[3] == 0:
                result.append(0)
            elif pixel == COLORS[1]:
                result.append(1)
            elif pixel == COLORS[2]:
                result.append(15)
            else:
                raise ValueError(f"{path}: 투명·불투명 흰색·불투명 검정만 사용하세요. 안티앨리어싱은 끄세요")
    return bytes(result)


def _manifest(project):
    path = Path(project) / META
    if not path.exists():
        return None
    result = json.loads(path.read_text(encoding="utf-8"))
    if result.get("version") not in (1, 2) or not isinstance(result.get("glyphs"), list):
        raise ValueError("작은 글꼴 PNG 목록의 형식이 다릅니다")
    return result


def _path(project, name):
    relative = PurePosixPath(name)
    if relative.is_absolute() or ".." in relative.parts or any(":" in part for part in relative.parts):
        raise ValueError("small PNG path must stay inside its editing folder")
    base = Path(project) / EDIT
    path = base.joinpath(*relative.parts)
    if not path.resolve().is_relative_to(base.resolve()):
        raise ValueError("small PNG path escapes its editing folder")
    return path


def read_sheet(path, manifest):
    """Read glyph boxes only; editor RGB conversion/palette reordering is safe."""
    with Image.open(path) as image:
        if image.format != "PNG" or list(image.size) != manifest["size"]:
            raise ValueError(f"{path}: 작은 글꼴 PNG 크기는 {manifest['size']}이어야 합니다")
        rgba = image.convert("RGBA")
        lookup = {PALETTE[value] + (255,): value for value in VALUES}
        result = []
        for entry in manifest["glyphs"]:
            x, y = entry["x"], entry["y"]
            if x < 0 or y < 0 or x + 8 > image.width or y + 8 > image.height:
                raise ValueError("작은 글꼴 좌표가 PNG 밖에 있습니다")
            pixels = bytearray()
            for pixel in rgba.crop((x, y, x + 8, y + 8)).getdata():
                if pixel[3] == 0:
                    pixels.append(0)
                elif pixel in lookup:
                    pixels.append(lookup[pixel])
                else:
                    label = " / ".join(entry["characters"])
                    raise ValueError(f"{label}: 글자 칸에는 자홍색(빈 픽셀)·흰색(획)·검정(그림자)만 사용하세요")
            result.append(bytes(pixels))
    return tuple(result)


def sheet_workspace(manifest, pixels):
    """Combine actual edited pixels while retaining their original baselines."""
    if len(pixels) != len(manifest["glyphs"]):
        raise ValueError("작은 글꼴 개수와 PNG 픽셀 개수가 다릅니다")
    result = {key: value for key, value in manifest.items() if key != "glyphs"}
    result.update(version=2, size=[COLUMNS * CELL_WIDTH,
                  HEADER + ((len(pixels) + COLUMNS - 1) // COLUMNS) * CELL_HEIGHT])
    entries = []
    for index, entry in enumerate(manifest["glyphs"]):
        row = {key: value for key, value in entry.items() if key not in ("file", "x", "y")}
        row.update(x=index % COLUMNS * CELL_WIDTH + 12,
                   y=HEADER + index // COLUMNS * CELL_HEIGHT + 17)
        entries.append(row)
    result["glyphs"] = entries
    image = Image.new("P", tuple(result["size"]), 2)
    image.putpalette([channel for color in PALETTE for channel in color])
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    # Labels are editor furniture; game glyphs below are copied byte-for-byte.
    label_font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 12)
    header_font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 14)
    draw.text((12, 7), "작은 글꼴 편집  |  아래 테두리 안 8×8 픽셀만 게임에 반영", font=header_font, fill=1)
    draw.text((12, 29), "0 자홍색 = 빈 픽셀    1 흰색 = 글자 획    15 검정 = 그림자", font=header_font, fill=1)
    draw.text((12, 51), "전체 크기 유지 · 안티앨리어싱 끄기 · 저장 후 빌드.cmd 실행", font=header_font, fill=1)
    for value in range(16):
        x = 12 + value * 62
        draw.rectangle((x, 82, x + 20, 102), fill=value, outline=14)
        draw.text((x + 25, 83), str(value), font=label_font, fill=1)
    for entry, glyph in zip(entries, pixels, strict=True):
        if len(glyph) != 64 or any(value not in VALUES for value in glyph):
            raise ValueError("작은 글꼴 픽셀은 0·1·15만 사용할 수 있습니다")
        x, y = entry["x"], entry["y"]
        draw.rectangle((x - 1, y - 1, x + 8, y + 8), outline=3)
        label = entry["characters"][0]
        label = "공백" if label in (" ", "　") else label
        draw.text((x + 4, y - 18), label, anchor="mt", font=label_font, fill=1)
        image.paste(Image.frombytes("P", (8, 8), glyph), (x, y))
    stream = BytesIO()
    image.save(stream, format="PNG", bits=4)
    data = stream.getvalue()
    assert read_sheet(BytesIO(data), result) == tuple(pixels)
    return result, data


def workspace_pixels(project, manifest):
    if manifest["version"] == 2:
        path = Path(project) / SHEET
        if not path.is_file():
            raise ValueError(f"편집용 작은 글꼴 PNG가 없습니다: {path}")
        return read_sheet(path, manifest)
    result = []
    for entry in manifest["glyphs"]:
        path = _path(project, entry["file"])
        if not path.is_file():
            raise ValueError(f"편집용 작은 글꼴 PNG가 없습니다: {path}")
        result.append(read_png(path))
    return tuple(result)


def changes(project):
    manifest = _manifest(project)
    if manifest is None:
        return {}
    result = {}
    for entry, pixels in zip(manifest["glyphs"], workspace_pixels(project, manifest), strict=True):
        if pixels != bytes.fromhex(entry["baseline"]):
            for label in entry["characters"]:
                result[label] = pixels
    return result


def apply_window(project, window):
    """Edit only labelled native tiles, preserving UI cells, palette and 12px data."""
    manifest = _manifest(project)
    edits = changes(project)
    if manifest is None:
        return window
    tiles = {}
    for entry in manifest["glyphs"]:
        label = entry["characters"][0]
        pixels = edits.get(label, bytes.fromhex(entry["baseline"]))
        for slot in entry["native_tiles"]:
            if not (0x33 <= slot <= 255 or slot == small_latin.J_TILE):
                raise ValueError("small PNG attempted to overwrite an unlabelled UI or accent tile")
            if slot in tiles and tiles[slot] != pixels:
                raise ValueError("shared native glyph aliases contain conflicting PNG edits")
            tiles[slot] = pixels
    if not tiles:
        return window
    sections = window_sections(window)
    texture = bytearray(sections[0])
    header = 8 + unpack_from("<I", texture, 8)[0]
    if unpack_from("<I4H", texture, header) != (32780, 960, 256, 64, 256):
        raise ValueError("small PNG WINDOW layout differs")
    changed = False
    for slot, pixels in tiles.items():
        x, y = 128 + slot % 16 * 8, 128 + slot // 16 * 8
        for row in range(8):
            at = header + 12 + (y + row) * 128 + x // 2
            packed = bytes(pixels[row*8+c] | pixels[row*8+c+1] << 4 for c in range(0,8,2))
            if texture[at:at+4] != packed:
                changed = True
                texture[at:at+4] = packed
    if not changed:
        return window
    result = replace_window_sections(window, {0:bytes(texture)})
    assert window_sections(result)[1:] == sections[1:]
    return result


def _file(label):
    if len(label) == 1 and "가" <= label <= "힣":
        return "한글/" + label + ".png"
    names = {" ":"공백", "\\":"역슬래시", "/":"슬래시", ":":"콜론", "*":"별표", "?":"물음표",
             '\"':"큰따옴표", "<":"작다", ">":"크다", "|":"세로줄", ".":"마침표", ",":"쉼표"}
    suffix = names.get(label, label)
    if any(c in suffix for c in '<>:"/\\|?*'):
        suffix = "기호"
    code = "-".join(f"{ord(c):04X}" for c in label)
    return f"영문·숫자·기호/U{code}_{suffix}.png"


def _native_slots(resource):
    from font.small_font_codebook import small_reading
    slots = {}
    for raw, label in small_reading().items():
        if len(raw) != 1:
            continue
        value = raw[0]
        if label == " " and value in (4, 0x2D, 0x44):
            continue
        slot = value + 0x40 if value < 0x29 else value + 0x17 if value < 0x33 else value
        slots.setdefault(label,set()).add(slot)
    for index,label in enumerate(resource.labels):
        record = resource.records[index * 17:(index+1)*17]
        if record[0] == 1:
            code = int.from_bytes(record[1:3],"little")
            slots.setdefault(label,set()).add(small_latin.J_TILE if code == small_latin.J_SENTINEL else code)
    return slots


def _write_source(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"이미 있는 원본 자료는 덮어쓰지 않습니다: {path}")
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)


def _atlas_png(window):
    pixels,palettes = small_latin.atlas(window)
    image = Image.frombytes("P",(128,128),pixels)
    palette=[]
    for value in unpack_from("<16H",palettes,7*32):
        palette.extend((value & 31)*255//31 if n==0 else ((value >> (5*n)) & 31)*255//31 for n in range(3))
    image.putpalette(palette+[0]*(768-len(palette)))
    stream=BytesIO();image.save(stream,format="PNG",transparency=0)
    return stream.getvalue()


def initialize(project):
    project=Path(project)
    existing = _manifest(project)
    if existing is not None:
        if existing["version"] == 2:
            # Never regenerate a user's edited sheet during a build/setup.
            return {"existing_workspace_preserved":True,"sheet":str(project/SHEET)}
        pixels = workspace_pixels(project, existing)
        manifest, data = sheet_workspace(existing, pixels)
        _write_source(project/SHEET, data)
        if _manifest(project) != existing or workspace_pixels(project, existing) != pixels:
            raise ValueError("작은 글꼴 PNG가 통합 중 변경됐습니다. 다시 실행하세요")
        (project/META).write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        return {"existing_workspace_preserved":True,"migrated_glyphs":len(pixels),"sheet":str(project/SHEET)}
    from font import name_runtime,small_resource
    from font.psx_pages import dialogue_source,read_glyph_source
    from text.field_edits import native_codes
    with image_path(project/"OriginalROM",1).open("rb") as stream:
        disc=Disc(stream);stock=disc.file("INIT","WINDOW.BIN")[1]
        release=project/"빌드 결과/FF7-Korean-Revision-Disc1.ppf"
        current=PatchedDisc(stream,release.read_bytes()).file("INIT","WINDOW.BIN")[1] if release.is_file() else stock
    with image_path(project/"OriginalROM-JP",1).open("rb") as stream:
        japanese=Disc(stream).file("INIT","WINDOW.BIN")[1]
    font=read_glyph_source(dialogue_source(project/"Pipeline"))
    codes,_=native_codes(stock,japanese,font)
    charset=name_runtime.build_charset(codes,dialogue_source(project/"Pipeline"),japanese)
    resource=small_resource.build(project,stock,japanese,charset,current_window=current,font=font)
    slots=_native_slots(resource)
    labels=list(dict.fromkeys(resource.labels))
    parent={label:label for label in labels}
    def find(label):
        while parent[label]!=label:
            label=parent[label]
        return label
    owners={}
    for label in labels:
        for slot in slots.get(label,()):
            if slot in owners:
                parent[find(label)]=find(owners[slot])
            else:owners[slot]=label
    groups={}
    for label in labels:groups.setdefault(find(label),[]).append(label)
    entries=[]
    seeds={}
    for aliases in groups.values():
        canonical=min(aliases,key=lambda c:(len(c)!=1,not c.isascii(),ord(c[0]),c))
        index=resource.labels.index(canonical);pixels=resource.glyphs[index]
        if any(resource.glyphs[resource.labels.index(label)]!=pixels for label in aliases):
            raise ValueError(f"shared native PNG aliases have different initial pixels: {aliases}")
        name=_file(canonical)
        seeds[name] = pixels
        entries.append({"file":name,"characters":aliases,"baseline":pixels.hex(),
                        "native_tiles":sorted({tile for label in aliases for tile in slots.get(label,())})})
    entries.sort(key=lambda row:row["file"])
    source_atlases=[]
    for folder,window in (("일판",japanese),("기존한글판",stock)):
        relative=Path("codex-lab/원본자료")/folder/"공통/INIT/WINDOW.BIN/작은 글꼴.png"
        _write_source(project/relative,_atlas_png(window))
        source_atlases.append(str(relative))
    manifest={"version":1,"glyphs":entries,"original_atlases":source_atlases,
              "current_window_sha256":sha256(current).hexdigest(),"saved_name_codes_changed":False}
    manifest, data = sheet_workspace(manifest, tuple(seeds[entry["file"]] for entry in entries))
    _write_source(project/SHEET, data)
    target=project/META;target.parent.mkdir(parents=True,exist_ok=True)
    _write_source(target,(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
    return {"glyphs":len(entries),"sheet":str(project/SHEET),"existing_workspace_preserved":False}



def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,default=Path(__file__).resolve().parents[3])
    args=parser.parse_args()
    print(json.dumps(initialize(args.project),ensure_ascii=False))


if __name__=="__main__":
    main()
