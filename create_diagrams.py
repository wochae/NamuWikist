import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, ConnectionPatch
import numpy as np

# 한글 폰트 설정
plt.rcParams['font.family'] = ['Arial Unicode MS', 'AppleGothic', 'Malgun Gothic', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

def create_user_flow_diagram():
    """사용자 플로우 다이어그램 생성"""
    fig, ax = plt.subplots(1, 1, figsize=(14, 10))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis('off')
    
    # 색상 정의
    colors = {
        'user': '#4CAF50',
        'system': '#2196F3', 
        'ai': '#FF9800',
        'data': '#9C27B0'
    }
    
    # 단계별 박스 정의
    steps = [
        {'text': '1. 나무위키 페이지\n브라우저에서 저장', 'pos': (1.5, 10.5), 'color': colors['user']},
        {'text': '2. HTML 파일\n업로드', 'pos': (1.5, 9), 'color': colors['user']},
        {'text': '3. 질문 입력', 'pos': (1.5, 7.5), 'color': colors['user']},
        {'text': '4. 로컬 파일 검색\n(LocalNamuWikiSearch)', 'pos': (4.5, 7.5), 'color': colors['system']},
        {'text': '5. HTML 파싱\n(LocalNamuWikiPage)', 'pos': (7.5, 7.5), 'color': colors['system']},
        {'text': '6. 컨텍스트 구성\n(RAG)', 'pos': (4.5, 6), 'color': colors['data']},
        {'text': '7. Azure OpenAI\n답변 생성', 'pos': (7.5, 6), 'color': colors['ai']},
        {'text': '8. 구조화된 답변\n출력', 'pos': (4.5, 4.5), 'color': colors['system']},
        {'text': '9. 사용자 확인\n(답변/컨텍스트/링크)', 'pos': (1.5, 4.5), 'color': colors['user']}
    ]
    
    # 박스 그리기
    boxes = []
    for step in steps:
        box = FancyBboxPatch(
            (step['pos'][0]-0.7, step['pos'][1]-0.4),
            1.4, 0.8,
            boxstyle="round,pad=0.1",
            facecolor=step['color'],
            edgecolor='black',
            alpha=0.7
        )
        ax.add_patch(box)
        boxes.append(box)
        
        # 텍스트 추가
        ax.text(step['pos'][0], step['pos'][1], step['text'], 
                ha='center', va='center', fontsize=9, fontweight='bold', color='white')
    
    # 화살표 연결
    arrows = [
        (steps[0]['pos'], steps[1]['pos']),
        (steps[1]['pos'], steps[2]['pos']),
        (steps[2]['pos'], steps[3]['pos']),
        (steps[3]['pos'], steps[4]['pos']),
        (steps[4]['pos'], steps[6]['pos']),
        (steps[3]['pos'], steps[5]['pos']),
        (steps[5]['pos'], steps[6]['pos']),
        (steps[6]['pos'], steps[7]['pos']),
        (steps[7]['pos'], steps[8]['pos'])
    ]
    
    for start, end in arrows:
        ax.annotate('', xy=end, xytext=start,
                   arrowprops=dict(arrowstyle='->', lw=2, color='black'))
    
    # 제목
    ax.text(5, 11.5, '나무위키 사서 에이전트 - 사용자 플로우', 
            ha='center', va='center', fontsize=16, fontweight='bold')
    
    # 범례
    legend_elements = [
        patches.Patch(color=colors['user'], label='사용자 액션'),
        patches.Patch(color=colors['system'], label='시스템 처리'),
        patches.Patch(color=colors['ai'], label='AI 처리'),
        patches.Patch(color=colors['data'], label='데이터 처리')
    ]
    ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(0.98, 0.98))
    
    plt.tight_layout()
    plt.savefig('/Users/dachae/IdeaProjects/aiLab/namuwikist/user_flow_diagram.png', 
                dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

def create_architecture_diagram():
    """서비스 아키텍처 다이어그램 생성"""
    fig, ax = plt.subplots(1, 1, figsize=(14, 10))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 10)
    ax.axis('off')
    
    # 색상 정의
    colors = {
        'frontend': '#4CAF50',
        'backend': '#2196F3',
        'ai': '#FF9800',
        'storage': '#9C27B0',
        'external': '#F44336'
    }
    
    # 컴포넌트 정의
    components = [
        # Frontend Layer
        {'text': 'Streamlit UI\n(app.py)', 'pos': (2, 8.5), 'size': (1.8, 0.8), 'color': colors['frontend']},
        {'text': 'File Upload\nInterface', 'pos': (5, 8.5), 'size': (1.6, 0.8), 'color': colors['frontend']},
        
        # Backend Layer
        {'text': 'NamuWikiAgentSystem\n(agents.py)', 'pos': (2, 6.5), 'size': (2, 0.8), 'color': colors['backend']},
        {'text': 'LocalNamuWikiSearch\n(retrieval.py)', 'pos': (5, 6.5), 'size': (2, 0.8), 'color': colors['backend']},
        {'text': 'LocalNamuWikiPage\n(retrieval.py)', 'pos': (8, 6.5), 'size': (2, 0.8), 'color': colors['backend']},
        
        # AI Layer
        {'text': 'LangGraph\nWorkflow', 'pos': (2, 4.5), 'size': (1.8, 0.8), 'color': colors['ai']},
        {'text': 'RAG Pipeline\n(Vector Store)', 'pos': (5, 4.5), 'size': (1.8, 0.8), 'color': colors['ai']},
        {'text': 'Azure OpenAI\nGPT-4o-mini', 'pos': (8, 4.5), 'size': (1.8, 0.8), 'color': colors['external']},
        
        # Storage Layer
        {'text': 'documents/\n(HTML Files)', 'pos': (2, 2.5), 'size': (1.8, 0.8), 'color': colors['storage']},
        {'text': 'Session State\n(Streamlit)', 'pos': (5, 2.5), 'size': (1.8, 0.8), 'color': colors['storage']},
        {'text': 'Config\n(.env)', 'pos': (8, 2.5), 'size': (1.8, 0.8), 'color': colors['storage']}
    ]
    
    # 컴포넌트 박스 그리기
    for comp in components:
        box = FancyBboxPatch(
            (comp['pos'][0] - comp['size'][0]/2, comp['pos'][1] - comp['size'][1]/2),
            comp['size'][0], comp['size'][1],
            boxstyle="round,pad=0.1",
            facecolor=comp['color'],
            edgecolor='black',
            alpha=0.7
        )
        ax.add_patch(box)
        
        # 텍스트 추가
        ax.text(comp['pos'][0], comp['pos'][1], comp['text'], 
                ha='center', va='center', fontsize=9, fontweight='bold', color='white')
    
    # 연결선 그리기
    connections = [
        # Frontend to Backend
        ((2, 8.1), (2, 6.9)),  # Streamlit UI -> AgentSystem
        ((5, 8.1), (5, 6.9)),  # File Upload -> LocalSearch
        
        # Backend connections
        ((3, 6.5), (4, 6.5)),  # AgentSystem -> LocalSearch
        ((6, 6.5), (7, 6.5)),  # LocalSearch -> LocalPage
        
        # Backend to AI
        ((2, 6.1), (2, 4.9)),  # AgentSystem -> LangGraph
        ((5, 6.1), (5, 4.9)),  # LocalSearch -> RAG
        ((8, 6.1), (8, 4.9)),  # LocalPage -> Azure OpenAI
        
        # AI connections
        ((3, 4.5), (4, 4.5)),  # LangGraph -> RAG
        ((6, 4.5), (7, 4.5)),  # RAG -> Azure OpenAI
        
        # Storage connections
        ((2, 4.1), (2, 2.9)),  # LangGraph -> documents
        ((5, 4.1), (5, 2.9)),  # RAG -> Session State
        ((8, 4.1), (8, 2.9)),  # Azure OpenAI -> Config
    ]
    
    for start, end in connections:
        ax.plot([start[0], end[0]], [start[1], end[1]], 
                'k-', linewidth=2, alpha=0.6)
        
        # 화살표 추가
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        if abs(dx) > abs(dy):  # 수평 연결
            arrow_x = end[0] - 0.1 * np.sign(dx)
            arrow_y = end[1]
        else:  # 수직 연결
            arrow_x = end[0]
            arrow_y = end[1] - 0.1 * np.sign(dy)
        
        ax.annotate('', xy=end, xytext=(arrow_x, arrow_y),
                   arrowprops=dict(arrowstyle='->', lw=1.5, color='black'))
    
    # 레이어 라벨
    ax.text(0.5, 8.5, 'Frontend\nLayer', ha='center', va='center', 
            fontsize=12, fontweight='bold', rotation=90)
    ax.text(0.5, 6.5, 'Backend\nLayer', ha='center', va='center', 
            fontsize=12, fontweight='bold', rotation=90)
    ax.text(0.5, 4.5, 'AI\nLayer', ha='center', va='center', 
            fontsize=12, fontweight='bold', rotation=90)
    ax.text(0.5, 2.5, 'Storage\nLayer', ha='center', va='center', 
            fontsize=12, fontweight='bold', rotation=90)
    
    # 제목
    ax.text(6, 9.5, '나무위키 사서 에이전트 - 서비스 아키텍처', 
            ha='center', va='center', fontsize=16, fontweight='bold')
    
    # 범례
    legend_elements = [
        patches.Patch(color=colors['frontend'], label='Frontend'),
        patches.Patch(color=colors['backend'], label='Backend'),
        patches.Patch(color=colors['ai'], label='AI/ML'),
        patches.Patch(color=colors['storage'], label='Storage'),
        patches.Patch(color=colors['external'], label='External API')
    ]
    ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(0.98, 0.98))
    
    plt.tight_layout()
    plt.savefig('/Users/dachae/IdeaProjects/aiLab/namuwikist/architecture_diagram.png', 
                dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

if __name__ == "__main__":
    print("사용자 플로우 다이어그램 생성 중...")
    create_user_flow_diagram()
    print("✅ 사용자 플로우 다이어그램 저장: user_flow_diagram.png")
    
    print("서비스 아키텍처 다이어그램 생성 중...")
    create_architecture_diagram()
    print("✅ 서비스 아키텍처 다이어그램 저장: architecture_diagram.png")
    
    print("🎉 모든 다이어그램 생성 완료!")