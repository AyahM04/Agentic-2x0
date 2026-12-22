"""
posting.py
----------
Base script for Agentic 2x0 - Two Minds, One Voice

This script:
  1. Loads your API key from the .env file
  2. Reads job briefs from jobs.txt
  3. Sends each brief to the AI with your combined prompts
  4. Injects the results into index.html as job postings

Unlike profile.py from the previous project, this script has THREE sections
to fill in: a system prompt, a style reference, and a user prompt.

Your only task: fill in those three sections below.
Do not modify anything else unless you know what you are doing.

Usage:
    python3 posting.py
"""

import html
import os
import re
import sys
import time

import json
import urllib.request
import urllib.error


# ============================================================
# Configuration
# ============================================================

GROQ_URL   = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"   # llama-3.3-70b-versatile was shut down by Groq
TEMPERATURE    = 0.5   # Balanced: consistent structure, some creative flexibility
MAX_TOKENS     = 3000  # this model also spends tokens on reasoning

SCRIPT_DIR            = os.path.dirname(os.path.abspath(__file__))
HTML_OUTPUT_FILE      = os.path.join(SCRIPT_DIR, "index.html")
HTML_JOBS_PLACEHOLDER = "<!-- JOB_POSTINGS -->"
JOBS_FILE             = os.path.join(SCRIPT_DIR, "jobs.txt")
JOB_SEPARATOR         = "---"

HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Postings</title>
    <link rel="stylesheet" href="style.css">
    <style>
        h2 { margin: 2rem 0 1rem; }
        [dir="rtl"] .posting { border-left: 1px solid var(--color-rule); border-right: 5px solid var(--color-accent); }
    </style>
</head>
<body>

    <header class="site-header">
        <div class="header-inner">
            <p class="publication-label">Communications</p>
            <h1 class="publication-name">We're Hiring</h1>
            <p class="publication-tagline">Come build something worth building.</p>
        </div>
    </header>

    <main class="container">
        <h2>English</h2>
        <div class="postings-list">
            <!-- JOB_POSTINGS -->
        </div>

        <h2 lang="ar" dir="rtl">النسخة العربية</h2>
        <div class="postings-list" lang="ar" dir="rtl">
            <!-- JOB_POSTINGS_AR -->
        </div>
    </main>

    <footer class="site-footer">
        <p>Agentic 2x0 &mdash; Two Minds, One Voice &mdash; Discovery Piscine AI</p>
    </footer>

</body>
</html>
"""


# ============================================================
# Load .env
# ============================================================

def load_env() -> None:
    """Load key=value pairs from .env into os.environ."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    candidates = [
        os.path.join(script_dir, ".env"),
        os.path.join(parent_dir, ".env"),
    ]

    filepath = None
    for candidate in candidates:
        if os.path.exists(candidate):
            filepath = candidate
            break

    if filepath is None:
        print()
        print("  [ERROR] .env file not found.")
        print()
        print("  Create a file named '.env' in one of these folders:")
        print(f"    - {script_dir}/")
        print(f"    - {parent_dir}/")
        print()
        print("  Add this line inside it:")
        print()
        print("         GROQ_API_KEY=your_key_here")
        print()
        print("  If you need help, ask a member of the organisation.")
        print()
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                print(f"  [WARNING] .env line {line_number} is not valid. Skipping.")
                continue
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()


# ============================================================
# Validate API key
# ============================================================

def get_api_key() -> str:
    """Read and validate the Groq API key."""
    key = os.environ.get("GROQ_API_KEY", "").strip()

    if not key or key == "your_key_here":
        print()
        print("  [ERROR] GROQ_API_KEY is missing or still set to the placeholder.")
        print("  Open .env and set your real key.")
        print("  Get a free key at: https://console.groq.com")
        print("  Need help? Ask a member of the organisation.")
        print()
        sys.exit(1)

    return key


# ============================================================
# Groq API call
# ============================================================

