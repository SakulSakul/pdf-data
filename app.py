import streamlit as st
import opendataloader_pdf
import tempfile
import os
import json
import re
import shutil

# ─── 페이지 설정 ───
st.set_page_config(
    page_title="PDF 파서 | OpenDataLoader",
    page_icon="📄",
    layout="wide",
)

# ─── 스타일 ───
st.markdown("""
<style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
    
    html, body, [class*="st-"] {
        font-family: 'Pretendard', sans-serif;
    }
    h1, h2, h3 {
        font-family: 'Pretendard', sans-serif;
        font-weight: 700;
    }
    .block-container { max-width: 1100px; padding-top: 2rem; }
    
    /* 업로드 영역 */
    [data-testid="stFileUploader"] {
        border: 2px dashed #c8a96e;
        border-radius: 12px;
        padding: 1rem;
    }
    [data-testid="stFileUploader"] label,
    [data-testid="stFileUploader"] span,
    [data-testid="stFileUploader"] p,
    [data-testid="stFileUploader"] small {
        font-size: 14px !important;
        line-height: 1.5 !important;
    }
    [data-testid="stFileUploaderDropzone"] {
        font-size: 14px !important;
    }
    [data-testid="stFileUploaderDropzoneInstructions"] > div > span {
        font-size: 14px !important;
    }
    [data-testid="stFileUploaderDropzoneInstructions"] > div > small {
        font-size: 12px !important;
    }
    [data-testid="stFileUploaderDropzone"] button {
        font-size: 13px !important;
        padding: 4px 12px !important;
    }
    
    /* 탭 스타일 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        font-weight: 600;
    }
    
    /* 메트릭 카드 */
    [data-testid="stMetric"] {
        background: #fafafa;
        border: 1px solid #eee;
        border-radius: 10px;
        padding: 12px 16px;
    }
    
    .gold-accent { color: #c8a96e; }

    /* 마크다운 텍스트 가독성 */
    .stMarkdown p {
        line-height: 1.8;
        word-break: break-word;
        overflow-wrap: break-word;
        margin-bottom: 0.75em;
    }
    .stMarkdown h1 { margin-top: 1.5em; }
    .stMarkdown h2 { margin-top: 1.2em; }
    .stMarkdown h3 { margin-top: 1em; }
    .stMarkdown ul, .stMarkdown ol {
        padding-left: 1.5em;
        line-height: 1.8;
    }
    .stMarkdown li { margin-bottom: 0.3em; }
    .stMarkdown table {
        width: 100%;
        border-collapse: collapse;
        margin: 1em 0;
    }
    .stMarkdown th, .stMarkdown td {
        border: 1px solid #ddd;
        padding: 6px 12px;
        text-align: left;
    }

    /* 코드·pre 줄바꿈 */
    pre, code {
        white-space: pre-wrap !important;
        word-break: break-word !important;
        overflow-wrap: break-word !important;
    }
</style>
""", unsafe_allow_html=True)

def _clean(text: str) -> str:
    """PDF 추출 텍스트의 과도한 공백·빈 줄 정규화"""
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = '\n'.join(line.rstrip() for line in text.splitlines())
    return text.strip()

# ─── 헤더 ───
st.markdown("# 📄 PDF 구조 파서")
st.markdown("PDF에서 Markdown · JSON · HTML을 추출합니다 — **OpenDataLoader PDF**")
st.divider()

# ─── 사이드바 설정 ───
with st.sidebar:
    st.markdown("### ⚙️ 파싱 옵션")
    
    output_formats = st.multiselect(
        "출력 형식",
        ["markdown", "json", "html", "text"],
        default=["markdown", "json"],
        help="추출할 형식을 선택하세요"
    )
    
    use_struct_tree = st.toggle(
        "Tagged PDF 구조 활용",
        value=False,
        help="PDF에 구조 태그가 있으면 활용합니다"
    )
    
    image_output = st.selectbox(
        "이미지 처리",
        ["off", "embedded", "external"],
        index=0,
        help="off: 이미지 무시 / embedded: Base64 포함 / external: 별도 파일"
    )
    
    st.divider()
    st.markdown("### 📌 참고")
    st.caption("• Java 11+ 필요 (Streamlit Cloud: packages.txt)")
    st.caption("• Hybrid 모드는 별도 서버 필요")
    st.caption("• convert() 호출 시 JVM 프로세스 생성 → 배치 권장")

# ─── 파일 업로드 ───
uploaded_files = st.file_uploader(
    "PDF 파일을 업로드하세요",
    type=["pdf"],
    accept_multiple_files=True,
    help="여러 파일을 한 번에 업로드할 수 있습니다"
)

