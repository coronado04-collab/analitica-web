import psutil #cpu usage control
import time
from multiprocessing import Process, Queue, Manager
import asyncio #async processes

#db classes
from db.manager import PrismaClientSingleton
from db.paper import Paper
from db.author import Author
from db.paper_reference import PaperReference
from db.paper_author import PaperAuthor

from api.paper import get_paper_from_id, get_top_paper_from_title, get_references_from_paper_id
from api.author import get_authors_from_paper_id

# Constants
CPU_THRESHOLD = 90  # Max CPU usage percentage
WAIT_TIME_BASE = 1  # Initial wait time for CPU cooldown
MAX_WORKERS = 75 
FIELD_LIMIT = 200  # Max papers to process per field of study
MAX_NUMBER_REFERENCES = 10

async def scrap_paper(paper_id: str = None, title: str = None, depth: int = 1, task_queue: Queue = None, field_counts: dict = None):
    """Main scraping logic for a paper."""
    #check connection and connect to prisma
    if not PrismaClientSingleton.get_instance().is_connected():
        await PrismaClientSingleton.get_instance().connect()

    # Fetch the paper by ID or title
    if paper_id:
        paper = get_paper_from_id(paper_id)
    elif title:
        paper = get_top_paper_from_title(title)
    else: #raise exception if no id is provided
        raise RuntimeError("Either paper_id or title must be provided")

    if not paper: #raise exception if paper not found
        print(f"Paper not found! ID: {paper_id}, Title: {title}")
        return
    
    field_of_study = paper.field_of_study #get field of study
    #add to the dictionarie field of study 
    if field_of_study not in field_counts:
        field_counts[field_of_study] = 0

    # Check if field limit has been reached
    if field_counts[field_of_study] >= FIELD_LIMIT:
        print(f"Field limit reached for: {field_of_study}. Skipping paper: {paper.title}")
        return

    field_counts[field_of_study] += 1 #if alright add one
    #check paper to be scraped
    print(f"Scraping paper: {paper.title}, depth: {depth}, field: {field_of_study}")

    paper_in_db = await Paper.get_by_id(paper.id)
    #check if the paper is already in the db
    if not paper_in_db:
        #if it isnt then create it
        print(f"Creating paper: {paper.title}")
        paper_in_db = await paper.create()
    #call teh scraper to get the author information
    authors = get_authors_from_paper_id(paper.id)
    for author in authors:
        #check if any authors are new in the db
        author_in_db = await Author.get_by_id(author.id)
        if not author_in_db:
            #if there were any then create them
            print(f"Creating author: {author.name}")
            author_in_db = await author.create()
        #check the relation paper <-> author and create if not existing
        paper_author_in_db = await PaperAuthor.get_by_id(paper_in_db.id, author_in_db.id)
        if not paper_author_in_db:
            await PaperAuthor(paper_in_db.id, author_in_db.id).create()

    if depth < 1:  # Base case for recursion
        return
    #retrieve references limiting to the max
    references = get_references_from_paper_id(paper.id)[:MAX_NUMBER_REFERENCES]
    for reference in references:
        #check if any field is empty
        if not reference.paper or not reference.paper.id:
            continue
        #check if in database
        reference_paper_in_db = await Paper.get_by_id(reference.paper.id)
        if not reference_paper_in_db:
            #if not in db create it
            reference_paper_in_db = await reference.paper.create()

        reference_in_db = await PaperReference.get_by_id(paper_in_db.id, reference_paper_in_db.id)
        #same but with the key between tables
        if not reference_in_db:
            await PaperReference(paper_in_db.id, reference_paper_in_db.id, reference.is_influential).create()

        # Add the next task to the queue
        task_queue.put((reference.paper.id, None, depth - 1))

    await PrismaClientSingleton.get_instance().disconnect()

def worker(task_queue: Queue, field_counts: dict):
    """Worker process that handles tasks from the queue."""
    while True:
        if psutil.cpu_percent(interval=1) > CPU_THRESHOLD:
            print(f"CPU usage high (> {CPU_THRESHOLD}%). Worker sleeping...")
            time.sleep(WAIT_TIME_BASE)
            continue

        try:
            paper_id, title, depth = task_queue.get(timeout=1)  # Wait for a task
            asyncio.run(scrap_paper(paper_id, title, depth, task_queue, field_counts))
        except Exception:
            print("Worker timeout: no tasks in queue.")
            break

def start_scraping(papers: list, max_depth: int):
    """Main function to initiate the scraping process."""
    task_queue = Queue()
    manager = Manager()
    field_counts = manager.dict()  # Shared dictionary for field counts

    for title in papers:
        # Initialize tasks for the queue
        task_queue.put((None, title, max_depth))

    # Start workers
    workers = []
    for _ in range(MAX_WORKERS):
        #each worker will use the scrap_paper function given enough CPU usage
        process = Process(target=worker, args=(task_queue, field_counts))
        process.start()
        workers.append(process)

    # Wait for all workers to complete
    for process in workers:
        process.join()

# Run the main function
if __name__ == "__main__":
    papers = [
        # Computer Science
        "Attention Is All You Need",
        "Transformers are SSMs: Generalized Models and Efficient Algorithms Through Structured State Space Duality",
        "Graph analysis of functional brain networks: practical issues in translational neuroscience",

        # Physics
        "Electric Field Effect in Atomically Thin Carbon Films",
        "Observation of a new particle in the search for the Standard Model Higgs boson with the ATLAS detector at the LHC",
        "Semiconductor physics and devices",
        "Dark Matter Search Results from a One Ton-Year Exposure of XENON1T.",

        # Math
        "Theory of Groups of Finite Order",
        "Mathematical Methods of Classical Mechanics",
        "Mathematical analysis of random noise",
        "Space/time trade-offs in hash coding with allowable errors",

        # Engineering
        "A functional basis for engineering design: Reconciling and evolving previous efforts",
        "Engineering precision nanoparticles for drug delivery",
        "Engineering Optimization : Theory and Practice",
        
        # Business
        "Proactive Behavior in Organizations",
        "Business Models, Business Strategy and Innovation",
        "Market-Based Assets and Shareholder Value: A Framework for Analysis",

        # Psychology
        "Proactive personality and career success.",
        "The Principles of Psychology",
        "Culture and the self: Implications for cognition, emotion, and motivation.",

        # Economics
        "Theory of games and economic behavior",
        "Transaction-Cost Economics: The Governance of Contractual Relations",
    ]

    start_scraping(papers=papers, max_depth=10)

