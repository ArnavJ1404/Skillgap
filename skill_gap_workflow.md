# SkillBridge v2 (Skill Gap Analyzer) — Deep Dive Architecture & Interview Guide

> **Elevator Pitch:** "SkillBridge is a multi-agent, RAG-grounded career war room. Instead of relying on a single LLM prompt—which often leads to hallucinations and generic advice—I architected a pipeline of 4 specialized AI Agents. These agents holistically evaluate a candidate's resume, ground their evaluation in real-world job descriptions using Retrieval-Augmented Generation (RAG), and dynamically generate a customized 4-week learning roadmap based on a database of actual courses. The entire system is built without a traditional SQL database, utilizing in-memory Pandas processing to keep the application lightweight, blazing fast, and highly scalable."

---

## 1. The Multi-Agent Pipeline Architecture

```mermaid
flowchart TD
    subgraph Frontend: Streamlit App
        UI1([User Uploads PDF Resume])
        UI2([User Selects Target Companies & Roles])
        UI3([User Selects Prep Timeline])
        BTN([Trigger: 'Run Full Analysis'])
    end

    subgraph Data Ingestion
        RP["resume_parser.py\n(Extracts raw byte stream via pypdf)"]
        UI1 --> RP
    end

    subgraph Agentic Engine: agent_optimizer.py
        A1["Agent 1: Full-Story Extractor\n(Enforces strict JSON schema for skills, leadership, etc.)"]
        A2["Agent 2: Scorecard Generator\n(Calibrated 5-axis scoring against real JD)"]
        A3["Agent 3: Roadmap Generator\n(Dynamic JSON timeline generation)"]
        A4["Agent 4: Career Coach\n(Context-aware conversational RAG Chatbot)"]
        
        RAG1[("job_postings.csv\n(Real MNC Job Descriptions)")]
        RAG2[("courses.csv\n(Real Coursera/edX Data)")]
    end

    RP -->|Raw Text| A1
    BTN --> A1
    UI2 --> A2
    UI2 --> A3
    UI3 --> A3

    A1 -->|Parsed JSON Candidate Profile| A2
    A1 -->|Parsed JSON Candidate Profile| A3
    A1 -->|Parsed JSON Candidate Profile| A4

    RAG1 -.->|"In-Memory Text Search via Pandas\nInjects Job Context"| A2
    RAG2 -.->|"Skill-matching via Pandas\nInjects Course Context"| A3

    subgraph Dynamic Output Dashboard
        D1(["Holistic Profile Audit UI"])
        D2(["5-Axis Semicircle Scorecard"])
        D3(["Interactive Timeline Flowchart"])
        D4(["Live Chat Sidebar (Session State Memory)"])
    end

    A1 --> D1
    A2 --> D2
    A3 --> D3
    A4 <--> D4
```

---

## 2. Deep Dive: How the 4 Agents Work

In an interview, explain that you explicitly moved away from a "One-Prompt-Fits-All" approach. By splitting the task into 4 agents, you reduced LLM token limits, prevented context overflow, and drastically improved accuracy.

### Agent 1: The Full-Story Extractor
*   **The Problem:** Standard parsers just look for keywords (e.g., "Python").
*   **The Solution:** You built a prompt that forces the LLM to read the resume holistically, extracting not just skills, but *Leadership, Extracurriculars, and Impact*. 
*   **Engineering detail:** You enforced **JSON Mode** (`json_mode=True`) and wrote a custom `_safe_json()` regex function to strip out markdown code blocks. This guarantees the frontend won't crash when trying to parse the LLM's output.

### Agent 2: The Scorecard Generator (RAG)
*   **The Problem:** LLMs give overly optimistic, generic scores (e.g., "9/10 for everyone").
*   **The Solution:** Before Agent 2 scores the candidate, your script reads `job_postings.csv` (RAG). If the user selected "McKinsey", your Pandas engine dynamically searches the CSV for McKinsey job descriptions and injects the actual text into the LLM prompt. The LLM is forced to grade the candidate *against the real hiring bar*.

