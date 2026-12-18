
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
    resume_text = ""

    for page in reader.pages:
        resume_text += page.extract_text() or ""

    if not resume_text.strip():
        raise ValueError(
            "Could not extract text. Please upload a text-based PDF."
        )

    return resume_text


def analyze_resume(pdf, mode, selected_job):

    if pdf is None:
        return ("Please upload a PDF resume.",) + ("",) * 8 + (
            gr.update(visible=True),
        )

    if mode == "I have a job in mind" and not selected_job:
        return ("Please select or type a job role.",) + ("",) * 8 + (
            gr.update(visible=True),
        )

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return ("GROQ_API_KEY is missing. Please configure it in your hosting environment.",) + ("",) * 8 + (
            gr.update(visible=True),
        )

    try:
        resume_text = read_resume(pdf)

        client = Groq(api_key=api_key)

        if mode == "I have a job in mind":
            job_instruction = f"""
            The candidate wants this job:
            {selected_job}

            Analyze the resume for this specific role.
            """
        else:
            job_instruction = """
            The candidate does not know which job to choose.

            Discover suitable job roles based on their actual
            education, skills and projects.
            Recommend the most suitable roles.
            """

        prompt = f"""
You are an expert AI Resume Analyzer.

Analyze the uploaded resume carefully.

{job_instruction}

Keep the answers SHORT, SIMPLE and EASY TO UNDERSTAND.

Do not invent qualifications, skills or experience.
Give realistic recommendations.

Return the report using EXACTLY these markers:

[[SECTION_1]]
Candidate Profile
Give a short candidate summary and education details.

[[SECTION_2]]
Technical and Soft Skills
List the technical skills and soft skills found in the resume.

[[SECTION_3]]
Projects Analysis
Analyze up to 3 projects.
Mention project name, technologies and a short observation.

[[SECTION_4]]
Job Match Analysis
Explain the job match.
Mention matching skills, missing skills and an estimated
match percentage out of 100.
If in discovery mode, explain the candidate's overall career fit.

[[SECTION_5]]
Suggested Job Recommendations
Suggest 3 suitable job roles.
Give one short reason for each recommendation.

[[SECTION_6]]
Strengths
List 5 important strengths.

[[SECTION_7]]
Missing Skills
List up to 5 useful skills that the candidate could develop.
Do not claim these are missing if the resume already shows them.

[[SECTION_8]]
Improvement Suggestions
Give 4 practical suggestions.

[[SECTION_9]]
Learning Roadmap
Give 4 simple steps in learning order.
Mention up to 5 important topics to learn.

RESUME CONTENT:
{resume_text}
"""

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional AI Resume Analyzer. Be accurate and concise."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_tokens=3500
        )

        report = response.choices[0].message.content

        sections = re.split(
            r"\[\[SECTION_(\d+)\]\]",
            report
        )

        results = [""] * 9

        for i in range(1, len(sections), 2):
            section_number = int(sections[i])
            content = sections[i + 1].strip()

            if 1 <= section_number <= 9:
                results[section_number - 1] = content

        if not any(results):
            results[0] = report

        return tuple(results) + (gr.update(visible=True),)

    except Exception as e:
        return (f"Analysis failed: {str(e)}",) + ("",) * 8 + (
            gr.update(visible=True),
        )


def change_mode(mode):
    enabled = mode == "I have a job in mind"
    return gr.update(interactive=enabled)


def clear_all():
    return (
        None,
        "I have a job in mind",
        None,
        "",
        *[""] * 9,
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

    with gr.Group():
        resume_file = gr.File(
            label="Upload Your Resume (PDF)",
            file_types=[".pdf"],
            type="filepath"
        )

        mode = gr.Radio(
            choices=[
                "I have a job in mind",
                "Discover jobs for me"
            ],
            value="I have a job in mind",
            label="What would you like to do?"
        )

        job_dropdown = gr.Dropdown(
            choices=JOB_ROLES,
            label="Choose or type your desired job role",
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

            with gr.Row():
                with gr.Column():
                    gr.Markdown("### Strengths")
                    strengths_output = gr.Markdown()

                with gr.Column():
                    gr.Markdown("### Missing Skills")
                    missing_output = gr.Markdown()

            gr.Markdown("### Improvement Suggestions")
            improvements_output = gr.Markdown()

        with gr.Accordion("7. Learning Roadmap"):
            roadmap_output = gr.Markdown()

    result_outputs = [
        candidate_output,
        skills_output,
        projects_output,
        match_output,
        recommendations_output,
        strengths_output,
        missing_output,
        improvements_output,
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
            gr.State(),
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
