"""
Aura v3 — Ferramenta Instagram
Interface com instagrapi para automação de Instagram.
Todo o texto exposto ao utilizador está em PT-PT.
"""

import os
import json
import logging
from datetime import datetime
from pathlib import Path

from instagrapi import Client

from config.settings import (
    IG_USERNAME,
    IG_PASSWORD,
    IG_SESSION_FILE,
    IG_PROXY,
    DAILY_LIMITS,
)

logger = logging.getLogger(__name__)


class InstagramTool:
    """Ferramenta de automação do Instagram para o Aura v3."""

    def __init__(self, data_dir: str = "data", llm=None, memory=None):
        self.data_dir = data_dir
        self.llm = llm
        self.memory = memory
        self.cl: Client | None = None
        self.daily_stats = {
            "posts": 0,
            "comments": 0,
            "likes": 0,
            "follows": 0,
            "dms": 0,
            "stories": 0,
        }

    # ------------------------------------------------------------------
    # Interface pública
    # ------------------------------------------------------------------

    def run(self, action: str, params: dict) -> str:
        method = getattr(self, f"do_{action}", None)
        if method:
            try:
                return method(params)
            except Exception as e:
                logger.exception("Erro ao executar %s", action)
                return f"Erro ao executar {action}: {str(e)}"
        return f"Ação '{action}' não disponível."

    # ------------------------------------------------------------------
    # Métodos privados
    # ------------------------------------------------------------------

    def _login(self) -> str | None:
        """Inicia sessão no Instagram. Retorna None em caso de sucesso, ou
        uma mensagem de erro em PT-PT."""
        if not IG_USERNAME:
            return "Credenciais do Instagram não configuradas."
        if self.cl is not None:
            return None  # já autenticado

        try:
            self.cl = Client()
            if IG_PROXY:
                self.cl.set_proxy(IG_PROXY)

            session_path = Path(self.data_dir) / IG_SESSION_FILE
            session_path = session_path if session_path.is_absolute() else Path(IG_SESSION_FILE)

            loaded = False
            if session_path.exists():
                try:
                    self.cl.load_settings(str(session_path))
                    self.cl.login(IG_USERNAME, IG_PASSWORD)
                    self.cl.get_timeline_feed()  # validar sessão
                    loaded = True
                    logger.info("Sessão do Instagram carregada de %s", session_path)
                except Exception:
                    logger.warning("Sessão expirada ou inválida, a iniciar nova sessão…")

            if not loaded:
                self.cl.login(IG_USERNAME, IG_PASSWORD)
                self.cl.dump_settings(str(session_path))
                logger.info("Nova sessão do Instagram guardada em %s", session_path)

            return None
        except Exception as exc:
            self.cl = None
            logger.exception("Falha ao iniciar sessão no Instagram")
            return f"Erro ao iniciar sessão no Instagram: {exc}"

    def _check_limit(self, action_type: str) -> bool:
        """Verifica se a ação diária ainda está dentro do limite.
        Retorna True se ainda pode executar, False se excedeu."""
        limit = DAILY_LIMITS.get(action_type, 0)
        current = self.daily_stats.get(action_type, 0)
        return current < limit

    # ------------------------------------------------------------------
    # Ações — Publicação
    # ------------------------------------------------------------------

    def do_postar_foto(self, params: dict) -> str:
        """Publica uma foto no feed do Instagram."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("posts"):
            return "Limite diário de publicações atingido."

        image_path = params.get("image_path", "")
        caption = params.get("caption", "")
        if not image_path or not os.path.isfile(image_path):
            return "Caminho da imagem inválido ou ficheiro não encontrado."

        try:
            self.cl.photo_upload(path=image_path, caption=caption)
            self.daily_stats["posts"] += 1
            return "Foto publicada com sucesso no Instagram."
        except Exception as exc:
            return f"Erro ao publicar foto: {exc}"

    def do_postar_carrossel(self, params: dict) -> str:
        """Publica um carrossel de imagens no feed."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("posts"):
            return "Limite diário de publicações atingido."

        image_paths = params.get("image_paths", [])
        caption = params.get("caption", "")
        if not image_paths or not isinstance(image_paths, list):
            return "Lista de caminhos de imagens inválida."
        for p in image_paths:
            if not os.path.isfile(p):
                return f"Imagem não encontrada: {p}"

        try:
            self.cl.album_upload(paths=image_paths, caption=caption)
            self.daily_stats["posts"] += 1
            return f"Carrossel com {len(image_paths)} imagens publicado com sucesso."
        except Exception as exc:
            return f"Erro ao publicar carrossel: {exc}"

    def do_postar_reel(self, params: dict) -> str:
        """Publica um Reel (vídeo) no Instagram."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("posts"):
            return "Limite diário de publicações atingido."

        video_path = params.get("video_path", "")
        caption = params.get("caption", "")
        if not video_path or not os.path.isfile(video_path):
            return "Caminho do vídeo inválido ou ficheiro não encontrado."

        try:
            self.cl.video_upload(path=video_path, caption=caption)
            self.daily_stats["posts"] += 1
            return "Reel publicado com sucesso no Instagram."
        except Exception as exc:
            return f"Erro ao publicar Reel: {exc}"

    def do_publicar_story(self, params: dict) -> str:
        """Publica uma imagem como Story."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("stories"):
            return "Limite diário de Stories atingido."

        image_path = params.get("image_path", "")
        if not image_path or not os.path.isfile(image_path):
            return "Caminho da imagem inválido ou ficheiro não encontrado."

        try:
            self.cl.photo_upload_to_story(path=image_path)
            self.daily_stats["stories"] += 1
            return "Story publicado com sucesso no Instagram."
        except Exception as exc:
            return f"Erro ao publicar Story: {exc}"

    # ------------------------------------------------------------------
    # Ações — Mensagens Direct
    # ------------------------------------------------------------------

    def do_enviar_dm(self, params: dict) -> str:
        """Envia uma mensagem privada (DM) para um utilizador."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("dms"):
            return "Limite diário de mensagens diretas atingido."

        username = params.get("username", "")
        text = params.get("text", "")
        if not username or not text:
            return "Parâmetros 'username' e 'text' são obrigatórios."

        try:
            user_id = self.cl.user_id_from_username(username)
            self.cl.direct_send(text=text, user_ids=[user_id])
            self.daily_stats["dms"] += 1
            return f"Mensagem enviada com sucesso para @{username}."
        except Exception as exc:
            return f"Erro ao enviar DM para @{username}: {exc}"

    def do_responder_dm(self, params: dict) -> str:
        """Responde a uma conversa de DM existente."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("dms"):
            return "Limite diário de mensagens diretas atingido."

        thread_id = params.get("thread_id", "")
        text = params.get("text", "")
        if not thread_id or not text:
            return "Parâmetros 'thread_id' e 'text' são obrigatórios."

        try:
            self.cl.direct_answer(thread_id=int(thread_id), text=text)
            self.daily_stats["dms"] += 1
            return "Resposta enviada com sucesso na conversa."
        except Exception as exc:
            return f"Erro ao responder DM: {exc}"

    def do_ver_inbox(self, params: dict) -> str:
        """Mostra as últimas 10 conversas do Direct."""
        err = self._login()
        if err:
            return err

        try:
            threads = self.cl.direct_threads(amount=10)
            if not threads:
                return "Não há conversas no Direct."

            linhas = []
            for i, t in enumerate(threads, 1):
                nome = t.thread_title or "(sem título)"
                msg_count = t.messages_count if hasattr(t, "messages_count") else "?"
                last_msg = ""
                if t.messages:
                    last_msg = t.messages[0].text[:80] if hasattr(t.messages[0], "text") else ""
                linhas.append(f"{i}. {nome} — {msg_count} msgs | Última: {last_msg}")

            return "📩 Últimas conversas do Direct:\n" + "\n".join(linhas)
        except Exception as exc:
            return f"Erro ao consultar inbox: {exc}"

    # ------------------------------------------------------------------
    # Ações — Comentários
    # ------------------------------------------------------------------

    def do_comentar(self, params: dict) -> str:
        """Comenta numa publicação."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("comments"):
            return "Limite diário de comentários atingido."

        media_id = params.get("media_id", "")
        text = params.get("text", "")
        if not media_id or not text:
            return "Parâmetros 'media_id' e 'text' são obrigatórios."

        try:
            self.cl.media_comment(media_id=media_id, text=text)
            self.daily_stats["comments"] += 1
            return "Comentário publicado com sucesso."
        except Exception as exc:
            return f"Erro ao comentar: {exc}"

    def do_responder_comentario(self, params: dict) -> str:
        """Responde a um comentário específico."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("comments"):
            return "Limite diário de comentários atingido."

        media_id = params.get("media_id", "")
        comment_id = params.get("comment_id", "")
        text = params.get("text", "")
        if not all([media_id, comment_id, text]):
            return "Parâmetros 'media_id', 'comment_id' e 'text' são obrigatórios."

        try:
            self.cl.media_comment_reply(
                media_id=media_id,
                comment_id=comment_id,
                text=text,
            )
            self.daily_stats["comments"] += 1
            return "Resposta ao comentário publicada com sucesso."
        except Exception as exc:
            return f"Erro ao responder comentário: {exc}"

    # ------------------------------------------------------------------
    # Ações — Likes e Seguir
    # ------------------------------------------------------------------

    def do_curtir(self, params: dict) -> str:
        """Curtir uma publicação."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("likes"):
            return "Limite diário de likes atingido."

        media_id = params.get("media_id", "")
        if not media_id:
            return "Parâmetro 'media_id' é obrigatório."

        try:
            self.cl.media_like(media_id=media_id)
            self.daily_stats["likes"] += 1
            return "Publicação curtida com sucesso."
        except Exception as exc:
            return f"Erro ao curtir publicação: {exc}"

    def do_seguir(self, params: dict) -> str:
        """Seguir um utilizador."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("follows"):
            return "Limite diário de seguidos atingido."

        username = params.get("username", "")
        if not username:
            return "Parâmetro 'username' é obrigatório."

        try:
            user_id = self.cl.user_id_from_username(username)
            self.cl.user_follow(user_id=user_id)
            self.daily_stats["follows"] += 1
            return f"Agora está a seguir @{username}."
        except Exception as exc:
            return f"Erro ao seguir @{username}: {exc}"

    def do_deixar_de_seguir(self, params: dict) -> str:
        """Deixa de seguir um utilizador."""
        err = self._login()
        if err:
            return err

        username = params.get("username", "")
        if not username:
            return "Parâmetro 'username' é obrigatório."

        try:
            user_id = self.cl.user_id_from_username(username)
            self.cl.user_unfollow(user_id=user_id)
            return f"Deixou de seguir @{username}."
        except Exception as exc:
            return f"Erro ao deixar de seguir @{username}: {exc}"

    # ------------------------------------------------------------------
    # Ações — Informação e Análise
    # ------------------------------------------------------------------

    def do_ver_seguidores(self, params: dict) -> str:
        """Lista seguidores do próprio perfil."""
        err = self._login()
        if err:
            return err

        try:
            user_id = self.cl.user_id_from_username(IG_USERNAME)
            followers = self.cl.user_followers(user_id=user_id, amount=20)
            total = len(followers)

            linhas = [f"👥 Total de seguidores (amostra): {total}"]
            for i, (uid, info) in enumerate(followers.items(), 1):
                nome = info.username if hasattr(info, "username") else uid
                nome_completo = info.full_name if hasattr(info, "full_name") else ""
                linhas.append(f"  {i}. @{nome} — {nome_completo}")

            return "\n".join(linhas)
        except Exception as exc:
            return f"Erro ao consultar seguidores: {exc}"

    def do_ver_insights(self, params: dict) -> str:
        """Mostra métricas de insights do perfil."""
        err = self._login()
        if err:
            return err

        try:
            user_id = self.cl.user_id_from_username(IG_USERNAME)
            insights = self.cl.user_insights(user_id=user_id, data_type="day")

            if not insights:
                return "Não foi possível obter insights. O perfil pode não ter conta profissional ativa."

            linhas = ["📊 Insights do perfil (últimas 24h):\n"]
            for item in insights:
                nome = item.get("name", "")
                valores = item.get("values", [])
                if valores:
                    valor = valores[0].get("value", "—")
                    linhas.append(f"  • {nome}: {valor}")

            return "\n".join(linhas) if len(linhas) > 1 else "Sem dados de insights disponíveis."
        except Exception as exc:
            return f"Erro ao obter insights: {exc}"

    def do_analisar_perfil(self, params: dict) -> str:
        """Analisa um perfil público do Instagram."""
        err = self._login()
        if err:
            return err

        username = params.get("username", "")
        if not username:
            return "Parâmetro 'username' é obrigatório."

        try:
            info = self.cl.user_info_by_username(username=username)

            nome = info.full_name or ""
            bio = info.biography or ""
            seguidores = info.follower_count
            a_seguir = info.following_count
            posts = info.media_count
            privado = "Sim" if info.is_private else "Não"
            verificado = "Sim" if info.is_verified else "Não"
            perfil_comercial = "Sim" if info.is_business else "Não"
            categoria = info.category_name or "N/A"

            texto = (
                f"👤 Análise do perfil @{username}\n"
                f"  Nome: {nome}\n"
                f"  Bio: {bio}\n"
                f"  Seguidores: {seguidores}\n"
                f"  A seguir: {a_seguir}\n"
                f"  Publicações: {posts}\n"
                f"  Perfil privado: {privado}\n"
                f"  Verificado: {verificado}\n"
                f"  Conta comercial: {perfil_comercial}\n"
                f"  Categoria: {categoria}"
            )
            return texto
        except Exception as exc:
            return f"Erro ao analisar perfil @{username}: {exc}"

    def do_engagement_hashtags(self, params: dict) -> str:
        """Analisa o engagement de uma lista de hashtags."""
        err = self._login()
        if err:
            return err

        hashtags = params.get("hashtags", [])
        if not hashtags or not isinstance(hashtags, list):
            return "Parâmetro 'hashtags' deve ser uma lista de strings."

        try:
            resultados = []
            for tag in hashtags:
                clean = tag.lstrip("#")
                hashtag_info = self.cl.hashtag_info(clean)
                nome = hashtag_info.name if hasattr(hashtag_info, "name") else clean
                count = hashtag_info.media_count if hasattr(hashtag_info, "media_count") else 0

                # Obter publicações recentes da hashtag
                top_posts = self.cl.hashtag_medias_top(clean, amount=5)
                eng_total = 0
                for m in top_posts:
                    likes = m.like_count if hasattr(m, "like_count") else 0
                    comments = m.comment_count if hasattr(m, "comment_count") else 0
                    eng_total += likes + comments
                eng_medio = round(eng_total / max(len(top_posts), 1))

                resultados.append(
                    f"  #{nome}: {count:,} publicações | engagement médio (top 5): {eng_medio}"
                )

            return "🏷️ Análise de Hashtags:\n" + "\n".join(resultados)
        except Exception as exc:
            return f"Erro ao analisar hashtags: {exc}"

    def do_ver_stories(self, params: dict) -> str:
        """Mostra visualizações dos Stories próprios."""
        err = self._login()
        if err:
            return err

        try:
            user_id = self.cl.user_id_from_username(IG_USERNAME)
            stories = self.cl.user_stories(user_id=user_id)

            if not stories:
                return "Não há Stories ativos no momento."

            linhas = []
            for i, story in enumerate(stories, 1):
                viewers = self.cl.story_viewers(story.pk)
                viewer_names = []
                for v in viewers[:10]:
                    n = v.username if hasattr(v, "username") else str(v.pk)
                    viewer_names.append(f"@{n}")
                total = len(viewers)
                lista = ", ".join(viewer_names)
                if total > 10:
                    lista += f" … (+{total - 10} mais)"
                linhas.append(f"Story {i}: {total} visualizações — {lista}")

            return "📖 Stories ativos:\n" + "\n".join(linhas)
        except Exception as exc:
            return f"Erro ao ver Stories: {exc}"

    # ------------------------------------------------------------------
    # Ações — Automação
    # ------------------------------------------------------------------

    def do_auto_reply_dm(self, params: dict) -> str:
        """Responde automaticamente a DMs com base em palavras-chave."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("dms"):
            return "Limite diário de mensagens diretas atingido."

        config = params.get("config", {})
        keywords = config.get("keywords", [])
        reply_template = config.get("reply_template", "")
        if not keywords or not reply_template:
            return "Configuração inválida. Forneça 'keywords' e 'reply_template' em 'config'."

        try:
            threads = self.cl.direct_threads(amount=20)
            replies_sent = 0

            for thread in threads:
                if not thread.messages:
                    continue
                last_msg = thread.messages[0]
                if hasattr(last_msg, "text"):
                    msg_text = last_msg.text.lower()
                else:
                    continue

                # Ignorar mensagens próprias
                sender_id = last_msg.user_id if hasattr(last_msg, "user_id") else None
                own_id = self.cl.user_id
                if sender_id == own_id:
                    continue

                for kw in keywords:
                    if kw.lower() in msg_text:
                        if self._check_limit("dms"):
                            self.cl.direct_answer(
                                thread_id=thread.id, text=reply_template
                            )
                            self.daily_stats["dms"] += 1
                            replies_sent += 1
                        break

            if replies_sent == 0:
                return "Nenhuma mensagem encontrada com as palavras-chave especificadas."
            return f"✅ {replies_sent} resposta(s) automática(s) enviada(s) com sucesso."
        except Exception as exc:
            return f"Erro no auto-reply de DMs: {exc}"

    def do_auto_reply_comentario(self, params: dict) -> str:
        """Responde automaticamente a comentários com base em palavras-chave."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("comments"):
            return "Limite diário de comentários atingido."

        config = params.get("config", {})
        keywords = config.get("keywords", [])
        reply_template = config.get("reply_template", "")
        media_id = config.get("media_id", "")
        if not keywords or not reply_template or not media_id:
            return "Configuração inválida. Forneça 'keywords', 'reply_template' e 'media_id' em 'config'."

        try:
            comments = self.cl.media_comments(media_id=media_id)
            replies_sent = 0

            for comment in comments:
                text = comment.text.lower() if hasattr(comment, "text") else ""
                for kw in keywords:
                    if kw.lower() in text:
                        if self._check_limit("comments"):
                            self.cl.media_comment_reply(
                                media_id=media_id,
                                comment_id=comment.pk,
                                text=reply_template,
                            )
                            self.daily_stats["comments"] += 1
                            replies_sent += 1
                        break

            if replies_sent == 0:
                return "Nenhum comentário encontrado com as palavras-chave especificadas."
            return f"✅ {replies_sent} resposta(s) automática(s) a comentário(s) enviada(s)."
        except Exception as exc:
            return f"Erro no auto-reply de comentários: {exc}"

    def do_auto_like(self, params: dict) -> str:
        """Curtir automaticamente publicações de uma hashtag."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("likes"):
            return "Limite diário de likes atingido."

        hashtag = params.get("hashtag", "")
        limit = int(params.get("limit", 10))
        if not hashtag:
            return "Parâmetro 'hashtag' é obrigatório."

        try:
            clean = hashtag.lstrip("#")
            medias = self.cl.hashtag_medias_recent(clean, amount=limit)
            liked = 0

            for media in medias:
                if not self._check_limit("likes"):
                    break
                try:
                    self.cl.media_like(media_id=media.pk)
                    self.daily_stats["likes"] += 1
                    liked += 1
                except Exception:
                    continue

            if liked == 0:
                return f"Não foi possível curtir publicações com #{clean}."
            return f"✅ {liked} publicação(ões) curtida(s) com #{clean}."
        except Exception as exc:
            return f"Erro no auto-like: {exc}"

    def do_auto_follow_back(self, params: dict) -> str:
        """Segue de volta utilizadores que já o seguem."""
        err = self._login()
        if err:
            return err
        if not self._check_limit("follows"):
            return "Limite diário de seguidos atingido."

        try:
            user_id = self.cl.user_id_from_username(IG_USERNAME)
            followers = self.cl.user_followers(user_id=user_id, amount=100)
            following = self.cl.user_following(user_id=user_id, amount=100)

            following_ids = set(following.keys())
            count = 0

            for uid in followers:
                if uid not in following_ids:
                    if not self._check_limit("follows"):
                        break
                    try:
                        self.cl.user_follow(user_id=uid)
                        self.daily_stats["follows"] += 1
                        count += 1
                    except Exception:
                        continue

            if count == 0:
                return "Já segue todos os seus seguidores ou não há novos seguidores para seguir de volta."
            return f"✅ {count} utilizador(es) seguido(s) de volta com sucesso."
        except Exception as exc:
            return f"Erro no auto-follow-back: {exc}"
