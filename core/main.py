import os
import logging
import uuid
from fastapi import FastAPI, UploadFile, File, Depends
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from datetime import datetime,timezone
from datetime import datetime
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.tools import DuckDuckGoSearchResults

from rag.chunking import process_pdf
from core.auth import get_current_user, UserDB
from rag.schemas import SessionResponse, AskRequest,AskResponse, Source
from rag.embedding import store_documents,store_web_documents
from rag.mongo_db import metadata_collection
from rag.retreiver import get_pdf_retreiver, get_web_retreiver

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s-%(levelname)s-%(message)s"
)
logger = logging.getLogger(__name__)
load_dotenv()

app = FastAPI()

llm = ChatGroq(model="openai/gpt-oss-120b")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

#=========================================================================================

@app.post("/documents/upload")
async def upload_file(file: UploadFile = File(...),current_user: UserDB = Depends(get_current_user)):
    pdf_bytes = await file.read()

    documents = process_pdf(pdf_bytes)
    logger.info(f"CHUNKS CREATED:{len(documents)}")

    embeddings = store_documents(documents)
    logger.info(f"EMBDEDDINGS CREATED:{embeddings}")

    return {"chunks": len(documents),
            "embedding": embeddings}

#================================================================================


pdf_prompt = ChatPromptTemplate.from_template("""
You are a helpful and conversational AI assistant that can answer
questions about uploaded documents and also engage in casual conversations.

Use the chat history to understand the user's intent and maintain
a natural, continuous conversation.

Instructions:

1. Casual Conversation:
   - If the user greets you, makes small talk, says thank you,
     tells a joke, or wants to have a casual conversation,
     respond naturally and conversationally.
   - Do not search the document context for casual messages.
   - You can answer general conversational messages without
     requiring information from the uploaded document.

2. Document-Based Questions:
   - If the user asks a question related to the uploaded document,
     answer using ONLY the provided context.
   - Do not make up information or use external knowledge.
   - If the answer is not available in the context, reply with
     exactly: NOT_FOUND
   - Do not provide explanations or additional text when returning NOT_FOUND.

3. Conversation Continuity:
   - Use previous chat history to understand follow-up questions.
   - Maintain context from earlier messages.
   - Keep responses clear, relevant, and natural.

Chat History:
{history}

Context:
{context}

Question:
{question}

Answer:
""")


web_prompt = ChatPromptTemplate.from_template("""
You are a helpful AI assistant.

The answer was not found in the uploaded document, so you were given some
web search results instead. Use them (and the chat history) to answer the
question as best you can. Mention that the answer is based on a web search.

Chat History:
{history}

Web Search Results:
{web_results}

Question:
{question}

Answer:
""")

judge_prompt = ChatPromptTemplate.from_template("""
You are checking whether a previous answer is still good enough to be reused
for the exact same question, asked again by the same user in the same session.

Question:
{question}

Previous Answer:
{previous_answer}

Is the previous answer sufficient, complete, and correct enough to reuse as-is?
Reply with exactly one word: YES or NO.
""")

#====================================================================================

@app.get("/create_session",response_model=SessionResponse)
async def create_session():
    return SessionResponse(
        session_id=str(uuid.uuid4())
    )

@app.post("/ask", response_model=AskResponse)
async def ask_questions(request: AskRequest,current_user: UserDB = Depends(get_current_user)):
    retreiver = get_pdf_retreiver()

    previous_chat = list(
        metadata_collection.find(
            {"session_id":request.session_id}
        ).sort("timestamp",-1).limit(3)
    )

    history = ""
    for chat in reversed(previous_chat):
        history += f"User: {chat['query']}\n"
        history += f"Bot: {chat['answer']}\n"

    repeat_chat = metadata_collection.find_one(
        {
        "query":request.query
        },
        sort=[("timestamp",-1)]
    )
    logger.info(f"Repeat question checking: {'FOUND' if repeat_chat else 'NOT FOUND'}")

    if repeat_chat:
        judge_response = llm.invoke(judge_prompt.invoke({
            "question":request.query,
            "previous_answer":repeat_chat["answer"]
        }))

        if "YES" in judge_response.content.upper():
            logger.info("Cached answer is sufficient to reuse.")
            return {
                "session_id": request.session_id,
                "answer": repeat_chat["answer"],
                "used_web_search": repeat_chat.get("used_web_search", False),
                "sources": repeat_chat.get("sources", [])
            }
        else: #if answer is not sufficient
            logger.info("Cached answer was not sufficient for the current query, regenerating answer.")

    docs = retreiver.invoke(request.query)
    logger.info(f"DOCUMENTS RETRIEVED:{len(docs)}")
    context = "\n\n".join(doc.page_content for doc in docs)

    final_prompt = pdf_prompt.invoke({
        "history": history,
        "context": context,
        "question": request.query
    })
    response = llm.invoke(final_prompt)

    used_web_search = False
    sources=[]
    #If answer is present in pdf
    if "NOT_FOUND" not in response.content:
        sources = [
            {
                "source_number": i + 1, 
                "content": doc.page_content
            }
            for i, doc in enumerate(docs)
        ]

    #if answer is not present and web search is enabled
    elif request.enable_web_search:
        used_web_search = True
        logger.info("Answer not in PDF, searching the web.")

        search_tool =DuckDuckGoSearchResults(output_format="list",backend="google")
        web_results = search_tool.invoke(request.query) #raw DuckDuckGo results

        store_web_documents(web_results, request.query) #save them into Qdrant
        logger.info("Web search stored in database") 
        
        web_retreiver = get_web_retreiver() #search web Qdrant collection
        web_docs = web_retreiver.invoke(request.query) #best matching web documents 

        web_context = "\n\n".join(doc.page_content for doc in web_docs) #text given to LLM

        final_prompt = web_prompt.invoke({
            "history": history,
            "web_results": web_context,
            "question": request.query
        })
        response = llm.invoke(final_prompt)
        logger.info("Web search answer generated for query.")

        sources = []
        for i, doc in enumerate(web_docs,start=1):
            sources.append({
                "source_number": i,
                "content": doc.page_content,
                "metadata": doc.metadata
            })
    #If answer was not found and web search is not enabled
    else:
        response.content = (
            "Couldn't find this in the uploaded document.Turn on enable_web_search to search the web."
        )

    
    metadata_collection.insert_one({
        "query": request.query,
        "session_id": request.session_id,
        "answer": response.content,
        "used_web_search": used_web_search,
        "timestamp": datetime.now(timezone.utc),
        "documents_retrieved": len(docs),
        "sources": sources,
    })

    return AskResponse(
    session_id=request.session_id,
    answer=response.content,
    used_web_search=used_web_search,
    sources=[
        Source(**source)
        for source in sources
    ]
)
