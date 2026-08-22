from datetime import datetime

class SecurityTool:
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
                return f"Erro na segurança: {e}"
        return f"Ação '{action}' não disponível na segurança."

    def do_gerir_roles(self, p):
        acao = p.get("acao", "listar")
        user_id = p.get("user_id", "")
        role = p.get("role", "")
        if self.memory:
            sec = self.memory.get_security()
            roles = sec.get("roles", {"proprietario": [], "administrador": [], "operador": [], "analista": []})
            if acao == "listar":
                r = "👥 Roles:\n\n"
                for role_name, users in roles.items():
                    r += f"  {role_name}: {', '.join(users) if users else 'vazio'}\n"
                return r
            elif acao == "atribuir" and user_id and role:
                if role not in roles:
                    return f"Role '{role}' inválida. Use: proprietário, administrador, operador, analista."
                if user_id not in roles[role]:
                    roles[role].append(user_id)
                    self.memory.update_security({"roles": roles})
                return f"✅ User {user_id} atribuído ao role '{role}'."
            elif acao == "remover" and user_id and role:
                if role in roles and user_id in roles[role]:
                    roles[role].remove(user_id)
                    self.memory.update_security({"roles": roles})
                return f"❌ User {user_id} removido do role '{role}'."
        return "Especifica uma ação: atribuir, remover ou listar."

    def do_audit_log(self, p):
        limit = p.get("limit", 20)
        if not self.memory:
            return "Memória não disponível."
        logs = self.memory.get_audit_log(limit)
        if not logs:
            return "📋 Audit log vazio."
        r = f"📋 Audit Log (últimas {limit} entradas):\n\n"
        for l in logs:
            ts = l.get("timestamp", "?")
            action = l.get("action", "?")
            tool = l.get("tool", "")
            r += f"  [{ts[:16]}] {action}"
            if tool:
                r += f" (via {tool})"
            r += "\n"
        return r

    def do_kill_switch(self, p):
        plataforma = p.get("plataforma", "global")
        acao = p.get("acao", "estado")
        if self.memory:
            sec = self.memory.get_security()
            ks = sec.get("kill_switches", {})
            if acao == "ativar":
                ks[plataforma] = {"active": True, "timestamp": datetime.now().isoformat()}
                self.memory.update_security({"kill_switches": ks})
                return f"🛑 KILL SWITCH ATIVADO para {plataforma}. Todas as ações foram paradas."
            elif acao == "desativar":
                ks[plataforma] = {"active": False, "timestamp": datetime.now().isoformat()}
                self.memory.update_security({"kill_switches": ks})
                return f"✅ Kill switch desativado para {plataforma}. Operações retomadas."
            elif acao == "estado":
                r = "🔒 Estado dos Kill Switches:\n\n"
                for k, v in ks.items():
                    estado = "🛑 ATIVO" if v.get("active") else "✅ Inativo"
                    r += f"  {k}: {estado}\n"
                if not ks:
                    r += "  Nenhum kill switch definido.\n"
                return r
        return f"Especifica uma ação: ativar, desativar ou estado."

    def do_verificar_sessao(self, p):
        plataforma = p.get("plataforma", "instagram")
        import os
        if plataforma == "instagram":
            session = os.path.exists("data/ig_session.json")
            return f"{'✅' if session else '❌'} Sessão do Instagram: {'Ativa' if session else 'Não encontrada'}"
        elif plataforma == "facebook":
            return "✅ Sessão do Facebook: Verificação requer navegador ativo."
        return f"Plataforma '{plataforma}' não suportada."

    def do_alertas_seguranca(self, p):
        if not self.memory:
            return "Memória não disponível."
        logs = self.memory.get_audit_log(50)
        alertas = [l for l in logs if "error" in str(l.get("result", "")).lower() or "fail" in str(l.get("action", "")).lower() or "kill" in str(l.get("action", "")).lower()]
        if not alertas:
            return "✅ Sem alertas de segurança recentes."
        r = f"⚠️ {len(alertas)} alertas de segurança:\n\n"
        for a in alertas[-10:]:
            r += f"  [{a.get('timestamp','?')[:16]}] {a.get('action','?')}\n"
        return r
