import argparse
import json
from datetime import datetime
from pathlib import Path
from struct import error

from common.disc import Disc, image_path, open_base
from common.paths import EDITED, WORK
from font.psx_pages import dialogue_source, read_glyph_source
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


def review_options(commands):
    review = commands.add_parser("review-text", help="compare field text before applying translation edits")
    review.add_argument("--field", action="append", default=[], help="one FIELD .DAT file; repeat to choose more")
    review.add_argument("--for-build", action="store_true", help="export an editable draft for the reviewed dialogue build")
    review.add_argument("--revision", type=Path, help="extract readable dialogue from a built PPF folder")
    review.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Text-Review")
    opening_review = commands.add_parser("review-opening", help="extract the first reactor mission and its encounters")
    opening_input = opening_review.add_mutually_exclusive_group(required=True)
    opening_input.add_argument("--revision", type=Path, help="built Korean PPF folder")
    opening_input.add_argument("--for-build", action="store_true", help="prepare editable draft entries for the builder")
    opening_review.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Opening-Review")
    kernel_review = commands.add_parser("review-kernel", help="compare names and descriptions in the PS1 kernel")
    kernel_review.add_argument("--table", action="append", default=[], help="one kernel text table; repeat to choose more")
    kernel_review.add_argument("--font-source", type=Path)
    kernel_review.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Kernel-Review")
    scene_review = commands.add_parser("review-scene", help="compare PS1 enemies, attacks, and battle messages")
    scene_review.add_argument("--font-source", type=Path)
    scene_review.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Scene-Review")
    world_review = commands.add_parser("review-world", help="compare PS1 world map names and event text")
    world_review.add_argument("--font-source", type=Path)
    world_review.add_argument("--out", type=Path, default=ROOT.parent / WORK / "World-Review")
    chocobo_review = commands.add_parser("review-chocobo", help="compare PS1 chocobo race names and prize labels")
    chocobo_review.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Chocobo-Review")


def run_review(project, args):
    if args.command == "review-text":
        from text import review

        print(review.export(project, args.out.resolve(), args.field, for_build=args.for_build, revision=args.revision))
    elif args.command == "review-opening":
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
        from text import kernel

        unknown = sorted(set(args.table) - kernel.TABLES.keys())
        if unknown:
            raise ValueError(f"unknown kernel text tables: {', '.join(unknown)}")
        source = args.font_source or dialogue_source(project / "Pipeline")
        print(kernel.export(project, args.out.resolve(), args.table, read_glyph_source(source)))
    elif args.command in ("review-scene", "review-world"):
        from text import scene, world

        source = args.font_source or dialogue_source(project / "Pipeline")
        module = scene if args.command == "review-scene" else world
        print(module.export(project, args.out.resolve(), read_glyph_source(source)))
    elif args.command == "review-chocobo":
        from text import chocobo

        print(chocobo.export(project, args.out.resolve()))


def font_options(commands):
    font = commands.add_parser("font", help="make and check PS1 glyph source and native atlas extracts")
    font.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/gulim.ttc"))
    font.add_argument("--out", type=Path, default=DIALOGUE_FONT)
    font_psx = commands.add_parser("font-psx", help="build the VRAM glyph and CLUT hardware test")
    font_psx.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_psx.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Font-PS1")
    font_psx.add_argument("--bank", type=int, default=0)
    font_psx.add_argument("--native-cache", action="store_true", help="also test a blank Korean native font plane")
    font_menu = commands.add_parser("font-menu-test", help="build a Disc 1 with an experimental title glyph overlay")
    font_menu.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_menu.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Font-Menu-Test")
    font_menu.add_argument("--sample")
    font_menu.add_argument("--disc-bank", type=Path, help="load one sample from an appended FF7 LZSS glyph bank")
    font_field = commands.add_parser("font-field-test", help="display map-loaded glyphs in the native field dialogue")
    font_field.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_field.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Font-Field-Multi")
    font_field.add_argument("--sample", default="힝뛴값삶")
    font_cd = commands.add_parser("font-cd", help="pack the full glyph bank into independently readable CD sectors")
    font_cd.add_argument("--source", type=Path, default=DIALOGUE_FONT)
    font_cd.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Font-CD")
    font_cd.add_argument("--verify-native", action="store_true", help="verify using the Japanese PS1 LZSS routine")


def run_font(project, args):
    if args.command == "font":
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


