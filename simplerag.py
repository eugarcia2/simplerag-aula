#!/usr/bin/env python
# coding: utf-8

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_openai import ChatOpenAI
from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence

import os
import json

from dotenv import load_dotenv
load_dotenv()


OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
print("OPENAI_API_KEY:", OPENAI_API_KEY)  # Deve mostrar sua chave ou None

# Load dos modelos (Embeddings e LLM)
# Load models (Embeddings and LLM)
embeddings_model = OpenAIEmbeddings()
llm = ChatOpenAI(
    model_name="gpt-3.5-turbo",
    max_tokens=200,
    
)

def loadData():
    # Load PDF
    pdf_link = "DOC-SF238339076816-20230503.pdf"
    loader = PyPDFLoader(pdf_link, extract_images=False)
    pages = loader.load_and_split()

    # Split into Chunks (Document pieces)
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=4000,
        chunk_overlap=20,
        length_function=len,
        add_start_index=True,
    )

    chunks = text_splitter.split_documents(pages)
    vector_db = Chroma.from_documents(chunks, embedding=embeddings_model)

    # Load Retriever
    return vector_db.as_retriever(search_kwargs={"k": 3})

def getRelevantDocs(question):
    retriever = loadData()
    return retriever.invoke(question)

def ask(question, llm):
    TEMPLATE = """
    You are a specialist in legislation and technology. Answer the question below using the provided context.
    Context: {context}
    
    Question: {question}
    """
    prompt = PromptTemplate(input_variables=["context", "question"], template=TEMPLATE)
    sequence = RunnableSequence(prompt | llm)
    context = getRelevantDocs(question)
    return sequence.invoke({"context": context,"question": question})


def lambda_handler(event, context):
    body = json.loads(event.get("body", {}))
    query = body.get("question")
    response = ask(query, llm).content
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps({
            "message": "Task completed successfully",
            "details": response,
        })
    }

