# SkillBridge v2 (Skill Gap Analyzer) — Deep Dive Architecture & Interview Guide

> **Elevator Pitch:** "SkillBridge is a multi-agent, RAG-grounded career war room. Instead of relying on a single LLM prompt—which often leads to hallucinations and generic advice—I architected a pipeline of 4 specialized AI Agents. These agents holistically evaluate a candidate's resume, ground their evaluation in real-world job descriptions using Retrieval-Augmented Generation (RAG), and dynamically generate a customized 4-week learning roadmap based on a database of actual courses. The entire system is built without a traditional SQL database, utilizing in-memory Pandas processing to keep the application lightweight, blazing fast, and highly scalable."

---

## 1. The Multi-Agent Pipeline Architecture (High Level)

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

## 2. Chronological Order of Code Execution (Step-by-Step)

If an interviewer asks you to walk them through exactly what happens line-by-line when a user visits your app, use this detailed breakdown:

### Phase 1: App Boot-Up (`app.py`)
1. **CSS Injection:** Streamlit starts executing `app.py` from top to bottom. The first thing it does is read `assets/index.css` and injects over 300 lines of custom CSS into the browser DOM using `st.markdown(unsafe_allow_html=True)`. This hides Streamlit's default headers and applies our premium beige/brown theme.
2. **Session State Initialization:** The app checks `st.session_state` to see if variables like `profile`, `scorecard`, `roadmap`, and `coach_history` exist. Since this is a fresh load, it initializes them to `None` or `[]`. This memory block is what prevents the app from losing data when the user types in the chatbox later.
3. **Sidebar Configuration:** The code renders the sidebar UI elements. It grabs the `GEMINI_API_KEY` from the `.env` file (checking if it exists via defensive programming). Then, it renders the file uploader for the PDF, the multi-select boxes for Target Companies, and the dropdown for the Prep Timeline.

### Phase 2: The Trigger (User Clicks "Run Full Analysis")
1. **Health Check:** Once the user clicks the button, `app.py` first calls `coach_obj.check_health()`. This hits the `agent_optimizer.py` file, sending a tiny 1-word "Ping" to the Gemini API. If the API is down or rate-limited, it fails gracefully right away instead of crashing mid-analysis.
2. **PDF Extraction (`resume_parser.py`):** The raw bytes of the uploaded PDF are sent to `extract_text_from_pdf()`. This function wraps the bytes in an `io.BytesIO` stream, uses `pypdf.PdfReader` to loop through every page, and glues all the text together into one massive string.

### Phase 3: The Multi-Agent Engine Runs (`agent_optimizer.py`)
Now, `app.py` sequentially calls the 3 primary agents:

1. **Agent 1 (Full-Story Extractor):**
   - `app.py` calls `coach_obj.extract_full_profile(resume_text)`.
   - The LLM receives a strict system prompt to read the raw text and extract skills, leadership, and projects. It enforces `response_mime_type="application/json"` to ensure Gemini returns structured data, completely bypassing the need for messy Regex text parsing.
   - `app.py` saves the returned dictionary into `st.session_state.profile`.

2. **Agent 2 (Scorecard Generator + RAG):**
   - `app.py` calls `coach_obj.generate_scorecard()`.
   - **RAG Step:** Before talking to Gemini, the code executes `_load_job_context()`. This loads `job_postings.csv` into a Pandas DataFrame. It searches the text for the user's selected target companies, grabs the best matching Job Descriptions, and formats them into a string.
   - The LLM is prompted with both the candidate's JSON profile and the real-world Job Descriptions. It scores the candidate on 5 axes (Technical Depth, Leadership, etc.).
   - `app.py` saves this to `st.session_state.scorecard`.

3. **Agent 3 (Roadmap Generator + RAG):**
   - `app.py` calls `coach_obj.generate_roadmap()`.
   - **RAG Step:** The code executes `_load_course_context()`. It loads `courses.csv` into Pandas, creates a custom `score_row` function, and does string-matching against the candidate's skills to find the most relevant real-world courses.
   - Gemini uses this course context to generate a structured 4-week timeline.
   - `app.py` saves this to `st.session_state.roadmap`.

### Phase 4: Dynamic UI Rendering (`app.py`)
Now that the agents have generated the data, Streamlit draws it on the screen:
1. **Audit Dashboard:** Uses Streamlit columns and metric cards to display the raw profile (CGPA, extracted skills).
2. **Scorecard Visualization:** Iterates through the Agent 2 JSON output. For each axis (e.g., Technical Depth), it executes custom HTML/SVG code to draw a dynamic Semicircle Donut Chart that physically fills up based on the score (0-100).
3. **Interactive Timeline:** Iterates through the Agent 3 JSON output to render the roadmap as a vertical flowchart using custom CSS classes (`timeline-container`, `timeline-item`).

### Phase 5: Agent 4 (The Always-On Career Coach)
1. At the very bottom of `app.py`, a `st.chat_input()` box waits for the user.
2. When the user types a question, it appends the message to `st.session_state.coach_history`.
3. It triggers `coach_obj.chat_coach()`. This function builds a massive "Memory Block" prompt containing the candidate's profile, the target roles, and the last 8 messages.
4. Gemini responds dynamically. If the user is applying for Consulting, the prompt instructs Gemini to switch personas and teach "Case Frameworks". If Product, it switches to "Root-Cause Analysis".
5. The response is appended to the UI without forcing the whole page (and the first 3 agents) to re-run, thanks to Streamlit session states.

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

**Q: Why didn't you use LangChain or LangGraph to build the agents?**
**A:** "I specifically avoided LangChain to build this from first principles. LangChain introduces heavy abstraction layers that hide the actual API mechanics and increase dependency bloat. Furthermore, LangGraph is designed for complex, cyclic autonomous agents. My architecture is a strict, highly controlled linear DAG (Directed Acyclic Graph): Upload → Extract → RAG → Output. Orchestrating this via standard Python methods inside a class is much faster, more transparent, and less prone to breaking than forcing it into a heavy graph framework."
