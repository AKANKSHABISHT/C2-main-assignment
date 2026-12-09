
import os
from dotenv import load_dotenv
from litellm import completion

load_dotenv()

LLM_MODEL = os.getenv("LLM_MODEL", "ollama/llama3.2:3b")

def ask_llm(messages):
    response = completion(
        model=LLM_MODEL,
        messages=messages,
        temperature=0,
     api_base=os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
    )
    return response.choices[0].message.content
