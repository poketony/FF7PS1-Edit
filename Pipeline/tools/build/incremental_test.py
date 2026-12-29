"""Synthetic integration tests for current. No original disc or game compressor is used."""
from collections import Counter
from contextlib import ExitStack, closing, redirect_stderr, redirect_stdout
from gzip import compress as gzip_compress
from io import StringIO
from pathlib import Path
import sqlite3
from struct import pack, pack_into
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch

from build import cache, current, stage
from common import lzss
from common.disc import DATA_SECTOR
from common.paths import EDITED
from font import field_runtime, name_build, psx_pages
from text import chocobo, default_names, field_edits, kernel, line_layout, menu_ui, scene, world


build_name_assets = name_build.apply
build_world_assets = world.edit_assets
build_align_field = line_layout.align_field


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


class Discs:
    groups = {
        "FIELD": ("A.DAT", "B.DAT", field_runtime.FIELD_OVERLAY),
        "INIT": ("WINDOW.BIN", "KERNEL.BIN"),
        "MENU": ("NAMEMENU.MNU", "SAVEMENU.MNU", "ITEMMENU.MNU", "EQIPMENU.MNU",
                 "STATMENU.MNU", "FORMMENU.MNU"),
        "BATTLE": ("SCENE.BIN", "BATTLE.X"),
        "WORLD": ("WORLD.BIN",),
        "MINI": ("CHOCOBO.BIN",),
    }

    def __init__(self, stream):
        self.reference = Path(stream.name).parent.name == "OriginalROM-JP"
        self.names = {i: group for i, group in enumerate(self.groups, 1)}
        self.root = {group: (index, 8) for index, group in self.names.items()}
        self.root.update({f"SLPS_010.{56 + number}": (100 + number, 8) for number in (1, 2, 3)})

    def directory(self, index, size):
        return {name: (index * 10 + i, 8) for i, name in enumerate(self.groups[self.names[index]])}

    def read(self, lba, size):
        if 10 <= lba <= 11:
            TestBuild.counts["reference DAT read" if self.reference else "base DAT read"] += 1
        return b"choice!!" if lba == 11 else bytes(8)

    def sector(self, lba):
        return b"sector"

    def file(self, group, name):
        locations = self.root if group is None else self.directory(*self.root[group])
        lba, size = locations[name]
        return lba, self.read(lba, size)


class PatchedDiscs:
    changes = {}

    def __init__(self, stream, overlay):
        if not overlay.startswith(stage.PPF_HEADER):
            raise ValueError("fixture PPF header differs")

    def file(self, folder, asset):
        return 0, b"guarded opening"


