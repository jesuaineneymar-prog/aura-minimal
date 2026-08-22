"""
A Aura v3 — Ferramenta Facebook
Interface com Selenium para automação do Facebook.
Todo o texto exposto ao utilizador está em PT-PT.
"""

import os
import time
import logging
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from config.settings import (
    FB_EMAIL,
    FB_PASSWORD,
    FB_PAGE_URL,
)

logger = logging.getLogger(__name__)


class FacebookTool:
    """Ferramenta de automação do Facebook para o Aura v3."""

    def __init__(self, data_dir: str = "data", llm=None, memory=None):
        self.data_dir = data_dir
        self.llm = llm
        self.memory = memory
        self.driver: webdriver.Chrome | None = None
        self._logged_in = False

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

    def _create_driver(self) -> webdriver.Chrome:
        """Cria e configura o WebDriver do Chrome."""
        opts = Options()
        opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-gpu")
        opts.add_argument("--window-size=1920,1080")
        opts.add_argument("--disable-notifications")
        opts.add_argument("--lang=pt-PT")
        opts.add_argument(
            "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        chrome_bin = os.getenv("CHROME_BIN", "")
        if chrome_bin:
            opts.binary_location = chrome_bin

        driver = webdriver.Chrome(options=opts)
        driver.set_page_load_timeout(30)
        return driver

    def _login(self) -> str | None:
        """Inicia sessão no Facebook. Retorna None em caso de sucesso
        ou uma mensagem de erro em PT-PT."""
        if not FB_EMAIL:
            return "Credenciais do Facebook não configuradas."
        if self._logged_in and self.driver:
            return None

        try:
            self.driver = self._create_driver()
            wait = WebDriverWait(self.driver, 15)

            self.driver.get("https://www.facebook.com/login")
            time.sleep(2)

            # Preencher email
            email_field = wait.until(
                EC.presence_of_element_located((By.ID, "email"))
            )
            email_field.send_keys(FB_EMAIL)

            # Preencher senha
            pass_field = wait.until(
                EC.presence_of_element_located((By.ID, "pass"))
            )
            pass_field.send_keys(FB_PASSWORD)

            # Clicar em entrar
            login_btn = wait.until(
                EC.element_to_be_clickable((By.ID, "loginbutton"))
            )
            login_btn.click()

            # Aguardar navegação
            time.sleep(4)

            # Verificar 2FA
            current_url = self.driver.current_url
            if "two-factor" in current_url or "checkpoint" in current_url:
                self._close_driver()
                return (
                    "Autenticação de dois fatores (2FA) detetada. "
                    "Inicie sessão manualmente ou forneça o código 2FA."
                )

            # Verificar se a sessão foi iniciada com sucesso
            if "login" not in self.driver.current_url:
                self._logged_in = True
                logger.info("Sessão do Facebook iniciada com sucesso.")
                return None
            else:
                self._close_driver()
                return (
                    "Falha ao iniciar sessão no Facebook. "
                    "Verifique as credenciais."
                )
        except Exception as exc:
            self._close_driver()
            logger.exception("Falha ao iniciar sessão no Facebook")
            return f"Erro ao iniciar sessão no Facebook: {exc}"

    def _close_driver(self):
        """Fecha o WebDriver de forma segura."""
        try:
            if self.driver:
                self.driver.quit()
        except Exception:
            pass
        finally:
            self.driver = None
            self._logged_in = False

    def _wait_and_find(self, by, value, timeout=10):
        """Aguarda até um elemento estar presente e devolve-o."""
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_element_located((by, value)))

    def _wait_and_click(self, by, value, timeout=10):
        """Aguarda até um elemento ser clicável e clica nele."""
        wait = WebDriverWait(self.driver, timeout)
        el = wait.until(EC.element_to_be_clickable((by, value)))
        el.click()
        return el

    def _safe_send_keys(self, element, text: str):
        """Envia texto para um elemento de forma segura."""
        element.clear()
        element.send_keys(text)

    # ------------------------------------------------------------------
    # Ações — Publicação
    # ------------------------------------------------------------------

    def do_postar_texto(self, params: dict) -> str:
        """Publica texto na página do Facebook."""
        err = self._login()
        if err:
            return err

        text = params.get("text", "")
        if not text:
            return "Parâmetro 'text' é obrigatório."

        try:
            target_url = FB_PAGE_URL or "https://www.facebook.com"
            self.driver.get(target_url)
            time.sleep(3)

            # Tentar encontrar a área de criação de publicação
            try:
                # Seletor comum para a área de texto no feed/página
                textarea = self._wait_and_find(
                    By.XPATH,
                    "//div[@role='textbox'] | //textarea[@name='xhpc_message_text']"
                    " | //div[@aria-label='Criar publicação']//div[@role='textbox']"
                    " | //div[@data-lexical-editor='true']",
                    timeout=8,
                )
                textarea.click()
                time.sleep(1)
                textarea.send_keys(text)
                time.sleep(2)
            except Exception:
                # Alternativa: clicar no botão 'Criar publicação'
                try:
                    self._wait_and_click(
                        By.XPATH,
                        "//*[contains(text(), 'Criar publicação')]"
                        " | //a[@aria-label='Criar publicação']",
                        timeout=5,
                    )
                    time.sleep(2)
                    box = self._wait_and_find(
                        By.XPATH, "//div[@role='textbox']", timeout=5
                    )
                    box.click()
                    box.send_keys(text)
                    time.sleep(2)
                except Exception as e2:
                    return f"Não foi possível encontrar a caixa de publicação: {e2}"

            # Clicar em Publicar
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//div[@aria-label='Publicar' and @role='button']"
                    " | //span[contains(text(), 'Publicar')]/ancestor::div[@role='button']"
                    " | //button[contains(text(), 'Publicar')]",
                    timeout=5,
                )
            except Exception:
                # Tecla Enter como fallback
                body = self.driver.find_element(By.TAG_NAME, "body")
                body.send_keys(Keys.CONTROL + Keys.RETURN)

            time.sleep(3)
            return "Texto publicado com sucesso no Facebook."
        except Exception as exc:
            return f"Erro ao publicar texto: {exc}"

    def do_postar_foto(self, params: dict) -> str:
        """Publica uma foto na página do Facebook."""
        err = self._login()
        if err:
            return err

        image_path = params.get("image_path", "")
        text = params.get("text", "")
        if not image_path or not os.path.isfile(image_path):
            return "Caminho da imagem inválido ou ficheiro não encontrado."

        try:
            target_url = FB_PAGE_URL or "https://www.facebook.com"
            self.driver.get(target_url)
            time.sleep(3)

            # Clicar em Foto/Vídeo
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//*[contains(text(), 'Foto/vídeo')]"
                    " | //span[contains(text(), 'Foto')]/ancestor::div[@role='button']",
                    timeout=8,
                )
                time.sleep(2)
            except Exception:
                return "Não foi possível encontrar o botão de upload de foto."

            # Carregar a imagem
            try:
                file_input = self._wait_and_find(
                    By.XPATH, "//input[@type='file']", timeout=5
                )
                file_input.send_keys(os.path.abspath(image_path))
                time.sleep(5)  # aguardar carregamento
            except Exception as e:
                return f"Erro ao carregar a imagem: {e}"

            # Adicionar texto
            if text:
                try:
                    textbox = self._wait_and_find(
                        By.XPATH, "//div[@role='textbox']", timeout=5
                    )
                    textbox.click()
                    time.sleep(1)
                    textbox.send_keys(text)
                    time.sleep(1)
                except Exception:
                    pass  # prosseguir sem texto

            # Publicar
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//div[@aria-label='Publicar' and @role='button']"
                    " | //span[contains(text(), 'Publicar')]/ancestor::div[@role='button']",
                    timeout=5,
                )
            except Exception:
                body = self.driver.find_element(By.TAG_NAME, "body")
                body.send_keys(Keys.CONTROL + Keys.RETURN)

            time.sleep(3)
            return "Foto publicada com sucesso no Facebook."
        except Exception as exc:
            return f"Erro ao publicar foto: {exc}"

    def do_postar_video(self, params: dict) -> str:
        """Publica um vídeo na página do Facebook."""
        err = self._login()
        if err:
            return err

        video_path = params.get("video_path", "")
        text = params.get("text", "")
        if not video_path or not os.path.isfile(video_path):
            return "Caminho do vídeo inválido ou ficheiro não encontrado."

        try:
            target_url = FB_PAGE_URL or "https://www.facebook.com"
            self.driver.get(target_url)
            time.sleep(3)

            # Clicar em Foto/Vídeo
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//*[contains(text(), 'Foto/vídeo')]"
                    " | //span[contains(text(), 'Foto')]/ancestor::div[@role='button']",
                    timeout=8,
                )
                time.sleep(2)
            except Exception:
                return "Não foi possível encontrar o botão de upload."

            # Carregar o vídeo
            try:
                file_input = self._wait_and_find(
                    By.XPATH, "//input[@type='file']", timeout=5
                )
                file_input.send_keys(os.path.abspath(video_path))
                # Vídeos demoram mais a carregar
                time.sleep(8)
            except Exception as e:
                return f"Erro ao carregar o vídeo: {e}"

            # Adicionar texto
            if text:
                try:
                    textbox = self._wait_and_find(
                        By.XPATH, "//div[@role='textbox']", timeout=5
                    )
                    textbox.click()
                    time.sleep(1)
                    textbox.send_keys(text)
                    time.sleep(1)
                except Exception:
                    pass

            # Publicar
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//div[@aria-label='Publicar' and @role='button']"
                    " | //span[contains(text(), 'Publicar')]/ancestor::div[@role='button']",
                    timeout=10,
                )
            except Exception:
                body = self.driver.find_element(By.TAG_NAME, "body")
                body.send_keys(Keys.CONTROL + Keys.RETURN)

            time.sleep(5)
            return "Vídeo publicado com sucesso no Facebook."
        except Exception as exc:
            return f"Erro ao publicar vídeo: {exc}"

    # ------------------------------------------------------------------
    # Ações — Comentários e Interação
    # ------------------------------------------------------------------

    def do_comentar(self, params: dict) -> str:
        """Comenta numa publicação do Facebook."""
        err = self._login()
        if err:
            return err

        post_id = params.get("post_id", "")
        text = params.get("text", "")
        if not post_id or not text:
            return "Parâmetros 'post_id' e 'text' são obrigatórios."

        try:
            post_url = (
                post_id if post_id.startswith("http")
                else f"https://www.facebook.com/{post_id}"
            )
            self.driver.get(post_url)
            time.sleep(4)

            # Encontrar a caixa de comentário
            comment_box = self._wait_and_find(
                By.XPATH,
                "//div[@role='textbox' and @aria-label='Escrever um comentário']"
                " | //textarea[@aria-label='Escrever um comentário']"
                " | //div[@aria-label='Comentar']//div[@role='textbox']",
                timeout=10,
            )
            comment_box.click()
            time.sleep(1)
            comment_box.send_keys(text)
            time.sleep(1)

            # Enviar com Ctrl+Enter
            comment_box.send_keys(Keys.CONTROL + Keys.RETURN)
            time.sleep(3)

            return "Comentário publicado com sucesso."
        except Exception as exc:
            return f"Erro ao comentar: {exc}"

    def do_enviar_mensagem(self, params: dict) -> str:
        """Envia uma mensagem no Messenger para um utilizador."""
        err = self._login()
        if err:
            return err

        user_id = params.get("user_id", "")
        text = params.get("text", "")
        if not user_id or not text:
            return "Parâmetros 'user_id' e 'text' são obrigatórios."

        try:
            messenger_url = f"https://www.facebook.com/messages/t/{user_id}"
            self.driver.get(messenger_url)
            time.sleep(4)

            # Encontrar a caixa de mensagem
            msg_box = self._wait_and_find(
                By.XPATH,
                "//div[@role='textbox' and @aria-label='Mensagem']"
                " | //div[@aria-label='Aa']//div[@role='textbox']"
                " | //div[@contenteditable='true' and @role='textbox']",
                timeout=10,
            )
            msg_box.click()
            time.sleep(1)
            msg_box.send_keys(text)
            time.sleep(1)

            # Enviar com Enter
            msg_box.send_keys(Keys.RETURN)
            time.sleep(3)

            return f"Mensagem enviada com sucesso para {user_id}."
        except Exception as exc:
            return f"Erro ao enviar mensagem: {exc}"

    def do_responder_mensagem(self, params: dict) -> str:
        """Responde a uma conversa existente no Messenger."""
        err = self._login()
        if err:
            return err

        thread_id = params.get("thread_id", "")
        text = params.get("text", "")
        if not thread_id or not text:
            return "Parâmetros 'thread_id' e 'text' são obrigatórios."

        try:
            thread_url = f"https://www.facebook.com/messages/t/{thread_id}"
            self.driver.get(thread_url)
            time.sleep(4)

            msg_box = self._wait_and_find(
                By.XPATH,
                "//div[@role='textbox' and @aria-label='Mensagem']"
                " | //div[@aria-label='Aa']//div[@role='textbox']"
                " | //div[@contenteditable='true' and @role='textbox']",
                timeout=10,
            )
            msg_box.click()
            time.sleep(1)
            msg_box.send_keys(text)
            time.sleep(1)
            msg_box.send_keys(Keys.RETURN)
            time.sleep(3)

            return "Resposta enviada com sucesso na conversa."
        except Exception as exc:
            return f"Erro ao responder mensagem: {exc}"

    def do_curtir(self, params: dict) -> str:
        """Curtir uma publicação do Facebook."""
        err = self._login()
        if err:
            return err

        post_id = params.get("post_id", "")
        if not post_id:
            return "Parâmetro 'post_id' é obrigatório."

        try:
            post_url = (
                post_id if post_id.startswith("http")
                else f"https://www.facebook.com/{post_id}"
            )
            self.driver.get(post_url)
            time.sleep(4)

            # Tentar encontrar o botão de Gosto
            self._wait_and_click(
                By.XPATH,
                "//div[@aria-label='Gosto']//span"
                " | //span[contains(text(), 'Gosto')]"
                " | //div[@aria-label='Gosto']",
                timeout=10,
            )
            time.sleep(2)

            return "Publicação curtida com sucesso."
        except Exception as exc:
            return f"Erro ao curtir publicação: {exc}"

    def do_reagir(self, params: dict) -> str:
        """Reage a uma publicação com uma reação específica."""
        err = self._login()
        if err:
            return err

        post_id = params.get("post_id", "")
        reaction = params.get("reaction", "like").lower()
        if not post_id:
            return "Parâmetro 'post_id' é obrigatório."

        # Mapear reações para rótulos do Facebook em PT-PT
        reaction_map = {
            "like": "Gosto",
            "love": "Amei",
            "haha": "Haha",
            "wow": "Uau",
            "sad": "Triste",
            "angry": "Grrr",
        }
        aria_label = reaction_map.get(reaction, "Gosto")

        try:
            post_url = (
                post_id if post_id.startswith("http")
                else f"https://www.facebook.com/{post_id}"
            )
            self.driver.get(post_url)
            time.sleep(4)

            # Passar o rato sobre o botão de reação para abrir o menu
            like_btn = self._wait_and_find(
                By.XPATH,
                "//div[@aria-label='Gosto'] | //span[contains(text(), 'Gosto')]",
                timeout=10,
            )
            from selenium.webdriver.common.action_chains import ActionChains
            actions = ActionChains(self.driver)
            actions.move_to_element(like_btn).perform()
            time.sleep(1)

            # Clicar na reação específica
            self._wait_and_click(
                By.XPATH,
                f"//div[@aria-label='{aria_label}'] | //span[@aria-label='{aria_label}']",
                timeout=5,
            )
            time.sleep(2)

            return f"Reação '{aria_label}' adicionada com sucesso."
        except Exception as exc:
            return f"Erro ao reagir à publicação: {exc}"

    def do_partilhar(self, params: dict) -> str:
        """Partilha uma publicação do Facebook."""
        err = self._login()
        if err:
            return err

        post_url = params.get("post_url", "")
        if not post_url:
            return "Parâmetro 'post_url' é obrigatório."

        try:
            self.driver.get(post_url)
            time.sleep(4)

            # Clicar em Partilhar
            self._wait_and_click(
                By.XPATH,
                "//div[@aria-label='Enviar'] | //span[contains(text(), 'Partilhar')]"
                " | //div[contains(@aria-label, 'Partilhar')]",
                timeout=10,
            )
            time.sleep(2)

            # Escolher 'Partilhar agora' se disponível
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//span[contains(text(), 'Partilhar agora')]"
                    " | //div[contains(text(), 'Partilhar agora')]",
                    timeout=5,
                )
                time.sleep(3)
            except Exception:
                # Tentar o botão de confirmação genérico
                try:
                    self._wait_and_click(
                        By.XPATH,
                        "//div[@role='dialog']//div[@aria-label='Publicar']",
                        timeout=5,
                    )
                    time.sleep(3)
                except Exception:
                    pass

            return "Publicação partilhada com sucesso."
        except Exception as exc:
            return f"Erro ao partilhar publicação: {exc}"

    # ------------------------------------------------------------------
    # Ações — Informação e Consulta
    # ------------------------------------------------------------------

    def do_ver_inbox(self, params: dict) -> str:
        """Mostra as últimas 10 conversas do Messenger."""
        err = self._login()
        if err:
            return err

        try:
            self.driver.get("https://www.facebook.com/messages/t/")
            time.sleep(4)

            # Extrair conversas da lista lateral
            conversations = self.driver.find_elements(
                By.XPATH,
                "//div[@role='row' and @aria-label] | //a[@role='link']//span//span",
            )

            if not conversations:
                # Tentar seletor alternativo
                conversations = self.driver.find_elements(
                    By.XPATH,
                    "//ul//li//div[@dir='auto'] | //div[@data-pagelet='LeftRail']//span",
                )

            if not conversations:
                return "Não foi possível extrair as conversas. A interface do Facebook pode ter mudado."

            linhas = []
            for i, conv in enumerate(conversations[:10], 1):
                nome = conv.text.strip()
                if nome:
                    linhas.append(f"{i}. {nome}")

            if not linhas:
                return "Não há conversas visíveis no Messenger."

            return "📩 Últimas conversas do Messenger:\n" + "\n".join(linhas)
        except Exception as exc:
            return f"Erro ao consultar inbox: {exc}"

    def do_ver_insights(self, params: dict) -> str:
        """Mostra métricas de insights da página."""
        err = self._login()
        if err:
            return err

        page_id = params.get("page_id", "")
        try:
            if page_id:
                url = f"https://www.facebook.com/{page_id}/insights/"
            elif FB_PAGE_URL:
                page_name = FB_PAGE_URL.rstrip("/").split("/")[-1]
                url = f"https://www.facebook.com/{page_name}/insights/"
            else:
                return "URL da página não configurada e 'page_id' não fornecido."

            self.driver.get(url)
            time.sleep(5)

            # Extrair métricas visíveis
            metricas = self.driver.find_elements(
                By.XPATH,
                "//div[@role='main']//span | //div[@data-pagelet]//span",
            )

            textos = []
            for m in metricas[:50]:
                t = m.text.strip()
                if t and len(t) < 100:
                    textos.append(t)

            if not textos:
                return "Não foi possível extrair métricas de insights. Verifique se tem acesso à página e se o perfil é profissional."

            return "📊 Insights da página:\n" + "\n".join(textos[:20])
        except Exception as exc:
            return f"Erro ao obter insights: {exc}"

    def do_pesquisar(self, params: dict) -> str:
        """Pesquisa conteúdo no Facebook."""
        err = self._login()
        if err:
            return err

        query = params.get("query", "")
        if not query:
            return "Parâmetro 'query' é obrigatório."

        try:
            self.driver.get("https://www.facebook.com")
            time.sleep(3)

            # Encontrar a barra de pesquisa
            search_box = self._wait_and_find(
                By.XPATH,
                "//input[@aria-label='Pesquisa']"
                " | //input[@placeholder='Pesquisa']"
                " | //input[@name='q']",
                timeout=8,
            )
            search_box.click()
            time.sleep(1)
            search_box.send_keys(query)
            time.sleep(1)
            search_box.send_keys(Keys.RETURN)
            time.sleep(4)

            # Extrair resultados
            results = self.driver.find_elements(
                By.XPATH,
                "//div[@role='main']//a | //div[@data-pagelet]//a",
            )

            linhas = []
            seen = set()
            for r in results[:15]:
                texto = r.text.strip()
                href = r.get_attribute("href") or ""
                if texto and texto not in seen:
                    seen.add(texto)
                    linhas.append(f"• {texto}")

            if not linhas:
                return f"Nenhum resultado encontrado para '{query}'."

            header = '🔍 Resultados para "' + query + '":\n'
            return header + "\n".join(linhas[:10])
        except Exception as exc:
            return f"Erro ao pesquisar: {exc}"

    # ------------------------------------------------------------------
    # Ações — Gestão
    # ------------------------------------------------------------------

    def do_gerir_grupo(self, params: dict) -> str:
        """Executa ações de gestão num grupo do Facebook."""
        err = self._login()
        if err:
            return err

        group_id = params.get("group_id", "")
        action = params.get("action", "")
        text = params.get("text", "")

        if not group_id or not action:
            return "Parâmetros 'group_id' e 'action' são obrigatórios."

        try:
            self.driver.get(f"https://www.facebook.com/groups/{group_id}/")
            time.sleep(4)

            if action == "post":
                if not text:
                    return "Parâmetro 'text' é obrigatório para a ação 'post'."
                try:
                    textarea = self._wait_and_find(
                        By.XPATH, "//div[@role='textbox']", timeout=8
                    )
                    textarea.click()
                    time.sleep(1)
                    textarea.send_keys(text)
                    time.sleep(1)
                    self._wait_and_click(
                        By.XPATH,
                        "//div[@aria-label='Publicar' and @role='button']"
                        " | //span[contains(text(), 'Publicar')]/ancestor::div[@role='button']",
                        timeout=5,
                    )
                    time.sleep(3)
                    return "Publicação criada no grupo com sucesso."
                except Exception as e:
                    return f"Erro ao publicar no grupo: {e}"

            elif action == "pin":
                return "Ação 'pin' (fixar) não é suportada diretamente via interface web. Utilize a API do Facebook Graph para esta funcionalidade."

            elif action == "info":
                # Extrair informação do grupo
                info_elements = self.driver.find_elements(
                    By.XPATH, "//div[@role='main']//span"
                )
                textos = [e.text.strip() for e in info_elements[:20] if e.text.strip()]
                if not textos:
                    return "Não foi possível extrair informação do grupo."
                return "ℹ️ Informação do grupo:\n" + "\n".join(textos[:15])

            else:
                return f"Ação '{action}' não suportada para grupos. Ações disponíveis: post, pin, info."
        except Exception as exc:
            return f"Erro ao gerir grupo: {exc}"

    def do_gerir_pagina(self, params: dict) -> str:
        """Executa ações de gestão numa página do Facebook."""
        err = self._login()
        if err:
            return err

        page_id = params.get("page_id", "")
        action = params.get("action", "")

        if not action:
            return "Parâmetro 'action' é obrigatório."

        try:
            url = page_id if page_id else FB_PAGE_URL
            if not url:
                return "URL da página não configurada e 'page_id' não fornecido."

            self.driver.get(url)
            time.sleep(4)

            if action == "info":
                info_elements = self.driver.find_elements(
                    By.XPATH, "//div[@role='main']//span"
                )
                textos = [e.text.strip() for e in info_elements[:20] if e.text.strip()]
                if not textos:
                    return "Não foi possível extrair informação da página."
                return "ℹ️ Informação da página:\n" + "\n".join(textos[:15])

            elif action == "settings":
                settings_url = f"{url.rstrip('/')}/settings/"
                self.driver.get(settings_url)
                time.sleep(4)
                settings_elements = self.driver.find_elements(
                    By.XPATH, "//div[@role='main']//span | //div[@role='main']//div"
                )
                textos = [e.text.strip() for e in settings_elements[:30] if e.text.strip()]
                if not textos:
                    return "Não foi possível extrair definições da página."
                return "⚙️ Definições da página:\n" + "\n".join(textos[:20])

            else:
                return f"Ação '{action}' não suportada para páginas. Ações disponíveis: info, settings."
        except Exception as exc:
            return f"Erro ao gerir página: {exc}"

    def do_publicar_story(self, params: dict) -> str:
        """Publica uma imagem como Story no Facebook."""
        err = self._login()
        if err:
            return err

        image_path = params.get("image_path", "")
        if not image_path or not os.path.isfile(image_path):
            return "Caminho da imagem inválido ou ficheiro não encontrado."

        try:
            target_url = FB_PAGE_URL or "https://www.facebook.com"
            self.driver.get(target_url)
            time.sleep(3)

            # Procurar o botão de criar Story
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//div[@aria-label='Criar história']"
                    " | //span[contains(text(), 'Criar história')]"
                    " | //a[@aria-label='Criar história']"
                    " | //div[contains(@aria-label, 'Story')]",
                    timeout=8,
                )
                time.sleep(3)
            except Exception:
                return "Não foi possível encontrar o botão de criar Story."

            # Carregar imagem
            try:
                file_input = self._wait_and_find(
                    By.XPATH, "//input[@type='file']", timeout=5
                )
                file_input.send_keys(os.path.abspath(image_path))
                time.sleep(5)
            except Exception as e:
                return f"Erro ao carregar a imagem no Story: {e}"

            # Publicar Story
            try:
                self._wait_and_click(
                    By.XPATH,
                    "//div[@aria-label='Publicar' and @role='button']"
                    " | //span[contains(text(), 'Publicar')]/ancestor::div[@role='button']"
                    " | //div[contains(text(), 'Partilhar agora')]",
                    timeout=5,
                )
            except Exception:
                body = self.driver.find_element(By.TAG_NAME, "body")
                body.send_keys(Keys.CONTROL + Keys.RETURN)

            time.sleep(3)
            return "Story publicado com sucesso no Facebook."
        except Exception as exc:
            return f"Erro ao publicar Story: {exc}"
