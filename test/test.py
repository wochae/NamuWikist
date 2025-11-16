import os
from dotenv import load_dotenv

load_dotenv()


def test_env():
    required = ["AOAI_ENDPOINT", "AOAI_API_KEY", "AOAI_DEPLOY_GPT4O_MINI", "AOAI_DEPLOY_EMBED_3_SMALL"]
    missing = [k for k in required if not os.getenv(k)]
    assert not missing, f"Missing envs: {missing}"


def test_search_basic():
    from config import Config
    from retrieval import NamuWikiSearch
    s = NamuWikiSearch(Config())
    results = s.search("이순신", max_results=3)
    assert isinstance(results, list)
    assert len(results) > 0
    assert "url" in results[0]

    