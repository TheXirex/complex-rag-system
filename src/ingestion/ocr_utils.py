"""OCR configuration utilities for document parsing."""

import logging
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, OcrMacOptions

logger = logging.getLogger(__name__)


def create_converter(enable_ocr: bool = False, images_scale: float = 3.0) -> DocumentConverter:
    """Create DocumentConverter with optional OCR support.
    
    Args:
        enable_ocr: If True, enables full-page OCR with English language support
        images_scale: Image resolution scale (1.0 = 72 DPI, 2.0 = 144 DPI, 3.0 = 216 DPI)
        
    Returns:
        Configured DocumentConverter instance
    """
    pipeline_options = PdfPipelineOptions()
    pipeline_options.images_scale = images_scale          # Set image resolution
    pipeline_options.generate_picture_images = True       # Enable image generation
    pipeline_options.generate_table_images = True         # Enable table image generation
    
    if enable_ocr:
        pipeline_options.do_ocr = True
        pipeline_options.ocr_options = OcrMacOptions(
            force_full_page_ocr=True,
            lang=["en-US"]
        )
    
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )


def detect_encoding_issues(text: str, threshold: float = 0.01) -> tuple[bool, float, int]:
    """Detect encoding issues in text by counting Unicode replacement characters.
    
    Args:
        text: Text to analyze
        threshold: Minimum ratio of replacement chars to consider as encoding issue
        
    Returns:
        Tuple of (has_issues, ratio, count)
    """
    if not text:
        return False, 0.0, 0
    
    replacement_char = '\ufffd'  # Unicode replacement character
    replacement_count = text.count(replacement_char)
    ratio = replacement_count / len(text)
    
    has_issues = ratio > threshold
    
    return has_issues, ratio, replacement_count
