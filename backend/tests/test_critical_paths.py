"""
Tests for critical paths: agent CRUD, workflow, tools, file parsing, API docs.
"""
import io
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture(scope="session")
async def test_app():
    import os
    os.environ["DATABASE_URL"] = TEST_DB_URL
    os.environ["GROQ_API_KEY"] = "gsk_test"
    from app.main import app
    from app.core.database import init_db
    await init_db()
    return app


@pytest_asyncio.fixture
async def client(test_app):
    async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as c:
        yield c


# ── Health ────────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "groq_configured" in data


@pytest.mark.anyio
async def test_root(client):
    resp = await client.get("/")
    assert resp.status_code == 200
    assert "docs" in resp.json()


# ── Agent CRUD ────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_create_agent(client):
    payload = {
        "name": "Test Agent",
        "role": "Tester",
        "system_prompt": "You are a test agent.",
        "model": "llama3-8b-8192",
        "tools": ["calculator", "get_current_datetime"],
    }
    resp = await client.post("/api/agents", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Test Agent"
    assert "calculator" in data["tools"]
    assert "id" in data


@pytest.mark.anyio
async def test_list_agents(client):
    resp = await client.get("/api/agents")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.anyio
async def test_get_agent_not_found(client):
    resp = await client.get("/api/agents/nonexistent-id")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_update_agent(client):
    resp = await client.post("/api/agents", json={
        "name": "Update Me", "role": "Role", "system_prompt": "Prompt", "model": "llama3-8b-8192",
    })
    agent_id = resp.json()["id"]
    resp = await client.patch(f"/api/agents/{agent_id}", json={"name": "Updated Name"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Name"


@pytest.mark.anyio
async def test_delete_agent(client):
    resp = await client.post("/api/agents", json={
        "name": "Delete Me", "role": "Role", "system_prompt": "Prompt", "model": "llama3-8b-8192",
    })
    agent_id = resp.json()["id"]
    resp = await client.delete(f"/api/agents/{agent_id}")
    assert resp.status_code == 204


@pytest.mark.anyio
async def test_clear_agent_memory(client):
    resp = await client.post("/api/agents", json={
        "name": "Memory Agent", "role": "Role", "system_prompt": "Prompt", "model": "llama3-8b-8192",
    })
    agent_id = resp.json()["id"]
    resp = await client.delete(f"/api/agents/{agent_id}/memory")
    assert resp.status_code == 200
    assert "cleared" in resp.json()["message"]


# ── Workflow CRUD ─────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_create_workflow(client):
    resp = await client.post("/api/workflows", json={
        "name": "Test Workflow", "description": "A test", "nodes": [], "edges": [],
    })
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test Workflow"


@pytest.mark.anyio
async def test_list_workflows(client):
    resp = await client.get("/api/workflows")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.anyio
async def test_workflow_execute_no_nodes(client):
    resp = await client.post("/api/workflows", json={"name": "Empty WF", "nodes": [], "edges": []})
    wf_id = resp.json()["id"]
    resp = await client.post(f"/api/workflows/{wf_id}/execute", json={"input": "test"})
    assert resp.status_code == 400  # no nodes


# ── Templates ─────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_list_templates(client):
    resp = await client.get("/api/templates")
    assert resp.status_code == 200
    templates = resp.json()
    assert len(templates) >= 3


@pytest.mark.anyio
async def test_get_template(client):
    resp = await client.get("/api/templates/template_research_writer")
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Research & Write"
    assert len(data["nodes"]) >= 2


# ── Tools ─────────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_available_tools(client):
    resp = await client.get("/api/agents/tools/available")
    assert resp.status_code == 200
    tools = resp.json()["tools"]
    names = [t["name"] for t in tools]
    assert "calculator" in names
    assert "web_search" in names
    assert "python_repl" in names
    assert "csv_analysis" in names
    assert len(tools) == 8


# ── Executions and Messages ───────────────────────────────────────────────────

@pytest.mark.anyio
async def test_list_executions(client):
    resp = await client.get("/api/executions")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.anyio
async def test_list_messages(client):
    resp = await client.get("/api/messages")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# ── Tool unit tests ───────────────────────────────────────────────────────────

def test_calculator_basic():
    from app.agents.tools import calculator
    assert calculator.invoke({"expression": "2 + 2"}) == "4"


def test_calculator_sqrt():
    from app.agents.tools import calculator
    assert calculator.invoke({"expression": "sqrt(16)"}) == "4.0"


def test_calculator_error():
    from app.agents.tools import calculator
    result = calculator.invoke({"expression": "import os"})
    assert "error" in result.lower()


def test_datetime_tool():
    from app.agents.tools import get_current_datetime
    result = get_current_datetime.invoke({"format": "date"})
    assert len(result) == 10  # YYYY-MM-DD
    assert "-" in result


def test_datetime_full():
    from app.agents.tools import get_current_datetime
    result = get_current_datetime.invoke({"format": "full"})
    assert "UTC" in result


def test_json_tool_format():
    from app.agents.tools import json_tool
    result = json_tool.invoke({"action": "format", "data": '{"key":"value"}'})
    assert '"key"' in result
    assert '"value"' in result


def test_json_tool_validate():
    from app.agents.tools import json_tool
    result = json_tool.invoke({"action": "validate", "data": '[1,2,3]'})
    assert "Valid" in result


def test_json_tool_extract():
    from app.agents.tools import json_tool
    result = json_tool.invoke({"action": "extract", "data": '{"user":{"name":"Alice"}}', "path": "user.name"})
    assert "Alice" in result


def test_text_analysis_wordcount():
    from app.agents.tools import text_analysis
    result = text_analysis.invoke({"action": "wordcount", "text": "hello world foo bar"})
    assert "Words: 4" in result


def test_text_analysis_extract_emails():
    from app.agents.tools import text_analysis
    result = text_analysis.invoke({"action": "extract_emails", "text": "Contact test@example.com or hello@world.org"})
    assert "test@example.com" in result
    assert "2 email" in result


def test_csv_analysis():
    from app.agents.tools import csv_analysis
    csv_data = "name,age,city\nAlice,30,NYC\nBob,25,LA\nCharlotte,35,Chicago"
    result = csv_analysis.invoke({"action": "info", "csv_data": csv_data})
    assert "Rows: 3" in result
    assert "name" in result


def test_csv_filter():
    from app.agents.tools import csv_analysis
    csv_data = "name,city\nAlice,NYC\nBob,LA\nCarol,NYC"
    result = csv_analysis.invoke({"action": "filter", "csv_data": csv_data, "params": "city=NYC"})
    assert "Alice" in result
    assert "Carol" in result


def test_python_repl():
    from app.agents.tools import python_repl
    result = python_repl.invoke({"code": "print(sum(range(10)))"})
    assert result.strip() == "45"


def test_python_repl_math():
    from app.agents.tools import python_repl
    result = python_repl.invoke({"code": "print(round(math.pi, 4))"})
    assert "3.14" in result


# ── File parser unit tests ────────────────────────────────────────────────────

def test_parse_txt():
    from app.agents.file_parser import parse_file
    content = b"Hello world\nThis is a test file."
    result = parse_file("test.txt", content)
    assert "Hello world" in result["text"]
    assert result["type"] == "Text File (.txt)"


def test_parse_csv():
    from app.agents.file_parser import parse_file
    content = b"name,age\nAlice,30\nBob,25"
    result = parse_file("data.csv", content)
    assert "name" in result["text"]
    assert result["type"] == "CSV File"
    assert result["total_rows"] == 2


def test_parse_json():
    from app.agents.file_parser import parse_file
    content = b'{"name": "Alice", "age": 30}'
    result = parse_file("data.json", content)
    assert "Alice" in result["text"]
    assert result["type"] == "JSON File"


def test_parse_image():
    from app.agents.file_parser import parse_file
    from PIL import Image
    img = Image.new("RGB", (100, 100), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    result = parse_file("photo.png", buf.getvalue())
    assert "100x100" in result["text"]
    assert "Image" in result["type"]


def test_build_file_context():
    from app.agents.file_parser import build_file_context
    files = [{"filename": "test.txt", "type": "Text File (.txt)", "text": "Hello world", "truncated": False}]
    ctx = build_file_context(files)
    assert "test.txt" in ctx
    assert "Hello world" in ctx
    assert "ATTACHED FILES" in ctx
