from dataclasses import dataclass


@dataclass
class LoadedDocument:
    source: str # 파일 이름 
    page_or_sheet: str # 페이지 또는 엑셀 시트
    text: str # 실제 텍스트 
    
    
@dataclass
class Chunk:
    chunk_id: str
    source: str
    page_or_sheet: str
    text: str