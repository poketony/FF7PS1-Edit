"""Exercise real extraction entry points without writing an export or human inputs."""
import ast
from io import StringIO
import json
from pathlib import Path
from unittest.mock import patch

from font.psx_pages import dialogue_source, read_glyph_source
from text import kernel, review, scene, workspace, world


class MemoryOutput:
    def __init__(self, files=None, name=""):
        self.files = {} if files is None else files
        self.name = name

    def exists(self):
        return False

    def mkdir(self, **kwargs):
        pass

    def __truediv__(self, name):
        return MemoryOutput(self.files, name)

    def open(self, mode, **kwargs):
        if mode != "w":
            raise AssertionError("only export writes may be captured")
        target = self
        class Capture(StringIO):
            def close(self):
                if not self.closed:
                    target.files[target.name] = self.getvalue()
                super().close()
        return Capture()

    def write_text(self, value, **kwargs):
        self.files[self.name] = value

    def rows(self, name):
        return [json.loads(line) for line in self.files[name].splitlines()]


def verify(project):
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    for name in ("review.py", "workspace.py", "kernel.py", "scene.py", "world.py", "encoding_audit.py"):
        ast.parse((Path(__file__).parent / name).read_text(encoding="utf-8-sig"))
    report = {}
    # The full encoding_audit separately hashes all six immutable source images.
    # Here only that repeated hash gate is skipped; files/parsers/maps/exports are real.
    def readonly(path, number):
        return path.open("rb")
    fields = MemoryOutput()
    with patch.object(review, "open_base", readonly):
        review.export(project, fields, ["COSIN1_1.DAT", "YOUGAN2.DAT", "MD1STIN.DAT"])
    rows = fields.rows("field-lines.jsonl")
    cosmo = next(row for row in rows if row["field"] == "COSIN1_1.DAT" and row["string_id"] == 13)
    assert "여깄군 여깄어" in cosmo["korean"]
    credits = [row for row in rows if row["field"] == "MD1STIN.DAT" and row["string_id"] == 29]
    first = next(row for row in credits if row["discs"] == [1])
    assert "본 작업물의 상업적 이용을 금합니다." in first["korean"]
    assert "작업자 D-ROP 올림" in first["korean"] and "PSP" in first["korean"]
    old = next(row for row in credits if row["discs"] == [2, 3])
    assert "상업번 로용" in old["korean"] and "P톱P" in old["korean"]
    yuffie = next(row for row in rows if row["field"] == "YOUGAN2.DAT" and row["string_id"] == 69)
    assert yuffie["japanese"] is None and "헤헤헤,역시 그렇구만." in yuffie["korean"]
    assert yuffie["status"] == "undecoded"  # Reading completeness must not silently approve pairing.
    assert not any(row["unmapped_korean_glyphs"] for row in rows)
    report["FIELD_original"] = {"rows": len(rows), "unmapped": 0,
        "known_phrases": ["상업적 이용", "D-ROP", "PSP", "여깄군 여깄어"],
        "Disc2_3_legacy_credits_preserved": True, "additional_Korean_row_pairing_still_blocked": True}
    revised = MemoryOutput()
    with patch.object(review, "open_base", readonly):
        review.export(project, revised, ["COSIN1_1.DAT"], revision=project / "빌드 결과")
    revision_rows = revised.rows("field-lines.jsonl")
    assert not any(row["unmapped_korean_glyphs"] for row in revision_rows)
    report["FIELD_revision"] = {"rows": len(revision_rows), "unmapped": 0}
    output = MemoryOutput()
    with patch.object(kernel, "open_base", readonly):
        kernel.export(project, output, ["battle", "command"], font)
    rows = output.rows("kernel-lines.jsonl")
    battle = {row["index"]: row["korean"] for row in rows if row["table"] == "battle"}
    assert battle[43].rstrip() == "레벨" and battle[44].rstrip() == "다음 레벨까지:"
    assert not any("<" in row["korean"] for row in rows if row["korean"])
    report["KERNEL"] = {"rows": len(rows), "battle43": battle[43], "battle44": battle[44], "battle45": battle[45]}
    output = MemoryOutput()
    with patch.object(world, "open_base", readonly):
        world.export(project, output, font)
    rows = output.rows("world-lines.jsonl")
    assert not any("<" in row["korean"] for row in rows if row["korean"])
    report["WORLD"] = {"rows": len(rows), "unmapped": 0}
    output = MemoryOutput()
    with patch.object(scene, "open_base", readonly):
        scene.export(project, output, font, formations=(0,))
    rows = output.rows("scene-lines.jsonl")
    assert rows and not any("<" in row["korean"] for row in rows if row["korean"])
    report["SCENE_selected_formation"] = {"rows": len(rows), "unmapped": 0}
    # Sources keeps the encoding map separate. Avoid preparing thousands of build rows here.
    from build import stage
    from text import field_edits
    with patch.object(stage, "prepared_dialogue", return_value={}):
        with workspace.Sources(project) as sources:
            jp, ko, _, native, reading, *_ = sources.disc(1)
            expected = field_edits.native_codes(ko.file("INIT", "WINDOW.BIN")[1],
                                               jp.file("INIT", "WINDOW.BIN")[1], font)[0]
            assert native == expected
            assert reading[bytes.fromhex("FE7D")] == "깄" and reading[b"\xE1"] == "알"
    report["workspace"] = {"native_encoder_map_unchanged": True, "verified_reading_connected": True}
    report["export_output_was_memory_only"] = True
    return report


if __name__ == "__main__":
    project = Path(__file__).resolve().parents[3]
    print(json.dumps(verify(project), ensure_ascii=True))