if uploaded_files:
    st.markdown(f"**{len(uploaded_files)}개 파일** 업로드됨")
    
    if st.button("🚀 파싱 시작", type="primary", use_container_width=True):
        
        # 임시 디렉토리 생성
        with tempfile.TemporaryDirectory() as tmp_input, \
             tempfile.TemporaryDirectory() as tmp_output:
            
            # 업로드 파일 저장
            input_paths = []
            for uf in uploaded_files:
                fpath = os.path.join(tmp_input, uf.name)
                with open(fpath, "wb") as f:
                    f.write(uf.getbuffer())
                input_paths.append(fpath)
            
            # 파싱 실행
            fmt_str = ",".join(output_formats)
            
            with st.spinner("PDF 파싱 중... (JVM 초기화 포함, 첫 실행 시 수 초 소요)"):
                try:
                    opendataloader_pdf.convert(
                        input_path=input_paths,
                        output_dir=tmp_output,
                        format=fmt_str,
                        use_struct_tree=use_struct_tree,
                        image_output=image_output,
                    )
                    st.success("파싱 완료!")
                except Exception as e:
                    st.error(f"파싱 오류: {e}")
                    st.info("Java 11+가 설치되어 있는지 확인하세요: `java -version`")
                    st.stop()
            
            # ─── 결과 표시 ───
            output_files = {}
            for root, dirs, files in os.walk(tmp_output):
                for fname in files:
                    full = os.path.join(root, fname)
                    ext = os.path.splitext(fname)[1].lower()
                    output_files.setdefault(ext, []).append((fname, full))
            
            if not output_files:
                st.warning("출력 파일이 생성되지 않았습니다.")
                st.stop()
            
            # 메트릭
            total_files = sum(len(v) for v in output_files.values())
            cols = st.columns(len(output_files) + 1)
            cols[0].metric("총 출력 파일", total_files)
            for i, (ext, flist) in enumerate(output_files.items(), 1):
                cols[i].metric(ext.upper().strip("."), f"{len(flist)}개")
            
            st.divider()
            
            # 탭별 결과
            tab_names = []
            tab_data = []
            
            for ext in [".md", ".json", ".html", ".txt"]:
                if ext in output_files:
                    tab_names.append(ext.upper().strip("."))
                    tab_data.append(output_files[ext])
            
            if tab_names:
                tabs = st.tabs(tab_names)
                
                for tab, (ext_label, file_list) in zip(tabs, zip(tab_names, tab_data)):
                    with tab:
                        for fname, fpath in file_list:
                            with st.expander(f"📎 {fname}", expanded=len(file_list) == 1):
                                with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                                    content = f.read()
                                
                                if ext_label == "JSON":
                                    try:
                                        parsed = json.loads(content)
                                        # 요소 통계
                                        if isinstance(parsed, list):
                                            types = {}
                                            for item in parsed:
                                                t = item.get("type", "unknown")
                                                types[t] = types.get(t, 0) + 1
                                            st.markdown("**요소 통계:** " + " · ".join(
                                                f"`{k}` {v}개" for k, v in sorted(types.items())
                                            ))
                                        st.json(parsed)
                                    except json.JSONDecodeError:
                                        st.code(content, language="json")
                                
                                elif ext_label == "MD":
                                    view_mode = st.radio(
                                        "보기 모드", ["렌더링", "원문"],
                                        horizontal=True, key=f"view_{fname}"
                                    )
                                    cleaned = _clean(content)
                                    if view_mode == "렌더링":
                                        st.markdown(cleaned)
                                    else:
                                        st.code(cleaned, language="markdown")

                                elif ext_label == "HTML":
                                    st.code(content, language="html")

                                else:
                                    st.code(_clean(content), language="text")
                                
                                # 다운로드 버튼
                                st.download_button(
                                    f"⬇️ {fname} 다운로드",
                                    data=content,
                                    file_name=fname,
                                    mime="text/plain",
                                    key=f"dl_{fname}"
                                )

else:
    # 빈 상태 안내
    st.markdown("""
    <div style="text-align:center; padding: 60px 20px; color: #999;">
        <p style="font-size: 48px; margin-bottom: 8px;">📄</p>
        <p style="font-size: 18px; font-weight: 600;">PDF 파일을 업로드하면 구조 파싱을 시작합니다</p>
        <p style="font-size: 14px; margin-top: 4px;">
            Markdown · JSON(바운딩 박스 포함) · HTML · Text 추출 지원
        </p>
    </div>
    """, unsafe_allow_html=True)
