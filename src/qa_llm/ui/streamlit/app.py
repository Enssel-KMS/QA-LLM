import sys
import os

sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
)

import streamlit as st
import requests
import uuid

from qa_llm.core.repository.testcase_repository import TestCaseRepository
from qa_llm.core.exporter.excel_exporter import ExcelExporter

# 초기화
repo = TestCaseRepository()
exporter = ExcelExporter()

# Session State 초기화
if "stage" not in st.session_state:
    st.session_state.stage = "input"
    
if "summary" not in st.session_state:
    st.session_state.summary = ""

if "testcases" not in st.session_state:
    st.session_state.testcases = []

if "excel_path" not in st.session_state:
    st.session_state.excel_path = None

if "last_requirement" not in st.session_state:
    st.session_state.last_requirement = ""
    
if "requirement_id" not in st.session_state:
    st.session_state.requirement_id = ""

if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = []

# 페이지 설정
st.set_page_config(layout="centered")

# 스타일
st.markdown("""
<style>

.main-title {
    text-align: center;
    font-size: 34px;
    margin-top: 60px;
    margin-bottom: 40px;
}

.step-box {
    padding: 12px;
    border-radius: 6px;
    border: 1px solid rgba(255,255,255,0.2);
    background-color: transparent;
    margin-bottom: 8px;
}

.generate-floating-button {
    position: fixed;
    bottom: 30px;
    right: 30px;
    z-index: 9999;
}

.generate-floating-button button {
    background-color: #00c853;
    color: white;
    border-radius: 30px;
    padding: 12px 20px;
    font-size: 15px;
    border: none;
}

.generate-floating-button button:hover {
    background-color: #00a844;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# INPUT STAGE
# ==========================================================

if st.session_state.stage == "input":

    st.markdown(
        '<div class="main-title">What do you want to test today?</div>',
        unsafe_allow_html=True
    )

    st.text_area(
        "",
        placeholder="Write a requirement...",
        height=140,
        label_visibility="collapsed",
        key="requirement_input"
    )

    uploaded_files = st.file_uploader(
        "Attach reference documents (optional)",
        type=["pdf", "docx", "xlsx", "txt"],
        accept_multiple_files=True
    )
    if uploaded_files:
        st.session_state.uploaded_files = uploaded_files

    st.markdown('<div class="generate-floating-button">', unsafe_allow_html=True)
    generate_clicked = st.button("Generate Test Case")
    st.markdown('</div>', unsafe_allow_html=True)

    if generate_clicked:

        requirement = st.session_state.requirement_input.strip()

        if not requirement:
            st.warning("Please enter a requirement.")
            st.stop()

        if requirement == st.session_state.last_requirement:
            st.stop()

        st.session_state.last_requirement = requirement

        with st.spinner("Generating Test Plan..."):

            requirement_id = f"REQ-{uuid.uuid4().hex[:6]}"

            data = {
                "requirement": requirement,
                "requirement_id": requirement_id
            }

            # -----------------------------
            # 수정된 요청 로직
            # 항상 multipart/form-data 사용
            # -----------------------------


            # 수정: 항상 data 방식 사용
            response = requests.post(
                "http://127.0.0.1:8000/qa/summary",
                data={
                     "requirement": requirement
                }
                
            )

            if response.status_code == 200:

                result = response.json()

                summary = result["summary"]

                st.session_state.summary = summary
                st.session_state.requirement_id = requirement_id
                st.session_state.stage = "review"

                st.rerun()

            else:
                st.error("Failed to generate test case.")
                st.text(response.text)
                st.stop()


# ==========================================================
# REVIEW STAGE
# ==========================================================

elif st.session_state.stage == "review":

    testcases = st.session_state.testcases


    # ==============================
    # STYLE
    # ==============================

    st.markdown("""
    <style>

    .review-title {
        font-size: 26px;
        font-weight: 600;
        margin-bottom: 20px;
    }

    .description-box {
        padding: 20px;
        border-radius: 10px;
        border: 1px solid rgba(255,255,255,0.15);
        background-color: rgba(255,255,255,0.02);
        margin-top: 10px;
        margin-bottom: 30px;
        font-size: 17px;
        line-height: 1.6;
    }

    /* Cancel 버튼 */
    button[kind="secondary"] {
        border: 1px solid #ff4b4b !important;
        color: #ff4b4b !important;
        background-color: transparent !important;
        height: 50px;
        font-size: 16px;
        border-radius: 8px;
    }

    button[kind="secondary"]:hover {
        background-color: rgba(255,75,75,0.1) !important;
        color: #ff4b4b !important;
    }

    /* Approve 버튼 */
    button[kind="primary"] {
        border: 1px solid #00c853 !important;
        color: #00c853 !important;
        background-color: transparent !important;
        height: 50px;
        font-size: 16px;
        border-radius: 8px;
    }

    button[kind="primary"]:hover {
        background-color: rgba(0,200,83,0.1) !important;
        color: #00c853 !important;
    }

    </style>
    """, unsafe_allow_html=True)

    import json
    
    # ==============================
    # TITLE
    # ==============================

    summary = st.session_state.summary

    # JSON 파싱
    try:
        summary = json.loads(summary)["summary"]
    except:
        pass

    st.markdown(
        '<div class="review-title">Test Plan</div>',
        unsafe_allow_html=True
    )


    # ==============================
    # DESCRIPTION
    # ==============================

    st.markdown(f"""
    <div class="description-box">
    {summary}
    </div>
    """, unsafe_allow_html=True)


    # ==============================
    # BUTTONS
    # ==============================

    col1, col2 = st.columns(2)


    # Cancel
    with col1:

        if st.button(
            "Cancel",
            use_container_width=True,
            type="secondary"
        ):

            st.session_state.stage = "input"
            st.session_state.testcases = []
            st.rerun()


    # Approve
    with col2:

        if st.button(
            "Approve",
            use_container_width=True,
            type="primary"
        ):

            with st.spinner("Generating Test Cases..."):
                files = []

                for file in st.session_state.uploaded_files:
                    files.append(
                        (
                            "files",
                            (
                                file.name,
                                file.getvalue(),
                                file.type
                            )
                        )
                    )

                response = requests.post(
                    "http://127.0.0.1:8000/qa/generate",
                    data={
                        "requirement": st.session_state.last_requirement,
                        "requirement_id": st.session_state.requirement_id,
                        "summary": st.session_state.summary
                    },
                    files = files 
                )

                result = response.json()

                from qa_llm.core.schemas.testcase import TestCase

                testcases = [
                    TestCase(**tc)
                    for tc in result["testcases"]
                ]

                st.session_state.testcases = testcases
                st.session_state.stage = "steps"

                st.rerun()


# ==========================================================
# STEPS STAGE
# ==========================================================

elif st.session_state.stage == "steps":

    testcases = st.session_state.testcases

    st.markdown("## Generated Test Cases")

    for tc in testcases:

        with st.expander(tc.title):

            st.write("### Steps")

            for i, step in enumerate(tc.steps, 1):

                st.markdown(f"""
                <div class="step-box">
                <b>Step {i}</b><br>
                {step}
                </div>
                """, unsafe_allow_html=True)

            st.write("### Expected Result")
            st.write(tc.expected_result)

    if st.button("Export Excel"):

        with st.spinner("Generating Excel..."):

            drafts = repo.list_drafts()

            testcases = [
                repo.load_draft(draft)
                for draft in drafts
            ]

            excel_path = exporter.export_to_excel(testcases)

            st.session_state.excel_path = excel_path
            st.session_state.stage = "download"

        st.rerun()


# ==========================================================
# DOWNLOAD STAGE
# ==========================================================

elif st.session_state.stage == "download":

    st.success("Excel generated successfully")

    excel_path = st.session_state.excel_path

    with open(excel_path, "rb") as f:

        st.download_button(
            label="Download Excel",
            data=f,
            file_name=excel_path.name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    if st.button("Create New Test Case"):

        st.session_state.stage = "input"
        st.session_state.testcases = []
        st.session_state.excel_path = None

        st.rerun()