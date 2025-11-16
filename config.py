import os
from dotenv import load_dotenv

class Config:
    def __init__(self):
        load_dotenv()
        self.AOAI_ENDPOINT = os.getenv("AOAI_ENDPOINT")
        self.AOAI_API_KEY = os.getenv("AOAI_API_KEY")
        self.AOAI_DEPLOY_GPT4O_MINI = os.getenv("AOAI_DEPLOY_GPT4O_MINI", "gpt-4o-mini")
        self.AOAI_DEPLOY_GPT4O = os.getenv("AOAI_DEPLOY_GPT4O", "gpt-4o")
        self.AOAI_DEPLOY_EMBED_3_SMALL = os.getenv("AOAI_DEPLOY_EMBED_3_SMALL", "text-embedding-3-small")
        self.AOAI_API_VERSION = os.getenv("AOAI_API_VERSION", "2024-02-15-preview")

        # 검색/파싱 설정 - 일반적인 브라우저로 위장
        self.USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def validate(self):
        missing = []
        for key in ["AOAI_ENDPOINT", "AOAI_API_KEY", "AOAI_DEPLOY_GPT4O_MINI", "AOAI_DEPLOY_EMBED_3_SMALL"]:
            if getattr(self, key) in (None, "",):
                missing.append(key)
        if missing:
            raise ValueError(f"Missing required environment: {', '.join(missing)}")