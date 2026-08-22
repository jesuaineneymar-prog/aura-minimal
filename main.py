# -*- coding: utf-8 -*-
"""
Ponto de entrada principal da Aura v3.
Monta o agente, regista todas as ferramentas e inicia o bot Telegram.
"""

import logging
import os
import sys

# Garantir que o diretório do projeto está no path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("aura")

# Importar configurações
from config.settings import (
    TELEGRAM_BOT_TOKEN,
    NVIDIA_API_KEY,
    DATA_DIR,
)

# Importar componentes do agente
from agent.core import AuraAgent
from agent.memory import AgentMemory

# Importar ferramentas
from tools.instagram import InstagramTool
from tools.facebook import FacebookTool
from tools.content import ContentTool
from tools.scheduler import SchedulerTool
from tools.inbox import InboxTool
from tools.leads import LeadsTool
from tools.analytics import AnalyticsTool
from tools.growth import GrowthTool
from tools.autonomy import AutonomyTool
from tools.security import SecurityTool
from tools.status import SystemTool

# Importar bot Telegram
from telegram_bot.bot import AuraTelegramBot


def main():
    # ------------------------------------------------------------------
    # Validação de variáveis de ambiente essenciais
    # ------------------------------------------------------------------
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN não definido. Defina a variável de ambiente e tente novamente.")
        sys.exit(1)

    if not NVIDIA_API_KEY:
        logger.error("NVIDIA_API_KEY não definido. Defina a variável de ambiente e tente novamente.")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Criar diretório de dados
    # ------------------------------------------------------------------
    os.makedirs(DATA_DIR, exist_ok=True)

    # ------------------------------------------------------------------
    # Inicializar memória
    # ------------------------------------------------------------------
    memory = AgentMemory()
    logger.info("Memória do agente inicializada (dir: %s)", DATA_DIR)

    # ------------------------------------------------------------------
    # Inicializar agente
    # ------------------------------------------------------------------
    agent = AuraAgent()
    logger.info("Agente Aura inicializado")

    # ------------------------------------------------------------------
    # Instanciar e registar ferramentas
    # ------------------------------------------------------------------
    tool_instances = [
        ("instagram", InstagramTool(memory=memory)),
        ("facebook", FacebookTool(memory=memory)),
        ("conteudo", ContentTool(memory=memory, llm=agent.llm)),
        ("agendador", SchedulerTool(memory=memory)),
        ("inbox", InboxTool(memory=memory)),
        ("leads", LeadsTool(memory=memory)),
        ("analytics", AnalyticsTool(memory=memory)),
        ("growth", GrowthTool(memory=memory)),
        ("autonomia", AutonomyTool(memory=memory)),
        ("seguranca", SecurityTool(memory=memory)),
        ("sistema", SystemTool(memory=memory, agent=agent)),
    ]

    for name, tool in tool_instances:
        agent.register_tool(name, tool)

    logger.info("Todas as ferramentas registadas (%d)", len(tool_instances))

    # ------------------------------------------------------------------
    # Iniciar bot Telegram
    # ------------------------------------------------------------------
    bot = AuraTelegramBot(agent=agent)
    logger.info("Bot Telegram criado, a iniciar polling...")

    try:
        bot.run()
    except KeyboardInterrupt:
        logger.info("Encerramento solicitado pelo utilizador.")
    except Exception as e:
        logger.exception("Erro fatal durante a execução do bot: %s", e)
        sys.exit(1)
    finally:
        logger.info("Aura v3 encerrada.")


if __name__ == "__main__":
    main()
