class ContentTool:
    def __init__(self, data_dir="data", llm=None, memory=None):
        self.data_dir = data_dir
        self.llm = llm
        self.memory = memory

    def run(self, action, params):
        m = getattr(self, f"do_{action}", None)
        if m:
            try:
                return m(params)
            except Exception as e:
                return f"Erro ao gerar conteúdo: {e}"
        return f"Ação '{action}' não disponível no motor de conteúdo."

    def _brand_context(self):
        if self.memory:
            bm = self.memory.get_brand_memory()
            return f"Marca: {bm.get('agency_name','')}. Tom: {bm.get('voice_tone','')}. Público: {bm.get('target_audience','')}"
        return ""

    def _ask_llm(self, prompt):
        if not self.llm:
            return "Motor LLM não disponível."
        system = f"És um especialista em conteúdo para redes sociais. {self._brand_context()} Responde em PT-PT."
        return self.llm.simple_chat(prompt, system)

    def do_gerar_legenda(self, p):
        tema = p.get("tema", "marketing digital")
        plataforma = p.get("plataforma", "instagram")
        tom = p.get("tom", "profissional")
        return self._ask_llm(f"Gera uma legenda criativa para {plataforma} sobre '{tema}'. Tom: {tom}. Inclui CTA e emojis moderados.")

    def do_gerar_ideias(self, p):
        nicho = p.get("nicho", "marketing digital")
        qtd = p.get("quantidade", 5)
        return self._ask_llm(f"Gera {qtd} ideias de conteúdo criativo para '{nicho}' em redes sociais. Numera cada ideia.")

    def do_gerar_hashtags(self, p):
        tema = p.get("tema", "marketing")
        plataforma = p.get("plataforma", "instagram")
        return self._ask_llm(f"Gera 20 hashtags relevantes para '{tema}' no {plataforma}. Inclui mistura de populares e de nicho.")

    def do_gerar_hook(self, p):
        tema = p.get("tema", "marketing digital")
        return self._ask_llm(f"Gera 5 hooks (frases de abertura) chamativos para conteúdo sobre '{tema}'. Devem prender a atenção nas primeiras 3 linhas.")

    def do_gerar_cta(self, p):
        tema = p.get("tema", "serviços")
        objetivo = p.get("objetivo", "engajamento")
        return self._ask_llm(f"Gera 5 calls-to-action para '{tema}' com objetivo de {objetivo}. Criativos e em PT-PT.")

    def do_gerar_script_reel(self, p):
        tema = p.get("tema", "dicas de marketing")
        duracao = p.get("duracao", "30 segundos")
        return self._ask_llm(f"Gera um script de reel para Instagram de {duracao} sobre '{tema}'. Inclui: cenário, locução, texto no ecrã, e CTA final.")

    def do_gerar_story(self, p):
        tema = p.get("tema", "bastidores")
        tipo = p.get("tipo", "interativo")
        return self._ask_llm(f"Gera conteúdo para story do Instagram tipo '{tipo}' sobre '{tema}'. Inclui texto para cada frame e sugestão de enquete ou pergunta.")

    def do_gerar_carrossel(self, p):
        tema = p.get("tema", "estratégia digital")
        slides = p.get("slides", 5)
        return self._ask_llm(f"Gera conteúdo para um carrossel de {slides} slides sobre '{tema}'. Para cada slide: título curto e texto explicativo.")

    def do_gerar_variacao_ab(self, p):
        original = p.get("conteudo_original", "")
        return self._ask_llm(f"Dado este conteúdo:\n\n{original}\n\nCria duas variações (A e B) para teste A/B. Mantém a mensagem mas altera abordagem.")

    def do_gerar_briefing(self, p):
        data = p.get("data", "hoje")
        obj = p.get("objetivos", "aumentar engajamento")
        return self._ask_llm(f"Cria um briefing de conteúdo diário para {data}. Objetivos: {obj}. Inclui: tema principal, sugestões de posts, melhores horários, e tipo de conteúdo.")

    def do_gerar_campanha(self, p):
        tema = p.get("tema", "lançamento")
        duracao = p.get("duracao", "7 dias")
        return self._ask_llm(f"Cria um plano de campanha de {duracao} sobre '{tema}'. Inclui: calendário de publicações, temas por dia, tipo de conteúdo, e KPIs a monitorizar.")

    def do_adaptar_plataforma(self, p):
        conteudo = p.get("conteudo", "")
        dest = p.get("plataforma_destino", "facebook")
        return self._ask_llm(f"Adapta este conteúdo para {dest}, mantendo a mensagem mas ajustando formato e tom:\n\n{conteudo}")

    def do_biblioteca_conteudo(self, p):
        if self.memory:
            camps = self.memory.get_campaigns()
            if camps:
                r = "📚 Biblioteca de Conteúdo:\n\n"
                for c in camps[-10:]:
                    r += f"- {c.get('tema','?')} ({c.get('estado','?')})\n"
                return r
        return "Biblioteca de conteúdo vazia. Cria uma campanha primeiro!"

    def do_historico_versoes(self, p):
        if self.memory:
            camps = self.memory.get_campaigns()
            if camps:
                r = "📜 Histórico de Versões:\n\n"
                for c in camps[-10:]:
                    r += f"- {c.get('tema','?')} | {c.get('data_criacao','?')} | v{c.get('versao',1)}\n"
                return r
        return "Sem histórico de versões."
