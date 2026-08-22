from datetime import datetime, timedelta
class AnalyticsTool:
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
                return f"Erro nas analytics: {e}"
        return f"Ação '{action}' não disponível nas analytics."

    def _get_metrics(self, plataforma, dias=30):
        if not self.memory:
            return []
        todos = self.memory.get_analytics()
        if plataforma:
            todos = [m for m in todos if m.get("plataforma") == plataforma]
        limite = (datetime.now() - timedelta(days=dias)).isoformat()[:10]
        return [m for m in todos if m.get("data", "").startswith(limite) or datetime.fromisoformat(m.get("timestamp", datetime.now().isoformat())).isoformat()[:10] >= limite]

    def do_estatisticas(self, p):
        plat = p.get("plataforma", "")
        periodo = p.get("periodo", 30)
        metrics = self._get_metrics(plat, periodo)
        if not metrics:
            return f"Sem dados de {plat or 'todas as plataformas'} nos últimos {periodo} dias."
        r = f"📊 Estatísticas ({plat or 'Geral'} - {periodo} dias):\n\n"
        agregado = {}
        for m in metrics:
            tipo = m.get("tipo", "outro")
            val = m.get("valor", 0)
            if tipo not in agregado:
                agregado[tipo] = []
            agregado[tipo].append(val)
        for tipo, vals in agregado.items():
            r += f"  {tipo}: {sum(vals)} (média: {round(sum(vals)/len(vals), 1) if vals else 0})\n"
        return r

    def do_relatorio(self, p):
        tipo = p.get("tipo", "semanal")
        periodo = p.get("periodo", 7 if tipo == "diario" else 7 if tipo == "semanal" else 30)
        plat = p.get("plataforma", "")
        metrics = self._get_metrics(plat, periodo)
        r = f"📈 Relatório {tipo.upper()} ({plat or 'Geral'}):\n{'='*40}\n\n"
        if not metrics:
            r += "Sem dados para o período.\n"
        else:
            tipos = {}
            for m in metrics:
                t = m.get("tipo", "?")
                tipos[t] = tipos.get(t, 0) + m.get("valor", 0)
            for t, v in tipos.items():
                r += f"  {t}: {v}\n"
        if self.memory:
            leads = self.memory.get_leads()
            convertidos = len([l for l in leads if l.get("estado") == "ganho"])
            r += f"\n👥 Leads convertidos: {convertidos}/{len(leads)}\n"
        return r

    def do_crescimento(self, p):
        plat = p.get("plataforma", "")
        metrics = self._get_metrics(plat, 30)
        seguidores = [m for m in metrics if m.get("tipo") == "seguidores"]
        if len(seguidores) >= 2:
            primeiro = seguidores[0]["valor"]
            ultimo = seguidores[-1]["valor"]
            crescimento = ultimo - primeiro
            pct = round(crescimento / primeiro * 100) if primeiro > 0 else 0
            return f"""📈 Crescimento de seguidores ({plat or 'Geral'}):
- Há 30 dias: {primeiro}
- Atual: {ultimo}
- Crescimento: +{crescimento} ({pct}%)"""
        return f"Dados insuficientes para análise de crescimento. Regista métricas primeiro."

    def do_alcance(self, p):
        plat = p.get("plataforma", "")
        metrics = self._get_metrics(plat, 30)
        alcance = sum(m.get("valor", 0) for m in metrics if m.get("tipo") == "alcance")
        impressoes = sum(m.get("valor", 0) for m in metrics if m.get("tipo") == "impressoes")
        return f"""📢 Alcance ({plat or 'Geral'} - 30 dias):
- Alcance total: {alcance}
- Impressões: {impressoes}
- Taxa de cliques: {round(alcance/impressoes*100, 2) if impressoes else 0}%"""

    def do_engagement(self, p):
        plat = p.get("plataforma", "")
        metrics = self._get_metrics(plat, 30)
        likes = sum(m.get("valor", 0) for m in metrics if m.get("tipo") == "likes")
        comments = sum(m.get("valor", 0) for m in metrics if m.get("tipo") == "comentarios")
        shares = sum(m.get("valor", 0) for m in metrics if m.get("tipo") == "partilhas")
        seguidores = [m for m in metrics if m.get("tipo") == "seguidores"]
        seg = seguidores[-1]["valor"] if seguidores else 1
        eng = round((likes + comments + shares) / seg * 100, 2) if seg > 0 else 0
        return f"""💬 Engagement ({plat or 'Geral'} - 30 dias):
- Likes: {likes}
- Comentários: {comments}
- Partilhas: {shares}
- Taxa de engagement: {eng}%"""

    def do_melhores_horarios(self, p):
        plat = p.get("plataforma", "")
        metrics = self._get_metrics(plat, 30)
        eng_metrics = [m for m in metrics if m.get("tipo") in ("likes", "comentarios")]
        horas = {}
        for m in eng_metrics:
            ts = m.get("timestamp", datetime.now().isoformat())
            try:
                h = datetime.fromisoformat(ts).hour
                horas[h] = horas.get(h, 0) + m.get("valor", 0)
            except:
                pass
        if not horas:
            return "Dados insuficientes. Publica conteúdo e regista métricas para descobrir os melhores horários."
        top = sorted(horas.items(), key=lambda x: x[1], reverse=True)[:5]
        r = "⏰ Melhores Horários para Publicar:\n\n"
        for h, score in top:
            r += f"  {h:02d}:00 - Score de engajamento: {score}\n"
        return r

    def do_melhores_temas(self, p):
        plat = p.get("plataforma", "")
        metrics = self._get_metrics(plat, 30)
        temas = {}
        for m in metrics:
            tema = m.get("tema", m.get("tipo", "outro"))
            temas[tema] = temas.get(tema, 0) + m.get("valor", 0)
        if not temas:
            return "Sem dados de temas."
        top = sorted(temas.items(), key=lambda x: x[1], reverse=True)[:10]
        r = "🏷️ Melhores Temas:\n\n"
        for t, v in top:
            r += f"  {t}: {v}\n"
        return r

    def do_comparar_periodos(self, p):
        plat = p.get("plataforma", "")
        p1 = p.get("periodo1", 7)
        p2 = p.get("periodo2", 7)
        m1 = self._get_metrics(plat, p1)
        m2_p = self._get_metrics(plat, p2)
        r = f"📊 Comparação de Períodos:\n\nPeríodo 1 ({p1} dias):\n"
        tipos1, tipos2 = {}, {}
        for m in m1:
            t = m.get("tipo", "?"); tipos1[t] = tipos1.get(t, 0) + m.get("valor", 0)
        for m in m2_p:
            t = m.get("tipo", "?"); tipos2[t] = tipos2.get(t, 0) + m.get("valor", 0)
        all_tipos = set(list(tipos1.keys()) + list(tipos2.keys()))
        r += f"Período 2 ({p2} dias):\n\n"
        for t in all_tipos:
            v1, v2 = tipos1.get(t, 0), tipos2.get(t, 0)
            diff = v2 - v1
            sinal = "+" if diff > 0 else ""
            r += f"  {t}: {v1} → {v2} ({sinal}{diff})\n"
        return r

    def do_detetar_anomalias(self, p):
        plat = p.get("plataforma", "")
        metrics = self._get_metrics(plat, 7)
        tipos = {}
        for m in metrics:
            t = m.get("tipo", "?")
            tipos.setdefault(t, []).append(m.get("valor", 0))
        anomalias = []
        for t, vals in tipos.items():
            if len(vals) >= 3:
                media = sum(vals) / len(vals)
                for i, v in enumerate(vals):
                    if media > 0 and abs(v - media) / media > 0.5:
                        anomalias.append(f"  ⚠️ {t}: valor {v} desvia {round(abs(v-media)/media*100)}% da média ({round(media, 1)})")
        if not anomalias:
            return f"✅ Nenhuma anomalia detetada nos últimos 7 dias."
        return f"🔍 Anomalias detetadas:\n\n" + "\n".join(anomalias)
