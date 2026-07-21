#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from io import BytesIO
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import pdfplumber
from PIL import Image, ImageChops, ImageOps

CAPTION_RE = re.compile(r"^(Figure|Fig\.|Table)\s+([A-Za-z]?\d+)\b[.\s:]*", re.IGNORECASE)


def normalize_cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value).replace("\x00", "").strip()


def normalize_text(text: str) -> str:
    return " ".join(text.replace("\x00", " ").split())


def rect_to_list(rect: fitz.Rect) -> list[float]:
    return [round(rect.x0, 2), round(rect.y0, 2), round(rect.x1, 2), round(rect.y1, 2)]


def ensure_dir(path: Path | None) -> Path | None:
    if path is None:
        return None
    path.mkdir(parents=True, exist_ok=True)
    return path


def extract_tables(pdf_path: Path) -> dict[int, list[list[list[str]]]]:
    tables_by_page: dict[int, list[list[list[str]]]] = {}
    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            extracted: list[list[list[str]]] = []
            try:
                for table in page.extract_tables() or []:
                    normalized_rows = [
                        [normalize_cell(cell) for cell in row]
                        for row in table
                        if row and any(normalize_cell(cell) for cell in row)
                    ]
                    if normalized_rows:
                        extracted.append(normalized_rows)
            except Exception as exc:  # pragma: no cover
                extracted.append([["__TABLE_EXTRACTION_ERROR__", str(exc)]])
            tables_by_page[idx] = extracted
    return tables_by_page


def extract_embedded_images(doc: fitz.Document, image_dir: Path | None) -> list[dict[str, Any]]:
    image_records: list[dict[str, Any]] = []
    if image_dir is None:
        return image_records

    ensure_dir(image_dir)
    seen_xrefs: dict[tuple[int, int], Path] = {}

    for page_index in range(doc.page_count):
        page = doc.load_page(page_index)
        page_num = page_index + 1
        for image_index, image in enumerate(page.get_images(full=True), start=1):
            xref = image[0]
            record_key = (page_num, xref)
            if record_key in seen_xrefs:
                saved_path = seen_xrefs[record_key]
            else:
                extracted = doc.extract_image(xref)
                extension = extracted.get("ext", "png")
                saved_path = image_dir / f"page_{page_num:03d}_img_{image_index:02d}.{extension}"
                saved_path.write_bytes(extracted["image"])
                seen_xrefs[record_key] = saved_path

            image_records.append(
                {
                    "page_num": page_num,
                    "image_index": image_index,
                    "xref": xref,
                    "width": image[2],
                    "height": image[3],
                    "path": str(saved_path),
                }
            )
    return image_records


def block_text(block: dict[str, Any]) -> str:
    pieces: list[str] = []
    for line in block.get("lines", []):
        for span in line.get("spans", []):
            pieces.append(span.get("text", ""))
    return normalize_text(" ".join(pieces))


def block_font_size(block: dict[str, Any]) -> float:
    sizes: list[float] = []
    for line in block.get("lines", []):
        for span in line.get("spans", []):
            size = span.get("size")
            if isinstance(size, (int, float)):
                sizes.append(float(size))
    if not sizes:
        return 0.0
    return sum(sizes) / len(sizes)


def is_body_text(text: str, rect: fitz.Rect, page_rect: fitz.Rect) -> bool:
    if not text or CAPTION_RE.match(text):
        return False
    width_ratio = rect.width / page_rect.width
    if width_ratio < 0.22:
        return False
    if len(text) < 90:
        return False
    punctuation_hits = sum(text.count(ch) for ch in ".;?!")
    return punctuation_hits >= 1


def is_running_header_or_footer(text: str, rect: fitz.Rect, page_rect: fitz.Rect) -> bool:
    if not text:
        return False
    near_top = rect.y0 < 55
    near_bottom = rect.y1 > page_rect.y1 - 38
    if not (near_top or near_bottom):
        return False
    return len(text) < 160


