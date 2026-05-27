"""
Scheduler service — runs agents on cron schedules using APScheduler.
"""
import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)


class SchedulerService:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._jobs: dict = {}

    async def start(self):
        self.scheduler.start()
        # Load existing scheduled agents from DB
        await self._load_scheduled_agents()
        logger.info("✅ Scheduler started")

    async def stop(self):
        self.scheduler.shutdown(wait=False)

    async def _load_scheduled_agents(self):
        try:
            from app.core.database import AsyncSessionLocal
            from app.models.agent import Agent
            from sqlalchemy import select

            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(Agent).where(Agent.schedule_enabled == True, Agent.is_active == True)
                )
                agents = result.scalars().all()

            for agent in agents:
                if agent.schedule_cron:
                    await self.schedule_agent(agent.id, agent.schedule_cron, agent.schedule_task or "Run scheduled task")
        except Exception as e:
            logger.error(f"Error loading scheduled agents: {e}")

    async def schedule_agent(self, agent_id: str, cron_expr: str, task: str):
        """Add or replace a scheduled job for an agent."""
        job_id = f"agent_{agent_id}"
        if job_id in self._jobs:
            self._jobs[job_id].remove()

        try:
            parts = cron_expr.strip().split()
            if len(parts) == 5:
                minute, hour, day, month, day_of_week = parts
            else:
                logger.warning(f"Invalid cron: {cron_expr}")
                return

            trigger = CronTrigger(
                minute=minute, hour=hour,
                day=day, month=month, day_of_week=day_of_week
            )
            job = self.scheduler.add_job(
                self._run_scheduled_agent,
                trigger=trigger,
                args=[agent_id, task],
                id=job_id,
                replace_existing=True,
            )
            self._jobs[job_id] = job
            logger.info(f"Scheduled agent {agent_id} with cron: {cron_expr}")
        except Exception as e:
            logger.error(f"Failed to schedule agent {agent_id}: {e}")

    async def remove_schedule(self, agent_id: str):
        job_id = f"agent_{agent_id}"
        if job_id in self._jobs:
            try:
                self._jobs[job_id].remove()
                del self._jobs[job_id]
            except Exception:
                pass

    async def _run_scheduled_agent(self, agent_id: str, task: str):
        """Execute a scheduled agent run."""
        logger.info(f"Running scheduled agent {agent_id}")
        try:
            from app.core.database import AsyncSessionLocal
            from app.models.agent import Agent
            from app.models.execution import Execution
            from app.agents.runtime import run_agent
            from sqlalchemy import select

            async with AsyncSessionLocal() as db:
                result = await db.execute(select(Agent).where(Agent.id == agent_id))
                agent = result.scalar_one_or_none()
                if not agent or not agent.is_active:
                    return

                agent_dict = {
                    "id": agent.id, "name": agent.name, "role": agent.role,
                    "system_prompt": agent.system_prompt, "model": agent.model,
                    "tools": agent.tools or [], "memory_enabled": agent.memory_enabled,
                    "memory_store": agent.memory_store or {}, "temperature": agent.temperature,
                    "max_tokens_per_run": agent.max_tokens_per_run, "max_iterations": agent.max_iterations,
                }

                run_result = await run_agent(agent_config=agent_dict, user_message=task)

                execution = Execution(
                    agent_id=agent_id,
                    status="completed" if run_result["success"] else "failed",
                    trigger="schedule",
                    trigger_source="scheduler",
                    input_data={"task": task},
                    output_data={"response": run_result["response"]},
                    logs=run_result["logs"],
                    total_tokens=run_result["tokens"]["total"],
                    estimated_cost_usd=run_result["cost_usd"],
                    started_at=datetime.utcnow(),
                    completed_at=datetime.utcnow(),
                )
                db.add(execution)
                agent.total_runs = (agent.total_runs or 0) + 1
                await db.commit()

                from app.core.ws_manager import ws_manager
                await ws_manager.broadcast("scheduled_run_completed", {
                    "agent_id": agent_id,
                    "agent_name": agent.name,
                    "response": run_result["response"][:200],
                })
        except Exception as e:
            logger.exception(f"Scheduled agent run failed: {e}")


scheduler_service = SchedulerService()
