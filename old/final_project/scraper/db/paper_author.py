from .manager import BaseModel
from .paper import Paper
from .author import Author

class PaperAuthor(BaseModel):
    def __init__(self, paper_id: str, author_id: str):
        self.paper_id = paper_id
        self.author_id = author_id

    async def create(self):
        paper_author = await self.prisma.paperauthor.create(
            data={'paper': {'connect': {'id': self.paper_id}}, 'author': {'connect': {'id': self.author_id}}}
        )
        return paper_author

    @classmethod
    async def get_by_id(cls, paper_id: str, author_id: str):
        paper = await Paper.get_by_id(paper_id)
        author = await Author.get_by_id(author_id)

        if paper is None or author is None:
            return None

        paper_author = await cls.prisma.paperauthor.find_first(
            where={'paperId': paper_id, 'authorId': author_id}
        )

        return paper_author

    async def delete(self):
        paper_author = await self.prisma.paperauthor.delete(where={'paperId': self.paper_id, 'authorId': self.author_id})
        return paper_author

    def __str__(self):
        return f"PaperAuthor: {self.paper_id} - {self.author_id}"
