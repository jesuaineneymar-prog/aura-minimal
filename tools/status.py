class SystemTool:
    def __init__(self, data_dir="data", llm=None, memory=None, agent=None):
        self.data_dir = data_dir
        self.llm = llm
        self.memory = memory
        self.agent = agent

    def run(self, action, params):
        m = getattr(self, f"do_{action}", None)
        if m:
            try:
                return m(params)
            except Exception as e:
                return f"Erro no sistema: {e}"
        return f"Ação '{action}' não disponível."

    def do_estado(self, p):
        from config.settings import IG_USERNAME, FB_EMAIL, AUTONOMY_MODE
        r = "🤖 Estado da Aura:\n\n"
        r += f"  🧠 Agente: {'Ativo' if self.agent else 'Não inicializado'}\n"
        r += f"  📱 Instagram: {'Configurado' if IG_USERNAME else 'Não configurado'}\n"
        r += f"  📘 Facebook: {'Configurado' if FB_EMAIL else 'Não configurado'}\n"
        r += f"  🤖 Autonomia: {AUTONOMY_MODE}\n"
        if self.memory:
            sec = self.memory.get_security()
            ks = sec.get("kill_switches", {})
            ativos = [k for k, v in ks.items() if v.get("active")]
            r += f"  🛑 Kill switches ativos: {', '.join(ativos) if ativos else 'Nenhum'}\n"
            scheduled = self.memory.get_scheduled_posts()
            r += f"  📅 Agendamentos: {len(scheduled)}\n"
            leads = self.memory.get_leads()
            r += f"  🎯 Leads: {len(leads)}\n"
        return r

    def do_saude(self, p):
        import os
        r = "🏥 Saúde do Sistema:\n\n"
        checks = []
        from config.settings import NVIDIA_API_KEY
        checks.append(("NVIDIA API", "✅" if NVIDIA_API_KEY else "❌"))
        from config.settings import IG_USERNAME
        checks.append(("Instagram", "✅" if IG_USERNAME else "❌"))
        checks.append(("IG Sessão", "✅" if os.path.exists("data/ig_session.json") else "⚠️"))
        from config.settings import FB_EMAIL
        checks.append(("Facebook", "✅" if FB_EMAIL else "❌"))
        checks.append(("Memória", "✅" if self.memory else "❌"))
        checks.append(("Agendador", "✅" if self.agent and hasattr(self.agent, 'tools') and 'agendador' in self.agent.tools else "⚠️"))
        for name, status in checks:
            r += f"  {status} {name}\n"
        return r

    def do_logs(self, p):
        limit = p.get("limit", 15)
        if not self.memory:
            return "Memória não disponível."
        logs = self.memory.get_audit_log(limit)
        if not logs:
            return "📋 Sem registos."
        r = f"📋 Últimos {limit} registos:\n\n"
        for l in logs:
            r += f"  [{l.get('timestamp','?')[:16]}] {l.get('action','?')} - {str(l.get('result',''))[:50]}\n"
        return r

    def do_atualizar_memoria(self, p):
        seccao = p.get("seccao", "")
        dados = p.get("dados", {})
        if not self.memory or not seccao:
            return """Especifica a seccão e os dados a atualizar.
Seccões: voice_tone, target_audience, services, products, pricing, forbidden"""
        if isinstance(dados, str):
            try:
                dados = __import__('json').loads(dados)
            except:
                dados = {"nota": dados}
        self.memory.update_brand_memory(dados)
        return f"✅ Memória da marca atualizada na seccão '{seccao}'."

    def do_configuracao(self, p):
        from config.settings import NVIDIA_MODEL, AGENT_TEMPERATURE, MAX_TOOL_ITERATIONS, TIMEZONE, AUTONOMY_MODE, DAILY_LIMITS
        r = "⚙️ Configuração da Aura:\n\n"
        r += f"  🤖 Modelo: {NVIDIA_MODEL}\n"
        r += f"  🌡️ Temperatura: {AGENT_TEMPERATURE}\n"
        r += f"  🔄 Máx iterações: {MAX_TOOL_ITERATIONS}\n"
        r += f"  🕐 Fuso: {TIMEZONE}\n"
        r += f"  🤖 Autonomia: {AUTONOMY_MODE}\n"
        r += "  📏 Limites diários:\n"
        for k, v in DAILY_LIMITS.items():
            r += f"     {k}: {v}\n"
        return r

    def do_sobre_aura(self, p):
        return """🤖 Sobre a Aura v3:

A Aura é um agente inteligente para gestão de redes sociais.
Arquitetura: Hermes (think → act → respond)
LLM: NVIDIA (meta/llama-3.1-8b-instruct)
Plataformas: Instagram + Facebook
Interface: Telegram (linguagem natural)
Funcionalidades: Conteúdo, Agendamento, Inbox, Leads, Analytics, Growth, Autonomia, Segurança"""

    def do_info_mwangobrain(self, p):
        from config.knowledge import MWANGOBRAIN_KNOWLEDGE, DEFAULT_BRAND_MEMORY
        return f"""🏢 Mwangobrain

{MWANGOBRAIN_KNOWLEDGE}

Tom de voz: {DEFAULT_BRAND_MEMORY.get('voice_tone', '?')}
Público-alvo: {DEFAULT_BRAND_MEMORY.get('target_audience', '?')}"""