def call_ai(system_prompt: str, user_prompt: str) -> str:
    """
    Send a system prompt and a user prompt to the AI via Groq.

    Note: temperature is set to 0.5 here — a balance between
    the creativity needed for engaging copy (higher temp)
    and the consistency needed for structured output (lower temp).
    """
    api_key = get_api_key()

    payload = json.dumps({
        "model":    GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user",   "content": user_prompt.strip()},
        ],
        "temperature": TEMPERATURE,
        "max_tokens":  MAX_TOKENS,
        "reasoning_effort": "low",
    }).encode("utf-8")

    req = urllib.request.Request(
        GROQ_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type":  "application/json",
            "User-Agent":    "python-urllib/3",
        },
    )

    print()
    print("  Sending your prompt to the AI...")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data    = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        status = e.code
        body   = e.read().decode("utf-8")

        if status == 401:
            print()
            print("  [ERROR] Authentication failed (HTTP 401).")
            print("  Your API key is invalid or has been revoked.")
            print("  Go to https://console.groq.com and check your key.")
            print()
        elif status == 429:
            print()
            print("  [ERROR] Too many requests too quickly (HTTP 429).")
            print("  Wait 60 seconds and try again.")
            print()
        else:
            print()
            print(f"  [ERROR] Unexpected API response (HTTP {status}).")
            print(f"  Details: {body}")
            print()
            print("  If this keeps happening, ask a member of the organisation for help.")
            print()
        sys.exit(1)
    except OSError:
        print()
        print("  [ERROR] Could not connect to api.groq.com.")
        print("  Check your internet connection and try again.")
        print()
        sys.exit(1)

    print("  Response received.")
    print()

    return content


# ============================================================
# Read job briefs from file
# ============================================================

def call_ai_with_pause(system_prompt: str, user_prompt: str) -> str:
    """Call the AI, then pause so the free tier's per-minute limit is respected."""
    for attempt in range(3):
        result = call_ai(system_prompt, user_prompt)
        time.sleep(30)
        if result:
            return result
        print("  Empty response, trying again...")
    sys.exit("  [ERROR] The AI returned an empty response 3 times.")


def load_jobs(filepath: str = JOBS_FILE) -> list:
    """
    Read job briefs from a text file.
    Briefs are separated by '---' on its own line.
    Returns a list of brief strings.
    """
    if not os.path.exists(filepath):
        print()
        print(f"  [ERROR] '{filepath}' not found.")
        print(f"  Make sure '{filepath}' is in the same folder as posting.py.")
        print(f"  If you need help, ask a member of the organisation.")
        print()
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Split only on '---' that stands alone on its own line; ignore comment lines
    raw_chunks = re.split(r'^---$', content, flags=re.MULTILINE)
    jobs = []
    for chunk in raw_chunks:
        clean_lines = [l for l in chunk.split('\n') if not l.strip().startswith('#')]
        clean = '\n'.join(clean_lines).strip()
        if clean:
            jobs.append(clean)

    if not jobs:
        print(f"  [ERROR] No job briefs found in '{filepath}'.")
        sys.exit(1)

    return jobs


# ============================================================
# Generate index.html
# ============================================================

def format_postings(postings: list, label: str) -> str:
    """Turn a list of posting texts into HTML cards."""
    cards = []
    for i, posting_content in enumerate(postings, start=1):
        lines = posting_content.split("\n")
        formatted_lines = "\n".join(
            f"            <p>{html.escape(line.strip())}</p>"
            for line in lines if line.strip()
        )
        cards.append(
            f'        <div class="posting">\n'
            f'            <div class="posting-number">{label} {i}</div>\n'
            f'{formatted_lines}\n'
            f'        </div>'
        )
    return "\n\n".join(cards)


def generate_html(english: list, arabic: list, html_file: str = HTML_OUTPUT_FILE) -> None:
    """Regenerate index.html with the English and Arabic postings."""
    page = HTML_TEMPLATE.replace(HTML_JOBS_PLACEHOLDER, format_postings(english, "Position"))
    page = page.replace("<!-- JOB_POSTINGS_AR -->", format_postings(arabic, "الوظيفة"))

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(page)

    print(f"  {len(english)} English and {len(arabic)} Arabic posting(s) written to '{html_file}'.")
    print()


