# -*- coding: utf-8 -*-
import os, sys, logging
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
logger = logging.getLogger("aura")

from config.settings import TELEGRAM_BOT_TOKEN, NVIDIA_API_KEY, DATA_DIR

if not TELEGRAM_BOT_TOKEN:
    logger.error("TELEGRAM_BOT_TOKEN nao definido.")
    sys.exit(1)
if not NVIDIA_API_KEY:
    logger.error("NVIDIA_API_KEY nao definido.")
    sys.exit(1)

os.makedirs(DATA_DIR, exist_ok=True)

from agent.core import AuraAgent
from agent.memory import AgentMemory
from tools.content import ContentTool
from tools.scheduler import SchedulerTool
from tools.inbox import InboxTool
from tools.leads import LeadsTool
from tools.analytics import AnalyticsTool
from tools.growth import GrowthTool
from tools.autonomy import AutonomyTool
from tools.security import SecurityTool
from tools.status import SystemTool
from telegram_bot.bot import AuraTelegramBot

memory = AgentMemory()
agent = AuraAgent()

tools_list = [
    ("conteudo", ContentTool(memory=memory, llm=agent.llm)),
    ("agendador", SchedulerTool(memory=memory)),
    ("inbox", InboxTool(memory=memory)),
    ("leads", LeadsTool(memory=memory)),
    ("analytics", AnalyticsTool(memory=memory)),
    ("growth", GrowthTool(memory=memory, llm=agent.llm)),
    ("autonomia", AutonomyTool(memory=memory)),
    ("seguranca", SecurityTool(memory=memory)),
    ("sistema", SystemTool(memory=memory, agent=agent)),
]
for name, tool in tools_list:
    agent.register_tool(name, tool)
logger.info("Aura v3 iniciada com %d ferramentas", len(tools_list))

bot = AuraTelegramBot(agent=agent)
try:
    bot.run()
except KeyboardInterrupt:
    logger.info("Encerrado.")
except Exception as e:
    logger.exception("Erro fatal: %s", e)
    sys.exit(1)
