from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import Column

from settings import SETTINGS

EMBEDDING_TABLE = SETTINGS.EMBEDDINGS_INDEX_NAME
EMBEDDING_MODEL = SETTINGS.OLLAMA_EMBEDDINGS_MODEL
EMBEDDINGS = OllamaEmbeddings(
    model=EMBEDDING_MODEL, num_ctx=2048, keep_alive=SETTINGS.OLLAMA_EMBEDDINGS_MODEL_KEEP_ALIVE
)
EMBEDDING_SIZE = len(EMBEDDINGS.embed_query("test"))
METADATA_COLUMNS = [
    Column("source", "TEXT"),
    Column("page", "INTEGER"),
]
METADATA_NAMES = ["source", "page"]
