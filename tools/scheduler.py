import uuid
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from zoneinfo import ZoneInfo

class SchedulerTool:
    def __init__(self, data_dir="data", llm=None, memory=None):
        self.data_dir = data_dir
        self.llm = llm
        self.memory = memory
        self.scheduler = BackgroundScheduler(timezone=ZoneInfo("Africa/Luanda"))
        self.scheduler.start()

    def run(self, action, params):
        m = getattr(self, f"do_{action}", None)
        if m:
            try:
                return m(params)
            except Exception as e:
                return f"Erro no agendador: {e}"
        return f"Ação '{action}' não disponível no agendador."

    def do_agendar(self, p):
        post_id = str(uuid.uuid4())[:8]
        dh = p.get("data_hora", "")
        if not dh:
            dh = (datetime.now(ZoneInfo("Africa/Luanda")) + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")
        post = {
            "id": post_id, "plataforma": p.get("plataforma", "instagram"),
            "tipo": p.get("tipo", "foto"), "conteudo": p.get("conteudo", ""),
            "data_hora": dh, "recurrence": p.get("recurrence", ""),
            "estado": "agendado", "criado_em": datetime.now(ZoneInfo("Africa/Luanda")).isoformat()
        }
        if self.memory:
            self.memory.add_scheduled(post)
        return f"""✅ Publicação agendada!
ID: {post_id}
Plataforma: {post['plataforma']}
Tipo: {post['tipo']}
Data/Hora: {dh}
Estado: Agendado"""

    def do_listar(self, p):
        if not self.memory:
            return "Memória não disponível."
        posts = self.memory.get_scheduled_posts()
        filtro = p.get("filtro", "")
        if filtro:
            posts = [x for x in posts if filtro in x.get("plataforma", "") or filtro in x.get("estado", "")]
        if not posts:
            return "Nenhuma publicação agendada."
        r = "📅 Agendamentos:\n\n"
        for p_ in posts[-15:]:
            r += f"[{p_.get('estado','?').upper()}] {p_.get('plataforma','?')} - {p_.get('tipo','?')} | {p_.get('data_hora','?')} | ID: {p_.get('id','?')}\n"
            if p_.get("conteudo"):
                r += f"   Conteúdo: {p_['conteudo'][:80]}...\n"
        return r

    def do_cancelar(self, p):
        pid = p.get("post_id", "")
        if not pid:
            return "Especifica o ID da publicação a cancelar."
        if self.memory:
            self.memory.remove_scheduled(pid)
        return f"❌ Publicação {pid} cancelada com sucesso."

    def do_calendario(self, p):
        if not self.memory:
            return "Memória não disponível."
        posts = self.memory.get_scheduled_posts()
        dias = p.get("dias", 7)
        tz = ZoneInfo("Africa/Luanda")
        limite = datetime.now(tz) + timedelta(days=dias)
        futuros = [x for x in posts if x.get("data_hora","") and datetime.fromisoformat(x["data_hora"]).replace(tzinfo=tz) <= limite]
        if not futuros:
            return f"Sem agendamentos nos próximos {dias} dias."
        r = f"🗓️ Calendário ({dias} dias):\n\n"
        for f_ in sorted(futuros, key=lambda x: x.get("data_hora","")):
            r += f"📅 {f_.get('data_hora','?')} | {f_.get('plataforma','?')} | {f_.get('tipo','?')}\n   {f_.get('conteudo','')[:60]}\n"
        return r
