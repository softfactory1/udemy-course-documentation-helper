from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore
from langchain_postgres import PGVectorStore
from loguru import logger
from sqlalchemy import create_engine, text

from db import ENGINE
from embeddings_db import EMBEDDING_TABLE, EMBEDDINGS, METADATA_NAMES
from settings import SETTINGS


def get_vector_store_from_documents(documents: list[Document]) -> VectorStore:
    vector_store_delete(documents)
    return PGVectorStore.from_documents(
        documents,
        EMBEDDINGS,
        ENGINE,
        EMBEDDING_TABLE,
        metadata_columns=METADATA_NAMES,
    )


def create_vector_store() -> PGVectorStore:
    # metadata_columns makes "source"/"page" go into their own table columns
    # (not only the JSON column), so delete(filter={"source": ...}) can match them.
    return PGVectorStore.create_sync(
        ENGINE, EMBEDDINGS, EMBEDDING_TABLE, metadata_columns=METADATA_NAMES
    )


def truncate_vector_store(schema_name: str = "public") -> None:
    """Delete all rows from the embeddings table, keeping the table and its HNSW index.

    PGVectorStore.delete() without ids/filter is a no-op, so this runs TRUNCATE directly.
    """
    table = '"{}"."{}"'.format(
        schema_name.replace('"', '""'), EMBEDDING_TABLE.replace('"', '""')
    )
    engine = create_engine(SETTINGS.DB_CONNECTION_URL)
    try:
        with engine.begin() as conn:
            conn.execute(text(f"TRUNCATE TABLE {table}"))
    finally:
        engine.dispose()


def vector_store_delete(documents: list[Document] | None = None):
    if documents:
        vector_store = create_vector_store()
        sources = {d.metadata["source"] for d in documents}
        for source in sources:
            vector_store.delete(filter={"source": {"$eq": source}})
            logger.info(f"Deleted vector store rows for source {source}")
    else:
        truncate_vector_store()
        logger.info("Deleted all data from vector store.")
