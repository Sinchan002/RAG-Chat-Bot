import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from dotenv import load_dotenv

load_dotenv()


from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import ChatGoogleGenerativeAI


## Document Loading
loader = PyPDFLoader("./result.pdf")

docs = loader.load()

## Splitting Document
splitter = RecursiveCharacterTextSplitter(chunk_size = 1000, chunk_overlap = 500)
docs = splitter.split_documents(docs);

## Embeddings and Vector Store

embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-2-preview")

vectordb = InMemoryVectorStore.from_documents(
    documents = docs,
    embedding = embeddings
)

Query = "What is the name of the marksheet holder and the grade earned in Software Engineering subject?"
documents = vectordb.similarity_search(Query, k=1)

#print(documents[0].page_content)
## generating context
context = ""
for doc in documents:
    
    context += doc.page_content
#generating Prompt
prompt = f"""
you are a helpfull  assistant and provide answer based on the context provide below
Context: {context}

Question : {Query}
"""
# Generting response
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash")

answer = llm.invoke(prompt)

if isinstance(answer.content, str):
    print(answer.content)
elif isinstance(answer.content, list):
    for part in answer.content:
        if isinstance(part, dict) and "text" in part:
            print(part["text"])
        else:
            print(part)
else:
    print(answer.content)
