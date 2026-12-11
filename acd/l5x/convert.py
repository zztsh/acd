import argparse
from pathlib import Path
from typing import List
from xml.dom import minidom


def find_acd_files(input_path: Path, recursive: bool) -> List[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() != ".acd":
            raise ValueError(f"Input file must end with .ACD: {input_path}")
        return [input_path]

    if not input_path.is_dir():
        raise ValueError(f"Input path does not exist: {input_path}")

    iterator = input_path.rglob("*") if recursive else input_path.iterdir()
    files = [path for path in iterator if path.is_file() and path.suffix.lower() == ".acd"]
    files.sort()

    if len(files) == 0:
        raise ValueError(f"No .ACD files found in: {input_path}")

    return files


def get_output_file(
    input_file: Path,
    input_root: Path,
    output_path: Path,
    multiple_inputs: bool,
) -> Path:
    if multiple_inputs:
        relative = input_file.relative_to(input_root).with_suffix(".L5X")
        return output_path / relative

    if output_path.suffix.lower() == ".l5x":
        return output_path

    return output_path / f"{input_file.stem}.L5X"


def render_xml(xml_text: str, pretty: bool) -> str:
    if not pretty:
        return xml_text
    return minidom.parseString(xml_text).toprettyxml(indent="   ")


def convert_file(input_file: Path, output_file: Path, temp_dir: str, pretty: bool) -> None:
    try:
        from acd.l5x.export_l5x import ExportL5x
    except ModuleNotFoundError as exc:
        module_name = exc.name or "unknown module"
        raise RuntimeError(
            "Missing Python dependency required for conversion "
            f"({module_name}). Install project dependencies first."
        ) from exc

    exporter = ExportL5x(input_file, temp_dir)
    xml_text = render_xml(exporter.project.to_xml(), pretty)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(xml_text, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert Rockwell ACD files to L5X files."
    )
    parser.add_argument("input", help="Input .ACD file or directory")
    parser.add_argument(
        "output",
        help="Output .L5X file (single input) or output directory (directory input)",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Recursively search subdirectories when input is a directory",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print output XML (slower, larger files)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing output files",
    )
    parser.add_argument(
        "--temp-dir",
        default="build",
        help="Working directory used while reading ACD databases (default: build)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    input_files = find_acd_files(input_path, args.recursive)

    multiple_inputs = input_path.is_dir() or len(input_files) > 1
    if multiple_inputs:
        output_path.mkdir(parents=True, exist_ok=True)

    input_root = input_path if input_path.is_dir() else input_path.parent

    for input_file in input_files:
        output_file = get_output_file(input_file, input_root, output_path, multiple_inputs)
        if output_file.exists() and not args.overwrite:
            raise FileExistsError(
                f"Output file exists (use --overwrite): {output_file}"
            )
        print(f"Converting {input_file} -> {output_file}")
        try:
            convert_file(input_file, output_file, args.temp_dir, args.pretty)
        except Exception as exc:
            print(f"ERROR: {exc}")
            return 1

    print(f"Converted {len(input_files)} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
