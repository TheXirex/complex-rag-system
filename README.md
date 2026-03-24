# Complex RAG System

PDF document parser that extracts text, tables, and images into separate files with metadata.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Parse PDF (default: 3x scale = 216 DPI)
python examples/parse_document.py document.pdf

# With lower resolution (2x scale = 144 DPI)
python examples/parse_document.py document.pdf --scale 2.0

# With OCR (for problematic PDFs)
python examples/parse_document.py document.pdf --ocr

# Combined
python examples/parse_document.py document.pdf --ocr --scale 4.0
```

## Output Structure

```
output/
├── {doc_id}_text.json          # Text chunks with metadata
├── {doc_id}_tables.json        # Table metadata
├── {doc_id}_pictures.json      # Picture metadata
├── tables/
│   └── {doc_id}_table_*.jpg    # Table images
└── images/
    └── {doc_id}_picture_*.jpg  # Picture images
```

### JSON Metadata

**Text** (`{doc_id}_text.json`):
- `id`, `content`, `label`, `page`, `position`
- Grouped by paragraphs, includes section headers and lists

**Tables** (`{doc_id}_tables.json`):
- `id`, `image_path`, `caption`, `page`, `position`, `num_rows`, `num_cols`
- Images saved as `.jpg` files

**Pictures** (`{doc_id}_pictures.json`):
- `id`, `image_path`, `caption`, `page`, `position`
- Images saved as `.jpg` files

## Features

- Semantic paragraph grouping (text + headers + lists)
- Automatic OCR fallback for encoding issues
- Metadata linking by page and position
- Tables and pictures exported as images
- Configurable image resolution (72-300+ DPI)