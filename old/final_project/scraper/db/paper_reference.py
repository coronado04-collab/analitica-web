from .manager import BaseModel
from .paper import Paper

class PaperReference(BaseModel):
    def __init__(self, paper_id: int, reference_id: int, is_influential: bool = False):
        self.paper_id = paper_id
        self.reference_id = reference_id
        self.is_influential = is_influential

    async def create(self):
        paper_reference = await self.prisma.paperreference.create(
            data={'paper': {'connect': {'id': self.paper_id}}, 'reference': {'connect': {'id': self.reference_id}}, 'isInfluential': self.is_influential}
        )
        return paper_reference

    @classmethod
    async def get_by_id(cls, paper_id: int, reference_id: int):
        paper = await Paper.get_by_id(paper_id)
        reference = await Paper.get_by_id(reference_id)

        if paper is None or reference is None:
            return None

        paper_reference = await cls.prisma.paperreference.find_first(
            where={'paperId': paper_id, 'referenceId': reference_id}
        )

        return paper_reference

    async def delete(self):
        paper_reference = await self.prisma.paperreference.delete(where={'paperId': self.paper_id, 'referenceId': self.reference_id})
        return paper_reference

    def __str__(self):
        return f"PaperReference: {self.paper_id} - {self.reference_id}, Influential: {self.is_influential}"

class Reference:
    def __init__(self, paper: Paper, is_influential: bool = False):
        self.paper = paper
        self.is_influential = is_influential
