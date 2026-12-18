
import os
import gradio as gr
from groq import Groq
from pypdf import PdfReader
from dotenv import load_dotenv

# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv()

MODEL = "openai/gpt-oss-120b"

JOB_OPTIONS = [
    "Software Developer",
    "Java Developer",
    "Python Developer",
    "Web Developer",
    "Frontend Developer",
    "Backend Developer",
    "Full Stack Developer",
    "Data Analyst",
    "Data Scientist",
    "AI Engineer",
    "Machine Learning Engineer",
    "Software Tester",
    "Cybersecurity Analyst",
    "Cloud Engineer",
    "DevOps Engineer",
    "UI/UX Designer",
    "Business Analyst"
]


# ==========================================
# READ PDF
# ==========================================

def read_resume(file_path):

    if not file_path:
        raise gr.Error("Please upload your resume PDF.")

    try:
        reader = PdfReader(file_path)
        resume_text = ""

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                resume_text += page_text + "\n"

        if not resume_text.strip():
            raise gr.Error(
                "No readable text found in the PDF."
            )

        return resume_text

    except gr.Error:
        raise

    except Exception as e:
        raise gr.Error(f"PDF reading error: {e}")


# ==========================================
# PARSE AI REPORT
# ==========================================

def parse_report(report):

    sections = []

    for i in range(1, 12):

        start_marker = f"[[SECTION_{i}]]"
        end_marker = f"[[SECTION_{i+1}]]"

        if start_marker not in report:
            sections.append("Information not available.")
            continue

        start = report.find(start_marker) + len(start_marker)

        if i < 11:
            end = report.find(end_marker, start)

            if end == -1:
                content = report[start:].strip()
            else:
                content = report[start:end].strip()

        else:
            content = report[start:].strip()

        sections.append(
            content if content else "Information not available."
        )

    return sections


# ==========================================
# ANALYZE RESUME
# ==========================================

def analyze_resume(pdf, mode, selected_job, custom_job):

    resume_text = read_resume(pdf)

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise gr.Error(
            "Groq API key not found. Check your .env file."
        )

    # JOB SELECTION

    if mode == "I have a job in mind":

        job_role = custom_job.strip() if custom_job else selected_job

        if not job_role:
            raise gr.Error("Please select or enter a job role.")

        job_instruction = f"""
        The candidate wants to become a {job_role}.
        Analyze the resume for this specific job.
        """

    else:

        job_instruction = """
        The candidate has not selected a job.

        Discover 5 suitable jobs based on:
        - Education
        - Technical skills
        - Projects
        - Experience

        Do not ask the candidate to select a job.
        """

    # AI PROMPT

    prompt = f"""
You are an expert AI Resume Analyzer and career guidance assistant.

Analyze the resume carefully.

{job_instruction}

IMPORTANT RULES:
- Use simple English.
- Give short and useful explanations.
- Do not invent skills or experience.
- Use only information supported by the resume.
- Avoid repeated information.
- Use clear headings and bullet points.
- Keep the report concise.

Return the report using EXACTLY these markers:

[[SECTION_1]]
Candidate Profile

Include:
- Candidate summary
- Education
- Experience
- Career profile

[[SECTION_2]]
Technical and Soft Skills

Separate:
- Technical skills
- Soft skills

[[SECTION_3]]
Projects Analysis

For each project include:
- Project name
- Technologies used
- What it demonstrates
- One improvement suggestion

[[SECTION_4]]
Job Match Analysis

Include:
- Match percentage
- Matching skills
- Missing skills
- Short explanation

For Discover Jobs mode, explain general career suitability.

[[SECTION_5]]
Suggested Job Recommendations

Recommend 5 suitable jobs.

For each job include:
- Job title
- Match percentage
- Why it suits the candidate
- Important skills needed

Keep each recommendation short.

[[SECTION_6]]
Strengths

Give only 5 important strengths.
Each strength should have one short explanation.

[[SECTION_7]]
Missing Skills

Give only 5 important missing skills.
Explain each in one simple sentence.

[[SECTION_8]]
Improvement Suggestions

Give only 4 practical suggestions:
1. Resume improvement
2. Technical skills improvement
3. Project improvement
4. Interview preparation

Each suggestion must be one short sentence.

[[SECTION_9]]
Suggested Projects

Suggest only 3 practical projects.

For each include:
- Project name
- Technologies
- What the project does

Choose projects suitable for the candidate's current level.

[[SECTION_10]]
Knowledge to Learn

Suggest 5 important topics.
Give one short reason for each topic.

[[SECTION_11]]
Learning Roadmap

Create a simple 4-step roadmap.

For each step include:
- Step title
- What to learn
- One practical task

Make it beginner-friendly and achievable.

RESUME CONTENT:

{resume_text}
"""

    try:

        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_tokens=4500
        )

        report = response.choices[0].message.content

        if not report:
            raise gr.Error("AI did not generate a report.")

        results = parse_report(report)

        return results + [gr.update(visible=True)]

    except gr.Error:
        raise

    except Exception as e:
        raise gr.Error(f"AI analysis failed: {str(e)}")


