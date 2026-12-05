from base64 import b64encode
from html import escape
from io import BytesIO
import json
from pathlib import Path
from string import Template

from PIL import Image

from font.stage import native_fonts
from text import review


class Atlas:
    def __init__(self, window):
        widths, banks = native_fonts(window)
        image = Image.new("L", (21 * 12, sum(bank.height for _, _, bank in banks)))
        self.glyphs = {}
        top, first = 0, 0
        for name, count, bank in banks:
            image.paste(bank, (0, top))
            prefix = bytes.fromhex(name) if name != "base" else b""
            for slot in range(count):
                raw = prefix + bytes((slot,))
                self.glyphs[raw] = (slot % 21 * 12, top + slot // 21 * 12, widths[first + slot] & 15)
            top += bank.height
            first += count
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        self.data_url = "data:image/png;base64," + b64encode(buffer.getvalue()).decode("ascii")

    def show(self, raw):
        x, y, advance = self.glyphs[raw]
        return (f'<span class="glyph" style="--x:{-2*x}px;--y:{-2*y}px;--advance:{2*advance}px"'
                f' title="{raw.hex(" ").upper()}" aria-hidden="true"></span>')


def render_current(hex_text, atlas, index):
    if hex_text is None:
        return '<p>한글판 원시 코드 없음</p>'
    binary = bytes.fromhex(hex_text) + b"\xff"
    chunks = [f'<div class="preview atlas-{index}" aria-label="한글판 글꼴 미리보기"><div class="line">']
    for raw, glyph in review.read_string(binary, 0, len(binary)):
        if raw == b"\xe7":
            chunks.append('</div><div class="line">')
        elif raw in (b"\xe8", b"\xe9"):
            chunks.append('</div><div class="page-break">다음 페이지</div><div class="line">')
        elif glyph and raw in atlas.glyphs:
            chunks.append(atlas.show(raw))
        elif len(raw) == 1 and 0xF6 <= raw[0] <= 0xF9:
            chunks.append(f'<span class="button-glyph">{escape(review.render([(raw, glyph)]))}</span>')
        else:
            label = review.render([(raw, glyph)]) or raw.hex(" ").upper()
            chunks.append(f'<span class="control" title="{raw.hex(" ").upper()}">{escape(label)}</span>')
    chunks.append("</div></div>")
    return "".join(chunks)


def candidate_details(candidates):
    if not candidates:
        return ""
    entries = []
    for item in candidates:
        speaker = item["korean_speaker"] or item["japanese_speaker"]
        heading = f'{item["edition"]} · {speaker}' if speaker else item["edition"]
        entries.append(f'<li><strong>{escape(heading)}</strong>'
                       f'<div class="match">{escape(item["japanese"])}<br>{escape(item["korean"])}</div>'
                       f'<code>{escape(item["file"])} · {escape(item["id"])}</code></li>')
    return f'<details><summary>리메이크·리버스 후보 ({len(entries)})</summary><ul>{"".join(entries)}</ul></details>'


def card(row, atlases, row_index=None):
    field = escape(row["field"])
    number = row["string_id"]
    discs = ", ".join(map(str, row["discs"]))
    original = escape(row["japanese"] or "일본판 원문 해석 불가")
    text = [
        f'<section class="entry" data-field="{field}"><h2>{field} · {number}',
        f'<small>Disc {discs}</small></h2><div class="columns">',
        f'<article><h3>일본판 원문</h3><pre>{original}</pre></article>',
        '<article><h3>현재 한글판</h3>',
    ]
    displays = {}
    for disc in row["discs"]:
        atlas_index, atlas = atlases[disc]
        if atlas_index not in displays:
            displays[atlas_index] = ([], atlas)
        displays[atlas_index][0].append(disc)
    for atlas_index, (variant, atlas) in displays.items():
        if len(displays) > 1:
            text.append(f'<p>Disc {", ".join(map(str, variant))}</p>')
        text.append(render_current(row["patched_hex"], atlas, atlas_index))
    text.append("</article></div>")
    if row_index is None:
        text.append('<p class="protected">원문 영문 포함</p>')
    else:
        for run_index, run in enumerate(row["replace_runs"]):
            text.append(f'<label>수정할 구간 {run["run"] + 1}'
                        f'<input type="text" data-row="{row_index}" data-run="{run_index}"'
                        f' value="{escape(run["text"], quote=True)}" spellcheck="false"></label>')
    text.append(candidate_details(row["modern_candidates"]))
    text.append("</section>")
    return "".join(text)


def write(output, drafts, protected, windows):
    by_window = {}
    atlases = {}
    for disc, window in windows.items():
        if window not in by_window:
            by_window[window] = len(by_window), Atlas(window)
        atlases[disc] = by_window[window]
    sprites = "\n".join(f'.atlas-{index} {{--atlas:url("{atlas.data_url}");}}' for index, atlas in by_window.values())
    ordered = sorted(enumerate(drafts), key=lambda pair: (
        pair[1]["field"], pair[1]["string_id"], pair[1]["discs"],
    ))
    sections = "\n".join(card(row, atlases, index) for index, row in ordered)
    if not sections:
        sections = "<p>선택한 필드에서 편집 가능한 대사를 찾지 못했습니다.</p>"
    protected_section = ""
    if protected:
        examples = "\n".join(card(row, atlases) for row in protected)
        protected_section = ('<details class="protected-section">'
                             f'<summary>원문 영문 보호 ({len(protected)})</summary>{examples}</details>')
    embedded = json.dumps(drafts, ensure_ascii=False).replace("<", "\\u003c")
    template = Template(Path(__file__).with_suffix(".html").read_text(encoding="utf-8"))
    (output / "review.html").write_text(
        template.substitute(sprites=sprites, sections=sections, protected=protected_section, data=embedded),
        encoding="utf-8",
    )
