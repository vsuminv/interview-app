import streamlit as st
from pathlib import Path
import sys
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))


st.set_page_config(
    page_title="AI 면접 코치",
    page_icon="🤖",
    layout="wide",
)

def build_navigation() -> None:
    pages = [
        st.Page("pages/interview.py",title = "Interview"),
        st.Page("pages/resume.py",title="Resume"),
        st.Page("pages/settings.py", title="settings"),
    ]

    navigation = st.navigation(pages)
    navigation.run()

build_navigation()


    