import re
import time
import html
import urllib.parse
import requests
import os
from pathlib import Path
from bs4 import BeautifulSoup
from typing import List, Dict, Optional, Tuple

from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

from config import Config

class LocalNamuWikiSearch:
    """로컬 HTML 파일을 읽어서 처리하는 클래스"""
    
    def __init__(self, documents_path: str = "documents/"):
        self.documents_path = Path(documents_path)
        
    def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """로컬 파일에서 검색어와 관련된 파일을 찾습니다."""
        results = []
        
        if not self.documents_path.exists():
            return results
            
        # HTML 파일들을 찾습니다
        html_files = list(self.documents_path.glob("*.html"))
        
        for html_file in html_files:
            # 파일명에서 제목 추출
            title = html_file.stem.replace(" - 나무위키", "")
            
            # 검색어가 제목에 포함되어 있는지 확인
            if query.lower() in title.lower():
                results.append({
                    "title": title,
                    "url": str(html_file)
                })
        
        return results[:max_results]


class LocalNamuWikiPage:
    """로컬 HTML 파일을 파싱하는 클래스"""
    
    def __init__(self, cfg: Config):
        self.cfg = cfg
        
    def fetch(self, file_path: str) -> Dict:
        """로컬 HTML 파일을 읽어서 파싱합니다."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
                
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 제목 추출
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text().replace(" - 나무위키", "")
            else:
                title = Path(file_path).stem.replace(" - 나무위키", "")
            
            # 본문 내용 추출
            text_parts = []
            
            # 메타 description에서 내용 추출
            meta_desc = soup.find('meta', property='og:description')
            if meta_desc:
                content = meta_desc.get('content', '')
                if content:
                    text_parts.append(content)
            
            # body 태그에서 텍스트 추출
            body = soup.find('body')
            if body:
                # 스크립트와 스타일 태그 제거
                for script in body(["script", "style", "nav", "header", "footer"]):
                    script.decompose()
                
                # 주요 콘텐츠 영역 찾기
                main_content = body.find('main') or body.find('article') or body
                
                # 텍스트 추출
                for elem in main_content.find_all(["p", "li", "h1", "h2", "h3", "h4", "div"]):
                    text = elem.get_text(" ", strip=True)
                    if text and len(text) > 10:  # 너무 짧은 텍스트는 제외
                        text_parts.append(text)
            
            # 링크 추출
            links = []
            for a in soup.find_all("a", href=True):
                href = a["href"]
                anchor_text = a.get_text(strip=True)
                if href.startswith("/w/"):
                    full_url = urllib.parse.urljoin("https://namu.wiki", href)
                    links.append({"text": anchor_text, "url": full_url})
            
            full_text = '\n'.join(text_parts)
            # 여러 줄바꿈을 하나로 정리
            full_text = re.sub(r'\n\s*\n', '\n\n', full_text)
            
            return {
                "title": title,
                "url": f"file://{file_path}",
                "text": full_text,
                "links": links
            }
            
        except Exception as e:
            print(f"로컬 파일 읽기 오류: {e}")
            return {
                "title": "오류",
                "url": f"file://{file_path}",
                "text": f"파일을 읽는 중 오류가 발생했습니다: {e}",
                "links": []
            }


class NamuWikiSearch:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": cfg.USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        })

    def search(self, query: str, max_results: int = 5) -> List[Dict]:
        # 요청 간 지연으로 봇 탐지 우회
        time.sleep(1)
        url = f"https://namu.wiki/Search?q={urllib.parse.quote(query)}"
        try:
            resp = self.session.get(url, timeout=10)
            resp.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if resp.status_code == 403:
                raise Exception(f"나무위키 접근이 차단되었습니다 (403 Forbidden). "
                              f"잠시 후 다시 시도하거나 다른 검색어를 사용해보세요. "
                              f"URL: {url}")
            else:
                raise e
        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        # 검색 결과 링크 추출: /w/ 타이틀로 이동하는 앵커
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("/w/"):
                title = a.get_text(strip=True)
                full_url = urllib.parse.urljoin("https://namu.wiki", href)
                if title and full_url:
                    results.append({"title": title, "url": full_url})
        # 중복 제거
        unique = []
        seen = set()
        for r in results:
            if r["url"] not in seen:
                unique.append(r)
                seen.add(r["url"])
        return unique[:max_results]

class NamuWikiPage:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": cfg.USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        })

    def fetch(self, url_or_title: str) -> Dict:
        # 요청 간 지연으로 봇 탐지 우회
        time.sleep(1)
        if url_or_title.startswith("http"):
            url = url_or_title
        else:
            url = f"https://namu.wiki/w/{urllib.parse.quote(url_or_title)}"
        try:
            resp = self.session.get(url, timeout=10)
            resp.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if resp.status_code == 403:
                raise Exception(f"나무위키 페이지 접근이 차단되었습니다 (403 Forbidden). "
                              f"잠시 후 다시 시도해보세요. URL: {url}")
            else:
                raise e
        soup = BeautifulSoup(resp.text, "html.parser")
        title = soup.find("title").get_text(strip=True) if soup.find("title") else url_or_title

        # 본문 텍스트 추출: 주요 콘텐츠 영역 추정
        main = soup.find("main") or soup.find("article") or soup
        text_parts = []
        for elem in main.find_all(["p", "li", "h2", "h3", "h4"]):
            txt = elem.get_text(" ", strip=True)
            if txt:
                text_parts.append(txt)
        full_text = "\n".join(text_parts)

        # 링크 추출
        links = []
        for a in main.find_all("a", href=True):
            href = a["href"]
            anchor_text = a.get_text(strip=True)
            if href.startswith("/w/"):
                full_url = urllib.parse.urljoin("https://namu.wiki", href)
                links.append({"text": anchor_text, "url": full_url})

        return {"title": title, "url": url, "text": full_text, "links": links}

class WikiVectorStore:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.embeddings = AzureOpenAIEmbeddings(
            azure_endpoint=cfg.AOAI_ENDPOINT,
            azure_deployment=cfg.AOAI_DEPLOY_EMBED_3_SMALL,
            api_key=cfg.AOAI_API_KEY,
            api_version=cfg.AOAI_API_VERSION,
        )

    def build(self, page: Dict) -> FAISS:
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        chunks = splitter.split_text(page["text"])
        docs = [Document(page_content=c, metadata={"source": page["url"], "title": page["title"]}) for c in chunks]
        store = FAISS.from_documents(docs, self.embeddings)
        return store

    def query(self, store: FAISS, question: str, k: int = 4) -> Tuple[List[Document], List[Tuple[Document, float]]]:
        docs = store.similarity_search(question, k=k)
        docs_with_scores = store.similarity_search_with_score(question, k=k)
        return docs, docs_with_scores