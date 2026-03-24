"""Document parser for extracting structured content from PDFs."""

import logging
from pathlib import Path
from typing import Optional
import json

from docling_core.types.doc.document import (
    TextItem,
    TableItem,
    PictureItem,
    TitleItem,
    SectionHeaderItem,
    ListItem,
)
from docling_core.types.doc.labels import DocItemLabel

from .models import (
    ParsedDocument,
    TextChunk,
    TableChunk,
    PictureChunk
)
from .ocr_utils import create_converter, detect_encoding_issues
from .paragraph_builder import ParagraphBuilder

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentParser:
    """Parse PDF documents into structured components using Docling."""
    
    def __init__(self, output_dir: Optional[Path] = None, enable_ocr: bool = False, images_scale: float = 3.0):
        """Initialize document parser.
        
        Args:
            output_dir: Directory to save output files
            enable_ocr: If True, always use OCR. If False, use OCR fallback when needed
            images_scale: Image resolution scale (1.0 = 72 DPI, 2.0 = 144 DPI, 3.0 = 216 DPI)
        """
        self.output_dir = Path(output_dir) if output_dir else Path("output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.enable_ocr = enable_ocr
        self.images_scale = images_scale
        
        self.converter = create_converter(enable_ocr, images_scale)
        
        logger.info(f"DocumentParser initialized with output_dir: {self.output_dir}, OCR: {enable_ocr}, images_scale: {images_scale}")
    
    def parse_pdf(self, pdf_path: Path, retry_with_ocr: bool = True) -> ParsedDocument:
        """Parse a PDF file into structured components.
        
        Args:
            pdf_path: Path to PDF file
            retry_with_ocr: If True, retry with OCR if encoding issues detected
            
        Returns:
            ParsedDocument with extracted text, tables, and pictures
        """
        pdf_path = Path(pdf_path)
        doc_id = pdf_path.stem
        
        logger.info(f"Starting parsing of PDF: {pdf_path}")
        
        result = self.converter.convert(str(pdf_path))
        doc = result.document
        
        # Check for encoding issues (Unicode replacement character U+FFFD)
        sample_text = doc.export_to_markdown()[:2000]
        has_issues, ratio, count = detect_encoding_issues(sample_text)
        
        # Retry with OCR if encoding issues detected and not already using OCR
        if has_issues and not self.enable_ocr and retry_with_ocr:
            logger.warning(
                f"Detected encoding issues ({ratio:.1%}, {count} replacement chars), "
                f"retrying with OCR..."
            )
            ocr_converter = create_converter(enable_ocr=True, images_scale=self.images_scale)
            result = ocr_converter.convert(str(pdf_path))
            doc = result.document
            logger.info("OCR retry completed")
        
        parsed_doc = ParsedDocument(
            doc_id=doc_id,
            source_path=pdf_path,
            metadata={
                "filename": pdf_path.name,
                "file_size": pdf_path.stat().st_size,
                "ocr_used": self.enable_ocr or (has_issues and retry_with_ocr),
                "encoding_issues_detected": has_issues,
            }
        )
        
        # Process document
        self._process_document_items(doc, parsed_doc, doc_id)
        
        logger.info(
            f"Parsing complete: {len(parsed_doc.text_chunks)} text chunks, "
            f"{len(parsed_doc.tables)} tables, {len(parsed_doc.pictures)} pictures"
        )
        
        return parsed_doc
    
    def _process_document_items(self, doc, parsed_doc: ParsedDocument, doc_id: str):
        """Process all document items and extract structured content."""
        # Collect all items first
        all_items = []
        for item, level in doc.iterate_items():
            page_no = item.prov[0].page_no if item.prov else 0
            all_items.append((item, level, page_no))
        
        # Initialize paragraph builder
        builder = ParagraphBuilder(doc_id)
        
        for item, level, page_no in all_items:
            # Handle tables
            if isinstance(item, TableItem):
                if builder.has_content():
                    builder.build_chunk(parsed_doc)
                
                self._process_table(item, page_no, level, doc, parsed_doc, doc_id)
            
            # Handle pictures
            elif isinstance(item, PictureItem):
                if builder.has_content():
                    builder.build_chunk(parsed_doc)
                
                self._process_picture(item, page_no, level, doc, parsed_doc, doc_id)
            
            # Handle text items
            elif isinstance(item, (TextItem, TitleItem, SectionHeaderItem, ListItem)):
                self._process_text_item(item, page_no, level, builder, parsed_doc)
        
        # Save any remaining paragraph
        if builder.has_content():
            builder.build_chunk(parsed_doc)
    
    def _process_table(self, item, page_no: int, level: int, doc, 
                      parsed_doc: ParsedDocument, doc_id: str):
        """Process a table item and export as image."""
        try:
            num_rows = item.data.num_rows if hasattr(item, 'data') else 0
            num_cols = item.data.num_cols if hasattr(item, 'data') else 0
            
            # Only save if it's a real table (has rows and columns)
            if num_rows > 0 and num_cols > 0:
                caption = None
                if hasattr(item, 'captions') and item.captions:
                    caption_ref = item.captions[0]
                    caption_item = caption_ref.resolve(doc)
                    if hasattr(caption_item, 'text'):
                        caption = caption_item.text
                
                position = len(parsed_doc.text_chunks) + len(parsed_doc.tables) + len(parsed_doc.pictures)
                
                # Export table as image
                image_path = None
                try:
                    # Create tables directory
                    tables_dir = self.output_dir / "tables"
                    tables_dir.mkdir(exist_ok=True)
                    
                    # Generate image filename
                    image_filename = f"{doc_id}_table_p{page_no}_{position}.jpg"
                    full_image_path = tables_dir / image_filename
                    
                    # Get PIL Image and save as JPG
                    pil_image = item.get_image(doc)
                    if pil_image:
                        # Convert to RGB if necessary (JPG doesn't support transparency)
                        if pil_image.mode in ('RGBA', 'LA', 'P'):
                            rgb_image = pil_image.convert('RGB')
                        else:
                            rgb_image = pil_image
                        
                        rgb_image.save(full_image_path, 'JPEG', quality=95)
                        image_path = str(full_image_path.relative_to(self.output_dir.parent))
                        logger.debug(f"Saved table image to {full_image_path}")
                except Exception as e:
                    logger.warning(f"Failed to export table image at page {page_no}: {e}")
                
                table_chunk = TableChunk(
                    id=f"{doc_id}_table_p{page_no}_{position}",
                    image_path=image_path,
                    caption=caption,
                    page=page_no,
                    position=position,
                    num_rows=num_rows,
                    num_cols=num_cols,
                    metadata={"level": level}
                )
                parsed_doc.tables.append(table_chunk)
            else:
                logger.debug(f"Skipping empty table at page {page_no}")
        
        except Exception as e:
            logger.warning(f"Failed to export table at page {page_no}: {e}")
    
    def _process_picture(self, item, page_no: int, level: int, doc,
                        parsed_doc: ParsedDocument, doc_id: str):
        """Process a picture item and export image to file."""
        caption = None
        description = None
        
        if hasattr(item, 'captions') and item.captions:
            caption_ref = item.captions[0]
            caption_item = caption_ref.resolve(doc)
            if hasattr(caption_item, 'text'):
                caption = caption_item.text
        
        if hasattr(item, 'meta') and item.meta:
            if hasattr(item.meta, 'description') and item.meta.description:
                description = item.meta.description.text
        
        position = len(parsed_doc.text_chunks) + len(parsed_doc.tables) + len(parsed_doc.pictures)
        
        # Export image to file
        image_path = None
        try:
            # Create images directory
            images_dir = self.output_dir / "images"
            images_dir.mkdir(exist_ok=True)
            
            # Generate image filename
            image_filename = f"{doc_id}_picture_p{page_no}_{position}.jpg"
            full_image_path = images_dir / image_filename
            
            # Get PIL Image and save as JPG
            pil_image = item.get_image(doc)
            if pil_image:
                # Convert to RGB if necessary (JPG doesn't support transparency)
                if pil_image.mode in ('RGBA', 'LA', 'P'):
                    rgb_image = pil_image.convert('RGB')
                else:
                    rgb_image = pil_image
                
                rgb_image.save(full_image_path, 'JPEG', quality=95)
                image_path = str(full_image_path.relative_to(self.output_dir.parent))
                logger.debug(f"Saved image to {full_image_path}")
        except Exception as e:
            logger.warning(f"Failed to export image at page {page_no}: {e}")
        
        picture_chunk = PictureChunk(
            id=f"{doc_id}_picture_p{page_no}_{position}",
            caption=caption,
            description=description,
            page=page_no,
            position=position,
            image_path=image_path,
            metadata={
                "level": level,
                "label": item.label.value if hasattr(item.label, 'value') else str(item.label),
            }
        )
        parsed_doc.pictures.append(picture_chunk)
    
    def _process_text_item(self, item, page_no: int, level: int, 
                          builder: ParagraphBuilder, parsed_doc: ParsedDocument):
        """Process a text item using paragraph builder."""
        if item.label not in [
            DocItemLabel.PARAGRAPH,
            DocItemLabel.TITLE,
            DocItemLabel.SECTION_HEADER,
            DocItemLabel.TEXT,
            DocItemLabel.LIST_ITEM,
        ]:
            return
        
        # Section headers
        if item.label == DocItemLabel.SECTION_HEADER:
            if builder.has_content():
                builder.build_chunk(parsed_doc)
            builder.add_section_header(item.text, page_no)
        
        # List items
        elif item.label == DocItemLabel.LIST_ITEM:
            if builder.add_list_item(item.text, page_no):
                # Page changed, save previous paragraph
                builder.build_chunk(parsed_doc)
                builder.add_list_item(item.text, page_no)
        
        # Regular text and paragraphs
        elif item.label in [DocItemLabel.PARAGRAPH, DocItemLabel.TEXT]:
            if builder.add_text(item.text, page_no):
                # Page changed, save previous paragraph
                builder.build_chunk(parsed_doc)
                builder.add_text(item.text, page_no)
        
        # Title
        elif item.label == DocItemLabel.TITLE:
            if builder.has_content():
                builder.build_chunk(parsed_doc)
            
            position = len(parsed_doc.text_chunks) + len(parsed_doc.tables) + len(parsed_doc.pictures)
            text_chunk = TextChunk(
                id=f"{builder.doc_id}_text_p{page_no}_{position}",
                content=item.text,
                label="title",
                page=page_no,
                position=position,
                metadata={"level": level}
            )
            parsed_doc.text_chunks.append(text_chunk)
    
    def save_parsed_document(self, parsed_doc: ParsedDocument) -> dict:
        """Save parsed document components to separate JSON files.
        
        Args:
            parsed_doc: Parsed document to save
            
        Returns:
            Dictionary of output file paths
        """
        doc_id = parsed_doc.doc_id
        output_paths = {}
        
        # Save text chunks
        text_path = self.output_dir / f"{doc_id}_text.json"
        with open(text_path, "w", encoding="utf-8") as f:
            json.dump(
                [chunk.model_dump(mode='json') for chunk in parsed_doc.text_chunks],
                f,
                indent=2,
                ensure_ascii=False
            )
        output_paths['text'] = text_path
        logger.info(f"Saved {len(parsed_doc.text_chunks)} text chunks to {text_path}")
        
        # Save tables
        tables_path = self.output_dir / f"{doc_id}_tables.json"
        with open(tables_path, "w", encoding="utf-8") as f:
            json.dump(
                [table.model_dump(mode='json') for table in parsed_doc.tables],
                f,
                indent=2,
                ensure_ascii=False
            )
        output_paths['tables'] = tables_path
        logger.info(f"Saved {len(parsed_doc.tables)} tables to {tables_path}")
        
        # Save pictures metadata
        pictures_path = self.output_dir / f"{doc_id}_pictures.json"
        with open(pictures_path, "w", encoding="utf-8") as f:
            json.dump(
                [pic.model_dump(mode='json') for pic in parsed_doc.pictures],
                f,
                indent=2,
                ensure_ascii=False
            )
        output_paths['pictures'] = pictures_path
        logger.info(f"Saved {len(parsed_doc.pictures)} pictures metadata to {pictures_path}")
        
        return output_paths