# ==========================================
# CHANGE MODE
# ==========================================

def change_mode(mode):

    if mode == "Discover jobs for me":

        return (
            gr.update(value=None, interactive=False),
            gr.update(value="", interactive=False)
        )

    return (
        gr.update(interactive=True),
        gr.update(interactive=True)
    )


# ==========================================
# CLEAR ALL
# ==========================================

def clear_all():

    empty_results = [""] * 11

    return (
        None,
        "I have a job in mind",
        None,
        "",
        *empty_results,
        gr.update(visible=False)
    )


# ==========================================
# WEBSITE
# ==========================================

with gr.Blocks(
    theme=gr.themes.Soft(),
    title="AI Resume Analyzer"
) as app:

    gr.Markdown(
        """
        # 🤖 AI Resume Analyzer

        ### Understand your resume. Discover your career opportunities.

        Upload your resume and get personalized career suggestions.
        """
    )

    # INPUT SECTION

    gr.Markdown("## 📄 Upload Your Resume")

    resume = gr.File(
        label="Upload Resume (PDF)",
        file_types=[".pdf"],
        type="filepath"
    )

    gr.Markdown("## 🎯 Choose Your Career Goal")

    mode = gr.Radio(
        choices=[
            "I have a job in mind",
            "Discover jobs for me"
        ],
        value="I have a job in mind",
        label="What would you like to do?"
    )

    selected_job = gr.Dropdown(
        choices=JOB_OPTIONS,
        label="Select Your Job Role",
        interactive=True,
        allow_custom_value=True
    )

    custom_job = gr.Textbox(
        label="Or Enter Your Own Job Role",
        placeholder="Example: Java Developer"
    )

    # BUTTONS

    with gr.Row():

        analyze_btn = gr.Button(
            "🚀 Analyze My Resume",
            variant="primary"
        )

        clear_btn = gr.Button(
            "🔄 Clear",
            variant="secondary"
        )

    # ======================================
    # RESULTS
    # ======================================

    with gr.Group(visible=False) as results_panel:

        gr.Markdown("---")

        gr.Markdown(
            """
            # 📊 Your Resume Analysis Report

            Explore your results below.
            """
        )

        # SECTION 1

        gr.Markdown("## 1. 👤 Candidate Profile")

        with gr.Accordion("View Candidate Profile", open=True):
            result1 = gr.Markdown()

        # SECTION 2

        gr.Markdown("## 2. 💻 Technical and Soft Skills")

        with gr.Accordion("View Your Skills", open=True):
            result2 = gr.Markdown()

        # SECTION 3

        gr.Markdown("## 3. 🚀 Projects Analysis")

        with gr.Accordion("View Project Analysis", open=True):
            result3 = gr.Markdown()

        # SECTION 4

        gr.Markdown("## 4. 🎯 Job Match Analysis")

        with gr.Accordion("View Job Match", open=True):
            result4 = gr.Markdown()

        # SECTION 5

        gr.Markdown("## 5. 💼 Suggested Job Recommendations")

        with gr.Accordion("Explore Suggested Jobs", open=True):
            result5 = gr.Markdown()

        # SECTION 6

        gr.Markdown("---")
        gr.Markdown("## 6. ⭐ Strengths and Improvements")

        with gr.Row(equal_height=False):

            with gr.Column(scale=1):

                with gr.Accordion("💪 Your Strengths", open=True):
                    result6 = gr.Markdown()

            with gr.Column(scale=1):

                with gr.Accordion("📌 Missing Skills", open=True):
                    result7 = gr.Markdown()

        with gr.Accordion("🛠️ Improvement Suggestions", open=True):
            result8 = gr.Markdown()

        # SECTION 7

        gr.Markdown("---")
        gr.Markdown("## 7. 📚 Your Learning Roadmap")

        with gr.Accordion("🚀 Suggested Projects", open=True):
            result9 = gr.Markdown()

        with gr.Accordion("🧠 Knowledge to Learn", open=True):
            result10 = gr.Markdown()

        with gr.Accordion("🗺️ Four-Step Learning Roadmap", open=True):
            result11 = gr.Markdown()

    # ======================================
    # OUTPUTS
    # ======================================

    outputs = [
        result1,
        result2,
        result3,
        result4,
        result5,
        result6,
        result7,
        result8,
        result9,
        result10,
        result11
    ]

    # ======================================
    # BUTTON EVENTS
    # ======================================

    analyze_btn.click(
        fn=analyze_resume,
        inputs=[
            resume,
            mode,
            selected_job,
            custom_job
        ],
        outputs=outputs + [results_panel]
    )

    clear_btn.click(
        fn=clear_all,
        inputs=[],
        outputs=[
            resume,
            mode,
            selected_job,
            custom_job
        ] + outputs + [results_panel]
    )

    mode.change(
        fn=change_mode,
        inputs=[mode],
        outputs=[
            selected_job,
            custom_job
        ]
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.queue().launch(
        share=False,
        inbrowser=True
    )
