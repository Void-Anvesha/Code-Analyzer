"""
Streamlit UI for Code Analyzer with Gemini AI
Run with: streamlit run app.py
"""

import streamlit as st
import os
from pathlib import Path
from analyzer import load_project_files, analyze_dependencies, analyze_with_gemini

# Page config
st.set_page_config(
    page_title="Code Analyzer - Gemini AI",
    page_icon="🔍",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 0;
    }
    .sub-header {
        color: #666;
        margin-top: 0;
    }
    .file-box {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
    .stSpinner > div {
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "files" not in st.session_state:
        st.session_state.files = []
    if "dep_map" not in st.session_state:
        st.session_state.dep_map = {}
    if "analysis" not in st.session_state:
        st.session_state.analysis = ""
    if "project_loaded" not in st.session_state:
        st.session_state.project_loaded = False
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []


def main():
    init_session_state()
    
    # Header
    st.markdown('<p class="main-header">🔍 Code Analyzer</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Powered by Gemini AI - Analyze your codebase and fix errors</p>', unsafe_allow_html=True)
    st.divider()
    
    # Sidebar - Configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # API Key
        api_key = st.text_input(
            "Gemini API Key",
            type="password",
            value=os.environ.get("GEMINI_API_KEY", ""),
            help="Get your API key from https://aistudio.google.com/apikey"
        )
        
        if api_key:
            os.environ["GEMINI_API_KEY"] = api_key
            st.success("✅ API Key set")
        else:
            st.warning("⚠️ Enter your Gemini API Key")
            st.markdown("[Get API Key →](https://aistudio.google.com/apikey)")
        
        st.divider()
        
        # Project Path
        st.header("📁 Project")
        project_path = st.text_input(
            "Project folder path",
            value=".",
            help="Enter the path to your project folder"
        )
        
        # Load Project Button
        if st.button("📂 Load Project", use_container_width=True, type="primary"):
            # Clean the path - remove quotes and extra spaces
            clean_path = project_path.strip().strip('"').strip("'")
            
            if not api_key:
                st.error("Please enter your API key first!")
            elif not os.path.exists(clean_path):
                st.error(f"Path does not exist: {clean_path}")
            else:
                with st.spinner("Loading project files..."):
                    abs_path = os.path.abspath(clean_path)
                    st.session_state.files = load_project_files(abs_path)
                    st.session_state.dep_map = analyze_dependencies(st.session_state.files)
                    st.session_state.project_loaded = True
                    st.session_state.analysis = ""
                    st.session_state.chat_history = []
                    st.success(f"Loaded {len(st.session_state.files)} files")
        
        # Show loaded files
        if st.session_state.project_loaded:
            st.divider()
            st.header("📄 Loaded Files")
            st.caption(f"{len(st.session_state.files)} files")
            
            with st.expander("View files", expanded=False):
                for f in st.session_state.files:
                    size_kb = f['size'] / 1024
                    st.text(f"📄 {f['path']} ({size_kb:.1f} KB)")
        
        # Clear button
        if st.session_state.project_loaded:
            st.divider()
            if st.button("🗑️ Clear Project", use_container_width=True):
                st.session_state.files = []
                st.session_state.dep_map = {}
                st.session_state.analysis = ""
                st.session_state.project_loaded = False
                st.session_state.chat_history = []
                st.rerun()
    
    # Main Content Area
    if not st.session_state.project_loaded:
        # Welcome screen
        st.info("👈 Enter your API key and load a project from the sidebar to get started.")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("### 1️⃣ Setup")
            st.markdown("Enter your Gemini API key in the sidebar")
        with col2:
            st.markdown("### 2️⃣ Load")
            st.markdown("Enter your project path and click Load")
        with col3:
            st.markdown("### 3️⃣ Analyze")
            st.markdown("Ask questions or paste errors to analyze")
    
    else:
        # Analysis Interface
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.header("💬 Ask About Your Code")
            
            # Quick action buttons
            st.caption("Quick Actions:")
            qcol1, qcol2, qcol3 = st.columns(3)
            
            quick_query = None
            with qcol1:
                if st.button("🐛 Find Bugs", use_container_width=True):
                    quick_query = "Find all bugs and errors in this codebase"
            with qcol2:
                if st.button("✨ Improvements", use_container_width=True):
                    quick_query = "Suggest improvements for code quality and performance"
            with qcol3:
                if st.button("🔒 Security", use_container_width=True):
                    quick_query = "Check for security vulnerabilities"
            
            # Text input for custom query
            user_query = st.text_area(
                "Enter your error message or question:",
                height=120,
                placeholder="Paste your error message here...\n\nOr ask a question like:\n- Why is my app crashing?\n- How can I optimize this code?\n- Explain what this function does"
            )
            
            # Use quick query if clicked
            if quick_query:
                user_query = quick_query
            
            # Analyze button
            if st.button("🚀 Analyze", use_container_width=True, type="primary"):
                if not user_query:
                    user_query = "Find all bugs, errors, and suggest improvements"
                
                with st.spinner("🤖 Gemini is analyzing your code... (10-30 seconds)"):
                    import google.generativeai as genai
                    genai.configure(api_key=api_key)
                    
                    analysis = analyze_with_gemini(
                        st.session_state.files,
                        st.session_state.dep_map,
                        user_query
                    )
                    st.session_state.analysis = analysis
                    st.session_state.chat_history.append({
                        "question": user_query,
                        "answer": analysis
                    })
        
        with col2:
            st.header("📊 Analysis Results")
            
            if st.session_state.analysis:
                st.markdown(st.session_state.analysis)
                
                # Copy button
                st.download_button(
                    label="📥 Download Analysis",
                    data=st.session_state.analysis,
                    file_name="code_analysis.md",
                    mime="text/markdown"
                )
            else:
                st.info("Analysis results will appear here after you click Analyze")
        
        # Chat History
        if len(st.session_state.chat_history) > 1:
            st.divider()
            st.header("📜 Previous Analyses")
            
            for i, chat in enumerate(reversed(st.session_state.chat_history[:-1])):
                with st.expander(f"Q: {chat['question'][:50]}...", expanded=False):
                    st.markdown(f"**Question:** {chat['question']}")
                    st.markdown("---")
                    st.markdown(chat['answer'])


if __name__ == "__main__":
    main()