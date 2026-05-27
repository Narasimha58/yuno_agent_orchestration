"""
Pre-built workflow templates.
Templates are stored as static definitions; users can instantiate them.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.workflow import Workflow

router = APIRouter()

TEMPLATES = [
    {
        "id": "template_research_writer",
        "name": "Research & Write",
        "description": "A Researcher agent gathers information, then a Writer agent produces a polished article.",
        "category": "content",
        "icon": "📝",
        "nodes": [
            {
                "id": "node_researcher",
                "agent_id": "__RESEARCHER__",
                "label": "Researcher",
                "task": "Research the topic thoroughly. Gather key facts, statistics, and insights.",
                "position": {"x": 100, "y": 200},
                "node_type": "agent",
            },
            {
                "id": "node_writer",
                "agent_id": "__WRITER__",
                "label": "Writer",
                "task": "Using the research provided, write a clear, engaging 500-word article.",
                "position": {"x": 500, "y": 200},
                "node_type": "agent",
            },
        ],
        "edges": [
            {
                "id": "edge_1",
                "source": "node_researcher",
                "target": "node_writer",
                "label": "Research → Write",
                "condition": "",
            }
        ],
        "suggested_agents": {
            "__RESEARCHER__": {
                "name": "Researcher",
                "role": "Research Specialist",
                "system_prompt": "You are an expert researcher. When given a topic, you provide comprehensive, accurate, well-structured research notes covering key facts, context, and important details.",
                "model": "llama3-70b-8192",
                "tools": ["web_search"],
                "avatar_emoji": "🔬",
                "color": "#0ea5e9",
            },
            "__WRITER__": {
                "name": "Writer",
                "role": "Content Writer",
                "system_prompt": "You are a professional content writer. Given research notes, you write compelling, clear, well-structured articles that are engaging and informative.",
                "model": "llama3-70b-8192",
                "tools": [],
                "avatar_emoji": "✍️",
                "color": "#8b5cf6",
            },
        },
    },
    {
        "id": "template_code_review",
        "name": "Code Review Pipeline",
        "description": "A Coder agent writes code, a Reviewer checks it for bugs, a Fixer patches the issues.",
        "category": "engineering",
        "icon": "🔧",
        "nodes": [
            {
                "id": "node_coder",
                "agent_id": "__CODER__",
                "label": "Coder",
                "task": "Write clean, working code for the given requirement.",
                "position": {"x": 100, "y": 200},
                "node_type": "agent",
            },
            {
                "id": "node_reviewer",
                "agent_id": "__REVIEWER__",
                "label": "Reviewer",
                "task": "Review the code for bugs, security issues, and code quality. List findings clearly.",
                "position": {"x": 450, "y": 200},
                "node_type": "agent",
            },
            {
                "id": "node_fixer",
                "agent_id": "__FIXER__",
                "label": "Fixer",
                "task": "Address all review findings and produce the final improved code.",
                "position": {"x": 800, "y": 200},
                "node_type": "agent",
            },
        ],
        "edges": [
            {
                "id": "edge_1",
                "source": "node_coder",
                "target": "node_reviewer",
                "label": "Code → Review",
                "condition": "",
            },
            {
                "id": "edge_2",
                "source": "node_reviewer",
                "target": "node_fixer",
                "label": "Review → Fix",
                "condition": "",
            },
        ],
        "suggested_agents": {
            "__CODER__": {
                "name": "Coder",
                "role": "Software Developer",
                "system_prompt": "You are an expert software developer. Write clean, efficient, well-commented code.",
                "model": "llama3-70b-8192",
                "tools": ["calculator"],
                "avatar_emoji": "💻",
                "color": "#10b981",
            },
            "__REVIEWER__": {
                "name": "Reviewer",
                "role": "Code Reviewer",
                "system_prompt": "You are a senior code reviewer. Identify bugs, security vulnerabilities, and code quality issues. Be specific and actionable.",
                "model": "llama3-70b-8192",
                "tools": [],
                "avatar_emoji": "🔍",
                "color": "#f59e0b",
            },
            "__FIXER__": {
                "name": "Fixer",
                "role": "Bug Fix Specialist",
                "system_prompt": "You are a bug fix specialist. Given code and review comments, produce the corrected, improved final version.",
                "model": "llama3-70b-8192",
                "tools": [],
                "avatar_emoji": "🛠️",
                "color": "#ef4444",
            },
        },
    },
    {
        "id": "template_customer_support",
        "name": "Customer Support Triage",
        "description": "Triage agent classifies the issue, Specialist agent resolves it, Summarizer closes the ticket.",
        "category": "support",
        "icon": "🎧",
        "nodes": [
            {
                "id": "node_triage",
                "agent_id": "__TRIAGE__",
                "label": "Triage",
                "task": "Classify this customer issue by category (billing/technical/general) and urgency (high/medium/low).",
                "position": {"x": 100, "y": 200},
                "node_type": "agent",
            },
            {
                "id": "node_specialist",
                "agent_id": "__SPECIALIST__",
                "label": "Specialist",
                "task": "Based on the triage, provide a detailed resolution for the customer's issue.",
                "position": {"x": 450, "y": 200},
                "node_type": "agent",
            },
            {
                "id": "node_summarizer",
                "agent_id": "__SUMMARIZER__",
                "label": "Summarizer",
                "task": "Create a concise, friendly summary of the resolution to send to the customer.",
                "position": {"x": 800, "y": 200},
                "node_type": "agent",
            },
        ],
        "edges": [
            {"id": "e1", "source": "node_triage", "target": "node_specialist", "label": "", "condition": ""},
            {"id": "e2", "source": "node_specialist", "target": "node_summarizer", "label": "", "condition": ""},
        ],
        "suggested_agents": {
            "__TRIAGE__": {
                "name": "Triage Agent",
                "role": "Support Triage",
                "system_prompt": "You triage customer support tickets. Classify by type and urgency. Be concise.",
                "model": "llama3-8b-8192",
                "tools": [],
                "avatar_emoji": "🎯",
                "color": "#6366f1",
            },
            "__SPECIALIST__": {
                "name": "Support Specialist",
                "role": "Issue Resolver",
                "system_prompt": "You are a knowledgeable support specialist. Provide clear, accurate, helpful resolutions.",
                "model": "llama3-70b-8192",
                "tools": ["web_search"],
                "avatar_emoji": "🧑‍💼",
                "color": "#0ea5e9",
            },
            "__SUMMARIZER__": {
                "name": "Summarizer",
                "role": "Communication Writer",
                "system_prompt": "You write warm, clear customer-facing summaries. Keep it brief and friendly.",
                "model": "llama3-8b-8192",
                "tools": [],
                "avatar_emoji": "📋",
                "color": "#14b8a6",
            },
        },
    },
]


@router.get("", response_model=list)
async def list_templates():
    return TEMPLATES


@router.get("/{template_id}", response_model=dict)
async def get_template(template_id: str):
    for t in TEMPLATES:
        if t["id"] == template_id:
            return t
    raise HTTPException(status_code=404, detail="Template not found")


@router.post("/{template_id}/instantiate", response_model=dict)
async def instantiate_template(template_id: str, db: AsyncSession = Depends(get_db)):
    """Create a workflow from a template (with placeholder agent IDs)."""
    template = None
    for t in TEMPLATES:
        if t["id"] == template_id:
            template = t
            break
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    wf = Workflow(
        name=f"{template['name']} (from template)",
        description=template["description"],
        nodes=template["nodes"],
        edges=template["edges"],
        trigger="manual",
        is_template=False,
        template_name=template["name"],
    )
    db.add(wf)
    await db.commit()
    await db.refresh(wf)

    return {
        "workflow_id": wf.id,
        "workflow": {
            "id": wf.id,
            "name": wf.name,
            "nodes": wf.nodes,
            "edges": wf.edges,
        },
        "suggested_agents": template.get("suggested_agents", {}),
        "message": "Workflow created from template. Assign real agent IDs to each node.",
    }
