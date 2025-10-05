from typing import List, Optional

from .manager import BaseModel

class Paper(BaseModel):
    def __init__(
        self,
        id: str,
        title: str,
        corpus_id: Optional[int] = None,
        url: Optional[str] = None,
        year: Optional[int] = None,
        is_open_access: bool = False,
        open_access_pdf: Optional[str] = None,
        citation_count: int = 0,
        influential_citation_count: int = 0,
        field_of_study: str = "",
        authors: List[str] = [],
        references: List[str] = [],
        cited_by: List[str] = [],
    ):
        # Initialize Paper attributes
        self.id = id
        self.title = title
        self.corpus_id = corpus_id
        self.url = url
        self.year = year
        self.is_open_access = is_open_access
        self.open_access_pdf = open_access_pdf
        self.citation_count = citation_count
        self.influential_citation_count = influential_citation_count
        self.field_of_study = field_of_study
        self.authors = authors
        self.references = references
        self.cited_by = cited_by

    async def create(self):
        """Create a new paper in the database."""
        paper = await self.prisma.paper.create(
            data={
                'id': self.id,
                'title': self.title,
                'corpusId': self.corpus_id,
                'url': self.url,
                'year': self.year,
                'isOpenAccess': self.is_open_access,
                'openAccessPdf': self.open_access_pdf,
                'citationCount': self.citation_count,
                'influentialCitationCount': self.influential_citation_count,
                'fieldOfStudy': self.field_of_study,
            }
        )

        return paper

    @classmethod
    async def get_by_id(cls, paper_id: str):
        """Get a paper by its ID."""


        paper = await cls.prisma.paper.find_first(
            where={'id': paper_id},
            include={
                'authors': True,
                'references': True,
                'citedBy': True
            }
        )

        return paper

    async def update(self):
        """Update an existing paper."""
        paper = await self.prisma.paper.update(
            where={'id': self.id},
            data={
                'title': self.title,
                'corpusId': self.corpus_id,
                'url': self.url,
                'year': self.year,
                'isOpenAccess': self.is_open_access,
                'openAccessPdf': self.open_access_pdf,
                'citationCount': self.citation_count,
                'influentialCitationCount': self.influential_citation_count,
                'fieldOfStudy': self.field_of_study,
            }
        )
        return paper

    async def delete(self):
        paper = await self.prisma.paper.delete(where={'id': self.id})
        return paper

    def __str__(self):
        return f'Paper(\n\tid={self.id}, \n\ttitle={self.title}, \n\tcorpus_id={self.corpus_id}, \n\turl={self.url}, \n\tyear={self.year}, \n\tis_open_access={self.is_open_access}, \n\topen_access_pdf={self.open_access_pdf}, \n\tcitation_count={self.citation_count}, \n\tinfluential_citation_count={self.influential_citation_count}, \n\tfield_of_study={self.field_of_study}, \n\tauthors={self.authors}, \n\treferences={self.references}, \n\tcited_by={self.cited_by})'