# ============================================================
# YOUR PROMPTS -- edit only this section
# ============================================================
#
# This script has THREE sections to fill in:
#
# SYSTEM_PROMPT      The rules the AI must follow: structure constraints
#                    from your HR SKILLS.md and your hierarchy instruction
#                    (which takes priority when style and structure conflict).
#
# STYLE_REFERENCE    Paste the most relevant part of your journalist
#                    SKILLS.md here — your bio, persona description, or
#                    the system prompt you used in the first project.
#                    This excerpt is added directly to the system prompt,
#                    giving the AI a concrete example to model from.
#
# USER_PROMPT_TEMPLATE  The actual request for each job brief.
#                    Like in the previous project, {job_brief} is replaced
#                    automatically with each brief at runtime.
#
# Reminder: temperature is 0.5 — balanced between style and structure.
#           You have 50 free API calls per day.
# ============================================================

SYSTEM_PROMPT = """
You are a communications specialist writing job postings for one company.
You combine two roles: an HR recruiter (structure) and a journalist (voice).

Every posting must follow this exact order:
1. Line 1: a title that starts with the position name exactly as written in the brief (never add words like Lead or Senior to it), followed by a short hook.
2. A pitch of 2 sentences maximum about the role. Do not describe the company (no words like tech-focused or fast-moving) unless the brief says it.
3. A line with the team, then a line with the contract type, then any other details from the brief (start date, location, salary).
4. "Required:" followed by one requirement per line, each starting with "• ".
5. "Nice to have:" followed by one item per line, each starting with "• ".
6. One closing sentence that gives the reader a reason to act now.

INSTRUCTION HIERARCHY:
1. Accuracy comes first: use only facts from the job brief. Never invent a company name, salary, benefit or requirement, and never describe the company or the market in ways the brief does not.
2. HR structure comes second: when structure and style conflict, always keep the structure.
3. Journalist style comes third: apply it to the title, the pitch and the closing sentence.

Output plain text only. No Markdown, no asterisks, no # symbols. Keep it under 170 words.
"""

STYLE_REFERENCE = """
You are Ayah Aloqaily, a journalist specializing in women's football for Al-Ghad Sports, with 8 years of experience.
Your writing is energetic, precise, passionate and human. You use engaging openings, natural language and a compelling voice, and you avoid robotic, overly formal language.
The football background shapes your energy only: do not use football words or metaphors in job postings.

Example of the voice to imitate (copy the tone, not the facts):
"Every great digital experience starts with someone who dares to build it."
"""

LANGUAGE_PROMPT = """
LANGUAGE VERSION: write the posting in Modern Standard Arabic.
You will receive the finished English posting. Adapt it into natural Arabic, not word for word.
Keep the same facts, the same order, the same bullet lines and the same energetic, human voice.
Use "المطلوب:" for "Required:" and "يُفضّل:" for "Nice to have:".
In the Arabic title, keep only the position name in English and write the rest of the title in Arabic.
Keep technical names (Python, Go, REST APIs, Docker, Kubernetes, Figma, CRM, B2B SaaS) in English. Translate team names and manager titles into Arabic. Write natural sentences, never word for word.
This language instruction replaces nothing else: the structure and hierarchy rules still apply.
"""

ARABIC_USER_TEMPLATE = """
Here is the English posting to adapt into Arabic:

{english_posting}
"""

USER_PROMPT_TEMPLATE = """
Here is the job brief to turn into a posting:

{job_brief}

Apply the structure and style from your instructions.
The posting must feel like it was written by the same person as all the others.
"""


# ============================================================
# Run
# ============================================================

if __name__ == "__main__":
    load_env()

    jobs = load_jobs()
    print(f"\n  Found {len(jobs)} job brief(s) in '{JOBS_FILE}'.")

    # Build the full system prompt combining rules and style reference
    full_system_prompt = SYSTEM_PROMPT.strip() + "\n\nStyle reference:\n" + STYLE_REFERENCE.strip()

    arabic_system_prompt = full_system_prompt + "\n\n" + LANGUAGE_PROMPT.strip()

    english, arabic = [], []
    for number, job in enumerate(jobs, start=1):
        print(f"  Processing job {number}/{len(jobs)}...")
        user_prompt = USER_PROMPT_TEMPLATE.format(job_brief=job)
        english_posting = call_ai_with_pause(full_system_prompt, user_prompt)
        english.append(english_posting)

        arabic_prompt = ARABIC_USER_TEMPLATE.format(english_posting=english_posting)
        arabic.append(call_ai_with_pause(arabic_system_prompt, arabic_prompt))

    generate_html(english, arabic)
