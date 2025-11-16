from typing import Dict, Any, List
from typing_extensions import TypedDict

from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.checkpoint.memory import MemorySaver

from config import Config
from retrieval import NamuWikiSearch, NamuWikiPage, WikiVectorStore, LocalNamuWikiSearch, LocalNamuWikiPage

class NamuState(MessagesState):
    question: str = ""
    selected: Dict[str, Any] = {}
    context_docs: List[Dict[str, Any]] = []
    answer: str = ""

class NamuWikiAgentSystem:
    def __init__(self):
        self.cfg = Config()
        self.cfg.validate()

        self.llm = AzureChatOpenAI(
            azure_endpoint=self.cfg.AOAI_ENDPOINT,
            azure_deployment=self.cfg.AOAI_DEPLOY_GPT4O_MINI,
            api_version=self.cfg.AOAI_API_VERSION,
            api_key=self.cfg.AOAI_API_KEY,
            temperature=0.2,
        )
        self.searcher = NamuWikiSearch(self.cfg)
        self.page = NamuWikiPage(self.cfg)
        self.vs = WikiVectorStore(self.cfg)
        
        # 로컬 파일 처리용 인스턴스 추가
        self.local_searcher = LocalNamuWikiSearch()
        self.local_page = LocalNamuWikiPage(self.cfg)

    def search_namuwiki(self, query: str) -> List[Dict[str, Any]]:
        """로컬 나무위키 파일에서 검색 결과 상위 N개 반환"""
        try:
            # 먼저 로컬 파일에서 검색 시도
            local_results = self.local_searcher.search(query, max_results=5)
            if local_results:
                return local_results
            
            # 로컬 파일에서 찾지 못한 경우 온라인 검색 시도 (403 오류 가능성 있음)
            print(f"로컬 파일에서 '{query}' 관련 문서를 찾지 못했습니다. 온라인 검색을 시도합니다...")
            return self.searcher.search(query, max_results=5)
        except Exception as e:
            print(f"검색 중 오류 발생: {e}")
            return []

    def open_namuwiki(self, url_or_title: str) -> Dict[str, Any]:
        """로컬 나무위키 파일 열기 및 본문/링크 추출"""
        try:
            # 로컬 파일 경로인지 확인
            if url_or_title.startswith("/Users/") or url_or_title.startswith("file://"):
                file_path = url_or_title.replace("file://", "")
                return self.local_page.fetch(file_path)
            
            # 온라인 페이지 접근 시도 (403 오류 가능성 있음)
            print(f"온라인 페이지 접근을 시도합니다: {url_or_title}")
            return self.page.fetch(url_or_title)
        except Exception as e:
            print(f"페이지 열기 중 오류 발생: {e}")
            return {
                "title": "오류",
                "url": url_or_title,
                "text": f"페이지를 열 수 없습니다: {e}",
                "links": []
            }

    def build_context(self, page: Dict[str, Any], question: str) -> Dict[str, Any]:
        """페이지로 벡터스토어 구축 후 질문 기반 유사도 상위 문서 반환"""
        store = self.vs.build(page)
        docs, docs_scores = self.vs.query(store, question, k=5)
        return {
            "docs": [{"content": d.page_content, "source": d.metadata.get("source"), "title": d.metadata.get("title")} for d in docs],
            "scores": [(d.metadata.get("title"), s) for d, s in docs_scores],
        }

    def _query_analyzer(self, state: NamuState) -> NamuState:
        """질문 재정의 및 검색 키워드 도출"""
        prompt = f"""
당신은 나무위키 전문 사서입니다.
질문을 명확히 하기 위해 핵심 키워드 3~5개를 제안하고, 모호한 부분은 짚어주세요.
질문: {state["question"]}
"""
        msg = self.llm.invoke([HumanMessage(content=prompt)])
        state["messages"] += [AIMessage(content=msg.content, name="query_analyzer")]
        return state

    def _search_agent(self, state: NamuState) -> NamuState:
        """검색 수행 및 후보 선택"""
        results = self.search_namuwiki(state["question"])
        state["messages"] += [AIMessage(content=f"검색 결과 {len(results)}건", name="search_agent")]
        if results:
            state["selected"] = results[0]  # 우선 1순위 선택 (UI에서 변경 가능)
        return state

    def _context_agent(self, state: NamuState) -> NamuState:
        """페이지 열고 RAG 컨텍스트 구축"""
        if not state.get("selected"):
            return state
        page = self.open_namuwiki(state["selected"]["url"])
        ctx = self.build_context(page, state["question"])
        state["context_docs"] = ctx["docs"]
        state["messages"] += [AIMessage(content=f"컨텍스트 문서 {len(state['context_docs'])}개 준비", name="context_agent")]
        return state

    def _answer_agent(self, state: NamuState) -> NamuState:
        """컨텍스트 기반 답변 작성 + 링크/인물 해설"""
        ctx_text = "\n\n".join([f"- [{d['title']}]({d['source']}): {d['content']}" for d in state.get("context_docs", [])[:4]])
        prompt = f"""
역할: 나무위키 사서. 질문자의 혼동을 줄이고 문맥을 정리해 안내하세요.
- 인명/용어가 하이퍼링크로만 존재하는 경우, 필요한 경우 맥락을 보충하세요.
- 답변은 단계적으로 구조화하고, 출처 링크를 명시하세요.
질문: {state["question"]}

컨텍스트:
{ctx_text}

출력 형식:
1) 요약
2) 핵심 설명 (오해 가능 포인트 정리)
3) 관련 인물/용어 해설
4) 참고 링크 목록
"""
        msg = self.llm.invoke([HumanMessage(content=prompt)])
        state["answer"] = msg.content
        state["messages"] += [AIMessage(content="최종 답변 생성", name="answer_agent")]
        return state

    def build_graph(self):
        builder = StateGraph(NamuState)
        builder.add_node("query_analyzer", self._query_analyzer)
        builder.add_node("search", self._search_agent)
        builder.add_node("context", self._context_agent)
        # 상태 키 'answer'와 충돌을 피하기 위해 노드명 변경
        builder.add_node("finalize_answer", self._answer_agent)

        builder.add_edge(START, "query_analyzer")
        builder.add_edge("query_analyzer", "search")
        builder.add_edge("search", "context")
        builder.add_edge("context", "finalize_answer")
        builder.add_edge("finalize_answer", END)

        memory = MemorySaver()
        graph = builder.compile(checkpointer=memory)
        return graph

    def run(self, question: str, thread_id: str | None = None) -> Dict[str, Any]:
        graph = self.build_graph()
        import uuid
        tid = thread_id or f"st-{uuid.uuid4().hex}"
        result = graph.invoke(
            {"messages": [HumanMessage(content=question)], "question": question},
            config={"configurable": {"thread_id": tid}}
        )
        return {
            "answer": result["answer"],
            "selected": result.get("selected", {}),
            "context_docs": result.get("context_docs", []),
            "trace": [m.content for m in result["messages"] if isinstance(m, AIMessage)],
        }