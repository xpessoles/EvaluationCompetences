import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

import fitz
import cv2
import numpy
from pypdf import PdfReader, PdfWriter


def natural_name(path: Path) -> list:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]


def merge_scans(input_dir: Path, output_pdf: Path) -> list[Path]:
    excluded_dirs = {input_dir / "tmp", input_dir / "output"}
    scans = sorted(
        (
            path for path in input_dir.glob("*.pdf")
            if path.is_file() and path.parent not in excluded_dirs
        ),
        key=natural_name,
    )
    if not scans:
        raise RuntimeError("Aucun fichier source correspondant a 1*.pdf n'a ete trouve.")

    writer = PdfWriter()
    for scan in scans:
        reader = PdfReader(str(scan))
        for page in reader.pages:
            writer.add_page(page)
    with output_pdf.open("wb") as destination:
        writer.write(destination)
    return scans


def split_half_pages(source_pdf: Path, destination_dir: Path) -> list[Path]:
    reader = PdfReader(str(source_pdf))
    pages = []

    for source_index, source_page in enumerate(reader.pages):
        x0 = float(source_page.mediabox.left)
        x1 = float(source_page.mediabox.right)
        y0 = float(source_page.mediabox.bottom)
        y1 = float(source_page.mediabox.top)
        midpoint = x0 + (x1 - x0) / 2

        for side_index, (left, right) in enumerate(((x0, midpoint), (midpoint, x1)), start=1):
            writer = PdfWriter()
            page = reader.pages[source_index]
            page.cropbox.lower_left = (left, y0)
            page.cropbox.upper_right = (right, y1)
            page.mediabox.lower_left = (left, y0)
            page.mediabox.upper_right = (right, y1)
            writer.add_page(page)
            page_number = source_index * 2 + side_index
            page_path = destination_dir / f"pg_{page_number:04d}.pdf"
            with page_path.open("wb") as destination:
                writer.write(destination)
            pages.append(page_path)

    return pages


def reorder_pages(destination_dir: Path) -> list[Path]:
    pages = sorted(destination_dir.glob("pg_*.pdf"), key=natural_name)
    reordered = []

    for block_start in range(0, len(pages), 4):
        block = pages[block_start:block_start + 4]
        if len(block) == 4:
            block = [block[1], block[2], block[3], block[0]]
        reordered.extend(block)

    for index, source in enumerate(reordered):
        destination = destination_dir / f"page_{index:04d}.pdf"
        if source != destination:
            source.replace(destination)

    return sorted(destination_dir.glob("page_*.pdf"), key=natural_name)


def decode_qr(pdf_path: Path, dpi: int) -> str | None:
    document = fitz.open(pdf_path)
    pixmap = document[0].get_pixmap(dpi=dpi, alpha=False)
    image = numpy.frombuffer(pixmap.samples, dtype=numpy.uint8).reshape(
        pixmap.height, pixmap.width, pixmap.n
    )
    if pixmap.n == 4:
        image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)
    elif pixmap.n == 1:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    detector = cv2.QRCodeDetector()
    payload, _, _ = detector.detectAndDecode(image)
    document.close()
    return payload.replace("\ufeff", "").strip() if payload else None


def safe_student_name(payload: str) -> str:
    name = payload.replace("\ufeff", "").strip()
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = name.rstrip(". ")
    if not name:
        raise RuntimeError("Un QR code contient une valeur vide.")
    if name in {".", ".."}:
        raise RuntimeError("Un QR code contient un nom d'etudiant invalide.")
    return name


def run(input_dir: Path, output_dir: Path, dpi: int) -> int:
    input_dir = input_dir.resolve()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    for child in (output_dir / "pages", output_dir / "students"):
        if child.exists():
            shutil.rmtree(child)
    for final_pdf in output_dir.glob("*.pdf"):
        final_pdf.unlink()

    with tempfile.TemporaryDirectory(prefix="parsing_", dir=input_dir) as temporary:
        temp_dir = Path(temporary)
        merged_pdf = temp_dir / "copiesA3.pdf"
        pages_dir = temp_dir / "pages"
        pages_dir.mkdir()

        scans = merge_scans(input_dir, merged_pdf)
        split_half_pages(merged_pdf, pages_dir)
        pages = reorder_pages(pages_dir)

        print(f"{len(scans)} fichier(s) source fusionne(s).")
        print(f"{len(pages)} page(s) A4 generee(s).")

        qr_pages = {}
        for index, page in enumerate(pages):
            payload = decode_qr(page, dpi)
            if payload:
                qr_pages[index] = safe_student_name(payload)

        student_outputs = {}
        current_student = None
        unassigned = 0

        for index, page in enumerate(pages):
            if index in qr_pages:
                current_student = qr_pages[index]
                student_outputs.setdefault(current_student, [])
            if current_student is None:
                unassigned += 1
                continue
            student_outputs[current_student].append(page)

        if unassigned:
            print(f"Avertissement: {unassigned} page(s) precedente(s) au premier QR code ignoree(s).")

        for student_name, student_pages in student_outputs.items():
            writer = PdfWriter()
            for student_page_index, page in enumerate(student_pages):
                reader = PdfReader(str(page))
                output_page = reader.pages[0]
                if student_page_index % 4 in (1, 2):
                    output_page.rotate(180)
                writer.add_page(output_page)
            final_pdf = output_dir / f"{student_name}.pdf"
            with final_pdf.open("wb") as destination:
                writer.write(destination)
            print(f"Etudiant {student_name}: {len(student_pages)} page(s)")

        print(f"Termine: {len(student_outputs)} copie(s) produite(s).")
        print(f"Resultats dans: {output_dir}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Preparation des copies PDF scannees pour Windows.")
    parser.add_argument("--input", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args()

    input_dir = args.input.resolve()
    output_dir = args.output.resolve() if args.output else input_dir / "output"
    try:
        return run(input_dir, output_dir, args.dpi)
    except Exception as error:
        print(f"Erreur: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