def is_margin_noise(text: str, rect: fitz.Rect, page_rect: fitz.Rect) -> bool:
    if not text:
        return False
    very_narrow = rect.width < 20 and rect.height > page_rect.height * 0.45
    near_side = rect.x0 > page_rect.width * 0.88 or rect.x1 < page_rect.width * 0.12
    return very_narrow and near_side


def looks_like_table_block(text: str) -> bool:
    if text.startswith("Note."):
        return True
    tokens = re.findall(r"\S+", text)
    if not tokens:
        return False
    digit_tokens = sum(any(ch.isdigit() for ch in token) for token in tokens)
    return digit_tokens >= 2 and (digit_tokens / len(tokens)) >= 0.10


def extract_layout_blocks(page: fitz.Page) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    page_dict = page.get_text("dict", sort=True)
    text_blocks: list[dict[str, Any]] = []
    image_blocks: list[dict[str, Any]] = []

    for idx, block in enumerate(page_dict.get("blocks", [])):
        rect = fitz.Rect(block["bbox"])
        if block["type"] == 0:
            text = block_text(block)
            if not text:
                continue
            text_blocks.append(
                {
                    "index": idx,
                    "bbox": rect,
                    "text": text,
                    "font_size": block_font_size(block),
                }
            )
        elif block["type"] == 1:
            image_blocks.append(
                {
                    "index": idx,
                    "bbox": rect,
                    "kind": "image",
                    "ext": block.get("ext", "png"),
                    "image_bytes": block.get("image"),
                    "transform": block.get("transform"),
                    "width": block.get("width"),
                    "height": block.get("height"),
                }
            )

    return text_blocks, image_blocks


def extract_drawing_elements(page: fitz.Page) -> list[dict[str, Any]]:
    elements: list[dict[str, Any]] = []
    for idx, drawing in enumerate(page.get_drawings()):
        rect = fitz.Rect(drawing["rect"])
        if rect.width * rect.height < 4:
            continue
        elements.append({"index": idx, "bbox": rect, "kind": "drawing"})
    return elements


