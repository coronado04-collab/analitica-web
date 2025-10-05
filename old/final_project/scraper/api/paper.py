from typing import List

from semanticscholar import SemanticScholar

from db.paper import Paper
from db.paper_reference import Reference

def get_paper_from_id(paper_id: str) -> Paper:
    sch = SemanticScholar() #open connection

    try: #get paper by id and handle
        response = sch.get_paper(paper_id)
    except Exception as e:
        print(e)
        return None

    if not response:
        return None
    #if sucessful then format it if not then none
    paper = format_response_to_paper(response)

    return paper
#same but with the title
def get_top_paper_from_title(title: str) -> Paper:
    sch = SemanticScholar()

    try:
        response = sch.search_paper(title)
    except Exception as e:
        print(e)
        return None

    if not response:
        return None
    #just get the first paper if there were many with
    #the same name
    paper = format_response_to_paper(response[0])

    return paper
#get reference by id
def get_references_from_paper_id(paper_id: str) -> List[Reference]:
    sch = SemanticScholar()

    try:
        references = sch.get_paper_references(paper_id)
    except Exception as e:
        print(e)
        return []

    if not references:
        return []

    reference_list = [] #create teh result list
    #iterate over the reverence
    for reference in references:
        reference_formatted = format_response_to_paper(reference["citedPaper"])
        is_influential = reference["isInfluential"]
        #obtain formatting and whether is influential
        if reference_formatted is None:
            continue
        #add to the list when possible
        reference_list.append(Reference(paper=reference_formatted, is_influential=is_influential))

    return reference_list

def format_response_to_paper(response: dict) -> Paper:
    if response["paperId"] is None:
        return None
    #given a valid id, create, instantiate and return the object
    paper = Paper(
        id=response["paperId"],
        title=response["title"],
        corpus_id=response["corpusId"],
        url=response["url"],
        year=response["year"],
        is_open_access=response["isOpenAccess"],
        open_access_pdf=response["openAccessPdf"]["url"] if response["openAccessPdf"] else None,
        citation_count=response["citationCount"],
        influential_citation_count=response["influentialCitationCount"],
        field_of_study=response["fieldsOfStudy"][0] if response["fieldsOfStudy"] else "NA",
    )

    return paper
