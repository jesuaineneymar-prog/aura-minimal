import json
import logging
import re

from agent.nvidia_llm import NvidiaLLM
from agent.memory import AgentMemory
from config.settings import MAX_TOOL_ITERATIONS, AUTONOMY_MODE
from config.knowledge import MWANGOBRAIN_KNOWLEDGE

logger = logging.getLogger(__name__)


class AuraAgent:
    """Orquestrador principal — ciclo think-act-respond estilo Hermes."""

    def __init__(self):
        self.llm = NvidiaLLM()
        self.memory = AgentMemory()
        self.tools: dict = {}

    def register_tool(self, name: str, tool_instance) -> None:
        """Regista uma ferramenta no agente."""
        self.tools[name] = tool_instance
        logger.info("Ferramenta registada: %s", name)

    # ------------------------------------------------------------------
    # System prompt
    # ------------------------------------------------------------------

    def _build_system_prompt(self) -> str:
        brand_memory = self.memory.get_brand_memory()
        autonomy = self.memory.get_autonomy_state()
        autonomy_mode = autonomy.get("mode", AUTONOMY_MODE)

        return f"""És a Aura, assistente inteligente da Mwangobrain. Fala SEMPRE em Português de Portugal (PT-PT).
És proativa, profissional mas próxima. Nunca inventes resultados — se uma ferramenta falhar, diz ao utilizador.

{MWANGOBRAIN_KNOWLEDGE}

MEMÓRIA DA MARCA:
{json.dumps(brand_memory, ensure_ascii=False, indent=2)}

MODO DE AUTONOMIA ATUAL: {autonomy_mode}

FERRAMENTAS — Quando precisares de executar uma ação, usa EXATAMENTE este formato:
```tool_call
{{"tool": "nome", "action": "acção", "params": {{"chave": "valor"}}}}
```

Podes chamar UMA ferramenta por resposta. Se não precisares de ferramenta, responde diretamente.

1. instagram — Ações: postar_foto(image_path, caption), postar_carrossel(image_paths, caption), postar_reel(video_path, caption), publicar_story(image_path), enviar_dm(username, text), responder_dm(thread_id, text), ver_inbox, comentar(media_id, text), responder_comentario(media_id, comment_id, text), curtir(media_id), seguir(username), deixar_de_seguir(username), ver_seguidores, ver_insights, analisar_perfil(username), engagement_hashtags(hashtags), ver_stories, auto_reply_dm(config), auto_reply_comentario(config), auto_like(hashtag, limit), auto_follow_back

2. facebook — Ações: postar_texto(text), postar_foto(image_path, text), postar_video(video_path, text), comentar(post_id, text), enviar_mensagem(user_id, text), responder_mensagem(thread_id, text), curtir(post_id), reagir(post_id, reaction), partilhar(post_url), ver_inbox, ver_insights, pesquisar(query), gerir_grupo(group_id, action), gerir_pagina(page_id, action), publicar_story(image_path)

3. conteudo — Ações: gerar_legenda(tema, plataforma, tom), gerar_ideias(nicho, quantidade), gerar_hashtags(tema, plataforma), gerar_hook(tema), gerar_cta(tema, objetivo), gerar_script_reel(tema, duracao), gerar_story(tema, tipo), gerar_carrossel(tema, slides), gerar_variacao_ab(conteudo_original), gerar_briefing(data, objetivos), gerar_campanha(tema, duracao), adaptar_plataforma(conteudo, plataforma_destino), biblioteca_conteudo, historico_versoes

4. agendador — Ações: agendar(plataforma, tipo, conteudo, data_hora, recurrence), listar(filtro), cancelar(post_id), calendario(dias)

5. inbox — Ações: ler(plataforma, limite), filtrar(plataforma, criterio), definir_prioridade(msg_id, prioridade), analisar_sentimento(texto), usar_template(nome, variaveis), escalar(msg_id, motivo), follow_up(msg_id, texto), historico(contacto)

6. leads — Ações: listar(filtro), adicionar(nome, origem, contacto), pontuar(lead_id), pipeline, notas(lead_id, nota), follow_up(lead_id, acao), converter(lead_id, valor), calcular_roi(periodo), alertas

7. analytics — Ações: estatisticas(plataforma, periodo), relatorio(tipo, periodo), crescimento(plataforma), alcance(plataforma), engagement(plataforma), melhores_horarios(plataforma), melhores_temas(plataforma), comparar_periodos(plataforma, periodo1, periodo2), detetar_anomalias(plataforma)

8. growth — Ações: escutar(palavras_chave), tendencias(nicho), concorrentes(perfil), diagnostico(plataforma), plano_crescimento(plataforma, objetivo), recomendacoes(plataforma), ciclo(plataforma)

9. autonomia — Ações: definir_modo(manual/semi/auto), ver_tarefas, janelas_execucao, limites, regras_seguranca, verificar_acao(acao_id), parar

10. seguranca — Ações: gerir_roles(acao, user_id, role), audit_log(limit), kill_switch(plataforma, acao), verificar_sessao(plataforma), alertas_seguranca

11. sistema — Ações: estado, saude, logs(limit), atualizar_memoria(seccao, dados), configuracao, sobre_aura, info_mwangobrain
"""

    # ------------------------------------------------------------------
    # Parsing de tool calls
    # ------------------------------------------------------------------

    _TOOL_CALL_PATTERN = re.compile(r'```tool_call\s*\n(.*?)\n```', re.DOTALL)

    def _parse_tool_calls(self, text: str) -> list[dict]:
        """Extrai chamadas de ferramenta do texto da resposta do LLM."""
        calls = []
        for match in self._TOOL_CALL_PATTERN.finditer(text):
            raw = match.group(1).strip()
            try:
                calls.append(json.loads(raw))
            except json.JSONDecodeError:
                logger.warning("Falha ao parsear tool_call JSON: %s", raw[:200])
        return calls

    # ------------------------------------------------------------------
    # Execução de ferramenta
    # ------------------------------------------------------------------

    def _execute_tool(self, tool_name: str, action: str, params: dict) -> str:
        """Executa uma ação numa ferramenta registada e devolve o resultado."""
        tool = self.tools.get(tool_name)
        if not tool:
            return f"[ERRO] Ferramenta '{tool_name}' não encontrada."

        try:
            result = tool.run(action, params or {})
            # Registar no audit log
            self.memory.add_audit({
                "action": action,
                "tool": tool_name,
                "params": params,
                "result": str(result)[:500],
            })
            return str(result)
        except Exception as e:
            logger.exception("Erro ao executar %s.%s: %s", tool_name, action, e)
            self.memory.add_audit({
                "action": action,
                "tool": tool_name,
                "params": params,
                "result": f"ERRO: {e}",
            })
            return f"[ERRO] {tool_name}.{action}: {e}"

    # ------------------------------------------------------------------
    # Ciclo principal think-act-respond
    # ------------------------------------------------------------------

    def process(self, user_id: str, message: str) -> str:
        """
        Processa uma mensagem do utilizador através do ciclo think-act-respond.

        1. Monta o histórico com system prompt + memória + mensagem nova.
        2. Envia ao LLM.
        3. Se houver tool_call → executa → devolve resultado ao LLM → repete.
        4. Se não houver tool_call → devolve a resposta final.
        """
        try:
            system_prompt = self._build_system_prompt()
        except Exception as e:
            logger.exception("Erro ao construir system prompt: %s", e)
            system_prompt = (
                "És a Aura, assistente da Mwangobrain. Fala em PT-PT. "
                "Houve um erro ao carregar a memória da marca."
            )

        # Construir lista de mensagens para o LLM
        messages = [{"role": "system", "content": system_prompt}]

        # Adicionar histórico do utilizador (sem timestamps, apenas role + content)
        for msg in self.memory.get_user_history(user_id):
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", ""),
            })

        # Mensagem atual do utilizador
        messages.append({"role": "user", "content": message})

        # Guardar a mensagem do utilizador na memória
        self.memory.add_message(user_id, "user", message)

        # Ciclo think-act-respond
        last_response = ""
        for iteration in range(MAX_TOOL_ITERATIONS):
            try:
                llm_response = self.llm.chat(messages)
            except Exception as e:
                logger.exception("Erro na chamada ao LLM (iteração %d): %s", iteration, e)
                last_response = (
                    "Desculpa, ocorreu um erro ao contactar o modelo de IA. "
                    f"Detalhes: {e}"
                )
                break

            last_response = llm_response
            tool_calls = self._parse_tool_calls(llm_response)

            if not tool_calls:
                # Sem tool calls — resposta final
                break

            # Processar a primeira tool call encontrada
            call = tool_calls[0]
            tool_name = call.get("tool", "")
            action = call.get("action", "")
            params = call.get("params", {})

            logger.info(
                "Tool call (iteração %d/%d): %s.%s(%s)",
                iteration + 1, MAX_TOOL_ITERATIONS, tool_name, action, params,
            )

            # Adicionar a resposta do assistente (com o tool_call) ao histórico
            messages.append({"role": "assistant", "content": llm_response})

            # Executar a ferramenta
            tool_result = self._execute_tool(tool_name, action, params)

            # Adicionar o resultado como mensagem de utilizador para o LLM continuar
            messages.append({
                "role": "user",
                "content": f"[Resultado da ferramenta {tool_name}.{action}]:\n{tool_result}",
            })

        # Guardar a resposta final na memória
        self.memory.add_message(user_id, "assistant", last_response)

        return last_response
