class GrowthTool:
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
                return f"Erro no growth: {e}"
        return f"Ação '{action}' não disponível no growth."

    def _ask(self, prompt):
        if not self.llm:
            return "LLM não disponível para análise."
        return self.llm.simple_chat(prompt, "És um especialista em crescimento em redes sociais e social listening. Responde em PT-PT com análises detalhadas.")

    def do_escutar(self, p):
        kw = p.get("palavras_chave", ["marketing digital"])
        kws = kw if isinstance(kw, list) else [kw]
        return self._ask(f"Faz social listening sobre: {', '.join(kws)}. Analisa o que se está a falar sobre estes temas nas redes sociais em Angola. Inclui: sentimento geral, tópicos relevantes, oportunidades.")

    def do_tendencias(self, p):
        nicho = p.get("nicho", "marketing digital angolano")
        return self._ask(f"Quais são as tendências atuais para '{nicho}' nas redes sociais? Inclui tendências de conteúdo, formato, e comportamento do utilizador.")

    def do_concorrentes(self, p):
        perfil = p.get("perfil", "agências de marketing digital em Angola")
        return self._ask(f"Faz uma análise de concorrência sobre: {perfil}. Inclui: pontos fortes prováveis, estratégias que devem usar, e como diferenciar-se.")

    def do_diagnostico(self, p):
        plat = p.get("plataforma", "Instagram")
        dados = ""
        if self.memory:
            analytics = self.memory.get_analytics()
            if analytics:
                dados = f"Métricas recentes: {analytics[-5:]}"
        return self._ask(f"Faz um diagnóstico da conta de {plat} da Mwangobrain. {dados} Inclui: pontos fortes, fracos, oportunidades e ameaças (análise SWOT).")

    def do_plano_crescimento(self, p):
        plat = p.get("plataforma", "Instagram")
        obj = p.get("objetivo", "aumentar seguidores e engagement")
        return self._ask(f"Cria um plano de crescimento detalhado para {plat} com objetivo de {obj}. Inclui: estratégias diárias, semanais e mensais, KPIs a monitorizar, e timeline.")

    def do_recomendacoes(self, p):
        plat = p.get("plataforma", "geral")
        dados = ""
        if self.memory:
            analytics = self.memory.get_analytics()
            if analytics:
                dados = f"Métricas: {str(analytics[-10:])}"
        return self._ask(f"Com base nestes dados da conta: {dados}, dá 5 recomendações prioritárias para melhorar o desempenho de {plat}.")

    def do_ciclo(self, p):
        plat = p.get("plataforma", "Instagram")
        return f"""🔄 Ciclo de Crescimento ({plat}):

1. 📊 ANALISAR: Avaliar métricas atuais, tendências e concorrência
2. ⚡ EXECUTAR: Implementar ações (conteúdo, engagement, automação)
3. 📏 MEDIR: Registar resultados e comparar com objetivos
4. 🧠 APRENDER: Identificar o que funcionou e o que não funcionou
5. 🔄 AJUSTAR: Otimizar a estratégia com base no aprendizado

Estado atual: Pede ao utilizador para iniciar uma análise.

Diz-me qual passo queres executar agora!"""
