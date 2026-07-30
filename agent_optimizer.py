"""
agent_optimizer.py — SkillBridge v2 Agentic Engine
====================================================
4 specialised agents, all RAG-grounded, no SQL database dependency:

  1. extract_full_profile   — holistic story extraction (not just CGPA/skills)
  2. generate_scorecard     — 5-axis company-calibrated scoring
  3. generate_roadmap       — 4-week plan grounded in real course data
  4. chat_coach             — always-on Coach Bridge conversational advisor

Uses raw HTTP requests only. Works with Gemini and OpenAI keys.
"""

import os  # os is used for interacting with the file system (building absolute paths)
import json  # json is used to parse the structured responses from the LLMs
import re  # re (Regular Expressions) is used to strip out markdown code blocks (```json) from LLM outputs
import pandas as pd  # pandas is used to load and search the CSV datasets for RAG (Retrieval-Augmented Generation)

# Build the absolute path to the 'data' directory where courses.csv and job_postings.csv live
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# Define the 5 core evaluation metrics used by the scorecard agent
SCORECARD_AXES = [
    "Technical Depth",
    "Leadership & Initiative",
    "Communication & Presentation",
    "Business Acumen",
    "Role Fit",
]


class AgenticCareerCoach:
    def __init__(self, api_key: str):
        """
        Constructor to initialize the career coach agent.
        Uses Google Gemini by default based on the provided API key.
        """
        # Remove any accidental leading/trailing whitespace from the user's API key
        self.api_key = api_key.strip()
        # Set the provider to Gemini
        self.provider = "gemini"
        # Default to the fastest lightweight Gemini model
        self.model = "gemini-2.5-flash-lite"

    def check_health(self) -> tuple[bool, str]:
        """
        HEALTH CHECK FEATURE:
        Sends a tiny 1-word prompt to test if the API key and model server are active.
        This prevents the app from failing mid-way through a long analysis.
        Returns:
          - (True, "") if the model responds successfully.
          - (False, "Error message") if the server returns a 503 (busy) or 429 (rate-limited).
        """
        # Wrap the network call in a try-except block to catch timeouts or invalid key errors
        try:
            # Call the central LLM routing method with a very cheap, simple prompt
            test_response = self._call_llm(
                system_instruction="You are a health checker. Respond ONLY with the word 'OK'.",
                prompt="Ping test",
                json_mode=False
            )
            # If the response starts with the warning emoji, it means the API call failed internally
            if test_response.strip().startswith("⚠"):
                # Return False (failed health check) and the error message
                return False, test_response
            # If we didn't get an error, the API is healthy and reachable
            return True, ""
        # Catch any unexpected Python exceptions
        except Exception as e:
            # Return False and stringify the exception
            return False, str(e)

    # ── Core LLM caller with model fallback chain ──────────────────────────────
    def _call_llm(self, system_instruction: str, prompt: str, json_mode: bool = False) -> str:
        """
        The central router that sends prompts to the Gemini API.
        It handles formatting, JSON payloads, and error catching.
        """
        # Wrap all network logic in a try block to gracefully handle API crashes
        try:
            # Dynamically import the Google GenAI SDK (only loads if needed, saving memory)
            from google import genai
            # Import the types module to configure JSON output modes
            from google.genai import types
            
            # Connect to Gemini using the official Google GenAI SDK client
            client = genai.Client(api_key=self.api_key)
            
            # Bundle system instruction inside the prompt to support all API versions safely
            combined_prompt = f"System Instruction:\n{system_instruction}\n\nCandidate Input:\n{prompt}"
            
            # Fallback models list in case the primary one is busy or has rate-limit issues
            models_to_try = [self.model, "gemini-2.5-flash", "gemini-2.0-flash"]
            
            # Initialize an empty configuration object
            config = None
            # If the calling agent specifically requested structured JSON output
            if json_mode:
                # Configure the Gemini SDK to force the LLM to output valid JSON
                config = types.GenerateContentConfig(
                    response_mime_type="application/json"
                )

            # Track the first error we see so we can report it if all fallbacks fail
            primary_error = ""
            # Loop through the list of models, trying them one by one (fallback chain)
            for i, m in enumerate(models_to_try):
                # Try to call the current model in the loop
                try:
                    # Send the actual HTTP request to the Google GenAI API
                    resp = client.models.generate_content(
                        model=m,
                        contents=combined_prompt,
                        config=config
                    )
                    # If we get a valid text response, return it immediately (break the loop)
                    if resp.text:
                        return resp.text
                # Catch rate limits (429) or server overloads (503) for this specific model
                except Exception as e:
                    # Convert the error to a string
                    err_msg = str(e)
                    # Save the error of the primary model (index 0) so we can show it to the user
                    if i == 0:
                        # Store the error message
                        primary_error = err_msg
                        
            # If we exhausted the entire fallback list, return a formatted warning string
            return f"⚠ LLM Error on {self.model}: {primary_error or 'Connection failed'}"

        # Catch any massive failures (like the internet being disconnected entirely)
        except Exception as e:
            # Return a safe error string that the UI can catch without crashing
            return f"⚠ Connection Error: {str(e)}"



    # ── RAG: Load course context from courses.csv ──────────────────────────────
    def _load_course_context(self, skills: list, top_n: int = 12) -> str:
        # Wrap in a try-except to prevent crashes if the CSV file is missing
        try:
            # Load the courses dataset from the data folder into a Pandas DataFrame
            df = pd.read_csv(os.path.join(DATA_DIR, "courses.csv"))
            # Identify which columns contain text (object dtype) so we don't try to string-search numbers
            str_cols = [c for c in df.columns if df[c].dtype == object]

            # If the user actually has skills to match against
            if skills:
                # Define a custom scoring function to run on every row of the CSV
                def score_row(row):
                    # Smash all the text from the row into one massive lowercase string
                    txt = " ".join(
                        str(row[c]) for c in str_cols if pd.notna(row.get(c))
                    ).lower()
                    # Count how many of the candidate's skills appear in this course's text
                    return sum(1 for s in skills if s.lower() in txt)

                # Apply the scoring function to create a new "_sc" (score) column
                df["_sc"] = df.apply(score_row, axis=1)
                # Sort the dataframe by the score descending, and take the top N best-matching courses
                sample = df.sort_values("_sc", ascending=False).head(top_n)
            # If the user provided no skills
            else:
                # Just blindly grab the first N courses in the dataset
                sample = df.head(top_n)

            # Initialize an empty list to hold the formatted strings
            lines = []
            # Loop through the selected best courses
            for _, row in sample.iterrows():
                # Dynamically hunt for a column that looks like it contains the course name, falling back to the first column
                name = next(
                    (str(row[c]) for c in ["course_name", "name", "title"] if c in row and pd.notna(row.get(c))),
                    str(row.iloc[0]),
                )
                # Dynamically hunt for a column containing the provider (e.g. Coursera, edX)
                platform = next(
                    (str(row[c]) for c in ["platform", "organization", "university"] if c in row and pd.notna(row.get(c))),
                    "Online",
                )
                # Dynamically hunt for a rating column
                rating = next(
                    (str(row[c]) for c in ["course_rating", "rating", "score"] if c in row and pd.notna(row.get(c))),
                    "N/A",
                )
                # Format the data cleanly for the LLM to read easily (saves context window tokens)
                lines.append(f'- "{name}" | {platform} | ⭐ {rating}')
            # Join all the formatted strings with newlines and return them, or a fallback message if empty
            return "\n".join(lines) or "No course data found."
        # If the file read fails
        except Exception as e:
            # Return an error context string rather than crashing the RAG pipeline
            return f"[Course data unavailable: {e}]"

    # ── RAG: Load job context from job_postings.csv ────────────────────────────
    def _load_job_context(self, companies: list, top_n: int = 15) -> str:
        # Wrap in a try-except to prevent crashes if the CSV file is missing
        try:
            # Load the job postings dataset into Pandas
            df = pd.read_csv(os.path.join(DATA_DIR, "job_postings.csv"))
            # Identify text-based columns
            str_cols = [c for c in df.columns if df[c].dtype == object]

            # If the user selected specific target companies
            if companies:
                # Define a custom scoring function
                def score_row(row):
                    # Smash all text in the row together
                    txt = " ".join(
                        str(row[c]) for c in str_cols if pd.notna(row.get(c))
                    ).lower()
                    # Check if the first word of the target company name (e.g., "Google" from "Google LLC") exists in the job posting
                    return sum(1 for co in companies if co.lower().split()[0] in txt)

                # Score the rows
                df["_sc"] = df.apply(score_row, axis=1)
                # Filter down to only jobs that actually mentioned one of the target companies
                filtered = df[df["_sc"] > 0].head(top_n)
                # If our strict filtering resulted in 0 matches
                if filtered.empty:
                    # Fallback: just return the top N rows generally
                    filtered = df.head(top_n)
            # If the user didn't specify target companies
            else:
                # Return top N rows
                filtered = df.head(top_n)

            # Initialize an empty list
            lines = []
            # Loop through the matched jobs
            for _, row in filtered.iterrows():
                # Hunt for the job title column
                title = next(
                    (str(row[c]) for c in ["title", "job_title", "position"] if c in row and pd.notna(row.get(c))),
                    "Role",
                )
                # Hunt for the employer column
                company = next(
                    (str(row[c]) for c in ["company_name", "company", "employer"] if c in row and pd.notna(row.get(c))),
                    "Company",
                )
                # Hunt for the job description column
                desc_col = next(
                    (c for c in ["description", "job_description", "summary"] if c in df.columns),
                    None,
                )
                # Extract the description and slice it to 180 chars to save LLM context window tokens
                desc = str(row[desc_col])[:180] if desc_col and pd.notna(row.get(desc_col)) else ""
                # Format into a bullet point
                lines.append(f"- '{title}' at {company}: {desc}")
            # Join and return
            return "\n".join(lines) or "No job data found."
        # If the file read fails
        except Exception as e:
            # Return error context safely
            return f"[Job data unavailable: {e}]"

    # ═══════════════════════════════════════════════════════════════════════════
    # Agent 1: Full-Story Profile Extractor
    # ═══════════════════════════════════════════════════════════════════════════
    def extract_full_profile(self, resume_text: str) -> dict:
        """
        Holistic resume extraction — captures everything, not just CGPA and skills.
        Includes leadership, social initiatives, positions of responsibility, awards, etc.
        """
        # Define the strict system prompt instructing the LLM on exactly what to extract and how to format it
        system = (
            "You are a thorough resume parser. Extract ALL information from this resume holistically. "
            "Do NOT omit any section. Specifically look for and capture: "
            "leadership positions (President, Secretary, Club Head, Society Member), "
            "social entrepreneurship or NGO initiatives, positions of responsibility, "
            "technical AND soft skills, all projects with descriptions, internships, "
            "certifications, awards, extracurricular activities, and any other achievements. "
            "Return ONLY valid JSON with exactly these keys:\n"
            "  name (str), cgpa (float or null), degree (str), college (str), graduation_year (str),\n"
            "  skills (list of str), projects (list of {name: str, description: str}),\n"
            "  leadership (list of str), internships (list of str), certifications (list of str),\n"
            "  extracurriculars (list of str), awards (list of str)"
        )
        # Call the central LLM router, passing the raw resume text and enforcing JSON mode
        raw = self._call_llm(system, f"Resume text:\n\n{resume_text}", json_mode=True)
        try:
            return json.loads(raw)
        except Exception:
            return {
                "name": "", "cgpa": None, "degree": "", "college": "", "graduation_year": "",
                "skills": [], "projects": [], "leadership": [], "internships": [],
                "certifications": [], "extracurriculars": [], "awards": [],
            }

    # ═══════════════════════════════════════════════════════════════════════════
    # Agent 2: Scorecard Generator (RAG-grounded)
    # ═══════════════════════════════════════════════════════════════════════════
    def generate_scorecard(self, profile: dict, target_companies: list, target_roles: list = None) -> dict:
        """
        5-axis scorecard calibrated to the hiring bar of the selected companies and roles.
        Grounded in real job postings via RAG.
        """
        # Format the lists into readable strings for the prompt
        companies_str = ", ".join(target_companies) if target_companies else "top MNCs"
        # Format roles list
        roles_str = ", ".join(target_roles) if target_roles else "a General Role"
        # Hit the RAG pipeline to fetch real job descriptions from the target companies
        job_ctx = self._load_job_context(target_companies)

        # Build a highly customized, persona-driven system prompt
        system = (
            f"You are a veteran recruiter hiring for {roles_str} at {companies_str}. Evaluate this candidate holistically and honestly. "
            f"Score 0–100 on five axes: Technical Depth, Leadership & Initiative, "
            f"Communication & Presentation, Business Acumen, Role Fit. "
            f"Be calibrated — a score of 80+ should be genuinely rare and impressive. "
            f"Consider ALL aspects of their profile, not just technical skills. "
            f"Leadership roles like 'President of Enactus' are HIGHLY valued by consulting and business firms. "
            f"CRITICAL: For each axis, write a very short (max 1-2 sentences) 'insight' in an informal, punchy, and conversational tone. "
            f"Talk to the candidate directly (using 'you'/'your') about what makes them stand out or what they are lacking. Avoid dry or verbose academic reporting. "
            f"Also perform a detailed skill gap analysis based on their profile vs target companies: "
            f"- 'skill_match_percentage': an integer (0-100) representing how well their current skills match the target job requirements. "
            f"- 'must_learn_immediately': a list of 3-5 specific high-priority skills or tools they must learn immediately. "
            f"- 'may_learn_future': a list of 3-5 lower-priority or secondary skills they should learn in the future. "
            f"Return ONLY valid JSON:\n"
            f"{{\"scores\": {{\"Technical Depth\": {{\"score\": int, \"insight\": str}}, ...}}, "
            f"\"skill_match_percentage\": int, "
            f"\"must_learn_immediately\": [str], "
            f"\"may_learn_future\": [str], "
            f"\"highlight_bullet\": str, \"overall_assessment\": str, \"red_flags\": [str]}}"
        )

        # Construct the user prompt containing the candidate's JSON profile and the RAG job context
        prompt = (
            f"Candidate Profile:\n{json.dumps(profile, indent=2)}\n\n"
            f"Target companies: {companies_str}\n\n"
            f"Real job postings from these companies (RAG context):\n{job_ctx}\n\n"
            f"Evaluate the candidate against this hiring bar. Be specific — reference their actual achievements."
        )

        # Call the LLM router in JSON mode
        raw = self._call_llm(system, prompt, json_mode=True)
        try:
            return json.loads(raw)
        except Exception:
            return {
                "scores": {ax: {"score": 50, "insight": "Analysis pending."} for ax in SCORECARD_AXES},
                "skill_match_percentage": 50,
                "must_learn_immediately": [],
                "may_learn_future": [],
                "highlight_bullet": "",
                "overall_assessment": "",
                "red_flags": [],
            }

    # ═══════════════════════════════════════════════════════════════════════════
    # Agent 3: RAG Learning Roadmap
    # ═══════════════════════════════════════════════════════════════════════════
    def generate_roadmap(self, profile: dict, target_companies: list, timeline: str = "4 Weeks", target_roles: list = None) -> dict:
        """
        Dynamic preparation plan tailored to the companies' and roles' actual hiring process.
        Course recommendations sourced from courses.csv via RAG.
        Outputs a JSON schema for a flowchart/timeline.
        """
        # Format companies for the prompt
        companies_str = ", ".join(target_companies) if target_companies else "top MNCs"
        # Format roles for the prompt
        roles_str = ", ".join(target_roles) if target_roles else "a General Role"
        # Hit the RAG pipeline, passing the candidate's skills so we can find relevant courses
        course_ctx = self._load_course_context(profile.get("skills", []))
        # Extract the candidate's name to personalize the output
        name = profile.get("name", "the candidate")

        # Define the system prompt enforcing a strict JSON array structure for UI rendering
        system = (
            f"You are an elite career mentor who has placed hundreds of students as {roles_str} at {companies_str}. "
            f"Design a personalised {timeline} preparation plan for {name} based on their full profile. "
            f"Tailor the plan to {companies_str}'s specific interview process and hiring bar. "
            f"Recommend specific courses from the provided list. "
            f"You MUST format the output as a valid JSON object strictly matching this schema:\n"
            f"{{\n"
            f"  \"phases\": [\n"
            f"    {{\n"
            f"      \"timeframe\": \"e.g. Week 1 or Days 1-15\",\n"
            f"      \"title\": \"e.g. Foundational Skills\",\n"
            f"      \"tasks\": [\"Task 1\", \"Task 2\"]\n"
            f"    }}\n"
            f"  ],\n"
            f"  \"final_project\": \"Brief idea for a final capstone project.\"\n"
            f"}}\n"
            f"Ensure you logically divide the {timeline} into 3 to 5 phases."
        )

        # Condense the candidate's projects into a flat string to save tokens
        projects_str = ", ".join(
            p.get("name", "") if isinstance(p, dict) else str(p)
            for p in profile.get("projects", [])
        )
        # Condense leadership into a flat string
        leadership_str = ", ".join(profile.get("leadership", []))

        # Build the user prompt injecting the condensed profile and the RAG course context
        prompt = (
            f"Profile:\n"
            f"  Name: {name}\n"
            f"  Degree: {profile.get('degree')} from {profile.get('college')}, CGPA: {profile.get('cgpa')}\n"
            f"  Skills: {', '.join(profile.get('skills', [])[:25])}\n"
            f"  Leadership: {leadership_str}\n"
            f"  Projects: {projects_str}\n"
            f"  Internships: {', '.join(profile.get('internships', []))}\n\n"
            f"Target companies: {companies_str}\n\n"
            f"Available courses (RAG — recommend these where relevant):\n{course_ctx}\n\n"
            f"Generate the {timeline} roadmap as JSON."
        )

        # Call the LLM in JSON mode
        raw = self._call_llm(system, prompt, json_mode=True)
        try:
            return json.loads(raw)
        except Exception:
            return {
                "phases": [{"timeframe": "Phase 1", "title": "Data Unavailable", "tasks": ["Please try again."]}],
                "final_project": "N/A"
            }

    # ═══════════════════════════════════════════════════════════════════════════
    # Agent 4: Career Coach — Conversational Career Advisor
    # ═══════════════════════════════════════════════════════════════════════════
    def chat_coach(
        self, history: list, user_message: str, profile: dict, target_companies: list, target_roles: list = None
    ) -> str:
        """
        Always-on conversational coach with full profile and company/role context.
        Adapts its style based on which companies and roles the user is targeting.
        """
        # Format contextual variables
        companies_str = ", ".join(target_companies) if target_companies else "top MNCs"
        # Format roles
        roles_str = ", ".join(target_roles) if target_roles else "a General Role"
        # Extract candidate name
        name = profile.get("name", "you")
        # Flatten leadership array
        leadership_str = ", ".join(profile.get("leadership", []))

        # System prompt implementing dynamic persona-switching based on target industries
        system = (
            f"You are 'Career Coach', a sharp and encouraging personal career advisor for {name}. "
            f"You know their complete profile and they are targeting {roles_str} at {companies_str}. "
            f"Adapt your advice style to the role and companies:\n"
            f"  • Consulting (Bain, McKinsey, BCG, PwC, EY, Deloitte, KPMG, Accenture): "
            f"Case frameworks (MECE, Issue Trees), guesstimates, behavioral STAR stories.\n"
            f"  • Analytics (ZS, KPMG Analytics): SQL queries, Excel modelling, business analytics.\n"
            f"  • Product (Zomato, Amazon, Flipkart, Swiggy): Product metrics, root-cause analysis, "
            f"user stories, GTM strategy.\n"
            f"  • Finance (Goldman Sachs, JP Morgan, Mastercard, Amex): Markets, financial modelling, "
            f"valuation, investment thesis.\n"
            f"Reference their actual achievements when relevant (e.g. their leadership as {leadership_str or 'a student leader'}, "
            f"specific projects). Be concise, structured using markdown, and genuinely helpful."
        )

        # Reconstruct the last 8 messages of chat history into a string to pass back to the LLM
        history_str = ""
        # Loop through the tail of the conversation history list
        for msg in history[-8:]:
            # Convert internal roles to human-readable names
            role = "Candidate" if msg["role"] == "user" else "Career Coach"
            # Append to the rolling string
            history_str += f"{role}: {msg['content']}\n"

        # Flatten projects for the context block
        projects_str = ", ".join(
            p.get("name", "") if isinstance(p, dict) else str(p)
            for p in profile.get("projects", [])
        )

        # Assemble the massive contextual "Memory Block" that grounds the LLM in who it is talking to
        profile_ctx = (
            f"Candidate: {name} | {profile.get('degree','')} from {profile.get('college','')} "
            f"| CGPA: {profile.get('cgpa','N/A')}\n"
            f"Skills: {', '.join(profile.get('skills', [])[:25])}\n"
            f"Leadership: {leadership_str}\n"
            f"Projects: {projects_str}\n"
            f"Internships: {', '.join(profile.get('internships', []))}\n"
            f"Target Roles: {roles_str}\n"
            f"Target companies: {companies_str}"
        )

        # Finalize the user prompt: Context + History + New Question
        prompt = (
            f"{profile_ctx}\n\n"
            f"Conversation so far:\n{history_str}\n"
            f"Candidate: {user_message}\n"
            f"Career Coach:"
        )

        # Call the LLM in standard conversational text mode (json_mode=False)
        return self._call_llm(system, prompt, json_mode=False)