class TestBuild(TestCase):
    counts = Counter()

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        self.pipeline = self.project / "Pipeline"
        self.editor = self.pipeline / EDITED
        self.log = self.pipeline / "검수·보관/빌드.log"
        self.output = self.project / current.RELEASE
        self.c = self.counts
        self.c.clear()
        self.fail_disc = None
        for folder in ("OriginalROM", "OriginalROM-JP"):
            for number in (1, 2, 3):
                put(self.project / folder / f"fixture (Disc {number}).bin", b"synthetic")
        for name in ("A", "B"):
            put(self.editor / "FIELD" / f"{name}.DAT.toml", name.encode())
        for path in ("BATTLE/SCENE.BIN.json", "WORLD/WORLD.BIN.json", "INIT/KERNEL.BIN.json",
                     "MINI/CHOCOBO.BIN.json", "INIT/기본 이름.json"):
            put(self.editor / path, b"1")
        for name in ("glyphs.csv", "glyphs.2bpp", "widths.bin"):
            put(self.editor / "INIT/WINDOW.BIN/글리프" / name, b"fixture")
        for path in ("ROOT/SLPS.json", *(f"MENU/{name}.json" for name in Discs.groups["MENU"][1:])):
            put(self.editor / path, b"initial menu")

        stack = ExitStack()
        self.addCleanup(stack.close)

        def stub(module, name, value):
            return stack.enter_context(patch.object(module, name, side_effect=value))

        def count(label, result):
            def build(*args, **kwargs):
                self.c[label] += 1
                return result(*args, **kwargs) if callable(result) else result
            return build

        fake_font = (["A"], bytes(36), bytes([12]))
        stub(cache, "open_base", count("original revision verification", lambda path, n: path.open("rb")))
        stub(stage, "Disc", Discs)
        stub(stage, "checksummed_sector", lambda value: value)
        stub(stage, "ppf_records", count("sector generation", lambda d, lba, data: data))
        stub(current, "PatchedDisc", PatchedDiscs)
        stub(stage.opening, "verify_output", lambda data: self.assertEqual(data, b"guarded opening"))
        stub(stage, "prepared_dialogue", count("opening", lambda *args: {}))
        stub(stage, "prepare_window", count("window", lambda p, d, n, r, c, png:
                                            ("INIT", "WINDOW.BIN", png.read_bytes() if png.is_file() else bytes(8))))
        stub(psx_pages, "read_glyph_source", count("font source parser", fake_font))

        def plans(path, *, windows=None):
            # B has an independent Disc 2 variant. A is only on Disc 1.
            number = 1 if path.name.startswith("A.") else 2
            asset = path.name.removesuffix(".toml")
            return {number: {asset: {0: path.read_bytes()}}}

        stub(field_edits, "load_manifest", count("field parser", plans))
        stub(field_edits, "Disc", Discs)
        stub(field_edits, "ask_text_ids", count("choice index", lambda data: (0,) if data == b"choice!!" else ()))
        stub(field_edits, "native_codes", count("native field codec", ({}, {})))
        stub(field_edits, "with_japanese_capitals", lambda font, ref: font)
        stub(field_runtime, "patch_overlay", count("field loader", bytes(8)))
        stub(line_layout, "align_field", count("alignment", None))
        from font import stage as font_stage

        stub(font_stage, "window_sections", lambda b: [b"\x01" + bytes(1301) if b == b"newwidth" else bytes(1302)])
        stub(field_edits, "add_field", count("encoded DAT", lambda n, name, jp, stock, font, rows, *a, **k:
                                            (rows[0].ljust(8, b" "), None)))
        stub(chocobo, "load_manifest", lambda path: {"unused": path.read_bytes()})
        stub(chocobo, "prize_version", lambda value: ())
        stub(chocobo, "edit_asset", count("chocobo", ("MINI", "CHOCOBO.BIN", bytes(8))))
        stub(scene, "load_manifest", lambda path: {n: {0: path.read_bytes()} for n in (1, 2, 3)})
        stub(kernel, "load_manifest", lambda path: {n: {} for n in (1, 2, 3)})
        stub(world, "load_manifest", lambda path: {n: {0: path.read_bytes()} for n in (1, 2, 3)})
        stub(world, "edit_assets", count("world", [("WORLD", "WORLD.BIN", bytes(8))]))
        stub(kernel, "edit_asset", count("kernel", ("INIT", "KERNEL.BIN", bytes(8))))
        stub(default_names, "edit_menu", count("initial names", ("MENU", "NAMEMENU.MNU", bytes(8))))

        def scene_asset(project, number, disc, font, entries):
            if self.fail_disc == number:
                print("fixture stderr", file=sys.stderr)
                raise ValueError("fixture SCENE failure")
            return ("BATTLE", "SCENE.BIN", entries[0].ljust(8, b" ")), None

        stub(scene, "edit_asset", count("scene", scene_asset))
        stub(menu_ui, "Disc", Discs)
        stub(menu_ui, "advances", lambda value: {})
        stub(menu_ui, "label_entries", lambda number, root, pair: {pair: [pair]})
        stub(menu_ui, "replace_labels", count("legacy menu", bytes(8)))
        stub(menu_ui, "replace_item_tabs", count("legacy menu", bytes(8)))
        stub(menu_ui, "prepare_small_labels", lambda asset, raw: raw)
        from font import small_latin
        stub(small_latin, "patch_menu_renderer", lambda raw: raw)
        stub(name_build, "apply", count("runtime", lambda p,n,d,f,c,*args,**kwargs: (c, b"", b"font", [])))
        stub(name_build, "cue_tail", lambda path: "  TRACK 02 MODE2/2352\n")

    def build(self, **options):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return current.build(self.project, **options)

    def release(self):
        return {p.name: p.read_bytes() for p in self.output.iterdir() if p.is_file()}

    def test_keyboard_helpers_invalidate_the_keyboard_and_parent_only(self):
        def keys():
            with cache.BuildCache(self.project) as store:
                return {name: store.tool(name) for name in cache.TOOL_FILES}

        before = keys()
        for helper in ("name_page_cache.py", "name_small_cache.py"):
            put(self.pipeline / "tools/font" / helper, b"updated")
            after = keys()
            self.assertEqual({name for name in before if before[name] != after[name]},
                             {"이름 키보드", "이름·메뉴 런타임"})
            before = after

    def test_missing_field_is_not_silently_dropped(self):
        put(self.pipeline / "tools/text/metadata/FIELD/MISSING.DAT.json", b"{}")
        with self.assertRaisesRegex(ValueError, "MISSING.DAT"):
            current.inputs(self.project)

    def test_window_notes_keep_edits_saved_while_writing_the_temporary_file(self):
        from text import field_notes, workspace

        path = self.editor / "FIELD/A.DAT.toml"
        put(path, '[001]\n"일본어" = "原"\n"번역문" = "이전"\n'.encode())
        meta = workspace.metadata_path(path)
        put(meta, b'{"rows":{"001":{"seed":{"string_id":1,"discs":[1]}}}}')
        saved = path.read_bytes().replace("이전".encode(), "수정".encode())
        temporary = workspace.NamedTemporaryFile

        def concurrent_save(*args, **kwargs):
            put(path, saved)
            return temporary(*args, **kwargs)

        sizes = {(1, path.stem): {1: (((100, 25),), (92, 25))}}
        with cache.BuildCache(self.project) as store, patch.object(workspace, "NamedTemporaryFile", concurrent_save):
            store.files([path, meta])
            with self.assertRaisesRegex(ValueError, "편집 파일"):
                field_notes.refresh_build_sizes({path: {"001": (1, [1], False)}}, sizes, store)
            self.assertEqual(path.read_bytes(), saved)
            self.assertFalse(store.stable())

    def test_window_notes_reuse_compiled_coordinates(self):
        from text import workspace, field_notes

        path = self.editor / "FIELD/A.DAT.toml"
        put(path, '[001]\n"일본어" = "原"\n"번역문" = "원고"\n"창 크기" = [120, 41]\n'.encode())
        meta = workspace.metadata_path(path)
        import json
        row = {"japanese": "原", "baseline": "원고", "seed": {"discs": [1], "string_id": 1}}
        put(meta, json.dumps({"version": 1, "kind": "field", "rows": {"001": row}}).encode())
        with cache.BuildCache(self.project) as store:
            store.files([path, meta])
            windows = {path: {}}
            workspace.read_manifest(path, windows=windows[path])
            self.assertEqual(windows[path], {"001": (1, [1], True)})
            sizes = {(1, path.stem): {1: (((120, 41),), (92, 25))}}
            with patch.object(workspace, "parse_view", side_effect=AssertionError):
                self.assertEqual(field_notes.refresh_build_sizes(windows, sizes, store), 1)
            self.assertEqual(workspace.read_view(path)["001"]["창 크기"], [120, 41])
            self.assertNotIn("직접 지정", path.read_text("utf8"))

    def test_window_notes_follow_sizes_and_preserve_edits(self):
        from text import field_notes, workspace

        path = self.editor / "FIELD/A.DAT.toml"
        put(path, '[001]\n"일본어" = "原"\n"번역문" = "내 원고"\n'.encode())
        meta = workspace.metadata_path(path)
        put(meta, b'{"rows":{"001":{"seed":{"string_id":1,"discs":[1]}}}}')
        sizes = {(1, path.stem): {1: (((100, 25),), (92, 25))}}
        with cache.BuildCache(self.project) as store:
            store.files([path, meta])
            def refresh():
                return field_notes.refresh_build_sizes({path: {"001": (1, [1], False)}}, sizes, store)
            self.assertEqual(refresh(), 1)
            self.assertEqual(refresh(), 0)
            with patch.object(workspace, "parse_view", side_effect=AssertionError):
                self.assertEqual(refresh(), 0)
            sizes[1, path.stem][1] = (((103, 25),), (96, 25))
            self.assertEqual(refresh(), 1)
            self.assertIn("103×25", path.read_text("utf8"))
            self.assertEqual(workspace.read_view(path)["001"]["번역문"], "내 원고")
            put(path, b"edited while building")
            self.assertEqual(refresh(), 0)
            self.assertEqual(path.read_bytes(), b"edited while building")

    def test_changed_assets_and_dependencies(self):
        # A legacy-format cache must be discarded even if it has an assets table.
        with closing(sqlite3.connect(self.pipeline / cache.NAME)) as conn, conn:
            conn.execute("CREATE TABLE assets (old BLOB)")
            conn.execute("INSERT INTO assets VALUES ('old')")
        self.build(full=True)
        self.assertEqual(self.c["encoded DAT"], 2)
        self.assertEqual(self.c["field parser"], 2)
        self.assertEqual(self.c["scene"], 3)
        self.assertEqual(self.c["original revision verification"], 3)
        self.assertEqual(len(self.release()), 8)

        self.c.clear()
        self.build()
        self.assertEqual(self.c, {})
        self.assertIn("변경된 빌드 입력이 없습니다", self.log.read_text(encoding="utf-8"))

        self.c.clear()
        put(self.editor / "FIELD/A.DAT.toml", b"A edited")
        self.build()
        for name in ("encoded DAT", "reference DAT read", "field parser", "native field codec"):
            self.assertEqual(self.c[name], 1, name)
        self.assertEqual(self.c["base DAT read"], 2)  # Editing and final indentation verification.
        self.assertEqual(self.c["alignment"], 1)
        for name in ("legacy menu", "scene", "kernel", "world", "runtime", "original revision verification"):
            self.assertEqual(self.c[name], 0, name)
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("FIELD/A.DAT.toml", log.replace("\\", "/"))
        self.assertIn("FIELD 대사: 새로 처리 1, 재사용 1", log)
        self.assertNotIn("재사용 |", log)
        self.assertNotIn("전체 모드", log)

        self.c.clear()
        put(self.pipeline / "tools/text/menu_ui.py", b"new menu tool")
        self.build()
        self.assertEqual(self.c["legacy menu"], 18)
        self.assertEqual(self.c["encoded DAT"], 0)
        self.assertEqual(self.c["base DAT read"], 0)
        self.assertEqual(self.c["reference DAT read"], 0)

        self.c.clear()
        put(self.pipeline / "tools/text/legacy_codebook.py", b"new shared encoder")
        self.build()
        self.assertEqual(self.c["encoded DAT"], 2)
        self.assertEqual(self.c["scene"], 3)
        self.assertEqual(self.c["kernel"], 3)

        self.c.clear()
        self.build(full=True)
        self.assertEqual(self.c["encoded DAT"], 2)
        self.assertEqual(self.c["scene"], 3)
        self.assertEqual(self.c["field parser"], 2)
        self.assertEqual(self.c["legacy menu"], 18)
        self.assertEqual(self.c["original revision verification"], 0)

    def test_choice_spacing_change_only_regenerates_edited_ask_maps(self):
        self.build()
        before = self.release()
        self.assertEqual(self.c["choice index"], 2)
        self.c.clear()
        put(self.pipeline / "tools/text/choice_spacing.py", b"new spacing rule")
        self.build()
        self.assertEqual(self.c, {"encoded DAT": 1, "base DAT read": 1, "reference DAT read": 1,
                                  "native field codec": 1})
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("FIELD 대사: 새로 처리 1, 재사용 1", log)
        self.assertIn("생성 완료 | FIELD 대사 (2, 'B.DAT')", log)
        self.assertEqual(self.release(), before)

    def test_field_keys_use_display_widths_not_pixels(self):
        self.build()
        comma = self.editor / "INIT/WINDOW.BIN/쉼표.png"
        self.c.clear()
        put(comma, b"newpixel")
        self.build()
        self.assertEqual(self.c["window"], 3)
        self.assertEqual(self.c["encoded DAT"], 0)
        self.assertEqual(self.c["reference DAT read"], 0)
        self.c.clear()
        put(comma, b"newwidth")
        self.build()
        self.assertEqual(self.c["encoded DAT"], 2)
        self.assertEqual(self.c["reference DAT read"], 2)

    def test_unrelated_menu_reuses_compiled_shared_runtime(self):
        from font import name_keyboard, name_keyboard_ext, name_mode, name_render, name_runtime, name_save
        from font import small_png, small_resource, small_runtime, world_names
        from text import battle_title, command_ui, kernel_ui, menu_catalog

        codes = {letter: letter.encode() for letter in "AB"}
        codes.update({letter: b"Z" for letter in menu_catalog.EXTENDED_MENU_GLYPHS})
        addresses = {name: 0x80012300 + i * 4 for i, name in enumerate((
            "world_named_copy", "world_party_copy", "equipment_mixed", "custom_button_draw",
            "small_draw", "native_limit_getter"))}
        views = {"NAMEMENU.MNU": {"a": "A"}, "STATMENU.MNU": {"a": "A"},
                 "BATTLE.X": menu_catalog.compile_view("BATTLE.X")}
        shared = SimpleNamespace(records=b"record", sidecar=b"", raw16=b"", labels=(),
                                 rare=(), label_ids={}, metadata={}, raw_data=b"small")
        font = (["A"], b"font", bytes([12]))
        assets = [("INIT", "KERNEL.BIN", b"kernel"), ("MENU", "NAMEMENU.MNU", b"initial names")]

        def counted(asset, value):
            def run(*args, **kwargs):
                self.c[asset] += 1
                return value(*args, **kwargs) if callable(value) else value
            return run

        def fixed_binary(raw, *args, **kwargs):
            return raw, {}

        class MenuDiscs(Discs):
            def file(self, group, name):
                lba, data = super().file(group, name)
                if name == "BATTLE.X":
                    data = (bytes(8) + gzip_compress(data, mtime=0)).ljust(64, b"\0")
                return lba, data

        with ExitStack() as st:
            def substitute(module, name, fn):
                st.enter_context(patch.object(module, name, side_effect=fn))

            substitute(name_build, "Disc", MenuDiscs)
            substitute(battle_title, "apply", lambda raw, _: raw)
            substitute(name_build, "install_shop_eot", lambda window: window)
            substitute(name_build, "menu_views", lambda p, **kwargs: views)
            substitute(name_build, "small_context", counted("small resource", ({"bank_lba": 9}, shared)))
            substitute(name_build, "kernel_records", counted("relocated KERNEL", b"kernel sectors"))
            substitute(small_resource, "SmallResource", lambda *args: shared)
            substitute(small_png, "apply_window", lambda p, b: b)
            substitute(name_runtime, "build_charset", lambda *args: name_runtime.Charset(codes, (), b"font glyphs"))
            substitute(name_runtime, "scratch_tile", lambda *args: b"tile")
            substitute(name_runtime, "plan_resident_kernel", counted("resident addresses", (b"", addresses, 0)))
            substitute(name_runtime, "kernel_payload", counted("KERNEL compression", (b"resident", addresses)))
            substitute(name_runtime, "resource_bytes", counted("font track", lambda charset, menu, lba, data:
                       (b"track", {"bank_lba": lba + name_keyboard_ext.LOAD_SIZE // current.DATA_SECTOR,
                                   "small_bank_lba": 9})))
            substitute(kernel, "archive", lambda *args: [SimpleNamespace(data=b"k")] * (max(i for i, _ in kernel.TABLES.values()) + 1))
            substitute(kernel, "strings", lambda b, n, *args: [SimpleNamespace(raw=b"A")] * n)
            substitute(kernel, "extended_ordinals", lambda b: ())
            substitute(scene, "extended_ordinals", lambda b: ())
            substitute(command_ui, "command_texts", lambda *args: ("A",) * 32)
            substitute(command_ui, "patch_asset", lambda a, raw, *args: (raw, []))
            substitute(kernel_ui, "font_context", lambda *args: (codes, {}))
            substitute(kernel_ui, "patch_asset", lambda a, raw: (raw, []))
            substitute(small_runtime, "compact_kernel_text", counted("KERNEL compaction", (b"compacted", {})))
            substitute(name_render, "patch_executable", counted("root renderer", (b"renderer", b"draw", {})))
            substitute(small_runtime, "patch_money_layout", fixed_binary)
            substitute(small_runtime, "patch_executable", fixed_binary)
            substitute(name_mode, "patch_executable", fixed_binary)
            substitute(name_mode, "patch_name_table", fixed_binary)
            substitute(name_save, "patch_menu", counted("save menu", fixed_binary))
            substitute(world_names, "patch_world", counted("world names", fixed_binary))
            substitute(default_names, "load", lambda p: ((), [(0, "A")]))
            substitute(name_keyboard_ext, "ordered_characters", lambda *args: ["A"])
            substitute(name_keyboard_ext, "bundle", counted("keyboard", b"menu bundle"))
            substitute(name_keyboard_ext, "latin_keys", lambda *args: [b"A"])
            substitute(name_keyboard, "source_coverage", lambda *args: {})
            substitute(menu_catalog, "font_context", lambda *args: (codes, {}))
            substitute(menu_catalog, "compile_view", lambda asset, view: view)
            substitute(menu_catalog, "slots", lambda asset: ())
            substitute(menu_catalog, "apply_asset", counted("menu encoded", lambda asset, raw, *args, values, **kwargs:
                       raw if asset != "STATMENU.MNU" else values["a"].encode()))

            with next((self.project / "OriginalROM").glob("*Disc 1*")).open("rb") as stream:
                disc = MenuDiscs(stream)
                with cache.BuildCache(self.project) as first:
                    build_name_assets(self.project, 1, disc, font, assets, cache=first, command_plans={})
                self.assertEqual(self.c["KERNEL compression"], 1)
                self.assertEqual(self.c["menu encoded"], 3)
                self.c.clear()
                views["STATMENU.MNU"]["a"] = "B"
                with cache.BuildCache(self.project) as second:
                    result, _, _, _ = build_name_assets(self.project, 1, disc, font, assets, cache=second, command_plans={})
                self.assertEqual(dict(((folder, asset), data) for folder, asset, data in result)["MENU", "STATMENU.MNU"], b"B")
                self.assertEqual(self.c, {"menu encoded": 1})

    def test_identical_fields_reuse_only_in_the_same_full_build(self):
        def same_plan(path, *, windows=None):
            if not path.name.startswith("A."):
                return {}
            return {number: {"A.DAT": {0: b"same"}} for number in (1, 2, 3)}

        with patch.object(field_edits, "load_manifest", side_effect=same_plan):
            for _ in range(2):
                self.c.clear()
                self.build(full=True)
                self.assertEqual(self.c["encoded DAT"], 1)
                self.assertEqual(self.c["alignment"], 2)  # Edited A and untouched B.
                log = self.log.read_text(encoding="utf-8")
                self.assertIn("FIELD 대사: 이번 실행의 동일 입력 재사용 2건", log)

    def test_identical_world_reuses_real_synthetic_txz_and_keeps_variants(self):
        raw = bytearray(world.BASE + world.TABLE_SIZE)
        first = 2 + 2 * world.COUNT
        pack_into("<H", raw, world.BASE, world.COUNT)
        for index in range(world.COUNT):
            pack_into("<H", raw, world.BASE + 2 + 2 * index, first + 2 * (index == 20))
        raw[world.BASE + first:world.BASE + first + 4] = b"\xff\xff\x01\xff"
        world_data = (pack("<II", len(raw), 0) + gzip_compress(raw, mtime=0)).ljust(DATA_SECTOR, b"\0")

        instructions = pack("<14H", world.PUSH, 8, world.PUSH, 149, world.PUSH, 20, world.PUSH, 41,
                            world.WINDOW, world.PUSH, 20, world.MESSAGE, 0, 0)
        table_start = 0x20
        script = bytearray(table_start + 0x400) + instructions
        pack_into("<II", script, 0x14, table_start - 4, len(script) - 4)
        compressed = lzss.compress(script)
        txz_data = (pack("<I", len(compressed)) + compressed).ljust(DATA_SECTOR, b"\0")
        base = SimpleNamespace(file=lambda folder, name: (0, world_data if name == "WORLD.BIN" else b"font"))
        fonts = ({"A": b"\x01"}, {}, {b"\x01": 12})
        plan = {20: (b"\x01", b"\x01", "AAA")}
        different = {20: (b"\x01", b"\x01", "AAAA")}

        with ExitStack() as mocks:
            mocks.enter_context(patch.object(world, "Disc", return_value=base))
            mocks.enter_context(patch.object(world, "fonts", return_value=fonts))
            mocks.enter_context(patch.object(world, "script_payloads", return_value={"WM.TXZ": bytes(txz_data)}))
            resized = mocks.enter_context(patch.object(world, "resize_scripts", wraps=world.resize_scripts))
            with cache.BuildCache(self.project, full=True) as shared:
                # Invoke the production implementation directly; setUp stubs it for the integration build.
                first_assets = build_world_assets(self.project, 1, base, None, plan, cache=shared)
                second_assets = build_world_assets(self.project, 2, base, None, plan, cache=shared)
                third_assets = build_world_assets(self.project, 3, base, None, different, cache=shared)
                self.assertEqual(shared.shared_hits["WORLD"], 1)
                self.assertEqual(resized.call_count, 2)
            self.assertEqual(first_assets, second_assets)
            self.assertNotEqual(first_assets, third_assets)
            name = "WM.TXZ"
            for packed, width in ((first_assets[-1][2], 52), (third_assets[-1][2], 64)):
                decoded, start, end = world.script_region(packed, name)
                self.assertEqual(world.script_calls(decoded, start, end)[20][0][2][-2:], (width, 41))

    def test_alignment_growing_within_sector_compacts_once(self):
        draft = b"field before alignment"
        revised = b"field after alignment!"
        layout = SimpleNamespace(raw=draft, references={0: []})
        checked = SimpleNamespace(raw=revised, references=layout.references)
        stored = pack("<I", 1).ljust(64, b"\0")
        original_align = build_align_field
        with ExitStack() as mocks:
            read = mocks.enter_context(patch.object(line_layout.review, "read_field", side_effect=(layout, checked)))
            mocks.enter_context(patch.object(line_layout, "align_strings", return_value=(revised, 1)))
            mocks.enter_context(patch.object(lzss, "patch_literals_and_references", return_value=None))
            mocks.enter_context(patch.object(lzss, "compress", return_value=b"x" * 90))
            compact = mocks.enter_context(patch.object(lzss, "compress_compact", return_value=b"y" * 70))
            actual = original_align("A.DAT", stored, stored, {}, True)
        self.assertEqual(actual, pack("<I", 70) + b"y" * 70)
        compact.assert_called_once_with(revised)
        self.assertEqual(read.call_count, 2)  # Edited field and output, no unused original layout.

    def test_partial_failure_reuses_success_and_logs(self):
        self.build()
        old = self.release()
        put(self.editor / "BATTLE/SCENE.BIN.json", b"changed")
        self.fail_disc = 2
        with self.assertRaisesRegex(ValueError, "fixture SCENE failure"):
            self.build(full=True)
        self.assertEqual(self.release(), old)
        log = self.log.read_text(encoding="utf-8")
        for detail in ("자산 실패 | SCENE 2", "Traceback", "fixture stderr", "빌드 실패"):
            self.assertIn(detail, log)

        self.c.clear()
        self.fail_disc = None
        self.build()
        self.assertEqual(self.c["scene"], 2)
        self.assertEqual(self.c["original revision verification"], 0)
        self.assertIn("SCENE: 새로 처리 2, 재사용 1", self.log.read_text(encoding="utf-8"))
        self.assertNotEqual(self.release(), old)

    def test_staged_validation_and_replacement_rollback(self):
        self.build()
        old = self.release()
        pending = dict.fromkeys(old, b"synthetic revised release")
        with patch.object(stage, "verify", side_effect=ValueError("invalid staged release")):
            with self.assertRaisesRegex(ValueError, "invalid staged release"):
                current.commit_release(None, self.output, pending)
        self.assertEqual(self.release(), old)

        move = current.replace
        staged = 0

        def interrupt(source, target):
            nonlocal staged
            if source.parent.name.startswith(".ff7-publish-"):
                staged += 1
                if staged == 4:
                    raise OSError("fixture fourth replacement failed")
            move(source, target)

        with patch.object(stage, "verify"), patch.object(current, "replace", side_effect=interrupt):
            with self.assertRaisesRegex(OSError, "fourth replacement"):
                current.commit_release(None, self.output, pending)
        self.assertEqual(self.release(), old)
        self.assertEqual(list(self.project.glob(".ff7-publish-*")), [])

    def test_interruption_is_logged(self):
        with patch.object(current, "prepare", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.build()
        self.assertFalse(self.output.exists())
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("Traceback", log)
        self.assertIn("빌드 중단", log)


if __name__ == "__main__":
    main()
