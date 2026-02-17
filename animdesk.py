import os
import shutil
import subprocess
import sys
import tempfile
import time

import pygame
import tkinter as tk
from tkinter import filedialog


class AnimDesk:
    def __init__(self):
        # ===== CONFIGURAÇÕES GERAIS =====
        self.LARGURA = 800
        self.ALTURA = 500
        self.ALTURA_TIMELINE = 190
        self.FPS = 12
        self.tamanho_pincel = 4

        # ===== INICIALIZAÇÃO PYGAME =====
        pygame.init()
        pygame.mixer.init()

        self.tela = pygame.display.set_mode(
            (self.LARGURA, self.ALTURA + self.ALTURA_TIMELINE)
        )
        pygame.display.set_caption("AnimDesk")

        self.clock = pygame.time.Clock()
        self.fonte = pygame.font.SysFont(None, 22)
        self.fonte_small = pygame.font.SysFont(None, 19)

        # ===== CORES =====
        self.BRANCO = (255, 255, 255)
        self.PRETO = (0, 0, 0)
        self.CINZA = (210, 210, 210)
        self.CINZA_ESCURO = (120, 120, 120)
        self.AZUL = (90, 140, 255)
        self.VERDE = (70, 170, 90)

        # ===== FRAMES =====
        self.frames = []
        self.frame_atual = 0

        frame = pygame.Surface((self.LARGURA, self.ALTURA))
        frame.fill(self.BRANCO)
        self.frames.append(frame)

        # ===== ESTADO =====
        self.desenhando = False
        self.rodando = False
        self.audio_path = None
        self.mostrar_config_avancada = False

    # ================= FUNÇÃO DE BOTÃO =================
    def botao(self, texto, x, y, w, h, cor=None):
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(self.tela, cor or self.AZUL, rect, border_radius=6)
        label = self.fonte_small.render(texto, True, self.BRANCO)
        self.tela.blit(label, (x + 10, y + 9))
        return rect

    # ================= IMPORTAR IMAGENS =================
    def importar_imagens(self):
        root = tk.Tk()
        root.withdraw()

        arquivos = filedialog.askopenfilenames(
            title="Importar imagens",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp")],
        )

        for caminho in arquivos:
            img = pygame.image.load(caminho).convert_alpha()
            img = pygame.transform.scale(img, (self.LARGURA, self.ALTURA))
            self.frames.append(img)

        if arquivos:
            self.frame_atual = len(self.frames) - 1

    # ================= IMPORTAR ÁUDIO =================
    def importar_audio(self):
        root = tk.Tk()
        root.withdraw()

        caminho = filedialog.askopenfilename(
            title="Importar áudio",
            filetypes=[("Áudio", "*.mp3 *.wav *.ogg *.flac *.m4a")],
        )

        if caminho:
            self.audio_path = caminho

    # ================= NOVO FRAME =================
    def novo_frame(self):
        frame = pygame.Surface((self.LARGURA, self.ALTURA))
        frame.fill(self.BRANCO)
        self.frames.append(frame)
        self.frame_atual = len(self.frames) - 1

    # ================= IA: GERAR FRAMES INTERMEDIÁRIOS =================
    def gerar_animacao_automatica(self):
        """
        Geração automática simples (estilo "IA"):
        cria 2 frames intermediários por crossfade entre cada par existente.
        """
        if len(self.frames) < 2:
            return

        novos = []
        for i in range(len(self.frames) - 1):
            a = self.frames[i]
            b = self.frames[i + 1]
            novos.append(a.copy())

            for alpha in (85, 170):
                blend = a.copy()
                overlay = b.copy()
                overlay.set_alpha(alpha)
                blend.blit(overlay, (0, 0))
                novos.append(blend)

        novos.append(self.frames[-1].copy())
        self.frames = novos
        self.frame_atual = 0

    # ================= EXPORTAR MP4 =================
    def exportar_video_mp4(self):
        root = tk.Tk()
        root.withdraw()

        destino = filedialog.asksaveasfilename(
            title="Exportar vídeo MP4",
            defaultextension=".mp4",
            filetypes=[("Vídeo MP4", "*.mp4")],
        )

        if not destino:
            return

        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            print("[AnimDesk] FFmpeg não encontrado. Instale e adicione ao PATH.")
            return

        tmp_dir = tempfile.mkdtemp(prefix="animdesk_frames_")

        try:
            # 1) Salva todos os frames como PNG sequencial
            for i, frame in enumerate(self.frames):
                arquivo = os.path.join(tmp_dir, f"frame_{i:05d}.png")
                pygame.image.save(frame, arquivo)

            # 2) Monta comando ffmpeg
            cmd = [
                ffmpeg,
                "-y",
                "-framerate",
                str(self.FPS),
                "-i",
                os.path.join(tmp_dir, "frame_%05d.png"),
            ]

            if self.audio_path and os.path.exists(self.audio_path):
                cmd.extend([
                    "-i",
                    self.audio_path,
                    "-shortest",
                ])

            cmd.extend([
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                destino,
            ])

            subprocess.run(cmd, check=True)
            print(f"[AnimDesk] Vídeo exportado com sucesso: {destino}")

        except subprocess.CalledProcessError as err:
            print(f"[AnimDesk] Falha ao exportar MP4: {err}")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    # ================= DESENHAR CANVAS =================
    def desenhar_canvas(self):
        self.tela.blit(self.frames[self.frame_atual], (0, 0))

    # ================= DESENHAR TIMELINE + UI =================
    def desenhar_timeline(self):
        y = self.ALTURA
        pygame.draw.rect(
            self.tela,
            self.CINZA,
            (0, y, self.LARGURA, self.ALTURA_TIMELINE),
        )

        btn_novo = self.botao("Novo Frame", 10, y + 10, 110, 33)
        btn_importar = self.botao("Importar Img", 130, y + 10, 110, 33)
        btn_play = self.botao("Play", 250, y + 10, 70, 33)
        btn_audio = self.botao("Importar Áudio", 330, y + 10, 125, 33)
        btn_exportar = self.botao("Exportar MP4", 465, y + 10, 110, 33, self.VERDE)
        btn_ia = self.botao("IA Auto", 585, y + 10, 85, 33)
        btn_config = self.botao("Config +", 680, y + 10, 100, 33, self.CINZA_ESCURO)

        if self.mostrar_config_avancada:
            texto_cfg = (
                f"FPS: {self.FPS}  |  Pincel: {self.tamanho_pincel}px  "
                "(atalhos: [ / ] para FPS, - / = para pincel)"
            )
            label = self.fonte_small.render(texto_cfg, True, self.PRETO)
            self.tela.blit(label, (12, y + 47))

        audio_label = "Áudio: nenhum"
        if self.audio_path:
            audio_label = f"Áudio: {os.path.basename(self.audio_path)}"
        label_audio = self.fonte_small.render(audio_label, True, self.PRETO)
        self.tela.blit(label_audio, (12, y + 70))

        mini_w, mini_h = 70, 70
        margem = 10
        x = 10
        y_mini = y + 105

        mini_rects = []

        for i, frame in enumerate(self.frames):
            mini = pygame.transform.scale(frame, (mini_w, mini_h))
            self.tela.blit(mini, (x, y_mini))

            rect = pygame.Rect(x, y_mini, mini_w, mini_h)
            mini_rects.append(rect)

            if i == self.frame_atual:
                pygame.draw.rect(self.tela, self.AZUL, rect, 3)

            x += mini_w + margem

        return {
            "novo": btn_novo,
            "importar": btn_importar,
            "play": btn_play,
            "audio": btn_audio,
            "exportar": btn_exportar,
            "ia": btn_ia,
            "config": btn_config,
            "minis": mini_rects,
        }

    # ================= REPRODUÇÃO =================
    def reproduzir(self):
        if self.audio_path and os.path.exists(self.audio_path):
            try:
                pygame.mixer.music.load(self.audio_path)
                pygame.mixer.music.play()
            except pygame.error:
                pass

        for f in self.frames:
            self.tela.blit(f, (0, 0))
            pygame.display.update()
            time.sleep(1 / max(1, self.FPS))

        pygame.mixer.music.stop()

    # ================= LOOP PRINCIPAL =================
    def run(self):
        while True:
            self.clock.tick(60)
            self.tela.fill(self.BRANCO)

            self.desenhar_canvas()
            ui = self.desenhar_timeline()

            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_LEFTBRACKET:
                        self.FPS = max(1, self.FPS - 1)
                    if evento.key == pygame.K_RIGHTBRACKET:
                        self.FPS = min(60, self.FPS + 1)
                    if evento.key == pygame.K_MINUS:
                        self.tamanho_pincel = max(1, self.tamanho_pincel - 1)
                    if evento.key == pygame.K_EQUALS:
                        self.tamanho_pincel = min(30, self.tamanho_pincel + 1)

                if evento.type == pygame.MOUSEBUTTONDOWN:
                    _, y = evento.pos

                    # Canvas
                    if y < self.ALTURA:
                        self.desenhando = True

                    # Botões
                    if ui["novo"].collidepoint(evento.pos):
                        self.novo_frame()

                    if ui["importar"].collidepoint(evento.pos):
                        self.importar_imagens()

                    if ui["play"].collidepoint(evento.pos):
                        self.rodando = True

                    if ui["audio"].collidepoint(evento.pos):
                        self.importar_audio()

                    if ui["exportar"].collidepoint(evento.pos):
                        self.exportar_video_mp4()

                    if ui["ia"].collidepoint(evento.pos):
                        self.gerar_animacao_automatica()

                    if ui["config"].collidepoint(evento.pos):
                        self.mostrar_config_avancada = not self.mostrar_config_avancada

                    # Timeline miniaturas
                    for i, r in enumerate(ui["minis"]):
                        if r.collidepoint(evento.pos):
                            self.frame_atual = i

                if evento.type == pygame.MOUSEBUTTONUP:
                    self.desenhando = False

                if evento.type == pygame.MOUSEMOTION and self.desenhando:
                    pygame.draw.circle(
                        self.frames[self.frame_atual],
                        self.PRETO,
                        evento.pos,
                        self.tamanho_pincel,
                    )

            if self.rodando:
                self.reproduzir()
                self.rodando = False

            pygame.display.update()


if __name__ == "__main__":
    AnimDesk().run()
