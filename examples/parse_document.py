"""
Example: Parse PDF into separate text, tables, and pictures components.

Usage:
    python examples/parse_document.py <pdf_file>
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion import DocumentParser


def main():
    if len(sys.argv) < 2:
        print("Usage: python examples/parse_document.py <pdf_file> [--ocr] [--scale N]")
        print("\nOptions:")
        print("  --ocr         Force OCR mode")
        print("  --scale N     Image resolution scale (default: 3.0)")
        print("                1.0 = 72 DPI, 2.0 = 144 DPI, 3.0 = 216 DPI")
        sys.exit(1)
    
    pdf_path = Path(sys.argv[1])
    enable_ocr = "--ocr" in sys.argv
    
    # Parse scale parameter
    images_scale = 3.0
    if "--scale" in sys.argv:
        try:
            scale_idx = sys.argv.index("--scale")
            images_scale = float(sys.argv[scale_idx + 1])
        except (IndexError, ValueError):
            print("Error: --scale requires a numeric value")
            sys.exit(1)
    
    if not pdf_path.exists():
        print(f"Error: File not found: {pdf_path}")
        sys.exit(1)
    
    # Create parser
    parser = DocumentParser(
        output_dir=Path("output"), 
        enable_ocr=enable_ocr,
        images_scale=images_scale
    )
    
    # Parse document
    print(f"\n{'='*60}")
    print(f"Parsing: {pdf_path}")
    print(f"OCR: {'Enabled' if enable_ocr else 'Auto (fallback if needed)'}")
    print(f"Image scale: {images_scale}x (~{int(images_scale * 72)} DPI)")
    print(f"{'='*60}\n")
    
    parsed_doc = parser.parse_pdf(pdf_path)
    
    # Print statistics
    print(f"\n{'='*60}")
    print("Parsing Results:")
    print(f"{'='*60}")
    print(f"Document ID: {parsed_doc.doc_id}")
    print(f"OCR Used: {parsed_doc.metadata.get('ocr_used', False)}")
    if parsed_doc.metadata.get('encoding_issues_detected'):
        print(f"⚠️  Encoding issues detected (OCR fallback triggered)")
    print(f"Text chunks: {len(parsed_doc.text_chunks)}")
    print(f"Tables: {len(parsed_doc.tables)}")
    print(f"Pictures: {len(parsed_doc.pictures)}")
    
    # Show sample text chunks
    if parsed_doc.text_chunks:
        print(f"\n{'='*60}")
        print("Sample Text Chunks (first 3):")
        print(f"{'='*60}")
        for chunk in parsed_doc.text_chunks[:3]:
            print(f"\n[{chunk.label}] Page {chunk.page}, Position {chunk.position}")
            print(f"Content: {chunk.content[:200]}..." if len(chunk.content) > 200 else chunk.content)
    
    # Show tables
    if parsed_doc.tables:
        print(f"\n{'='*60}")
        print(f"Tables Found ({len(parsed_doc.tables)}):")
        print(f"{'='*60}")
        for table in parsed_doc.tables:
            print(f"\n[Table] Page {table.page}, Position {table.position}")
            if table.caption:
                print(f"Caption: {table.caption}")
            print(f"Size: {table.num_rows} rows x {table.num_cols} cols")
            if table.image_path:
                print(f"Image saved to: {table.image_path}")
    
    # Show pictures
    if parsed_doc.pictures:
        print(f"\n{'='*60}")
        print(f"Pictures Found ({len(parsed_doc.pictures)}):")
        print(f"{'='*60}")
        for pic in parsed_doc.pictures:
            print(f"\n[Picture] Page {pic.page}, Position {pic.position}")
            if pic.caption:
                print(f"Caption: {pic.caption}")
            if pic.description:
                print(f"Description: {pic.description}")
    
    # Save to files
    print(f"\n{'='*60}")
    print("Saving to files...")
    print(f"{'='*60}")
    
    output_paths = parser.save_parsed_document(parsed_doc)
    
    print("\nOutput files created:")
    for key, path in output_paths.items():
        print(f"  {key}: {path}")
    
    # Show image export info
    if parsed_doc.pictures:
        images_with_files = [p for p in parsed_doc.pictures if p.image_path]
        if images_with_files:
            print(f"\nExported {len(images_with_files)} images to output/images/")
    
    # Show table export info
    if parsed_doc.tables:
        tables_with_files = [t for t in parsed_doc.tables if t.image_path]
        if tables_with_files:
            print(f"Exported {len(tables_with_files)} tables to output/tables/")
    
    print(f"\n{'='*60}")
    print("Done!")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
