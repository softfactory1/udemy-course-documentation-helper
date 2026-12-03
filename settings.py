from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    OLLAMA_API_KEY: str = "12345"
    OLLAMA_MODEL: str
    OLLAMA_EMBEDDINGS_MODEL: str
    OLLAMA_MODEL_KEEP_ALIVE: int | str | None
    OLLAMA_EMBEDDINGS_MODEL_KEEP_ALIVE: int

    TAVILY_API_KEY: str | None = None

    SEARX_HOST: str
    SEARXNG_MAX_RESULTS: int = 5

    PHOENIX_PROJECT_NAME: str = "udemy-langchain-course"
    PHOENIX_RAG_GIST_PROJECT_NAME: str = "rag-gist"
    PHOENIX_TRACES_ENDPOINT: str = "http://localhost:6006/v1/traces"
    PHOENIX_AUTO_INSTRUMENT: bool = True

    EMBEDDINGS_INDEX_NAME: str
    DB_CONNECTION_URL: str
    SOURCE_FILE_PATH: str
    LOADER_MAX_CHARACTERS: int = 1_000_000
    CHUNKING_STRATEGY: str = "basic"
    SPLITTER_CHUNK_SIZE: int = 1000
    #SPLITTER_CHUNK_SIZE: int = 10

    CRAWLER_URL: str
    CRAWLER_EXCLUDED_PATTERNS: list[str] = ["*bugs.python.org/issue*"]
    CRAWLER_MAX_PAGES: int = 50

SETTINGS = Settings()