import json
import os
from datetime import datetime, date
from typing import Any

from config.settings import DATA_DIR
from config.knowledge import DEFAULT_BRAND_MEMORY


# Número máximo de mensagens por utilizador no histórico
MAX_USER_MESSAGES = 50


# Valores por omissão para cada ficheiro JSON
_DEFAULTS: dict[str, Any] = {
    "memory.json": {},
    "brand_memory.json": dict(DEFAULT_BRAND_MEMORY),
    "leads.json": [],
    "inbox_cache.json": [],
    "analytics.json": {"daily": {}, "total": {}},
    "campaigns.json": [],
    "audit_log.json": [],
    "scheduled_posts.json": [],
    "autonomy_state.json": {"mode": "manual", "settings": {}},
    "security.json": {
        "roles": {},
        "kill_switches": {},
    },
}


class AgentMemory:
    """Sistema de memória persistente baseado em ficheiros JSON."""

    def __init__(self, data_dir: str | None = None):
        self.data_dir = data_dir or DATA_DIR
        os.makedirs(self.data_dir, exist_ok=True)

        # Carregar todos os ficheiros em memória
        self._data: dict[str, Any] = {}
        for filename in _DEFAULTS:
            self._data[filename] = self._load(filename)

    # ------------------------------------------------------------------
    # Helpers de leitura / escrita
    # ------------------------------------------------------------------

    def _path(self, filename: str) -> str:
        return os.path.join(self.data_dir, filename)

    def _load(self, filename: str) -> Any:
        filepath = self._path(filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            # Devolver uma cópia profunda do valor por omissão
            import copy
            return copy.deepcopy(_DEFAULTS.get(filename, {}))
        except (json.JSONDecodeError, TypeError):
            import copy
            return copy.deepcopy(_DEFAULTS.get(filename, {}))

    def _save(self, filename: str) -> None:
        filepath = self._path(filename)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self._data[filename], f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # Memória de conversação (per-utilizador)
    # ------------------------------------------------------------------

    def get_user_history(self, user_id: str) -> list[dict]:
        return self._data["memory.json"].get(str(user_id), [])

    def add_message(self, user_id: str, role: str, content: str) -> None:
        user_id = str(user_id)
        if user_id not in self._data["memory.json"]:
            self._data["memory.json"][user_id] = []

        history = self._data["memory.json"][user_id]
        history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })

        # Manter no máximo MAX_USER_MESSAGES por utilizador
        if len(history) > MAX_USER_MESSAGES:
            self._data["memory.json"][user_id] = history[-MAX_USER_MESSAGES:]

        self._save("memory.json")

    # ------------------------------------------------------------------
    # Memória da marca
    # ------------------------------------------------------------------

    def get_brand_memory(self) -> dict:
        return self._data["brand_memory.json"]

    def update_brand_memory(self, updates: dict) -> None:
        self._deep_merge(self._data["brand_memory.json"], updates)
        self._save("brand_memory.json")

    # ------------------------------------------------------------------
    # Leads
    # ------------------------------------------------------------------

    def get_leads(self) -> list:
        return self._data["leads.json"]

    def add_lead(self, lead: dict) -> None:
        lead.setdefault("id", datetime.now().strftime("%Y%m%d%H%M%S%f"))
        lead.setdefault("created_at", datetime.now().isoformat())
        lead.setdefault("score", 0)
        lead.setdefault("status", "novo")
        lead.setdefault("notes", [])
        self._data["leads.json"].append(lead)
        self._save("leads.json")

    def update_lead(self, lead_id: str, updates: dict) -> None:
        for lead in self._data["leads.json"]:
            if str(lead.get("id")) == str(lead_id):
                lead.update(updates)
                lead["updated_at"] = datetime.now().isoformat()
                break
        self._save("leads.json")

    def get_pipeline(self) -> dict:
        pipeline: dict[str, list] = {}
        for lead in self._data["leads.json"]:
            status = lead.get("status", "novo")
            pipeline.setdefault(status, []).append(lead)
        return pipeline

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------

    def get_analytics(self) -> dict:
        return self._data["analytics.json"]

    def record_metric(self, platform: str, metric_type: str, value: Any, date: str | None = None) -> None:
        dt = date or datetime.now().strftime("%Y-%m-%d")
        analytics = self._data["analytics.json"]

        # Entrada diária
        daily = analytics.setdefault("daily", {})
        day_data = daily.setdefault(dt, {})
        plat_data = day_data.setdefault(platform, {})
        plat_data[metric_type] = plat_data.get(metric_type, 0) + value

        # Total acumulado
        total = analytics.setdefault("total", {})
        plat_total = total.setdefault(platform, {})
        plat_total[metric_type] = plat_total.get(metric_type, 0) + value

        self._save("analytics.json")

    def reset_daily_stats(self) -> None:
        """Limpa os contadores diários (para ser chamado ao início de cada dia)."""
        self._data["analytics.json"].setdefault("daily", {}).clear()
        self._save("analytics.json")

    # ------------------------------------------------------------------
    # Campanhas
    # ------------------------------------------------------------------

    def get_campaigns(self) -> list:
        return self._data["campaigns.json"]

    def add_campaign(self, campaign: dict) -> None:
        campaign.setdefault("id", datetime.now().strftime("%Y%m%d%H%M%S%f"))
        campaign.setdefault("created_at", datetime.now().isoformat())
        campaign.setdefault("status", "ativa")
        self._data["campaigns.json"].append(campaign)
        self._save("campaigns.json")

    def update_campaign(self, campaign_id: str, updates: dict) -> None:
        for campaign in self._data["campaigns.json"]:
            if str(campaign.get("id")) == str(campaign_id):
                campaign.update(updates)
                campaign["updated_at"] = datetime.now().isoformat()
                break
        self._save("campaigns.json")

    # ------------------------------------------------------------------
    # Audit log
    # ------------------------------------------------------------------

    def add_audit(self, entry: dict) -> None:
        entry.setdefault("timestamp", datetime.now().isoformat())
        self._data["audit_log.json"].append(entry)
        # Manter no máximo 500 entradas
        if len(self._data["audit_log.json"]) > 500:
            self._data["audit_log.json"] = self._data["audit_log.json"][-500:]
        self._save("audit_log.json")

    def get_audit_log(self, limit: int = 20) -> list:
        return self._data["audit_log.json"][-limit:]

    # ------------------------------------------------------------------
    # Posts agendados
    # ------------------------------------------------------------------

    def get_scheduled_posts(self) -> list:
        return self._data["scheduled_posts.json"]

    def add_scheduled(self, post: dict) -> None:
        post.setdefault("id", datetime.now().strftime("%Y%m%d%H%M%S%f"))
        post.setdefault("created_at", datetime.now().isoformat())
        post.setdefault("status", "agendado")
        self._data["scheduled_posts.json"].append(post)
        self._save("scheduled_posts.json")

    def remove_scheduled(self, post_id: str) -> None:
        original_len = len(self._data["scheduled_posts.json"])
        self._data["scheduled_posts.json"] = [
            p for p in self._data["scheduled_posts.json"]
            if str(p.get("id")) != str(post_id)
        ]
        if len(self._data["scheduled_posts.json"]) < original_len:
            self._save("scheduled_posts.json")

    # ------------------------------------------------------------------
    # Autonomia
    # ------------------------------------------------------------------

    def get_autonomy_state(self) -> dict:
        return self._data["autonomy_state.json"]

    def set_autonomy_mode(self, mode: str) -> None:
        self._data["autonomy_state.json"]["mode"] = mode
        self._data["autonomy_state.json"]["updated_at"] = datetime.now().isoformat()
        self._save("autonomy_state.json")

    def update_autonomy_settings(self, updates: dict) -> None:
        settings = self._data["autonomy_state.json"].setdefault("settings", {})
        self._deep_merge(settings, updates)
        self._data["autonomy_state.json"]["updated_at"] = datetime.now().isoformat()
        self._save("autonomy_state.json")

    # ------------------------------------------------------------------
    # Segurança
    # ------------------------------------------------------------------

    def get_security(self) -> dict:
        return self._data["security.json"]

    def update_security(self, updates: dict) -> None:
        self._deep_merge(self._data["security.json"], updates)
        self._save("security.json")

    def add_kill_switch(self, platform: str, active: bool = True) -> None:
        switches = self._data["security.json"].setdefault("kill_switches", {})
        switches[platform] = {
            "active": active,
            "activated_at": datetime.now().isoformat(),
        }
        self._save("security.json")

    # ------------------------------------------------------------------
    # Cache do inbox
    # ------------------------------------------------------------------

    def get_inbox_cache(self) -> list:
        return self._data["inbox_cache.json"]

    def update_inbox_cache(self, messages: list) -> None:
        self._data["inbox_cache.json"] = messages
        self._save("inbox_cache.json")

    # ------------------------------------------------------------------
    # Utilitários internos
    # ------------------------------------------------------------------

    @staticmethod
    def _deep_merge(base: dict, updates: dict) -> None:
        """Funde recursivamente `updates` dentro de `base` (in-place)."""
        for key, value in updates.items():
            if (
                key in base
                and isinstance(base[key], dict)
                and isinstance(value, dict)
            ):
                AgentMemory._deep_merge(base[key], value)
            else:
                base[key] = value
