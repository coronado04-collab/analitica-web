from typing import List

from db.author import Author
from semanticscholar import SemanticScholar
#DEclaring methods for connection, querying and formatting
def get_author_from_id(author_id: str) -> Author:
    sch = SemanticScholar() #create the connection
    
    try: #try querying with the author id
        response = sch.get_author(author_id)
    except Exception as e:
        print(e)    #handle errors
        return None

    if not response: #handle null responses
        return None
    #if sucess give format and create object
    author = format_response_to_author(response)

    return author
#same idea but returning a list of the authors
def get_authors_from_paper_id(paper_id: str) -> List[Author]:
    sch = SemanticScholar()

    try:
        authors = sch.get_paper_authors(paper_id)
    except Exception as e:
        print(e)
        return []

    if not authors:
        return [] #return empty list

    author_list = []
    #if not empty iterate and format each author 
    for author in authors:
        author_formatted = format_response_to_author(author)
        #if there was an error just jump to next iteration
        if author_formatted is None:
            continue
        #store into the result array
        author_list.append(author_formatted)

    return author_list

def format_response_to_author(response: dict) -> Author:
    if response["authorId"] is None:
        return None
    #If the authorId exists create, initialize and return
    #an Author object.
    author = Author(
        id=response["authorId"],
        name=response["name"],
        url=response["url"],
        citation_count=response["citationCount"],
        paper_count=response["paperCount"],
        homepage=response["homepage"],
        h_index=response["hIndex"],
    )

    return author
