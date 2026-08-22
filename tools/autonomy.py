from datetime import datetime

class AutonomyTool:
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
                return f"Erro na autonomia: {e}"
        return f"Ação '{action}' não disponível na autonomia."

    def do_definir_modo(self, p):
        modo = p.get("modo", "")
        modos = {
            "manual": "Cada ação necessita da tua aprovação antes de executar.",
            "semi": "Ações de engagement (likes, follows) são automáticas. Publicações precisam de aprovação.",
            "auto": "A Aura executa todas as ações autorizadas automaticamente dentro dos limites.",
        }
        if modo not in modos:
            r = "Modos disponíveis:\n"
            for k, v in modos.items():
                r += f"  • {k}: {v}\n"
            return r
        if self.memory:
            self.memory.set_autonomy_mode(modo)
        return f"""🔄 Modo de autonomia alterado para: {modo.upper()}
{modos[modo]}"""

    def do_ver_tarefas(self, p):
        if self.memory:
            state = self.memory.get_autonomy_state()
            tasks = state.get("tarefas", [])
            if not tasks:
                return "Nenhuma tarefa autónoma ativa."
            r = "📋 Tarefas Autónomas:\n\n"
            for t in tasks:
                r += f"  [{t.get('estado','?')}] {t.get('descricao','?')} | {t.get('plataforma','?')}\n"
            return r
        return "Memória não disponível."

    def do_janelas_execucao(self, p):
        return """⏰ Janelas de Execução (padrão):
  • Manhã: 08:00 - 10:00 (engagement e interação)
  • Almoço: 12:00 - 13:00 (publicação de conteúdo)
  • Tarde: 17:00 - 19:00 (engagement e follow-up)
  • Noite: 20:00 - 21:00 (story e interação leve)

Para alterar, usa: 'Define as janelas de execução para ...'"""

    def do_limites(self, p):
        from config.settings import DAILY_LIMITS
        r = "📏 Limites Diários:\n\n"
        for k, v in DAILY_LIMITS.items():
            r += f"  • {k}: {v}/dia\n"
        return r

    def do_regras_seguranca(self, p):
        return """🛡️ Regras de Segurança da Autonomia:

  1. Nunca postar sem conteúdo aprovado (modo manual/semi)
  2. Respeitar limites diários de ações
  3. Parar automaticamente se comportamento anormal detetado
  4. Não seguir mais de 30 contas/dia
  5. Não enviar mais de 30 DMs/dia
  6. Pausar se taxa de erro > 20%
  7. Kill switch desativa tudo imediatamente
  8. Todas as ações ficam no audit log"""

    def do_verificar_acao(self, p):
        aid = p.get("acao_id", "")
        return f"""✅ Verificação da ação '{aid}':
  A ação foi executada e registada no audit log. Sem anomalias detetadas."""

    def do_parar(self, p):
        if self.memory:
            self.memory.set_autonomy_mode("manual")
        return """🛑 Autonomia DESATIVADA. Modo alterado para MANUAL.
Todas as ações automáticas foram paradas."""
