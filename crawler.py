
import os
import ssl

import certifi
from crawl4ai import AsyncWebCrawler

# Configure SSL context to use certifi certificates
ssl_context = ssl.create_default_context(cafile=certifi.where())
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()


async def crawl(urls: list[str] | tuple[str]):
    urls = list(urls) if isinstance(urls, tuple) else urls
    # filter_chain = FilterChain([
    #     # reverse=True -> skip URLs matching any of the patterns
    #     URLPatternFilter(patterns=SETTINGS.CRAWLER_EXCLUDED_PATTERNS, reverse=True),
    # ])
    # config = CrawlerRunConfig(
    #     deep_crawl_strategy=BFSDeepCrawlStrategy(
    #         max_depth=2,
    #         include_external=False,
    #         #filter_chain=filter_chain,
    #         #max_pages=SETTINGS.CRAWLER_MAX_PAGES,
    #     )
    # )
    async with AsyncWebCrawler() as crawler_ai:
        results = await crawler_ai.arun_many(urls)
        data = [{"raw_content": r.markdown, "url": r.url} for r in results if r.success]
        return data
        # return [
        #     Document(page_content=r.markdown, metadata={"source": r.url})
        #     for r in results if r.success
        # ]

# docs = asyncio.run(crawl([SETTINGS.CRAWLER_URL]))
# get_vector_store_from_documents(docs)
# logger.info(f"Scrap {len(docs)} pages")
