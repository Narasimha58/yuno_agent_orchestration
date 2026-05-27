"""
Telegram Bot — connects an agent to Telegram so users can chat with it.
The bot looks up the first agent that has "telegram" in its channels list,
then routes all incoming messages through the agent runtime.
"""
import logging
from datetime import datetime
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class TelegramService:
    def __init__(self):
        self.application = None
        self._running = False

    async def start(self):
        if not settings.TELEGRAM_BOT_TOKEN:
            logger.info("No TELEGRAM_BOT_TOKEN — Telegram bot disabled")
            return
        try:
            from telegram import Update
            from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

            from app.core.database import AsyncSessionLocal
            from app.models.agent import Agent
            from app.models.message import Message
            from app.models.execution import Execution
            from app.agents.runtime import run_agent
            from sqlalchemy import select

            app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()

            async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
                await update.message.reply_text(
                    "👋 Hello! I'm your Yuno AI assistant.\n"
                    "Send me any message and I'll respond using the configured AI agent.\n"
                    "Use /agents to see available agents."
                )

            async def agents_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
                async with AsyncSessionLocal() as db:
                    result = await db.execute(
                        select(Agent).where(Agent.is_active == True)
                    )
                    agents = result.scalars().all()
                if not agents:
                    await update.message.reply_text("No active agents configured yet.")
                    return
                lines = ["🤖 *Available Agents:*\n"]
                for a in agents:
                    channels = ", ".join(a.channels or []) or "internal only"
                    lines.append(f"{a.avatar_emoji} *{a.name}* — {a.role}\n  Channels: {channels}")
                await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

            async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
                user_text = update.message.text
                chat_id = str(update.message.chat_id)
                user_name = update.message.from_user.first_name or "User"

                # Find a Telegram-enabled agent
                async with AsyncSessionLocal() as db:
                    result = await db.execute(
                        select(Agent).where(Agent.is_active == True)
                    )
                    all_agents = result.scalars().all()

                # Prefer agents with telegram channel; fall back to first active agent
                telegram_agents = [a for a in all_agents if "telegram" in (a.channels or [])]
                agent = telegram_agents[0] if telegram_agents else (all_agents[0] if all_agents else None)

                if not agent:
                    await update.message.reply_text("⚠️ No active agents available. Please create one in the UI.")
                    return

                # Typing indicator
                await context.bot.send_chat_action(chat_id=chat_id, action="typing")

                agent_dict = {
                    "id": agent.id,
                    "name": agent.name,
                    "role": agent.role,
                    "system_prompt": agent.system_prompt,
                    "model": agent.model,
                    "tools": agent.tools or [],
                    "memory_enabled": agent.memory_enabled,
                    "memory_store": agent.memory_store or {},
                    "temperature": agent.temperature,
                    "max_tokens_per_run": agent.max_tokens_per_run,
                    "max_iterations": agent.max_iterations,
                }

                result_data = await run_agent(
                    agent_config=agent_dict,
                    user_message=user_text,
                )

                response_text = result_data["response"]

                # Persist messages
                async with AsyncSessionLocal() as db:
                    # Create execution
                    execution = Execution(
                        agent_id=agent.id,
                        status="completed" if result_data["success"] else "failed",
                        trigger="channel",
                        trigger_source=f"telegram:{chat_id}",
                        input_data={"message": user_text},
                        output_data={"response": response_text},
                        total_tokens=result_data["tokens"]["total"],
                        prompt_tokens=result_data["tokens"]["prompt"],
                        completion_tokens=result_data["tokens"]["completion"],
                        estimated_cost_usd=result_data["cost_usd"],
                        logs=result_data["logs"],
                        started_at=datetime.utcnow(),
                        completed_at=datetime.utcnow(),
                    )
                    db.add(execution)
                    await db.flush()

                    # User message
                    db.add(Message(
                        execution_id=execution.id,
                        sender_id=chat_id,
                        sender_name=user_name,
                        sender_type="user",
                        recipient_id=agent.id,
                        recipient_name=agent.name,
                        content=user_text,
                        channel="telegram",
                        channel_chat_id=chat_id,
                    ))
                    # Agent response
                    db.add(Message(
                        execution_id=execution.id,
                        sender_id=agent.id,
                        sender_name=agent.name,
                        sender_type="agent",
                        recipient_id=chat_id,
                        recipient_name=user_name,
                        content=response_text,
                        channel="telegram",
                        channel_chat_id=chat_id,
                        extra_data={"tokens": result_data["tokens"], "cost": result_data["cost_usd"]},
                    ))

                    # Update agent stats
                    agent_obj = await db.get(Agent, agent.id)
                    if agent_obj:
                        agent_obj.total_runs = (agent_obj.total_runs or 0) + 1
                        agent_obj.total_tokens_used = (agent_obj.total_tokens_used or 0) + result_data["tokens"]["total"]
                        agent_obj.total_cost_usd = (agent_obj.total_cost_usd or 0.0) + result_data["cost_usd"]
                        if agent_obj.memory_enabled:
                            mem = agent_obj.memory_store or {}
                            mems = mem.get("memories", [])
                            mems.append(f"{user_name}: {user_text[:80]} → {response_text[:80]}")
                            agent_obj.memory_store = {**mem, "memories": mems[-50:]}

                    await db.commit()

                # Reply in Telegram (split long messages)
                if len(response_text) > 4096:
                    for i in range(0, len(response_text), 4096):
                        await update.message.reply_text(response_text[i:i+4096])
                else:
                    await update.message.reply_text(response_text)

            app.add_handler(CommandHandler("start", start_cmd))
            app.add_handler(CommandHandler("agents", agents_cmd))
            app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

            self.application = app
            await app.initialize()
            await app.start()
            await app.updater.start_polling(drop_pending_updates=True)
            self._running = True
            logger.info("✅ Telegram bot polling started")

        except Exception as e:
            logger.error(f"Failed to start Telegram bot: {e}")

    async def stop(self):
        if self.application and self._running:
            try:
                await self.application.updater.stop()
                await self.application.stop()
                await self.application.shutdown()
            except Exception as e:
                logger.error(f"Error stopping Telegram bot: {e}")


telegram_service = TelegramService()