def detect_captions(text_blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    captions: list[dict[str, Any]] = []
    for block in text_blocks:
        match = CAPTION_RE.match(block["text"])
        if not match:
            continue
        kind = "figure" if match.group(1).lower().startswith("fig") else "table"
        captions.append(
            {
                "kind": kind,
                "number": match.group(2),
                "label": f"{match.group(1)} {match.group(2)}",
                "caption": block["text"],
                "bbox": fitz.Rect(block["bbox"]),
                "font_size": block["font_size"],
            }
        )
    return captions


def cluster_elements(elements: list[dict[str, Any]], gap: float = 16.0) -> list[dict[str, Any]]:
    if not elements:
        return []

    ordered = sorted(elements, key=lambda item: (item["bbox"].y0, item["bbox"].x0))
    clusters: list[dict[str, Any]] = []
    current_items = [ordered[0]]
    current_rect = fitz.Rect(ordered[0]["bbox"])

    for element in ordered[1:]:
        rect = fitz.Rect(element["bbox"])
        if rect.y0 - current_rect.y1 <= gap:
            current_items.append(element)
            current_rect |= rect
        else:
            clusters.append({"bbox": current_rect, "elements": current_items[:]})
            current_items = [element]
            current_rect = fitz.Rect(rect)

    clusters.append({"bbox": current_rect, "elements": current_items[:]})
    return clusters


def cluster_distance_to_caption(cluster_rect: fitz.Rect, caption_rect: fitz.Rect) -> float:
    vertical_overlap = not (cluster_rect.y1 < caption_rect.y0 or cluster_rect.y0 > caption_rect.y1)
    if vertical_overlap:
        return 0.0
    if cluster_rect.y1 <= caption_rect.y0:
        return caption_rect.y0 - cluster_rect.y1
    return cluster_rect.y0 - caption_rect.y1


def choose_cluster(
    caption: dict[str, Any],
    candidate_elements: list[dict[str, Any]],
    preferred_side: str | None = None,
) -> dict[str, Any] | None:
    caption_rect = caption["bbox"]
    clusters = cluster_elements(candidate_elements)
    if not clusters:
        return None

    scored: list[tuple[tuple[float, float], dict[str, Any]]] = []
    for cluster in clusters:
        rect = cluster["bbox"]
        if preferred_side == "below" and rect.y0 < caption_rect.y0 - 2 and not rect.intersects(caption_rect):
            continue
        if preferred_side == "above" and rect.y1 > caption_rect.y1 + 2 and not rect.intersects(caption_rect):
            continue
        distance = cluster_distance_to_caption(rect, caption_rect)
        area = rect.width * rect.height
        scored.append(((distance, -area), cluster))

    if not scored and preferred_side is not None:
        return choose_cluster(caption, candidate_elements, preferred_side=None)

    if not scored:
        return None

    scored.sort(key=lambda item: item[0])
    return scored[0][1]


def choose_figure_cluster(
    caption: dict[str, Any],
    candidate_elements: list[dict[str, Any]],
) -> dict[str, Any] | None:
    clusters = cluster_elements(candidate_elements)
    if not clusters:
        return None

    caption_rect = caption["bbox"]
    best_cluster: dict[str, Any] | None = None
    best_score = -1.0
    for cluster in clusters:
        rect = cluster["bbox"]
        distance = cluster_distance_to_caption(rect, caption_rect)
        area = rect.width * rect.height
        score = area / (distance + 1.0)
        if score > best_score:
            best_score = score
            best_cluster = cluster
    return best_cluster


def union_bboxes(elements: list[dict[str, Any]]) -> fitz.Rect | None:
    if not elements:
        return None
    rect = fitz.Rect(elements[0]["bbox"])
    for element in elements[1:]:
        rect |= fitz.Rect(element["bbox"])
    return rect


def clip_rect(rect: fitz.Rect, page_rect: fitz.Rect, margin: float = 6.0) -> fitz.Rect:
    expanded = fitz.Rect(
        max(page_rect.x0, rect.x0 - margin),
        max(page_rect.y0, rect.y0 - margin),
        min(page_rect.x1, rect.x1 + margin),
        min(page_rect.y1, rect.y1 + margin),
    )
    return expanded


def collect_region_text(text_blocks: list[dict[str, Any]], region: fitz.Rect) -> str:
    items = [block["text"] for block in text_blocks if fitz.Rect(block["bbox"]).intersects(region)]
    return "\n".join(items)


def save_raw_image_element(element: dict[str, Any], output_path: Path) -> bool:
    image_bytes = element.get("image_bytes")
    if not image_bytes:
        return False

    with Image.open(BytesIO(image_bytes)) as image:
        normalized = ImageOps.exif_transpose(image)
        if normalized.mode in ("CMYK", "P", "LA", "PA"):
            normalized = normalized.convert("RGB")
        normalized.save(output_path)
    return True


def rotate_saved_image(output_path: Path, rotation_degrees: int) -> None:
    if rotation_degrees == 0:
        return

    with Image.open(output_path) as image:
        rotated = image.rotate(rotation_degrees, expand=True)
        rotated.save(output_path)


def trim_white_margins(output_path: Path, padding: int = 10, threshold: int = 250) -> None:
    with Image.open(output_path) as image:
        rgb_image = image.convert("RGB")
        background = Image.new("RGB", rgb_image.size, (255, 255, 255))
        diff = ImageChops.difference(rgb_image, background)
        diff = diff.point(lambda value: 0 if value <= (255 - threshold) else value)
        bbox = diff.getbbox()
        if bbox is None:
            return

        left = max(0, bbox[0] - padding)
        upper = max(0, bbox[1] - padding)
        right = min(rgb_image.width, bbox[2] + padding)
        lower = min(rgb_image.height, bbox[3] + padding)
        cropped = rgb_image.crop((left, upper, right, lower))
        cropped.save(output_path)


def render_region(
    page: fitz.Page,
    region: fitz.Rect,
    image_dir: Path | None,
    kind: str,
    number: str,
    page_num: int,
    cluster_elements: list[dict[str, Any]],
    rotation_degrees: int = 0,
) -> str | None:
    if image_dir is None:
        return None

    safe_number = re.sub(r"[^0-9A-Za-z_-]+", "_", number)
    output_path = image_dir / f"{kind}_{safe_number}_page_{page_num:03d}.png"

    used_raw_image = False
    if len(cluster_elements) == 1 and cluster_elements[0].get("kind") == "image":
        used_raw_image = save_raw_image_element(cluster_elements[0], output_path)

    if not used_raw_image:
        matrix = fitz.Matrix(200 / 72, 200 / 72)
        pix = page.get_pixmap(matrix=matrix, clip=region, alpha=False)
        pix.save(output_path)
        rotate_saved_image(output_path, rotation_degrees)

    trim_white_margins(output_path)

    return str(output_path)


def extract_captioned_items(doc: fitz.Document, image_dir: Path | None) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    ensure_dir(image_dir)

    for page_index in range(doc.page_count):
        page = doc.load_page(page_index)
        page_num = page_index + 1
        page_rect = page.rect
        text_blocks, image_blocks = extract_layout_blocks(page)
        drawing_elements = extract_drawing_elements(page)
        captions = detect_captions(text_blocks)

        body_blocks = [
            block
            for block in text_blocks
            if is_body_text(block["text"], fitz.Rect(block["bbox"]), page_rect)
        ]
        non_body_text = [
            {
                "bbox": fitz.Rect(block["bbox"]),
                "kind": "text",
                "text": block["text"],
            }
            for block in text_blocks
            if block not in body_blocks
            and not CAPTION_RE.match(block["text"])
            and not is_running_header_or_footer(block["text"], fitz.Rect(block["bbox"]), page_rect)
            and not is_margin_noise(block["text"], fitz.Rect(block["bbox"]), page_rect)
        ]
        image_elements = image_blocks[:]
        drawing_items = [{"bbox": fitz.Rect(item["bbox"]), "kind": "drawing"} for item in drawing_elements]
        sorted_captions = sorted(captions, key=lambda item: (item["bbox"].y0, item["bbox"].x0))

        for order_on_page, caption in enumerate(sorted_captions, start=1):
            kind = caption["kind"]
            caption_rect = fitz.Rect(caption["bbox"])
            is_rotated_caption = caption_rect.height > caption_rect.width * 4
            next_caption_y = page_rect.y1
            for other in sorted_captions[order_on_page:]:
                if other["bbox"].y0 > caption_rect.y0:
                    next_caption_y = other["bbox"].y0
                    break

            if kind == "figure":
                image_cluster = choose_figure_cluster(caption, image_elements)
                if image_cluster is not None:
                    cluster = image_cluster
                else:
                    candidate_elements = drawing_items + non_body_text
                    cluster = choose_figure_cluster(caption, candidate_elements)
            else:
                cluster = None
                if is_rotated_caption:
                    candidate_elements = drawing_items + non_body_text
                    cluster = choose_figure_cluster(caption, candidate_elements)
                else:
                    table_text_elements: list[dict[str, Any]] = []
                    for block in text_blocks:
                        block_rect = fitz.Rect(block["bbox"])
                        if block_rect.y0 < caption_rect.y1 or block_rect.y0 >= next_caption_y:
                            continue
                        if CAPTION_RE.match(block["text"]):
                            continue
                        if is_running_header_or_footer(block["text"], block_rect, page_rect):
                            continue
                        if is_margin_noise(block["text"], block_rect, page_rect):
                            continue
                        if (
                            table_text_elements
                            and is_body_text(block["text"], block_rect, page_rect)
                            and not looks_like_table_block(block["text"])
                        ):
                            break
                        table_text_elements.append(
                            {"bbox": block_rect, "kind": "text", "text": block["text"]}
                        )

                    table_drawing_elements = [
                        item
                        for item in drawing_items
                        if item["bbox"].y0 >= caption_rect.y1 and item["bbox"].y0 < next_caption_y
                    ]
                    merged_table_elements = table_text_elements + table_drawing_elements
                    table_rect = union_bboxes(merged_table_elements)
                    if table_rect is not None:
                        cluster = {"bbox": table_rect, "elements": merged_table_elements}
                    else:
                        candidate_elements = drawing_items + non_body_text
                        cluster = choose_cluster(caption, candidate_elements, preferred_side="below")

            if cluster is None:
                continue

            content_rect = fitz.Rect(cluster["bbox"])
            if kind == "table" and not is_rotated_caption and content_rect.y0 < caption_rect.y0:
                content_rect = fitz.Rect(
                    content_rect.x0,
                    caption_rect.y1 + 2,
                    content_rect.x1,
                    content_rect.y1,
                )
            region = clip_rect(content_rect, page_rect)
            rotation_degrees = -90 if is_rotated_caption else 0
            saved_path = render_region(
                page,
                region,
                image_dir,
                kind,
                caption["number"],
                page_num,
                cluster["elements"],
                rotation_degrees=rotation_degrees,
            )
            region_text = collect_region_text(text_blocks, region)

            items.append(
                {
                    "kind": kind,
                    "number": caption["number"],
                    "label": caption["label"],
                    "caption": caption["caption"],
                    "page_num": page_num,
                    "order_on_page": order_on_page,
                    "caption_bbox": rect_to_list(caption_rect),
                    "content_bbox": rect_to_list(content_rect),
                    "crop_bbox": rect_to_list(region),
                    "path": saved_path,
                    "region_text": region_text,
                    "content_kinds": sorted({element.get("kind", "unknown") for element in cluster["elements"]}),
                    "rotation_applied": rotation_degrees,
                }
            )

    items.sort(key=lambda item: (item["page_num"], item["order_on_page"], item["kind"], item["number"]))
    for idx, item in enumerate(items, start=1):
        item["order"] = idx
    return items


def parse_pdf(pdf_path: Path, image_dir: Path | None) -> dict[str, Any]:
    doc = fitz.open(pdf_path)
    tables_by_page = extract_tables(pdf_path)
    embedded_images = extract_embedded_images(doc, image_dir)
    captioned_items = extract_captioned_items(doc, image_dir)

    pages: list[dict[str, Any]] = []
    for page_index in range(doc.page_count):
        page_num = page_index + 1
        page = doc.load_page(page_index)
        pages.append(
            {
                "page_num": page_num,
                "text": page.get_text("text"),
                "tables": tables_by_page.get(page_num, []),
            }
        )

    metadata = {key: value for key, value in (doc.metadata or {}).items() if value}
    figures = [item for item in captioned_items if item["kind"] == "figure"]
    tables = [item for item in captioned_items if item["kind"] == "table"]

    return {
        "source_pdf": str(pdf_path),
        "page_count": doc.page_count,
        "metadata": metadata,
        "pages": pages,
        "images": embedded_images,
        "figures": figures,
        "tables": tables,
        "extracted_items": captioned_items,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract page text and captioned figures / tables from a PDF."
    )
    parser.add_argument("pdf", type=Path, help="Input PDF path")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output JSON path")
    parser.add_argument("--image-dir", type=Path, default=None, help="Optional output directory for crops")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    pdf_path = args.pdf.expanduser().resolve()
    output_path = args.output.expanduser().resolve()
    image_dir = args.image_dir.expanduser().resolve() if args.image_dir else None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = parse_pdf(pdf_path, image_dir)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