def graphics_options(commands):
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
    prompts.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Graphics" / "DiscPrompts")
    condor = commands.add_parser("condor-graphics", help="prepare editable Korean Fort Condor textures")
    condor.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Graphics" / "Condor")
    snowboard = commands.add_parser("snowboard-graphics", help="prepare editable Korean snowboard textures")
    snowboard.add_argument("--out", type=Path, default=ROOT.parent / WORK / "Graphics" / "Snowboard")


def run_graphics(project, args):
    if args.command == "graphics":
        from graphics import stage

        out = args.out or ROOT.parent / WORK / "Graphics" / f"Disc{args.disc}-{args.asset.replace('/', '-')}"
        report = stage.inspect(project, args.disc, args.asset, out.resolve())
        print("Extracted textures", {name: len(info["textures"]) for name, info in report["variants"].items()})
    elif args.command == "graphics-workspace":
        from graphics import workspace

        output = args.out or project / "Pipeline" / EDITED / workspace.GALLERY
        workspace.export(project, output.resolve(), args.asset)
    elif args.command == "field-graphics":
        from graphics import field_background

        asset = args.asset.upper()
        out = args.out or ROOT.parent / WORK / "Graphics" / f"Disc{args.disc}-{asset.replace('/', '-')}"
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


def custom_build_options(commands):
    for name in ("build", "verify", "rebuild-graphics"):
        graphics = name == "rebuild-graphics"
        help_text = "build from the editable PNGs" if graphics else f"{name} a playable revision"
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--out", type=Path, required=not graphics)
        command.add_argument("--ppf", action="store_true", help="use overlay format")
        command.add_argument("--graphics-edits", action="append", type=Path, help="PNG edit manifest (repeatable)")
        command.add_argument("--reviewed-dialogue", action="store_true")
        for asset in ("field", "kernel", "scene", "world", "chocobo"):
            command.add_argument(f"--{asset}-edits", type=Path, action="append" if asset == "field" else "store")
        command.add_argument("--default-names", action="store_true")
        if not graphics:
            command.add_argument("--opening-only", action="store_true", help="apply only the opening dialogue changes")
            command.add_argument("--font-source", type=Path)


def run_custom_build(project, args):
    from build import stage

    options = vars(args).copy()
    command = options.pop("command")
    options.pop("project")
    output = options.pop("out")
    ppf = options.pop("ppf")
    if command == "rebuild-graphics":
        if not options["graphics_edits"]:
            folder = project / "Pipeline" / EDITED / "MOVIE"
            options["graphics_edits"] = tuple(sorted(folder.glob("DISK*.LZS/edits.json")))
            if not options["graphics_edits"]:
                raise ValueError("no disc-swap graphics found; supply --graphics-edits")
        if output is None:
            output = ROOT.parent / WORK / datetime.now().strftime("Graphics-%Y%m%d-%H%M%S")
    if command == "verify":
        stage.verify(stage.prepare(project, **options), output.resolve(), ppf)
    else:
        stage.build(project, output.resolve(), ppf, **options)
        if command == "rebuild-graphics":
            print(output.resolve() / f"{stage.STEM}.m3u")


def main():
    cli = argparse.ArgumentParser(description="Local FF7 PS1 Korean revision pipeline")
    cli.add_argument("--project", type=Path, default=ROOT.parent)
    commands = cli.add_subparsers(dest="command", required=True)
    current = commands.add_parser("current", help="build the single playable revision from the edit tree")
    current.add_argument("--full", action="store_true", help="rebuild all assets from the original discs")
    current.add_argument("--jobs", type=int, choices=(1, 2, 3), default=3,
                         help="number of discs to process in parallel (default: 3; 1 is serial)")
    commands.add_parser("final-images", help="make three complete PS1 disc images from the published build")
    raw_asset = commands.add_parser("extract-original", help="extract an unmodified file at its disc path")
    raw_asset.add_argument("asset")
    raw_asset.add_argument("--disc", choices=(1, 2, 3), type=int, default=1)
    raw_asset.add_argument("--japanese", action="store_true")
    commands.add_parser("opening", help="compare the original and patched opening bytecode")
    review_options(commands)
    font_options(commands)
    graphics_options(commands)
    custom_build_options(commands)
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
        elif args.command.startswith("review-"):
            run_review(project, args)
        elif args.command == "font" or args.command.startswith("font-"):
            run_font(project, args)
        elif args.command in ("build", "verify", "rebuild-graphics"):
            run_custom_build(project, args)
        else:
            run_graphics(project, args)
    except (OSError, ValueError, KeyError, error) as exc:
        cli.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
