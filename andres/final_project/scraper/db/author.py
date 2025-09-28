from typing import List, Optional

from .manager import BaseModel

# Declaration of the class Author
class Author(BaseModel):
    def __init__(
        self,
        id: str,
        name: str,
        url: Optional[str] = None,
        citation_count: int = 0,
        paper_count: int = 0,
        homepage: Optional[str] = None,
        h_index: int = 0,
        papers: List[str] = [],
    ): #constructor and initialization
        self.id = id
        self.name = name
        self.url = url
        self.citation_count = citation_count
        self.paper_count = paper_count
        self.homepage = homepage
        self.h_index = h_index
        self.papers = papers

    async def create(self):
        author = await self.prisma.author.create(
            data={
                'id': self.id,
                'name': self.name,
                'url': self.url,
                'citationCount': self.citation_count,
                'paperCount': self.paper_count,
                'homepage': self.homepage,
                'hIndex': self.h_index,
            }
        )
        return author
    #Get, update, delete and to_string methods
    @classmethod
    async def get_by_id(cls, author_id: str):
        author = await cls.prisma.author.find_first(
            where={'id': author_id},
            include={
                'papers': True
            }
        )

        return author

    async def update(self):
        author = await self.prisma.author.update(
            where={'id': self.id},
            data={
                'name': self.name,
                'url': self.url,
                'citationCount': self.citation_count,
                'paperCount': self.paper_count,
                'homepage': self.homepage,
                'hIndex': self.h_index
            }
        )
        return author

    async def delete(self):
        author = await self.prisma.author.delete(where={'id': self.id})
        return author

    def __str__(self):
        return f'Author(\n\tid={self.id},\n\tname={self.name},\n\turl={self.url},\n\tcitation_count={self.citation_count},\n\tpaper_count={self.paper_count},\n\thomepage={self.homepage},\n\th_index={self.h_index}\n)'
