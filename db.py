from langchain_postgres import PGEngine

from settings import SETTINGS


ENGINE = PGEngine.from_connection_string(url=SETTINGS.DB_CONNECTION_URL)
