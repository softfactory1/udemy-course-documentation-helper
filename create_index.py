from langchain_postgres import PGVectorStore
from langchain_postgres.v2.indexes import DistanceStrategy, HNSWIndex

from db import ENGINE
from embeddings_db import EMBEDDING_SIZE, EMBEDDING_TABLE, METADATA_COLUMNS, EMBEDDINGS, METADATA_NAMES

if __name__ == "__main__":
    ENGINE.init_vectorstore_table(
        table_name=EMBEDDING_TABLE,
        vector_size=EMBEDDING_SIZE,
        metadata_columns=METADATA_COLUMNS,
        overwrite_existing=True,
    )
    store = PGVectorStore.create_sync(
        engine=ENGINE,
        table_name=EMBEDDING_TABLE,
        embedding_service=EMBEDDINGS,
        metadata_columns=METADATA_NAMES,
    )
    store.apply_vector_index(HNSWIndex(distance_strategy=DistanceStrategy.COSINE_DISTANCE))
