class InboxTool:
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
                return f"Erro no inbox: {e}"
        return f"Ação '{action}' não disponível no inbox."

    def do_ler(self, p):
        if not self.memory:
            return "Memória não disponível."
        msgs = self.memory.get_inbox_cache()
        plat = p.get("plataforma", "")
        limite = p.get("limite", 10)
        if plat:
            msgs = [m for m in msgs if m.get("plataforma", "") == plat]
        if not msgs:
            return "Inbox vazio."
        r = f"📥 Inbox ({len(msgs)} mensagens):\n\n"
        for m in msgs[-limite:]:
            prio = m.get("prioridade", "normal")
            icon = "🔴" if prio == "alta" else "🟡" if prio == "media" else "🟢"
            r += f"{icon} [{m.get('plataforma','?')}] {m.get('remetente','?')}: {m.get('texto','')[:80]}\n"
            if m.get("sentimento"):
                r += f"   Sentimento: {m['sentimento']} | Intenção: {m.get('intencao','desconhecida')}\n"
        return r

    def do_filtrar(self, p):
        if not self.memory:
            return "Memória não disponível."
        msgs = self.memory.get_inbox_cache()
        plat = p.get("plataforma", "")
        criterio = p.get("criterio", "")
        if plat:
            msgs = [m for m in msgs if m.get("plataforma") == plat]
        if criterio == "nao_lido":
            msgs = [m for m in msgs if not m.get("lido")]
        elif criterio == "alta_prioridade":
            msgs = [m for m in msgs if m.get("prioridade") == "alta"]
        elif criterio == "negativo":
            msgs = [m for m in msgs if m.get("sentimento") == "negativo"]
        if not msgs:
            return f"Nenhuma mensagem com filtro '{criterio}'."
        lines = [f"- [{m.get('plataforma','?')}] {m.get('remetente','?')}: {m.get('texto','')[:60]}" for m in msgs[:15]]
        return f"Filtro '{criterio}': {len(msgs)} mensagens encontradas.\n\n" + "\n".join(lines)

    def do_definir_prioridade(self, p):
        mid = p.get("msg_id", "")
        prio = p.get("prioridade", "media")
        if not self.memory:
            return "Memória não disponível."
        msgs = self.memory.get_inbox_cache()
        for m in msgs:
            if m.get("id") == mid or mid in m.get("texto", ""):
                m["prioridade"] = prio
                self.memory.update_inbox_cache(msgs)
                return f"Prioridade de '{mid}' definida como {prio}."
        return f"Mensagem '{mid}' não encontrada."

    def do_analisar_sentimento(self, p):
        texto = p.get("texto", "")
        if not texto:
            return "Fornece um texto para analisar."
        positivos = ["obrigado", "bom", "excelente", "adorei", "gosto", "feliz", "melhor", "incrível", "recomendo", "amo", "perfeito", "fantástico", "ótimo", "maravilhoso", "positivo"]
        negativos = ["mau", "péssimo", "horrível", "pior", "odeio", "frustrado", "terrível", "reclamo", "problema", "insatisfeito", "ruim", "defeito", "lento", "caro", "fraude", "scam", "injusto"]
        t = texto.lower()
        pos = sum(1 for w in positivos if w in t)
        neg = sum(1 for w in negativos if w in t)
        total = pos + neg
        if total == 0:
            return f"Análise de sentimento: Neutro\nTexto: {texto[:100]}"
        conf = round(max(pos, neg) / total * 100)
        sentimento = "Positivo" if pos > neg else "Negativo" if neg > pos else "Misto"
        intencao = "compra" if any(w in t for w in ["preço", "quanto", "comprar", "valor"]) else "suporte" if any(w in t for w in ["problema", "erro", "ajuda", "funciona"]) else "reclamação" if neg > pos else "interesse geral"
        return f"""Análise de Sentimento:
- Sentimento: {sentimento} (confiança: {conf}%)
- Intenção: {intencao}
- Positivas: {pos} | Negativas: {neg}"""

    def do_usar_template(self, p):
        nome = p.get("nome", "")
        templates = {
            "boas_vindas": "Olá {nome}! Obrigado pelo contacto. Como posso ajudar?",
            "agradecimento": "Muito obrigado pelo interesse, {nome}! Estamos disponíveis para esclarecer qualquer dúvida.",
            "seguimento": "Olá {nome}! Gostava de saber se ainda tem interesse nos nossos serviços. Estamos aqui para ajudar.",
            "preco": "Olá {nome}! Os nossos preços variam consoante as necessidades do projeto. Podemos agendar uma chamada para detalhar?",
        }
        if nome and nome in templates:
            return f"Template '{nome}':\n{templates[nome]}"
        r = "Templates disponíveis:\n\n"
        for k, v in templates.items():
            r += f"- {k}: {v[:60]}...\n"
        return r

    def do_escalar(self, p):
        mid = p.get("msg_id", "")
        motivo = p.get("motivo", "não especificado")
        if self.memory:
            self.memory.add_audit({"action": "escalation", "msg_id": mid, "motivo": motivo, "timestamp": __import__('datetime').datetime.now().isoformat()})
        return f"""⬆️ Mensagem '{mid}' escalada para intervenção humana.
Motivo: {motivo}"""

    def do_follow_up(self, p):
        mid = p.get("msg_id", "")
        texto = p.get("texto", "Aguardar resposta do cliente.")
        if self.memory:
            self.memory.add_audit({"action": "follow_up_scheduled", "msg_id": mid, "nota": texto, "timestamp": __import__('datetime').datetime.now().isoformat()})
        return f"🔄 Follow-up registado para '{mid}': {texto}"

    def do_historico(self, p):
        contacto = p.get("contacto", "")
        if not self.memory:
            return "Memória não disponível."
        msgs = self.memory.get_inbox_cache()
        hist = [m for m in msgs if m.get("remetente", "") == contacto or contacto in m.get("texto", "")]
        if not hist:
            return f"Sem histórico para '{contacto}'."
        r = f"📜 Histórico de '{contacto}' ({len(hist)} mensagens):\n\n"
        for m in hist[-20:]:
            r += f"[{m.get('data',m.get('timestamp','?'))}] {m.get('plataforma','?')}: {m.get('texto','')[:80]}\n"
        return r
