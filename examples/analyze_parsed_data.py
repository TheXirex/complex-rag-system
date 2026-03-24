"""
Example: Analyze parsed document data and show linking possibilities.

Usage:
    python examples/analyze_parsed_data.py <doc_id>
"""

import sys
import json
from pathlib import Path


def load_parsed_data(doc_id: str, output_dir: Path = Path("output")):
    """Load all parsed components for a document."""
    data = {}
    
    # Load text chunks
    text_path = output_dir / f"{doc_id}_text.json"
    with open(text_path, 'r') as f:
        data['text_chunks'] = json.load(f)
    
    # Load tables
    tables_path = output_dir / f"{doc_id}_tables.json"
    with open(tables_path, 'r') as f:
        data['tables'] = json.load(f)
    
    # Load pictures
    pictures_path = output_dir / f"{doc_id}_pictures.json"
    with open(pictures_path, 'r') as f:
        data['pictures'] = json.load(f)
    
    return data


def analyze_document_structure(data):
    """Analyze document structure and show insights."""
    print(f"\n{'='*70}")
    print("DOCUMENT ANALYSIS")
    print(f"{'='*70}\n")
    
    text_chunks = data['text_chunks']
    tables = data['tables']
    pictures = data['pictures']
    
    # Basic stats
    print("Component Statistics:")
    print(f"  - Text chunks: {len(text_chunks)}")
    print(f"  - Tables: {len(tables)}")
    print(f"  - Pictures: {len(pictures)}\n")
    
    # Text analysis
    text_by_label = {}
    for chunk in text_chunks:
        label = chunk['label']
        text_by_label[label] = text_by_label.get(label, 0) + 1
    
    print("Text chunk types:")
    for label, count in sorted(text_by_label.items()):
        print(f"  - {label}: {count}")
    
    # Page distribution
    pages = set()
    for chunk in text_chunks + tables + pictures:
        pages.add(chunk['page'])
    
    print(f"\nPages with content: {sorted(pages)}")
    print(f"Total pages: {len(pages)}")
    
    return data


def demonstrate_linking(data):
    """Demonstrate how to link components using metadata."""
    print(f"\n{'='*70}")
    print("LINKING DEMONSTRATION")
    print(f"{'='*70}\n")
    
    text_chunks = data['text_chunks']
    tables = data['tables']
    pictures = data['pictures']
    
    # Example 1: Find elements on same page
    if tables:
        table = tables[0]
        page = table['page']
        
        print(f"Example 1: Elements on same page as first table")
        print(f"Table ID: {table['id']}")
        print(f"Page: {page}, Position: {table['position']}")
        if table['caption']:
            print(f"Caption: {table['caption'][:80]}...")
        
        # Find text chunks on same page
        same_page_text = [
            c for c in text_chunks 
            if c['page'] == page
        ]
        
        print(f"\nText chunks on same page: {len(same_page_text)}")
        
        # Find chunks before and after table
        before = [c for c in same_page_text if c['position'] < table['position']]
        after = [c for c in same_page_text if c['position'] > table['position']]
        
        print(f"  - Before table: {len(before)}")
        print(f"  - After table: {len(after)}")
        
        if before:
            print(f"\nLast chunk before table:")
            chunk = before[-1]
            print(f"  ID: {chunk['id']}")
            print(f"  Type: {chunk['label']}")
            print(f"  Content: {chunk['content'][:100]}...")
    
    # Example 2: Create context window
    print(f"\n{'='*70}")
    print("Example 2: Context window for tables")
    print(f"{'='*70}\n")
    
    for table in tables[:2]:  # First 2 tables
        print(f"\nTable: {table['id']}")
        print(f"Page {table['page']}, Position {table['position']}")
        
        # Show table image path
        if table.get('image_path'):
            print(f"Image: {table['image_path']}")
        
        # Get surrounding context (3 chunks before, 2 after)
        context_chunks = [
            c for c in text_chunks 
            if c['page'] == table['page'] 
            and abs(c['position'] - table['position']) <= 5
        ]
        context_chunks.sort(key=lambda x: x['position'])
        
        print(f"Context chunks: {len(context_chunks)}")
        for chunk in context_chunks[:3]:
            print(f"  [{chunk['label']}] {chunk['content'][:60]}...")
    
    # Example 3: Build document graph
    print(f"\n{'='*70}")
    print("Example 3: Document graph structure")
    print(f"{'='*70}\n")
    
    all_elements = []
    for chunk in text_chunks:
        all_elements.append({
            'id': chunk['id'],
            'type': 'text',
            'page': chunk['page'],
            'position': chunk['position'],
            'label': chunk['label']
        })
    
    for table in tables:
        all_elements.append({
            'id': table['id'],
            'type': 'table',
            'page': table['page'],
            'position': table['position'],
        })
    
    for pic in pictures:
        all_elements.append({
            'id': pic['id'],
            'type': 'picture',
            'page': pic['page'],
            'position': pic['position'],
            'image_path': pic.get('image_path'),
        })
    
    # Sort by page and position
    all_elements.sort(key=lambda x: (x['page'], x['position']))
    
    print("Document flow (first 20 elements):")
    for elem in all_elements[:20]:
        label = elem.get('label', '')
        label_str = f" ({label})" if label else ""
        print(f"  {elem['position']:3d}. [{elem['type']:7s}] Page {elem['page']}{label_str}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python examples/analyze_parsed_data.py <doc_id>")
        print("\nExample:")
        print("  python examples/analyze_parsed_data.py 2408.09869v5")
        sys.exit(1)
    
    doc_id = sys.argv[1]
    
    try:
        data = load_parsed_data(doc_id)
        analyze_document_structure(data)
        demonstrate_linking(data)
        
        print(f"\n{'='*70}")
        print("Analysis complete!")
        print(f"{'='*70}\n")
        
    except FileNotFoundError as e:
        print(f"Error: Could not find parsed data for document '{doc_id}'")
        print(f"Make sure you've run: python examples/parse_document.py <pdf_file>")
        sys.exit(1)


if __name__ == "__main__":
    main()
