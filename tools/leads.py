import uuid
from datetime import datetime


class LeadsTool:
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
                return f"Erro nos leads: {e}"
        return f"Ação '{action}' não disponível nos leads."

    def do_listar(self, p):
        if not self.memory:
            return "Memória não disponível."
        leads = self.memory.get_leads()
        filtro = p.get("filtro", "")
        if filtro:
            leads = [l for l in leads if filtro in l.get("estado", "") or filtro in str(l.get("pontuacao", ""))]
        if not leads:
            return "Nenhum lead registado."
        r = f"🎯 Leads ({len(leads)} total):\n\n"
        for l in leads[-20:]:
            pont = l.get("pontuacao", 0)
            temp = "🔴 Quente" if pont >= 61 else "🟡 Morno" if pont >= 31 else "🔵 Frio"
            r += f"{temp} | {l.get('nome','?')} | {l.get('estado','?')} | Pontuação: {pont}\n"
            r += f"   Origem: {l.get('origem','?')} | Contacto: {l.get('contacto','?')}\n"
        return r

    def do_adicionar(self, p):
        lead = {
            "id": str(uuid.uuid4())[:8],
            "nome": p.get("nome", "Sem nome"),
            "origem": p.get("origem", "manual"),
            "contacto": p.get("contacto", ""),
            "estado": "novo", "pontuacao": 10,
            "valor_estimado": 0, "valor_realizado": 0,
            "data_criacao": datetime.now().isoformat(),
            "notas": [], "interacoes": 1
        }
        if self.memory:
            self.memory.add_lead(lead)
        return f"""✅ Lead adicionado!
Nome: {lead['nome']}
Origem: {lead['origem']}
Estado: Novo | Pontuação: 10 (Frio)"""

    def do_pontuar(self, p):
        lid = p.get("lead_id", "")
        if not self.memory:
            return "Memória não disponível."
        leads = self.memory.get_leads()
        for l in leads:
            if l.get("id") == lid:
                score = 10
                reasons = []
                if l.get("interacoes", 0) > 3:
                    score += 20; reasons.append("Múltiplas interações")
                if l.get("origem") in ("instagram", "facebook", "indicação"):
                    score += 15; reasons.append("Origem qualificada")
                dias = (datetime.now() - datetime.fromisoformat(l.get("data_criacao", datetime.now().isoformat()))).days
                if dias <= 7:
                    score += 15; reasons.append("Recente")
                elif dias <= 30:
                    score += 10; reasons.append("Ativo recentemente")
                if len(l.get("notas", [])) > 2:
                    score += 10; reasons.append("Histórico rico")
                score = min(score, 100)
                l["pontuacao"] = score
                self.memory.update_lead(lid, {"pontuacao": score})
                temp = "🔴 Quente" if score >= 61 else "🟡 Morno" if score >= 31 else "🔵 Frio"
                return f"""📊 Pontuação: {score}/100 ({temp})
Motivos: {', '.join(reasons) if reasons else 'Perfil base'}"""
        return f"Lead '{lid}' não encontrado."

    def do_pipeline(self, p):
        if not self.memory:
            return "Memória não disponível."
        leads = self.memory.get_leads()
        estados = {"novo": [], "contato": [], "qualificado": [], "proposta": [], "negociacao": [], "ganho": [], "perdido": []}
        for l in leads:
            e = l.get("estado", "novo")
            if e in estados:
                estados[e].append(l)
        r = "📊 Pipeline de Vendas:\n\n"
        icons = {"novo": "🆕", "contato": "📞", "qualificado": "✅", "proposta": "📝", "negociacao": "🤝", "ganho": "🏆", "perdido": "❌"}
        total_valor = sum(l.get("valor_realizado", 0) for l in estados.get("ganho", []))
        for e, leads_e in estados.items():
            count = len(leads_e)
            r += f"{icons.get(e, '•')} {e.upper()}: {count} leads\n"
        r += f"\n💰 Total convertido: {total_valor} Kz\n"
        return r

    def do_notas(self, p):
        lid = p.get("lead_id", "")
        nota = p.get("nota", "")
        if not self.memory or not nota:
            return "Fornece lead_id e nota."
        leads = self.memory.get_leads()
        for l in leads:
            if l.get("id") == lid:
                notas = l.get("notas", [])
                notas.append({"texto": nota, "data": datetime.now().isoformat()})
                self.memory.update_lead(lid, {"notas": notas, "interacoes": l.get("interacoes", 0) + 1})
                return f"📝 Nota adicionada ao lead '{lid}'. Total de notas: {len(notas)}"
        return f"Lead '{lid}' não encontrado."

    def do_follow_up(self, p):
        lid = p.get("lead_id", "")
        acao = p.get("acao", "contactar")
        if self.memory:
            self.memory.add_audit({"action": "lead_follow_up", "lead_id": lid, "acao": acao, "timestamp": datetime.now().isoformat()})
        return f"🔄 Follow-up registado para lead '{lid}': {acao}"

    def do_converter(self, p):
        lid = p.get("lead_id", "")
        valor = p.get("valor", 0)
        if self.memory:
            self.memory.update_lead(lid, {"estado": "ganho", "valor_realizado": valor, "data_conversao": datetime.now().isoformat()})
            self.memory.record_metric("geral", "conversao", valor)
        return f"🏆 Lead '{lid}' convertido! Valor: {valor} Kz"

    def do_calcular_roi(self, p):
        if not self.memory:
            return "Dados insuficientes para calcular ROI."
        leads = self.memory.get_leads()
        ganhos = sum(l.get("valor_realizado", 0) for l in leads if l.get("estado") == "ganho")
        total = len(leads)
        convertidos = len([l for l in leads if l.get("estado") == "ganho"])
        taxa = round(convertidos / total * 100) if total > 0 else 0
        r = f"""📈 ROI e Conversão:
- Total de leads: {total}
- Convertidos: {convertidos} ({taxa}%)
- Valor total convertido: {ganhos} Kz
- Custo por lead: N/A (definir custos)
- ROI: {(ganhos / 1 if ganhos else 0)}%"""
        return r

    def do_alertas(self, p):
        if not self.memory:
            return "Sem dados."
        leads = self.memory.get_leads()
        alertas = []
        for l in leads:
            if l.get("pontuacao", 0) >= 61 and l.get("estado") not in ("ganho", "perdido"):
                alertas.append(f"🔴 {l.get('nome','?')} - Quente ({l.get('pontuacao',0)}pts) no estado '{l.get('estado','?')}'")
        if not alertas:
            return "✅ Sem alertas. Nenhum lead quente pendente."
        return f"⚠️ {len(alertas)} alertas:\n\n" + "\n".join(alertas)
