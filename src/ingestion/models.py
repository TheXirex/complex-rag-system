from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from pathlib import Path


class DocumentContent(BaseModel):
    file_path: Path
    text: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    num_pages: int = 0
    
    class Config:
        arbitrary_types_allowed = True


class TextChunk(BaseModel):
    """Represents a text chunk from the document."""
    id: str
    content: str
    label: str  # PARAGRAPH, TITLE, SECTION_HEADER, etc.
    page: int
    position: int  # order in document
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TableChunk(BaseModel):
    """Represents a table from the document."""
    id: str
    image_path: Optional[str] = None  # path to table image
    caption: Optional[str] = None
    page: int
    position: int
    num_rows: int = 0
    num_cols: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PictureChunk(BaseModel):
    """Represents a picture/figure from the document."""
    id: str
    caption: Optional[str] = None
    description: Optional[str] = None
    page: int
    position: int
    image_path: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ParsedDocument(BaseModel):
    """Container for all parsed document components."""
    doc_id: str
    source_path: Path
    text_chunks: List[TextChunk] = Field(default_factory=list)
    tables: List[TableChunk] = Field(default_factory=list)
    pictures: List[PictureChunk] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        arbitrary_types_allowed = True
