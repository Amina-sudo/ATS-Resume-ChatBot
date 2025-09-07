import streamlit as st
import google.generativeai as genai
import PyPDF2 as pdf
import os
from dotenv import load_dotenv
import json
import re
import plotly.graph_objects as go

# Load environment variables
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# ---------------- Gemini Helper Functions ----------------
def get_gemini_response(prompt):
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(prompt)
    return response.text

def clean_json_response(response):
    json_match = re.search(r'\{.*\}', response, re.DOTALL)
    if json_match:
        json_str = json_match.group(0).replace('\n', ' ').replace('\r', '')
        return json_str
    return None

def input_pdf_text(file):
    reader = pdf.PdfReader(file)
    text = ""
    for page in range(len(reader.pages)):
        text += str(reader.pages[page].extract_text())
    return text

# ---------------- Prompt ----------------
input_prompt = """ 
You are an expert ATS (Applicant Tracking System) with deep knowledge in tech fields including software engineering, data science, data analytics and machine learning.
Your task is to analyze the resume against the given job description and 
provide a detailed analysis of how well the resume matches the job description.
Consider the competitive job market and provide actionable improvement suggestions.

Respond ONLY in this JSON format:
{{
    "JD Match": "X%", 
    "MissingKeywords": ["keyword1", "keyword2", ...],
    "profileSummary": "your detailed analysis and improvement suggestions here"
}}
resume: {text}
description: {jd}
"""

# ---------------- Streamlit Page Config ----------------
st.set_page_config(
    page_title="ATS Resume Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("### 🤖 ATS Resume Analyzer")
    st.write("Upload your resume and paste a job description to check your ATS score, missing keywords, and get smart suggestions.")
    st.markdown("---")
    st.write("Built with Google Gemini AI")
    st.write("Upload PDF Resume")
    st.write("Get JD Match %")
    st.write("Improve with suggestions")

# ---------------- Main Layout ----------------
st.title("📄ATS Resume Analyzer")
st.markdown("### Optimize your Resume for ATS Systems")

col1, col2 = st.columns([1,2])

with col1:
    st.subheader("Job Description")
    jd = st.text_area("Paste the Job Description here", height=200, placeholder="Enter job description...")

    st.subheader("Upload Resume")
    uploaded_file = st.file_uploader("Upload Your Resume (PDF)", type="pdf")

    submit = st.button("🔍 Analyze Resume", use_container_width=True)

with col2:
    if submit:
        if uploaded_file is not None and jd:
            text = input_pdf_text(uploaded_file)
            prompt = input_prompt.format(text=text, jd=jd)
            response = get_gemini_response(prompt)
            json_str = clean_json_response(response)

            if json_str:
                try:
                    result = json.loads(json_str)

                    st.success("✅ Analysis Completed!")
                    st.subheader("Results Overview")

                    # JD Match %
                    jd_match_value = int(result["JD Match"].replace("%", "").strip())
                    # Create donut chart
                    fig = go.Figure(data=[go.Pie(
                    labels=["Match", "Gap"],
                    values=[jd_match_value, 100 - jd_match_value],
                    hole=0.7,
                    marker=dict(colors=["#1f77b4", "#e0e0e0"]),
                    textinfo="none"
                    )])

                    # Add % text in the center of donut
                    fig.update_layout(
                    annotations=[dict(
                        text=f"{jd_match_value}%",
                        x=0.5, y=0.5,
                        font_size=24,
                        showarrow=False
                    )],
                    showlegend=False,
                    height=400, width=400
                    )

                    # Display chart
                    st.plotly_chart(fig, use_container_width=False)

                    # Missing Keywords as colorful tags
                    st.subheader("Missing Keywords")
                    if result['MissingKeywords']:
                        keyword_tags = " ".join(
                            [f"<span style='background-color:#ffcccc;padding:6px;border-radius:8px;margin:3px;display:inline-block'>{kw}</span>" 
                             for kw in result['MissingKeywords']]
                        )
                        st.markdown(keyword_tags, unsafe_allow_html=True)
                    else:
                        st.success("No missing keywords found!")

                    # Profile Summary in expander
                    with st.expander("Profile Summary & Suggestions", expanded=True):
                        st.write(result['profileSummary'])

                except json.JSONDecodeError:
                    st.error("⚠️ Error parsing JSON response. Try again.")
            else:
                st.error("⚠️ No valid JSON response found. Try again.")
        else:
            st.warning("⚠️ Please upload a PDF resume and paste a job description.")
