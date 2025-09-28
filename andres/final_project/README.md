# Semanticscholar Graph Finder
## About
### What problem are we trying to solve?
Question: How can we make complex scientific topics more accessible to a general audience?

We want to develop an interactive visualization where users can view a graph of connected documents and authors. The nodes will represent papers, authors, or concepts, and the edges will represent citations, co-authorships, or keyword/topic similarities.

In order to make the information more accessible, the user will be able to click on a node and get a summary of the paper or author, related papers, and other relevant information.

The user will be able to filter the graph by field, citation count, or date.

### State of the Art
Arxiv has implemented a [Related Papers tab](https://blog.arxiv.org/2021/02/03/new-tool-to-visualize-related-articles/) to show papers that are similar to the one the user is currently viewing. However, this feature is limited to the papers that are most similar to the one the user is viewing. Our project will provide a more comprehensive view of the connections between papers, authors, and concepts. Moreover, we will provide characterics of papers such as the number of citations, the number of authors, and the keywords to help the user understand the importance of the paper.

Moreover, [Paperscape](https://paperscape.org/) is a web-based tool that visualizes the connections between papers and all papers in arXiv. Our project will be similar to Paperscape but provide graph analysis and community detection to help the user understand the connections between papers and authors and more easily find relevant papers.

Finally, [Connected Papers](https://tools.kausalflow.com/tools/connectedpapers/) is a tool to visualize the connections between papers. Our project will be similar to Connected Papers also but same as Paperscape, we will provide graph analysis and community detection to help the user understand the connections between papers and authors and more easily find relevant papers.

### How are we going to solve it?
1. Data Collection: We will use the arXiv API to get the data we need. We will get the abstracts of the papers, the authors, the citations, and the keywords. We will use the Python library [arxiv](https://lukasschwab.me/arxiv.py/arxiv.html).

2. Data Analysis: We will build a graph where the nodes are papers, authors, or concepts, and the edges are citations, co-authorships, or keyword/topic similarities. We will use centrality measures like PageRank or eigenvector centrality to identify influential papers or authors. We will also apply community detection algorithms like Louvain or Infomap to find clusters of papers or topics.

3. Data Visualization: We will build an interactive graph showing key topics, authors, or seminal papers. The user will be able to filter the graph by field, citation count, or date. We will also provide short, easy-to-understand summaries (abstracts). There are different methods to create interactive graphs. One good option to get inspiration is the [Org Roam UI](https://github.com/org-roam/org-roam-ui). There are different Python modules to use, such as [pyvis](https://pyvis.readthedocs.io/en/latest/tutorial.html#networkx-integration) with NetworkX or [Bokeh](https://melaniewalsh.github.io/Intro-Cultural-Analytics/06-Network-Analysis/02-Making-Network-Viz-with-Bokeh.html).

## Database 

The schema of the database is as follows:

![Database Schema](resources/database_schema.png)

### **1. Paper**
Represents a research paper with metadata and relationships to authors and referenced papers.

- **Fields:**
  - `id` (`String`): Unique Semantic Scholar ID for the paper.
  - `title` (`String`): The title of the paper.
  - `corpusId` (`Int?`): Corpus ID (optional identifier).
  - `url` (`String?`): URL to the paper (optional).
  - `year` (`Int?`): Year of publication (optional).
  - `isOpenAccess` (`Boolean`): Indicates if the paper is open access (default is `false`).
  - `openAccessPdf` (`String?`): URL to the open access PDF (optional).
  - `citationCount` (`Int`): Total number of citations (default is `0`).
  - `influentialCitationCount` (`Int`): Count of influential citations (default is `0`).
  - `fieldOfStudy` (`String`): The primary field of study for the paper.

- **Relations:**
  - `authors` (`PaperAuthor[]`): List of authors associated with the paper.
  - `references` (`PaperReference[]`): Papers that this paper references (as the citing paper).
  - `citedBy` (`PaperReference[]`): Papers that cite this paper.

### **2. Author**
Represents an author of one or more research papers.

- **Fields:**
  - `id` (`String`): Unique Semantic Scholar ID for the author.
  - `name` (`String`): Name of the author.
  - `url` (`String?`): URL to the author's profile or homepage (optional).
  - `citationCount` (`Int`): Total number of citations the author has received (default is `0`).
  - `paperCount` (`Int`): Total number of papers the author has published (default is `0`).
  - `homepage` (`String?`): URL to the author's homepage (optional).
  - `hIndex` (`Int`): Author's h-index (default is `0`).

### **3. PaperAuthor**
Represents the many-to-many relationship between `Paper` and `Author`.

- **Fields:**
  - `paperId` (`String`): ID of the associated paper.
  - `authorId` (`String`): ID of the associated author.

- **Relations:**
  - `paper` (`Paper`): The paper associated with this relationship.
  - `author` (`Author`): The author associated with this relationship.

### **4. PaperReference**
Represents the many-to-many relationship where a `Paper` references another `Paper`.

- **Fields:**
  - `paperId` (`String`): ID of the citing paper.
  - `referenceId` (`String`): ID of the referenced paper.
  - `isInfluential` (`Boolean`): Indicates if the reference is influential (default is `false`).

- **Relations:**
  - `paper` (`Paper`): The citing paper.
  - `reference` (`Paper`): The referenced paper.
