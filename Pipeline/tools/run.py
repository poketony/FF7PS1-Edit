import argparse
import json
from datetime import datetime
from pathlib import Path
from struct import error

from common.disc import Disc, image_path, open_base
from common.paths import EDITED, WORK
from font.psx_pages import dialogue_source
from opening import stage as opening


ROOT = Path(__file__).resolve().parents[1]
DIALOGUE_FONT = dialogue_source(ROOT)
OPENING_FIELDS = tuple(f"{name}.DAT" for name in (
    "MD1STIN", "MD1_1", "MD1_2", "NRTHMK", "NMKIN_1", "ELEVTR1",
    "NMKIN_2", "NMKIN_3", "NMKIN_4", "NMKIN_5", "MD8_4", "MD8_1",
))
# Scripted fights and enabled encounter tables in the first reactor mission.
OPENING_FORMATIONS = range(300, 325)


def opening_report(project):
    entries = {}
    for n in (1, 2, 3):
        jp_path = image_path(project / "OriginalROM-JP", n, required=False)
        if jp_path is not None:
            with jp_path.open("rb") as stream:
                opening.verify_reference(Disc(stream).file("FIELD", opening.NAME)[1])
        path = image_path(project / "OriginalROM", n)
        with open_base(path, n) as stream:
            disc = Disc(stream)
            _, data = disc.file("FIELD", opening.NAME)
            opening.verify_output(opening.apply(data, n))
        entries[n] = {
            "reference": jp_path.name if jp_path else None,
            "patched_script_verified": True,
        }
    return entries


