# Parsed JSON Schema

Output of `scripts/parse_pdf.py`.

## Top-Level Fields

```json
{
  "source_pdf": "/absolute/path/to/file.pdf",
  "page_count": 12,
  "metadata": {
    "title": "",
    "author": "",
    "subject": "",
    "creator": ""
  },
  "pages": [],
  "images": [],
  "figures": [],
  "tables": [],
  "extracted_items": []
}
```

## `pages[]`

```json
{
  "page_num": 1,
  "text": "Full page text as extracted by PyMuPDF...",
  "tables": [
    [
      ["Header A", "Header B"],
      ["cell", "cell"]
    ]
  ]
}
```

`tables` here are pdfplumber grid extractions — independent of captioned table crops in `extracted_items`.

## `images[]`

Embedded raster images found via `page.get_images()`:

```json
{
  "page_num": 3,
  "image_index": 1,
  "xref": 42,
  "width": 800,
  "height": 600,
  "path": "analysis/images_foo/page_003_img_01.png"
}
```

## `figures[]` / `tables[]` / `extracted_items[]`

Caption-driven visual records (same shape; `extracted_items` is figures + tables in document order):

```json
{
  "order": 1,
  "kind": "figure",
  "number": "1",
  "label": "Figure 1",
  "caption": "Figure 1. Example caption text...",
  "page_num": 5,
  "order_on_page": 1,
  "caption_bbox": [x0, y0, x1, y1],
  "content_bbox": [x0, y0, x1, y1],
  "crop_bbox": [x0, y0, x1, y1],
  "path": "analysis/images_foo/figure_1_page_005.png",
  "region_text": "Text overlapping the cropped region",
  "content_kinds": ["drawing", "image"],
  "rotation_applied": 0
}
```

### Continued tables

Multi-page tables emit **multiple records** with the same `number`, sorted by page. Do not merge silently in downstream analysis.

### Caption pattern limitation

Current regex: `^(Figure|Fig\.|Table)\s+([A-Za-z]?\d+)\b`

Chinese captions (`图 1`, `表 2`) are not matched yet. Note gaps in analysis JSON when relying on manual figure selection from `pages[].text` or embedded `images[]`.

## Usage Notes

- Prefer `extracted_items` for reading-order visual inventory.
- Use `pages[].text` for full-text search and section detection.
- Use `pages[].tables` for numeric grid data; use captioned `tables[]` crops for visual reproduction in LaTeX.