### Agent 3: The Roadmap Generator (RAG)
*   **The Problem:** LLMs invent fake courses or give vague advice like "Learn SQL".
*   **The Solution:** The script looks at the candidate's missing skills, searches the local `courses.csv` dataset, and finds the top 12 actual, real-world courses (from Coursera, edX, etc.). It injects these into Agent 3's prompt, forcing the LLM to build a realistic 4-week timeline using real course names.

### Agent 4: The Conversational Career Coach
*   **The Problem:** Chatbots forget who you are when the page refreshes.
*   **The Solution:** You utilized Streamlit's `st.session_state` to build a persistent memory block. Every time the user sends a message, Agent 4 receives the *entire candidate profile*, the *target companies*, and the *last 8 chat messages*. It also dynamically switches personas (e.g., if the user wants Consulting, the bot switches to teaching Case Frameworks; if Product, it teaches Root-Cause Analysis).

---

## 3. Interview Talking Points (The "Wow" Factors)

If the interviewer asks about the technical complexity of the project, bring up these specific architectural decisions:

### "I utilized Gemini's native JSON enforcement."
> "Traditionally, getting structured data out of LLMs is messy and requires complex Regex to strip away markdown code blocks. Instead of writing brittle parsing logic, I configured the Gemini GenAI SDK by passing `response_mime_type=\"application/json\"` into the `GenerateContentConfig`. This forces the model at the API level to return a clean, structured JSON object, completely eliminating parsing crashes."

### "I built a lightweight RAG system without a Vector Database."
> "Traditionally, RAG requires spinning up a vector database like Pinecone or ChromaDB. Because my career datasets (jobs and courses) easily fit into RAM, I built an in-memory RAG engine using Pandas. I wrote custom scoring functions (`score_row`) that rapidly string-match the candidate's skills against the CSV data. It's infinitely cheaper, faster, and easier to deploy than a full vector database."

### "I built an internal fallback chain to handle rate limits."
> "When relying on external APIs, rate limits (HTTP 429) are inevitable. In my `_call_llm` method, I implemented a fallback array (`models_to_try`). If `gemini-2.5-flash-lite` crashes or times out, the system automatically catches the exception and retries the prompt using a slightly heavier model. It ensures the user never sees a broken app just because a server was busy."

### "I completely hijacked Streamlit's default UI."
> "Streamlit is great for data apps, but it often looks like a basic script. I injected over 300 lines of custom CSS to completely override the DOM. I hid the default headers, imported custom Google Fonts (Lora and Inter), built dynamic SVG Semicircle Donut gauges for the skill match percentage, and designed a custom interactive timeline flowchart purely in HTML/CSS."

---

## 4. Anticipated Interview Questions & Answers

**Q: Why didn't you just use an SQL database to store the resumes and courses?**
**A:** "For this specific use-case, an SQL database would have added unnecessary latency and infrastructure overhead. The application is designed to be a lightweight, stateless analysis engine. The candidate uploads a resume, gets immediate feedback, and leaves. Because the course and job datasets are static references (read-only), loading them into Pandas memory is significantly faster and requires zero database maintenance."

**Q: How do you prevent the LLM from hallucinating bad advice?**
**A:** "Three ways: First, the multi-agent design limits the scope of what any single LLM has to think about. Second, the RAG implementation physically restricts the LLM by saying 'Only recommend courses from this specific list'. Third, I set the model `temperature` to 0.3 in the API calls, making the outputs highly analytical, deterministic, and grounded rather than creative."

**Q: How do you guarantee the LLM outputs valid JSON for the roadmap and scorecard?**
**A:** "Instead of trying to parse the LLM's text output using Regular Expressions (which often breaks if the LLM hallucinates markdown like ` ```json `), I used the Gemini SDK's built-in schema enforcement. By explicitly setting the `response_mime_type` to `application/json` in the API call configuration, the model is physically restricted to returning valid JSON strings. I wrap the parsing step in a simple try-except block so that if a catastrophic failure occurs, the app gracefully falls back to a dummy dictionary structure rather than crashing the Python frontend."
