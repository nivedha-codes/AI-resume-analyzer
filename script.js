// NOTE: The API key is entered in the browser, so it is visible to whoever uses this page.
// For a public site, send requests through your own backend instead.
const MODEL = "openai/gpt-oss-120b";
const API_URL = "https://api.groq.com/openai/v1/chat/completions";

const JOB_ROLES = ["Python Developer","Java Developer","Frontend Developer","Backend Developer",
  "Full Stack Developer","Web Developer","Software Engineer","Data Analyst","Data Scientist",
  "AI Engineer","Machine Learning Engineer","UI/UX Designer","Cloud Engineer",
  "Cybersecurity Analyst","Database Administrator","DevOps Engineer"];

const TITLES = ["1. Candidate Profile","2. Technical and Soft Skills","3. Projects Analysis",
  "4. Job Match Analysis","5. Suggested Job Recommendations","6. Strengths and Improvements","7. Learning Roadmap"];

pdfjsLib.GlobalWorkerOptions.workerSrc =
  "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

const $ = id => document.getElementById(id);
const apiKeyEl = $("apiKey"), fileEl = $("resumeFile"), jobEl = $("jobInput"),
  jobField = $("jobField"), statusEl = $("status"), resultsEl = $("results"),
  sectionsEl = $("sections"), analyzeBtn = $("analyzeBtn");

JOB_ROLES.forEach(r => { const o = document.createElement("option"); o.value = r; $("jobList").appendChild(o); });

try { apiKeyEl.value = localStorage.getItem("groq_api_key") || ""; } catch (e) {}

const getMode = () => document.querySelector('input[name="mode"]:checked').value;

document.querySelectorAll('input[name="mode"]').forEach(r =>
  r.addEventListener("change", () => {
    const on = getMode() === "job";
    jobEl.disabled = !on;
    jobField.style.opacity = on ? 1 : .5;
  }));

function setStatus(msg, isError = false) {
  statusEl.textContent = msg;
  statusEl.className = isError ? "error" : "";
}

async function readResume(file) {
  const data = new Uint8Array(await file.arrayBuffer());
  const pdf = await pdfjsLib.getDocument({ data }).promise;
  let text = "";
  for (let i = 1; i <= pdf.numPages; i++) {
    const page = await pdf.getPage(i);
    const content = await page.getTextContent();
    text += content.items.map(it => it.str).join(" ") + "\n";
  }
  if (!text.trim()) throw new Error("No readable text found. Please upload a text-based PDF.");
  return text;
}

function buildPrompt(resumeText, mode, job) {
  const jobInstruction = mode === "job"
    ? `Analyze the resume for this selected job:\n${job}`
    : `The candidate wants to discover suitable careers.\nIdentify the most suitable jobs using their education,\nskills and projects.`;

  return `
You are an expert AI Resume Analyzer.

Analyze the resume carefully.

${jobInstruction}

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

${resumeText}
`;
}

function parseSections(report) {
  const parts = report.split(/\[\[SECTION_(\d+)\]\]/);
  const results = Array(7).fill("");
  for (let i = 1; i < parts.length; i += 2) {
    const n = parseInt(parts[i], 10);
    if (n >= 1 && n <= 7) results[n - 1] = (parts[i + 1] || "").trim();
  }
  if (!results.some(Boolean)) results[0] = report;
  return results;
}

function render(results) {
  sectionsEl.innerHTML = "";
  results.forEach((md, i) => {
    const d = document.createElement("details");
    if (i === 0) d.open = true;
    const s = document.createElement("summary");
    s.textContent = TITLES[i];
    const b = document.createElement("div");
    b.className = "body";
    b.innerHTML = DOMPurify.sanitize(marked.parse(md || "_No content returned._"));
    d.append(s, b);
    sectionsEl.appendChild(d);
  });
  resultsEl.hidden = false;
  resultsEl.scrollIntoView({ behavior: "smooth" });
}

async function analyze() {
  const key = apiKeyEl.value.trim();
  const file = fileEl.files[0];
  const mode = getMode();
  const job = jobEl.value.trim();

  if (!key) return setStatus("Enter your Groq API key.", true);
  if (!file) return setStatus("Please upload your PDF resume.", true);
  if (mode === "job" && !job) return setStatus("Please select or type a job role.", true);

  try { localStorage.setItem("groq_api_key", key); } catch (e) {}

  analyzeBtn.disabled = true;
  setStatus("Reading resume...");
  try {
    const resumeText = await readResume(file);
    setStatus("Analyzing with AI. This can take a few seconds...");

    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": `Bearer ${key}` },
      body: JSON.stringify({
        model: MODEL,
        messages: [
          { role: "system", content: "You are a professional resume analyzer. Provide accurate, concise and helpful analysis." },
          { role: "user", content: buildPrompt(resumeText, mode, job) }
        ],
        temperature: 0.2,
        max_tokens: 3500
      })
    });

    if (!res.ok) {
      let msg = `Request failed (${res.status}).`;
      try { msg = (await res.json()).error?.message || msg; } catch (e) {}
      throw new Error(msg);
    }

    const data = await res.json();
    render(parseSections(data.choices?.[0]?.message?.content || ""));
    setStatus("");
  } catch (err) {
    setStatus("Analysis failed: " + err.message, true);
  } finally {
    analyzeBtn.disabled = false;
  }
}

function clearAll() {
  fileEl.value = "";
  jobEl.value = "";
  document.querySelector('input[name="mode"][value="job"]').checked = true;
  jobEl.disabled = false;
  jobField.style.opacity = 1;
  sectionsEl.innerHTML = "";
  resultsEl.hidden = true;
  setStatus("");
}

analyzeBtn.addEventListener("click", analyze);
$("clearBtn").addEventListener("click", clearAll);
