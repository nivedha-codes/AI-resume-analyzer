
import os
import re

import gradio as gr
from groq import Groq
from pypdf import PdfReader
from dotenv import load_dotenv

load_dotenv()

MODEL = "openai/gpt-oss-120b"

JOB_ROLES = [
    "Python Developer",
    "Java Developer",
    "Frontend Developer",
    "Backend Developer",
    "Full Stack Developer",
    "Web Developer",
    "Software Engineer",
    "Data Analyst",
    "Data Scientist",
    "AI Engineer",
    "Machine Learning Engineer",
    "UI/UX Designer",
    "Cloud Engineer",
    "Cybersecurity Analyst",
    "Database Administrator",
    "DevOps Engineer"
]


def read_resume(file_path):
    reader = PdfReader(file_path)
    text = ""

    for page in reader.pages:
        text += page.extract_text() or ""

    if not text.strip():
        raise ValueError(
            "No readable text found. Please upload a text-based PDF."
        )

    return text


def analyze_resume(pdf, mode, selected_job):

    if pdf is None:
        return (
            *["Please upload your PDF resume."] + [""] * 6,
            gr.update(visible=True)
        )

    if mode == "I have a job in mind" and not selected_job:
        return (
            *["Please select or type a job role."] + [""] * 6,
            gr.update(visible=True)
        )

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return (
            *["GROQ_API_KEY is missing. Configure it in Render Environment Variables."] + [""] * 6,
            gr.update(visible=True)
        )

    try:
        resume_text = read_resume(pdf)

        client = Groq(api_key=api_key)

        if mode == "I have a job in mind":
            job_instruction = f"""
            Analyze the resume for this selected job:
            {selected_job}
            """
        else:
            job_instruction = """
            The candidate wants to discover suitable careers.
            Identify the most suitable jobs using their education,
            skills and projects.
            """

        prompt = f"""
You are an expert AI Resume Analyzer.

Analyze the resume carefully.

{job_instruction}

IMPORTANT:
- Use simple English.
- Keep answers short and useful.
- Do not invent skills or experience.
- Give realistic recommendations.
- Use bullet points.
- Follow the exact section markers below.

[[SECTION_1]]

# 1. Candidate Profile

Give a short candidate summary.
Mention educational qualification and experience.

[[SECTION_2]]

# 2. Technical and Soft Skills

List technical skills and soft skills separately.
Mention only skills supported by the resume.

[[SECTION_3]]

# 3. Projects Analysis

Analyze up to 3 projects.
For each project mention:
- Project name
- Technologies used
- Short evaluation

[[SECTION_4]]

# 4. Job Match Analysis

Explain how well the candidate matches the selected role.
Mention matching skills and skills to develop.
Give an estimated match percentage.

If discovery mode is selected, explain the candidate's
general career suitability.

[[SECTION_5]]

# 5. Suggested Job Recommendations

Suggest 3 suitable job roles.
Give a short reason for each role.

[[SECTION_6]]

# 6. Strengths and Improvements

## Strengths
Give 5 important strengths.

## Missing Skills
Suggest up to 5 useful skills to develop.
Do not list a skill as missing if the resume shows it.

## Improvement Suggestions
Give 4 practical suggestions.

[[SECTION_7]]

# 7. Learning Roadmap

Give 4 practical learning steps in order.
Include important topics and practical activities.

RESUME:

{resume_text}
"""

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional resume analyzer. "
                        "Provide accurate, concise and helpful analysis."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_tokens=3500
        )

        report = response.choices[0].message.content or ""

        sections = re.split(
            r"\[\[SECTION_(\d+)\]\]",
            report
        )

        results = [""] * 7

        for i in range(1, len(sections), 2):
            section_number = int(sections[i])

            if 1 <= section_number <= 7:
                results[section_number - 1] = sections[i + 1].strip()

        if not any(results):
            results[0] = report

        return (*results, gr.update(visible=True))

    except Exception as e:
        return (
            *[f"Analysis failed: {str(e)}"] + [""] * 6,
            gr.update(visible=True)
        )


def change_mode(mode):
    return gr.update(
        interactive=(mode == "I have a job in mind")
    )


def clear_all():
    return (
        None,
        "I have a job in mind",
        None,
        *[""] * 7,
        gr.update(visible=False)
    )


with gr.Blocks(
    theme=gr.themes.Soft(),
    title="AI Resume Analyzer"
) as app:

    gr.Markdown("""
    # AI RESUME ANALYZER

    ### Smart Resume Analysis and Career Recommendations

    Upload your resume and discover your career opportunities.
    """)

    gr.Markdown("### Upload Your Resume")

    resume_file = gr.File(
        label="Choose PDF Resume",
        file_types=[".pdf"],
        type="filepath"
    )

    mode = gr.Radio(
        choices=[
            "I have a job in mind",
            "Discover jobs for me"
        ],
        value="I have a job in mind",
        label="Choose Your Career Preference"
    )

    job_dropdown = gr.Dropdown(
        choices=JOB_ROLES,
        label="Select or type your desired job",
        allow_custom_value=True,
        interactive=True
    )

    mode.change(
        fn=change_mode,
        inputs=mode,
        outputs=job_dropdown
    )

    with gr.Row():
        analyze_button = gr.Button(
            "Analyze Resume",
            variant="primary"
        )

        clear_button = gr.Button(
            "Clear All",
            variant="secondary"
        )

    with gr.Group(visible=False) as results_group:

        gr.Markdown("## Your Resume Analysis Report")

        with gr.Accordion("1. Candidate Profile", open=True):
            candidate_output = gr.Markdown()

        with gr.Accordion("2. Technical and Soft Skills"):
            skills_output = gr.Markdown()

        with gr.Accordion("3. Projects Analysis"):
            projects_output = gr.Markdown()

        with gr.Accordion("4. Job Match Analysis"):
            match_output = gr.Markdown()

        with gr.Accordion("5. Suggested Job Recommendations"):
            recommendations_output = gr.Markdown()

        with gr.Accordion("6. Strengths and Improvements"):
            section_six_output = gr.Markdown()

        with gr.Accordion("7. Learning Roadmap"):
            roadmap_output = gr.Markdown()

    result_outputs = [
        candidate_output,
        skills_output,
        projects_output,
        match_output,
        recommendations_output,
        section_six_output,
        roadmap_output
    ]

    analyze_button.click(
        fn=analyze_resume,
        inputs=[
            resume_file,
            mode,
            job_dropdown
        ],
        outputs=result_outputs + [results_group]
    )

    clear_button.click(
        fn=clear_all,
        inputs=[],
        outputs=[
            resume_file,
            mode,
            job_dropdown,
            *result_outputs,
            results_group
        ]
    )


if __name__ == "__main__":

    port = int(os.environ.get("PORT", 7860))

    app.queue().launch(
        server_name="0.0.0.0",
        server_port=port,
        share=False,
        inbrowser=False
    )
