import asyncio
import threading
from itertools import batched
from typing import Any

from ollama import AsyncClient

from logger import Colors
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore
from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter
#from langchain_unstructured import UnstructuredLoader
from loguru import logger
import re
import requests

from crawler import crawl
from settings import SETTINGS
from embeddings_vector_store import create_vector_store, vector_store_delete


from concurrent.futures import ThreadPoolExecutor


#LLMS_TXT = "https://docs.langchain.com/llms.txt"

def get_documentation_urls() -> list[str]:
    """Find every LangChain Python docs page through the site's llms.txt."""
    llms_txt = requests.get(SETTINGS.CRAWLER_URL, timeout=30).text
    python_line = next(line for line in llms_txt.splitlines() if "Build / Python" in line)
    python_index = re.search(r"\((https://\S+?\.txt)\)", python_line).group(1)
    index = requests.get(python_index, timeout=30).text
    urls = re.findall(r"\((https://docs\.langchain\.com/\S+?\.md)\)", index)
    return [url for url in urls if "/oss/python/" in url]


def chunk_urls(urls: list[str], chunk_size: int = 20) -> list[tuple[str]]:
    """Split the URLs into batches for TavilyExtract."""
    return list(batched(urls, chunk_size))
    #return [urls[i : i + chunk_size] for i in range(0, len(urls), chunk_size)]


async def extract_batch(urls: tuple[str], batch_num: int) -> list[dict[str, Any]]:
    """Extract one batch of URLs with TavilyExtract."""
    logger.info(f"🔄 Crawl4AI: Processing batch {batch_num} with {len(urls)} URLs")
    #response = await tavily_extract.ainvoke(input={"urls": urls})
    results = await crawl(urls)
    #response = await crawl(urls)
    #results = response.get("results", [])
    logger.success(f"Crawl4AI: Completed batch {batch_num} - {len(results)} pages")
    return results


async def async_extract(url_batches: list[tuple[str]]) -> list[Document]:
    """Extract all batches concurrently and turn each page into a LangChain Document."""
    logger.info("DOCUMENT EXTRACTION PHASE")
    tasks = [extract_batch(batch, i + 1) for i, batch in enumerate(url_batches)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_docs: list[Document] = []
    for batch_num, batch_results in enumerate(results, start=1):
        if isinstance(batch_results, Exception):
            logger.error(f"Crawl4AI: Batch {batch_num} failed - {batch_results}")
            continue
        for result in batch_results:
            if not result.get("raw_content"):
                logger.warning(f"Crawl4AI: Skipping {result.get('url')} - no content")
                continue
            all_docs.append(
                Document(
                    page_content=result["raw_content"],
                    metadata={"source": result["url"]},
                )
            )
    logger.success(f"Crawl4AI: Extracted {len(all_docs)} documents")
    return all_docs


async def index_documents_async(documents: list[Document], batch_size: int = 50):
    """Process documents in batches asynchronously."""

    # from concurrent.futures import ThreadPoolExecutor
    #
    # asyncio.get_running_loop().set_default_executor(
    #     ThreadPoolExecutor(max_workers=20)
    # )

    logger.info("VECTOR STORAGE PHASE")
    logger.info(
        f"📚 VectorStore Indexing: Preparing to add {len(documents)} documents to vector store",
        Colors.DARKCYAN,
    )

    # Create batches
    batches = list(batched(documents, batch_size))
    # batches = [
    #     documents[i : i + batch_size] for i in range(0, len(documents), batch_size)
    # ]

    logger.info(
        f"📦 VectorStore Indexing: Split into {len(batches)} batches of {batch_size} documents each"
    )

    vector_store = create_vector_store()
    vector_store_delete()

    # update_documents runs in worker threads (asyncio.to_thread), so a threading.Lock
    # (not asyncio.Lock) is needed to allow only one batch insert at a time.
    # insert_lock = threading.Lock()

    async def update_documents(docs: list[Document], batch_num: int, count: int) -> bool:
        try:
            #vs = create_vector_store()
            logger.info(
                f"VectorStore Indexing started for: {batch_num}/{count} ({len(docs)} documents)"
            )
            await vector_store.aadd_documents(docs)
            logger.success(
                f"VectorStore Indexing: "
                f"Successfully added batch {batch_num}/{count} ({len(docs)} documents)"
            )
        except Exception as e:
            logger.error(f"VectorStore Indexing: Failed to add batch {batch_num} - {e}")
            return False
        return True
        #return vector_store.add_documents(docs)


    # Process all batches concurrently
    async def add_batch(batch: list[Document] | tuple[Document], batch_num: int) -> bool:
        batch = list(batch) if isinstance(batch, tuple) else batch
        return await update_documents(batch, batch_num, len(batches))
        #return await asyncio.to_thread(update_documents, vs, batch, batch_num, len(batches))


    # Process batches concurrently
    tasks = [add_batch(batch, i + 1) for i, batch in enumerate(batches)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Count successful batches
    successful = sum(1 for result in results if result is True)

    if successful == len(batches):
        logger.success(
            f"VectorStore Indexing: All batches processed successfully! ({successful}/{len(batches)})"
        )
    else:
        logger.warning(
            f"VectorStore Indexing: Processed {successful}/{len(batches)} batches successfully"
        )


# def ingest_documents() -> VectorStore:
#     logger.info("Ingesting...")
#     loader = UnstructuredLoader(
#         file_path=SETTINGS.SOURCE_FILE_PATH,
#         chunking_strategy=SETTINGS.CHUNKING_STRATEGY,
#         max_characters=SETTINGS.LOADER_MAX_CHARACTERS,
#     )
#     documents = loader.load()
#     logger.info(f"Loaded document {documents}")
#
#     text_splitter = CharacterTextSplitter(
#         chunk_size=SETTINGS.SPLITTER_CHUNK_SIZE,
#         chunk_overlap=0,
#     )
#     texts = text_splitter.split_documents(documents)
#     return get_vector_store_from_documents(texts)


async def main():
    """Main async function to orchestrate the entire process."""
    logger.info("DOCUMENTATION INGESTION PIPELINE")

    logger.info(
        f"📄 llms.txt: Reading the documentation index from {SETTINGS.CRAWLER_URL}",
        Colors.PURPLE
    )
    urls = get_documentation_urls()
    logger.success(f"llms.txt: Found {len(urls)} documentation pages")

    url_batches = chunk_urls(urls, chunk_size=20)
    all_docs = await async_extract(url_batches)

    # Split documents into chunks
    logger.info("DOCUMENT CHUNKING PHASE")
    logger.info(
        f"✂️  Text Splitter: Processing {len(all_docs)} documents with 2000 chunk size and 200 overlap",
        Colors.YELLOW,
    )
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=200)
    splitted_docs = text_splitter.split_documents(all_docs)
    logger.success(
        f"Text Splitter: Created {len(splitted_docs)} chunks from {len(all_docs)} documents"
    )

    # Process documents asynchronously
    await index_documents_async(splitted_docs, batch_size=60)

    logger.info("PIPELINE COMPLETE")
    logger.success("🎉 Documentation ingestion pipeline finished successfully!")
    logger.info("📊 Summary:", Colors.BOLD)
    logger.info(f"   • URLs found: {len(urls)}")
    logger.info(f"   • Documents extracted: {len(all_docs)}")
    logger.info(f"   • Chunks created: {len(splitted_docs)}")


if __name__ == '__main__':
    asyncio.run(main())
