# agent/agent.py
import os
from typing import List
from langchain.prompts import ChatPromptTemplate
from langchain.schema.output_parser import StrOutputParser
from langchain_groq import ChatGroq

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY missing. Add it to .env or env vars.")

_llm = ChatGroq(model_name=GROQ_MODEL, groq_api_key=GROQ_API_KEY, temperature=0)

# --- Quick (issue-only) chain
_quick_prompt = ChatPromptTemplate.from_template(
    """You are a senior API support engineer.
User reported issue:
{issue}

Give a brief, practical reply:
- likely cause (1-2 bullets)
- immediate next steps (1-3 bullets)
Keep it concise."""
)
_quick_chain = _quick_prompt | _llm | StrOutputParser()

# --- Detailed (issue + logs) chain
_detailed_prompt = ChatPromptTemplate.from_template(
    """You are a senior API support engineer.
Issue:
{issue}

Relevant logs (may be noisy):
{logs}

Task:
1) Identify most likely root cause, citing specific log lines if helpful.
2) Provide precise remediation steps (config/timeout/retry/sample cURL, etc.).
3) Call out missing information (headers, versions, time window) if needed.
Be specific and actionable."""
)
_detailed_chain = _detailed_prompt | _llm | StrOutputParser()

def quick_analyze(issue: str) -> str:
    return _quick_chain.invoke({"issue": issue})

def detailed_analyze(issue: str, logs: List[str]) -> str:
    logs_text = "\n".join(logs) if logs else "(no matching logs)"
    return _detailed_chain.invoke({"issue": issue, "logs": logs_text})
