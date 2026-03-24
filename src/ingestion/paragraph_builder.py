"""Paragraph building logic for grouping document items."""

import logging
from typing import List, Optional
from docling_core.types.doc.document import (
    TextItem,
    TitleItem,
    SectionHeaderItem,
    ListItem,
)
from docling_core.types.doc.labels import DocItemLabel

from .models import ParsedDocument, TextChunk

logger = logging.getLogger(__name__)


class ParagraphBuilder:
    """Builds semantic paragraphs by grouping text items."""
    
    def __init__(self, doc_id: str):
        self.doc_id = doc_id
        self.current_paragraph: List[str] = []
        self.current_list_items: List[str] = []
        self.current_page: Optional[int] = None
        self.pending_section_header: Optional[str] = None
    
    def add_section_header(self, text: str, page: int):
        """Add a section header to be prepended to the next paragraph."""
        # Save any accumulated content first
        self.pending_section_header = text
        if self.current_page is None:
            self.current_page = page
    
    def add_text(self, text: str, page: int):
        """Add text content to current paragraph."""
        if self.current_page is None:
            self.current_page = page
        
        # If page changed, current paragraph is complete
        if page != self.current_page:
            return True  # Signal to save current paragraph
        
        self.current_paragraph.append(text)
        return False
    
    def add_list_item(self, text: str, page: int):
        """Add a list item to current paragraph."""
        if self.current_page is None:
            self.current_page = page
        
        # If page changed, current paragraph is complete
        if page != self.current_page:
            return True  # Signal to save current paragraph
        
        self.current_list_items.append(text)
        return False
    
    def build_chunk(self, parsed_doc: ParsedDocument) -> bool:
        """Build and save current paragraph as a chunk.
        
        Returns:
            True if a chunk was created, False otherwise
        """
        if not self.current_paragraph and not self.current_list_items and not self.pending_section_header:
            return False
        
        # Skip if we only have a section header with no content
        if self.pending_section_header and not self.current_paragraph and not self.current_list_items:
            logger.debug(f"Skipping empty section header: {self.pending_section_header}")
            self._reset()
            return False
        
        # Combine all parts
        content_parts = []
        
        # Add section header first (if exists)
        if self.pending_section_header:
            content_parts.append(f"## {self.pending_section_header}")
        
        # Add paragraph text
        if self.current_paragraph:
            content_parts.append(" ".join(self.current_paragraph))
        
        # Add list items as bullet points
        if self.current_list_items:
            list_text = "\n".join([f"- {item}" for item in self.current_list_items])
            content_parts.append(list_text)
        
        content = "\n\n".join(content_parts)
        position = len(parsed_doc.text_chunks) + len(parsed_doc.tables) + len(parsed_doc.pictures)
        
        text_chunk = TextChunk(
            id=f"{self.doc_id}_text_p{self.current_page}_{position}",
            content=content,
            label="paragraph",
            page=self.current_page,
            position=position,
            metadata={
                "num_list_items": len(self.current_list_items),
                "has_section_header": self.pending_section_header is not None
            }
        )
        parsed_doc.text_chunks.append(text_chunk)
        
        self._reset()
        return True
    
    def _reset(self):
        """Reset builder state."""
        self.current_paragraph = []
        self.current_list_items = []
        self.current_page = None
        self.pending_section_header = None
    
    def has_content(self) -> bool:
        """Check if builder has any accumulated content."""
        return bool(self.current_paragraph or self.current_list_items or self.pending_section_header)