def main():
    cli = argparse.ArgumentParser(description="Local FF7 PS1 Korean revision pipeline")
    cli.add_argument("--project", type=Path, default=ROOT.parent)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("opening", help="compare the original and patched opening bytecode")
    current = commands.add_parser("current", help="build the single playable revision from the edit tree")
    current.add_argument("--full", action="store_true", help="rebuild all assets from the original discs")
    current.add_argument("--jobs", type=int, choices=(1, 2, 3), default=3,
                         help="number of discs to process in parallel (default: 3; 1 is serial)")
    commands.add_parser("final-images", help="make three complete PS1 disc images from the published build")
    raw_asset = commands.add_parser("extract-original", help="extract an unmodified file at its disc path")
    raw_asset.add_argument("asset")
    raw_asset.add_argument("--disc", choices=(1, 2, 3), type=int, default=1)
    raw_asset.add_argument("--japanese", action="store_true")
    review = commands.add_parser("review-text", help="compare field text before applying translation edits")
    review.add_argument("--field", action="append", default=[], help="one FIELD .DAT file; repeat to choose more")
    review.add_argument("--for-build", action="store_true", help="export an editable draft for the reviewed dialogue build")
    review.add_argument("--revision", type=Path, help="extract readable dialogue from a built PPF folder")
    review.add_argument("--out", type=Path, default=ROOT / WORK / "Text-Review")
    opening_review = commands.add_parser("review-opening", help="extract the first reactor mission and its encounters")
    opening_input = opening_review.add_mutually_exclusive_group(required=True)
    opening_input.add_argument("--revision", type=Path, help="built Korean PPF folder")
    opening_input.add_argument("--for-build", action="store_true", help="prepare editable draft entries for the builder")
    opening_review.add_argument("--out", type=Path, default=ROOT / WORK / "Opening-Review")
    kernel_review = commands.add_parser("review-kernel", help="compare names and descriptions in the PS1 kernel")
    kernel_review.add_argument("--table", action="append", default=[], help="one kernel text table; repeat to choose more")
    kernel_review.add_argument("--font-source", type=Path)
    kernel_review.add_argument("--out", type=Path, default=ROOT / WORK / "Kernel-Review")
    scene_review = commands.add_parser("review-scene", help="compare PS1 enemies, attacks, and battle messages")
    scene_review.add_argument("--font-source", type=Path)
    scene_review.add_argument("--out", type=Path, default=ROOT / WORK / "Scene-Review")
    world_review = commands.add_parser("review-world", help="compare PS1 world map names and event text")
    world_review.add_argument("--font-source", type=Path)
    world_review.add_argument("--out", type=Path, default=ROOT / WORK / "World-Review")
    chocobo_review = commands.add_parser("review-chocobo", help="compare PS1 chocobo race names and prize labels")
    chocobo_review.add_argument("--out", type=Path, default=ROOT / WORK / "Chocobo-Review")
    font = commands.add_parser("font", help="make and check PS1 glyph source and native atlas extracts")
    font.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/gulim.ttc"))
    font.add_argument("--out", type=Path, default=DIALOGUE_FONT)
    font_psx = commands.add_parser("font-psx", help="build the VRAM glyph and CLUT hardware test")
    font_psx.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_psx.add_argument("--out", type=Path, default=ROOT / WORK / "Font-PS1")
    font_psx.add_argument("--bank", type=int, default=0)
    font_psx.add_argument("--native-cache", action="store_true", help="also test a blank Korean native font plane")
    font_menu = commands.add_parser("font-menu-test", help="build a Disc 1 with an experimental title glyph overlay")
    font_menu.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_menu.add_argument("--out", type=Path, default=ROOT / WORK / "Font-Menu-Test")
    font_menu.add_argument("--sample")
    font_menu.add_argument("--disc-bank", type=Path, help="load one sample from an appended FF7 LZSS glyph bank")
    font_field = commands.add_parser("font-field-test", help="display map-loaded glyphs in the native field dialogue")
    font_field.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_field.add_argument("--out", type=Path, default=ROOT / WORK / "Font-Field-Multi")
    font_field.add_argument("--sample", default="힝뛴값삶")
    font_cd = commands.add_parser("font-cd", help="pack the full glyph bank into independently readable CD sectors")
    font_cd.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_cd.add_argument("--out", type=Path, default=ROOT / WORK / "Font-CD")
    font_cd.add_argument("--verify-native", action="store_true", help="verify using the Japanese PS1 LZSS routine")
    graphics = commands.add_parser("graphics", help="export base and Japanese textures for review")
    graphics.add_argument("asset", help="ISO file path such as MINI/CONDOR3.LZS")
    graphics.add_argument("--disc", choices=(1, 2, 3), type=int, default=1)
    graphics.add_argument("--out", type=Path)
    field_graphics = commands.add_parser("field-graphics", help="export editable PS1 field background layers")
    field_graphics.add_argument("asset", help="ISO file path such as FIELD/MRKT1.MIM")
    field_graphics.add_argument("--disc", choices=(1, 2, 3), type=int, default=1)
    field_graphics.add_argument("--out", type=Path)
    workspace = commands.add_parser("graphics-workspace", help="extract both versions into the editable graphics gallery")
    workspace.add_argument("--asset", action="append", default=[])
    workspace.add_argument("--out", type=Path)
    prompts = commands.add_parser("disc-prompts", help="prepare Korean disc-swap graphics and an edit manifest")
    prompts.add_argument("--out", type=Path, default=ROOT / WORK / "Graphics" / "DiscPrompts")
    condor = commands.add_parser("condor-graphics", help="prepare editable Korean Fort Condor textures")
    condor.add_argument("--out", type=Path, default=ROOT / WORK / "Graphics" / "Condor")
    snowboard = commands.add_parser("snowboard-graphics", help="prepare editable Korean snowboard textures")
    snowboard.add_argument("--out", type=Path, default=ROOT / WORK / "Graphics" / "Snowboard")
    rebuild = commands.add_parser("rebuild-graphics", help="build from the editable PNGs")
    rebuild.add_argument("--out", type=Path)
    rebuild.add_argument("--ppf", action="store_true")
    rebuild.add_argument("--graphics-edits", action="append", type=Path, help="select one or more graphics manifests")
    rebuild.add_argument("--reviewed-dialogue", action="store_true")
    rebuild.add_argument("--field-edits", action="append", type=Path)
    rebuild.add_argument("--kernel-edits", type=Path)
    rebuild.add_argument("--scene-edits", type=Path)
    rebuild.add_argument("--world-edits", type=Path)
    rebuild.add_argument("--chocobo-edits", type=Path)
    rebuild.add_argument("--default-names", action="store_true")
    for name in ("build", "verify"):
        command = commands.add_parser(name, help=f"{name} a playable revision")
        command.add_argument("--out", type=Path, required=True)
        command.add_argument("--ppf", action="store_true", help="use overlay format")
        command.add_argument("--opening-only", action="store_true", help="omit the already-tested revision 2 dialogue edits")
        command.add_argument("--graphics-edits", action="append", type=Path,
                             help="approved Japanese image regions in one or more JSON manifests")
        command.add_argument("--reviewed-dialogue", action="store_true", help="include wording checked against the Japanese script")
        command.add_argument("--field-edits", action="append", type=Path, help="apply verified field text edits from one or more JSON files")
        command.add_argument("--kernel-edits", type=Path, help="apply verified kernel names or descriptions from a JSON file")
        command.add_argument("--scene-edits", type=Path, help="apply verified battle scene text edits from a JSON file")
        command.add_argument("--world-edits", type=Path, help="apply verified world map text edits from a JSON file")
        command.add_argument("--chocobo-edits", type=Path, help="apply racer name edits and synchronize prizes with the kernel")
        command.add_argument("--default-names", action="store_true", help="apply the official Korean default character names")
        command.add_argument("--font-source", type=Path, help="glyph source folder for field or kernel text edits")
    args = cli.parse_args()
    project = args.project.resolve()
    try:
        if args.command == "opening":
            print(json.dumps(opening_report(project), ensure_ascii=False, indent=2))
        elif args.command == "current":
            from build.current import build

            result = build(project, full=args.full, jobs=args.jobs)
            if result is not None:
                print(result)
        elif args.command == "final-images":
            from build.final_images import export

            print(export(project))
        elif args.command == "extract-original":
            from build.current import extract_original

            print(extract_original(project, args.disc, args.asset, args.japanese))
        elif args.command == "review-text":
            from text import review

            print(review.export(project, args.out.resolve(), args.field, for_build=args.for_build, revision=args.revision))
        elif args.command == "review-opening":
            from font.psx_pages import read_glyph_source
            from text import review, scene

            output = args.out.resolve()
            if output.exists():
                raise ValueError(f"choose a new output folder: {output}")
            revision = args.revision.resolve() if args.revision is not None else None
            font = read_glyph_source(dialogue_source(project / "Pipeline"))
            print(review.export(project, output / "field", OPENING_FIELDS,
                                for_build=args.for_build, revision=revision))
            print(scene.export(project, output / "battle", font, formations=OPENING_FORMATIONS, revision=revision))
        elif args.command == "review-kernel":
            from font.psx_pages import read_glyph_source
            from text import kernel

            unknown = sorted(set(args.table) - kernel.TABLES.keys())
            if unknown:
                raise ValueError(f"unknown kernel text tables: {', '.join(unknown)}")
            source = args.font_source or dialogue_source(project / "Pipeline")
            print(kernel.export(project, args.out.resolve(), args.table, read_glyph_source(source)))
        elif args.command == "review-scene":
            from font.psx_pages import read_glyph_source
            from text import scene

            source = args.font_source or dialogue_source(project / "Pipeline")
            print(scene.export(project, args.out.resolve(), read_glyph_source(source)))
        elif args.command == "review-world":
            from font.psx_pages import read_glyph_source
            from text import world

            source = args.font_source or dialogue_source(project / "Pipeline")
            print(world.export(project, args.out.resolve(), read_glyph_source(source)))
        elif args.command == "review-chocobo":
            from text import chocobo

            print(chocobo.export(project, args.out.resolve()))
        elif args.command == "font":
            from font import stage

            report = stage.generate(project, args.font, args.out.resolve())
            print(json.dumps(report, indent=2))
        elif args.command == "font-psx":
            from font import psx_test

            print(psx_test.build(args.source.resolve(), args.out.resolve(), args.bank,
                                 project if args.native_cache else None))
        elif args.command == "font-menu-test":
            from font import menu_test

            bank = args.disc_bank.resolve() if args.disc_bank else None
            sample = args.sample if args.sample is not None else ("힝" if bank else "뛴힝A")
            print(menu_test.build(project, args.source.resolve(), sample, args.out.resolve(), bank))
        elif args.command == "font-field-test":
            from font import field_test

            print(field_test.build(project, args.source.resolve(), args.sample, args.out.resolve()))
        elif args.command == "font-cd":
            from font import disc_bank

            print(disc_bank.build(args.source.resolve(), args.out.resolve(), project if args.verify_native else None))
        elif args.command == "graphics":
            from graphics import stage

            out = args.out or ROOT / WORK / "Graphics" / f"Disc{args.disc}-{args.asset.replace('/', '-')}"
            report = stage.inspect(project, args.disc, args.asset, out.resolve())
            print("Extracted textures", {name: len(info["textures"]) for name, info in report["variants"].items()})
        elif args.command == "graphics-workspace":
            from graphics import workspace

            output = args.out or project / "Pipeline" / EDITED / workspace.GALLERY
            workspace.export(project, output.resolve(), args.asset)
        elif args.command == "field-graphics":
            from graphics import field_background

            asset = args.asset.upper()
            out = args.out or ROOT / WORK / "Graphics" / f"Disc{args.disc}-{asset.replace('/', '-')}"
            layers = field_background.inspect(project, args.disc, asset, out.resolve())
            print(f"Extracted {len(layers)} editable layers to {out.resolve()}")
        elif args.command == "disc-prompts":
            from graphics.disc_prompts import generate

            print(generate(project, args.out.resolve()))
        elif args.command == "condor-graphics":
            from graphics.condor import generate

            print(generate(project, args.out.resolve()))
        elif args.command == "snowboard-graphics":
            from graphics.snowboard import generate

            print(generate(project, args.out.resolve()))
        elif args.command == "rebuild-graphics":
            from build import stage

            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            output = (args.out or ROOT / WORK / f"Graphics-{timestamp}").resolve()
            edited = project / "Pipeline" / EDITED
            prompts = tuple(sorted((edited / "MOVIE").glob("DISK*.LZS/edits.json")))
            if not args.graphics_edits and not prompts:
                raise ValueError("no disc-swap graphics found; supply --graphics-edits")
            stage.build(
                project, output, args.ppf,
                graphics_edits=args.graphics_edits or prompts,
                reviewed_dialogue=args.reviewed_dialogue, field_edits=args.field_edits, kernel_edits=args.kernel_edits,
                default_names=args.default_names, scene_edits=args.scene_edits, world_edits=args.world_edits,
                chocobo_edits=args.chocobo_edits,
            )
            print(output / f"{stage.STEM}.m3u")
        else:
            from build import stage

            if args.command == "build":
                stage.build(project, args.out.resolve(), args.ppf, args.opening_only,
                            args.graphics_edits, args.reviewed_dialogue, args.field_edits, args.font_source,
                            args.kernel_edits, args.default_names, args.scene_edits, args.world_edits, args.chocobo_edits)
            else:
                prepared = stage.prepare(project, args.opening_only, args.graphics_edits,
                                         args.reviewed_dialogue, args.field_edits, args.font_source,
                                         args.kernel_edits, args.default_names, args.scene_edits, args.world_edits,
                                         args.chocobo_edits)
                stage.verify(prepared, args.out.resolve(), args.ppf)
    except (OSError, ValueError, KeyError, error) as exc:
        cli.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
