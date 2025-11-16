import streamlit as st
import os
import shutil
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

from agents import NamuWikiAgentSystem
from config import Config

st.set_page_config(page_title="나무위키 사서 에이전트", page_icon="📚", layout="wide")

def save_uploaded_file(uploaded_file):
    """업로드된 파일을 documents 폴더에 저장"""
    documents_dir = Path("documents")
    documents_dir.mkdir(exist_ok=True)
    
    file_path = documents_dir / uploaded_file.name
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return str(file_path)

def get_available_documents():
    """documents 폴더의 HTML 파일 목록 반환"""
    documents_dir = Path("documents")
    if not documents_dir.exists():
        return []
    return list(documents_dir.glob("*.html"))

def init():
    if "agent" not in st.session_state:
        st.session_state.agent = NamuWikiAgentSystem()
    if "history" not in st.session_state:
        st.session_state.history = []

st.markdown("<h1>📚 나무위키 사서 에이전트</h1>", unsafe_allow_html=True)
st.markdown("나무위키를 도서관처럼 이용할 수 있도록 검색, 문맥 정리, 링크 안내를 도와줍니다.")

# 사용 방법 안내
with st.expander("📖 사용 방법 안내", expanded=False):
    st.markdown("""
    ### 🚀 시작하기
    1. **나무위키 페이지 저장**: 관심 있는 나무위키 페이지에서 브라우저 메뉴 → '다른 이름으로 저장' → '웹페이지, 완전' 선택
    2. **파일 업로드**: 왼쪽 사이드바에서 저장한 HTML 파일을 업로드
    3. **질문하기**: 업로드한 문서에 대해 자유롭게 질문
    
    ### ⚠️ 주의사항
    - 나무위키 온라인 접근 시 403 오류가 발생할 수 있어 로컬 파일 방식을 사용합니다
    - 업로드한 HTML 파일의 내용만 검색 가능합니다
    - 본 서비스는 참고용이며, 정확한 정보는 원본 나무위키 페이지를 확인하세요
    
    ### 💡 팁
    - 여러 관련 페이지를 미리 저장해두면 더 풍부한 답변을 받을 수 있습니다
    - 파일명에 검색어가 포함되도록 저장하면 검색이 더 정확합니다
    """)

st.divider()

with st.sidebar:
    st.markdown("### 📁 문서 관리")
    st.markdown("**나무위키 HTML 파일 업로드**")
    st.markdown("1. 나무위키에서 원하는 페이지 접속")
    st.markdown("2. 브라우저에서 '다른 이름으로 저장' → '웹페이지, 완전'")
    st.markdown("3. 저장된 HTML 파일을 아래에 업로드")
    
    uploaded_file = st.file_uploader(
        "HTML 파일 선택", 
        type=['html'],
        help="나무위키 페이지를 HTML로 저장한 파일을 업로드하세요"
    )
    
    if uploaded_file is not None:
        try:
            file_path = save_uploaded_file(uploaded_file)
            st.success(f"파일 업로드 완료: {uploaded_file.name}")
        except Exception as e:
            st.error(f"파일 업로드 실패: {e}")
    
    # 현재 사용 가능한 문서 목록
    available_docs = get_available_documents()
    if available_docs:
        st.markdown("**사용 가능한 문서**")
        for doc in available_docs:
            doc_name = doc.stem.replace(" - 나무위키", "")
            st.write(f"📄 {doc_name}")
    else:
        st.warning("업로드된 문서가 없습니다")
    
    st.divider()
    
    st.markdown("### 🔧 시스템 상태")
    try:
        cfg = Config()
        cfg.validate()
        st.success("Azure OpenAI 설정 확인 완료")
    except Exception as e:
        st.error(f"환경설정 오류: {e}")
    
    st.markdown("### 📝 최근 질의")
    for item in reversed(st.session_state.get("history", [])[-5:]):
        st.write(f"- {item['q'][:30]}…")

init()

st.markdown("### 💬 질문하기")

# 업로드된 문서에 따른 동적 예시 생성
available_docs = get_available_documents()
if available_docs:
    # 업로드된 문서가 있는 경우
    doc_names = [doc.stem.replace(" - 나무위키", "") for doc in available_docs[:3]]
    examples = [
        f"{doc_names[0]}에 대해 자세히 설명해줘" if len(doc_names) > 0 else "업로드된 문서에 대해 설명해줘",
        f"{doc_names[1]}의 주요 특징을 정리해줘" if len(doc_names) > 1 else "문서의 핵심 내용을 요약해줘",
        f"{doc_names[2]}와 관련된 정보를 찾아줘" if len(doc_names) > 2 else "관련 링크와 정보를 알려줘"
    ]
else:
    # 업로드된 문서가 없는 경우
    examples = [
        "먼저 나무위키 HTML 파일을 업로드해주세요",
        "사이드바에서 파일을 업로드한 후 질문하세요",
        "업로드 방법은 위의 '사용 방법 안내'를 참고하세요"
    ]
cols = st.columns(len(examples))
for i, ex in enumerate(examples):
    with cols[i]:
        if st.button(f"예시: {ex[:10]}…", use_container_width=True):
            st.session_state.q = ex

q = st.text_area("나무위키에서 무엇이 궁금하신가요?", key="q", height=120)

if st.button("🚀 검색 및 안내 시작", type="primary"):
    if not q or not q.strip():
        st.warning("질문을 입력해주세요.")
    elif not get_available_documents():
        st.error("먼저 나무위키 HTML 파일을 업로드해주세요. 사이드바의 '문서 관리' 섹션을 확인하세요.")
    else:
        with st.spinner("나무위키 검색 중..."):
            try:
                res = st.session_state.agent.run(q.strip())
                st.session_state.history.append({"q": q.strip(), "t": datetime.now().isoformat(), "res": res})

                st.success("완료!")

                st.markdown("### ⚖️ 최종 안내")
                st.markdown(res["answer"])

                st.markdown("### 🔗 선택된 문서")
                sel = res.get("selected", {})
                if sel:
                    st.write(f"[{sel.get('title', '문서')}]({sel.get('url')})")

                st.markdown("### 📄 참고 컨텍스트 (상위 일치)")
                for i, d in enumerate(res.get("context_docs", [])[:5], 1):
                    with st.expander(f"{i}. {d.get('title')}"):
                        st.write(d.get("content"))
                        if d.get("source"):
                            st.write(f"출처: {d['source']}")

                st.markdown("### 🧠 에이전트 처리 내역")
                for i, step in enumerate(res.get("trace", []), 1):
                    st.write(f"{i}. {step}")

            except Exception as e:
                st.error(f"오류가 발생했습니다: {e}")

st.divider()
st.markdown("""
**📋 이용 안내**
- 본 서비스는 업로드한 나무위키 HTML 파일을 기반으로 동작합니다
- 나무위키 온라인 접근 제한으로 인해 로컬 파일 방식을 사용합니다
- 답변은 참고용이며, 정확한 정보는 원본 나무위키 페이지를 확인하세요
- 개인정보가 포함된 파일은 업로드하지 마세요
""")