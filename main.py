import pygame
import random
import math
from pathlib import Path

BASE_DIR = Path(__file__).parent


def asset(nombre):
    return str(BASE_DIR / nombre)


# ── Init ──────────────────────────────────────────────────────────────────────
pygame.init()
ANCHO, ALTO = 800, 600
pantalla = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Invasión de los Migajeros")
clock = pygame.time.Clock()
FPS = 60

icono = pygame.image.load(asset("migajas.png"))
pygame.display.set_icon(icono)
fondo_img = pygame.image.load(asset("fondo.png")).convert()
fondo_img = pygame.transform.scale(fondo_img, (ANCHO, ALTO))

pygame.mixer.music.load(asset("MusicaFondo.mp3"))
pygame.mixer.music.set_volume(0.2)
pygame.mixer.music.play(-1)

sonido_disparo = pygame.mixer.Sound(asset("disparo.mp3"))
sonido_explosion = pygame.mixer.Sound(asset("Golpe.mp3"))
sonido_disparo.set_volume(0.4)
sonido_explosion.set_volume(0.6)

# ── Fuentes ───────────────────────────────────────────────────────────────────
fuente_hud = pygame.font.Font(None, 32)
fuente_grande = pygame.font.Font(None, 72)
fuente_media = pygame.font.Font(None, 42)

# ── Imágenes ──────────────────────────────────────────────────────────────────
img_jugador = pygame.transform.scale(
    pygame.image.load(asset("La_Nave_Migajera.png")).convert_alpha(), (64, 64)
)
img_enemigo = pygame.transform.scale(
    pygame.image.load(asset("migajero.png.png")).convert_alpha(), (48, 48)
)
img_bala = pygame.transform.scale(
    pygame.image.load(asset("bullet.png")).convert_alpha(), (8, 20)
)

# bala enemiga: imagen angry.png
img_bala_enemigo = pygame.transform.scale(
    pygame.image.load(asset("angry.png")).convert_alpha(), (32, 32))

# ── Estrellas de fondo ────────────────────────────────────────────────────────
estrellas = [
    (random.randint(0, ANCHO), random.randint(0, ALTO), random.choice([1, 1, 2]))
    for _ in range(120)
]


def dibujar_estrellas():
    for i, (x, y, vel) in enumerate(estrellas):
        ny = (y + vel) % ALTO
        estrellas[i] = (x, ny, vel)
        brillo = 180 if vel == 1 else 255
        pygame.draw.circle(pantalla, (brillo, brillo, brillo), (x, int(ny)), vel)


# ── Constantes de juego ───────────────────────────────────────────────────────
FILAS_ENEMIGOS = 3
COLS_ENEMIGOS = 8
MARGEN_X = 60
MARGEN_Y = 60
ESPACIO_X = 80
ESPACIO_Y = 60
VIDAS_INICIALES = 3
VEL_BALA_JUGADOR = 8
VEL_BALA_ENEMIGO = 4
COOLDOWN_DISPARO = 300  # ms entre disparos del jugador
PROB_DISPARO_ENE = 0.002  # probabilidad por frame por enemigo de disparar

# ── Estado del juego ──────────────────────────────────────────────────────────
ESTADO_INICIO = "inicio"
ESTADO_JUGANDO = "jugando"
ESTADO_PAUSA = "pausa"
ESTADO_GAME_OVER = "game_over"
ESTADO_VICTORIA = "victoria"


def crear_formacion(oleada):
    """Devuelve lista de dicts con datos de cada enemigo."""
    enemigos = []
    for fila in range(FILAS_ENEMIGOS):
        for col in range(COLS_ENEMIGOS):
            x = MARGEN_X + col * ESPACIO_X
            y = MARGEN_Y + fila * ESPACIO_Y
            enemigos.append({"x": float(x), "y": float(y), "vivo": True})
    return enemigos


def reiniciar(oleada=1):
    jugador = {
        "x": float(ANCHO // 2 - 32),
        "y": float(ALTO - 80),
        "vel": 5,
        "vidas": VIDAS_INICIALES,
        "invulnerable": 0,  # frames de invulnerabilidad tras recibir daño
    }
    return {
        "jugador": jugador,
        "balas_jugador": [],  # lista de {"x","y"}
        "balas_enemigas": [],  # lista de {"x","y"}
        "enemigos": crear_formacion(oleada),
        "dir_formacion": 1,  # 1=derecha, -1=izquierda
        "vel_formacion": 1.0 + oleada * 0.3,
        "puntaje": 0,
        "oleada": oleada,
        "estado": ESTADO_JUGANDO,
        "ultimo_disparo": 0,
        "flash_timer": 0,  # para efecto de daño en pantalla
    }


estado = reiniciar(1)
estado["estado"] = ESTADO_INICIO  # arranca en pantalla de inicio
puntaje_total = 0

# parpadeo del texto "ENTER" en la pantalla de inicio
parpadeo_timer = 0
mostrar_enter = True

# ── Volúmenes (0.0 – 1.0) ─────────────────────────────────────────────────────
vol_musica = 0.2
vol_efectos = 0.5
PASO_VOL = 0.1  # cuánto sube/baja cada pulsación

# opción seleccionada en el menú de pausa: 0=música, 1=efectos, 2=reanudar, 3=menú
pausa_opcion = 0
PAUSA_OPCIONES = ["Música", "Efectos", "Reanudar", "Menu"]

# ── Loop principal ────────────────────────────────────────────────────────────
ejecutando = True
while ejecutando:
    dt = clock.tick(FPS)
    ahora = pygame.time.get_ticks()

    # ── Eventos ───────────────────────────────────────────────────────────────
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            ejecutando = False

        if evento.type == pygame.KEYDOWN:
            if estado["estado"] == ESTADO_INICIO:
                if evento.key == pygame.K_RETURN:
                    estado = reiniciar(1)
                elif evento.key == pygame.K_ESCAPE:
                    ejecutando = False

            elif estado["estado"] == ESTADO_JUGANDO:
                if evento.key == pygame.K_ESCAPE:
                    estado["estado"] = ESTADO_PAUSA
                    pygame.mixer.music.pause()
                    pausa_opcion = 0

            elif estado["estado"] == ESTADO_PAUSA:
                if evento.key == pygame.K_ESCAPE:
                    # ESC de nuevo = reanudar
                    estado["estado"] = ESTADO_JUGANDO
                    pygame.mixer.music.unpause()

                elif evento.key == pygame.K_UP:
                    pausa_opcion = (pausa_opcion - 1) % len(PAUSA_OPCIONES)

                elif evento.key == pygame.K_DOWN:
                    pausa_opcion = (pausa_opcion + 1) % len(PAUSA_OPCIONES)

                elif evento.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    delta = PASO_VOL if evento.key == pygame.K_RIGHT else -PASO_VOL
                    if pausa_opcion == 0:  # música
                        vol_musica = max(0.0, min(1.0, vol_musica + delta))
                        pygame.mixer.music.set_volume(vol_musica)
                    elif pausa_opcion == 1:  # efectos
                        vol_efectos = max(0.0, min(1.0, vol_efectos + delta))
                        sonido_disparo.set_volume(vol_efectos * 0.8)
                        sonido_explosion.set_volume(vol_efectos)

                elif evento.key == pygame.K_RETURN:
                    if pausa_opcion == 2:  # Reanudar
                        estado["estado"] = ESTADO_JUGANDO
                        pygame.mixer.music.unpause()
                    elif pausa_opcion == 3:  # Menú principal
                        puntaje_total = 0
                        estado = reiniciar(1)
                        estado["estado"] = ESTADO_INICIO
                        pygame.mixer.music.unpause()

            if estado["estado"] in (ESTADO_GAME_OVER, ESTADO_VICTORIA):
                if evento.key == pygame.K_r:
                    puntaje_total = 0
                    estado = reiniciar(1)
                elif evento.key == pygame.K_ESCAPE:
                    ejecutando = False

    # ── Lógica de juego ───────────────────────────────────────────────────────
    if estado["estado"] == ESTADO_JUGANDO:
        jugador = estado["jugador"]
        teclas = pygame.key.get_pressed()

        # Movimiento jugador
        if teclas[pygame.K_LEFT]:
            jugador["x"] -= jugador["vel"]
        if teclas[pygame.K_RIGHT]:
            jugador["x"] += jugador["vel"]
        jugador["x"] = max(0, min(ANCHO - 64, jugador["x"]))

        # Disparo jugador (mantener SPACE = disparo continuo con cooldown)
        if teclas[pygame.K_SPACE]:
            if ahora - estado["ultimo_disparo"] >= COOLDOWN_DISPARO:
                estado["balas_jugador"].append(
                    {"x": jugador["x"] + 28, "y": jugador["y"]}
                )
                sonido_disparo.play()
                estado["ultimo_disparo"] = ahora

        # Mover balas jugador
        for b in estado["balas_jugador"]:
            b["y"] -= VEL_BALA_JUGADOR
        estado["balas_jugador"] = [b for b in estado["balas_jugador"] if b["y"] > -20]

        # Mover formación enemiga
        enemigos_vivos = [e for e in estado["enemigos"] if e["vivo"]]
        if enemigos_vivos:
            xs = [e["x"] for e in enemigos_vivos]
            mover_abajo = False
            if max(xs) >= ANCHO - 60:
                estado["dir_formacion"] = -1
                mover_abajo = True
            elif min(xs) <= 10:
                estado["dir_formacion"] = 1
                mover_abajo = True

            for e in estado["enemigos"]:
                if e["vivo"]:
                    e["x"] += estado["vel_formacion"] * estado["dir_formacion"]
                    if mover_abajo:
                        e["y"] += 20

            # Game over si llegan abajo
            if any(e["y"] >= ALTO - 120 for e in enemigos_vivos):
                estado["estado"] = ESTADO_GAME_OVER

        # Disparos enemigos aleatorios
        for e in enemigos_vivos:
            if random.random() < PROB_DISPARO_ENE:
                estado["balas_enemigas"].append({"x": e["x"] + 8, "y": e["y"] + 48})

        # Mover balas enemigas
        for b in estado["balas_enemigas"]:
            b["y"] += VEL_BALA_ENEMIGO
        estado["balas_enemigas"] = [
            b for b in estado["balas_enemigas"] if b["y"] < ALTO + 20
        ]

        # Colisión bala jugador vs enemigo
        for b in estado["balas_jugador"][:]:
            for e in estado["enemigos"]:
                if not e["vivo"]:
                    continue
                dist = math.hypot(b["x"] - (e["x"] + 24), b["y"] - (e["y"] + 24))
                if dist < 28:
                    e["vivo"] = False
                    estado["balas_jugador"].remove(b)
                    estado["puntaje"] += 10
                    puntaje_total += 10
                    sonido_explosion.play()
                    break

        # Colisión bala enemiga vs jugador
        if jugador["invulnerable"] <= 0:
            for b in estado["balas_enemigas"][:]:
                dist = math.hypot(
                    b["x"] - (jugador["x"] + 32), b["y"] - (jugador["y"] + 32)
                )
                if dist < 30:
                    estado["balas_enemigas"].remove(b)
                    jugador["vidas"] -= 1
                    jugador["invulnerable"] = 120  # 2 segundos a 60fps
                    estado["flash_timer"] = 20
                    if jugador["vidas"] <= 0:
                        estado["estado"] = ESTADO_GAME_OVER
                    break

        if jugador["invulnerable"] > 0:
            jugador["invulnerable"] -= 1
        if estado["flash_timer"] > 0:
            estado["flash_timer"] -= 1

        # Victoria: todos los enemigos eliminados → siguiente oleada
        if all(not e["vivo"] for e in estado["enemigos"]):
            siguiente = estado["oleada"] + 1
            puntaje_guardado = puntaje_total
            estado = reiniciar(siguiente)
            puntaje_total = puntaje_guardado
            estado["puntaje"] = puntaje_total

    # ── Dibujo ────────────────────────────────────────────────────────────────
    pantalla.blit(fondo_img, (0, 0))
    dibujar_estrellas()

    if estado["estado"] == ESTADO_INICIO:
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        pantalla.blit(overlay, (0, 0))

        # Título principal
        txt_titulo = fuente_grande.render("La Invasión de los", True, (255, 220, 50))
        txt_titulo2 = fuente_grande.render("Migajeros", True, (255, 220, 50))
        pantalla.blit(txt_titulo, (ANCHO // 2 - txt_titulo.get_width() // 2, 160))
        pantalla.blit(txt_titulo2, (ANCHO // 2 - txt_titulo2.get_width() // 2, 235))

        # Imagen de la nave como decoración
        nave_deco = pygame.transform.scale(img_jugador, (80, 80))
        pantalla.blit(nave_deco, (ANCHO // 2 - 40, 330))

        # Texto parpadeante
        parpadeo_timer += dt
        if parpadeo_timer >= 500:
            mostrar_enter = not mostrar_enter
            parpadeo_timer = 0
        if mostrar_enter:
            txt_enter = fuente_media.render("Presiona ENTER para jugar", True, (200, 255, 200))
            pantalla.blit(txt_enter, (ANCHO // 2 - txt_enter.get_width() // 2, 440))

        txt_esc = fuente_hud.render("ESC = Salir", True, (150, 150, 150))
        pantalla.blit(txt_esc, (ANCHO // 2 - txt_esc.get_width() // 2, 500))

    elif estado["estado"] == ESTADO_JUGANDO:
        jugador = estado["jugador"]

        # Flash de daño
        if estado["flash_timer"] > 0:
            flash = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            flash.fill((255, 0, 0, 60))
            pantalla.blit(flash, (0, 0))

        # Jugador (parpadea cuando es invulnerable)
        if jugador["invulnerable"] == 0 or (jugador["invulnerable"] // 6) % 2 == 0:
            pantalla.blit(img_jugador, (int(jugador["x"]), int(jugador["y"])))

        # Enemigos
        for e in estado["enemigos"]:
            if e["vivo"]:
                pantalla.blit(img_enemigo, (int(e["x"]), int(e["y"])))

        # Balas jugador
        for b in estado["balas_jugador"]:
            pantalla.blit(img_bala, (int(b["x"]), int(b["y"])))

        # Balas enemigas
        for b in estado["balas_enemigas"]:
            pantalla.blit(img_bala_enemigo, (int(b["x"]), int(b["y"])))

        # HUD
        txt_puntaje = fuente_hud.render(
            f"Puntaje: {puntaje_total}", True, (255, 255, 255)
        )
        txt_oleada = fuente_hud.render(
            f"Oleada: {estado['oleada']}", True, (200, 220, 255)
        )
        pantalla.blit(txt_puntaje, (10, 10))
        pantalla.blit(txt_oleada, (10, 40))

        # Vidas como iconos pequeños
        for v in range(jugador["vidas"]):
            mini = pygame.transform.scale(img_jugador, (28, 28))
            pantalla.blit(mini, (ANCHO - 40 - v * 34, 10))

    elif estado["estado"] == ESTADO_PAUSA:
        # ── Juego congelado de fondo ──────────────────────────────────────────
        jugador = estado["jugador"]
        for e in estado["enemigos"]:
            if e["vivo"]:
                pantalla.blit(img_enemigo, (int(e["x"]), int(e["y"])))
        pantalla.blit(img_jugador, (int(jugador["x"]), int(jugador["y"])))
        for b in estado["balas_jugador"]:
            pantalla.blit(img_bala, (int(b["x"]), int(b["y"])))
        for b in estado["balas_enemigas"]:
            pantalla.blit(img_bala_enemigo, (int(b["x"]), int(b["y"])))

        # ── Overlay oscuro ────────────────────────────────────────────────────
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((5, 5, 20, 175))
        pantalla.blit(overlay, (0, 0))

        # ── Dimensiones del panel (más alto para que todo quepa) ──────────────
        panel_w, panel_h = 420, 460
        panel_x = ANCHO // 2 - panel_w // 2
        panel_y = ALTO // 2 - panel_h // 2

        # Sombra del panel
        sombra = pygame.Surface((panel_w + 16, panel_h + 16), pygame.SRCALPHA)
        pygame.draw.rect(sombra, (0, 0, 0, 110), (0, 0, panel_w + 16, panel_h + 16), border_radius=22)
        pantalla.blit(sombra, (panel_x - 8, panel_y + 10))

        # Fondo del panel
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (12, 14, 45, 240), (0, 0, panel_w, panel_h), border_radius=18)
        pantalla.blit(panel, (panel_x, panel_y))

        # Borde doble (glow)
        pygame.draw.rect(pantalla, (60, 80, 180), (panel_x, panel_y, panel_w, panel_h), 3, border_radius=18)
        pygame.draw.rect(pantalla, (100, 130, 255), (panel_x + 2, panel_y + 2, panel_w - 4, panel_h - 4), 1, border_radius=16)

        # ── Título PAUSA ──────────────────────────────────────────────────────
        sombra_txt = fuente_grande.render("PAUSA", True, (20, 20, 80))
        pantalla.blit(sombra_txt, (ANCHO // 2 - sombra_txt.get_width() // 2 + 2, panel_y + 18 + 2))
        txt_pausa = fuente_grande.render("PAUSA", True, (255, 220, 50))
        pantalla.blit(txt_pausa, (ANCHO // 2 - txt_pausa.get_width() // 2, panel_y + 18))

        # Línea separadora bajo el título
        sep_y = panel_y + 84
        pygame.draw.line(pantalla, (70, 90, 200), (panel_x + 30, sep_y), (panel_x + panel_w - 30, sep_y), 1)

        # ── Helper: barra de volumen ──────────────────────────────────────────
        def dibujar_barra_vol(vol, bx, by, bw=200, bh=14):
            pygame.draw.rect(pantalla, (30, 30, 70), (bx, by, bw, bh), border_radius=7)
            pygame.draw.rect(pantalla, (50, 55, 110), (bx, by, bw, bh), 1, border_radius=7)
            fill_w = int(bw * vol)
            if fill_w > 0:
                if vol < 0.5:
                    r = int(vol * 2 * 255)
                    g = 220
                else:
                    r = 255
                    g = int((1 - (vol - 0.5) * 2) * 220)
                col_fill  = (r, g, 60)
                col_bright = (min(r + 60, 255), min(g + 60, 255), 140)
                pygame.draw.rect(pantalla, col_fill,  (bx, by, fill_w, bh), border_radius=7)
                pygame.draw.rect(pantalla, col_bright, (bx, by, fill_w, bh // 2), border_radius=7)
            knob_x = max(bx + 7, min(bx + bw - 7, bx + fill_w))
            pygame.draw.circle(pantalla, (200, 210, 255), (knob_x, by + bh // 2), 8)
            pygame.draw.circle(pantalla, (255, 255, 255), (knob_x, by + bh // 2), 5)

        # ── Helper: botón ─────────────────────────────────────────────────────
        def dibujar_boton(texto, bx, by, bw, bh, seleccionado, color_sel, color_norm):
            if seleccionado:
                col_bg     = color_sel
                col_bright = tuple(min(c + 60, 255) for c in color_sel)
                col_borde  = tuple(min(c + 80, 255) for c in color_sel)
                col_texto  = (10, 30, 10)
            else:
                col_bg     = color_norm
                col_bright = color_norm
                col_borde  = tuple(min(c + 40, 255) for c in color_norm)
                col_texto  = (160, 200, 160)
            pygame.draw.rect(pantalla, col_bg,     (bx, by, bw, bh), border_radius=10)
            pygame.draw.rect(pantalla, col_bright, (bx, by, bw, bh // 2), border_radius=10)
            pygame.draw.rect(pantalla, col_borde,  (bx, by, bw, bh), 2, border_radius=10)
            txt_s = fuente_media.render(texto, True, col_texto)
            pantalla.blit(txt_s, (bx + bw // 2 - txt_s.get_width() // 2,
                                   by + bh // 2 - txt_s.get_height() // 2))

        # ── Filas de volumen ──────────────────────────────────────────────────
        pad_x   = panel_x + 36
        bar_w   = panel_w - 90
        base_y  = panel_y + 100

        for i, (nombre, vol_val) in enumerate([("Musica", vol_musica), ("Efectos", vol_efectos)]):
            seleccionado = (i == pausa_opcion)
            cy = base_y + i * 80
            label_color = (255, 240, 80) if seleccionado else (180, 190, 220)

            # Triángulo indicador
            if seleccionado:
                pts = [(panel_x + 16, cy + 5), (panel_x + 16, cy + 21), (panel_x + 27, cy + 13)]
                pygame.draw.polygon(pantalla, (255, 220, 50), pts)

            pantalla.blit(fuente_hud.render(nombre, True, label_color), (pad_x, cy))
            pct = fuente_hud.render(f"{int(vol_val * 100)}%", True, label_color)
            pantalla.blit(pct, (panel_x + panel_w - 52, cy))
            dibujar_barra_vol(vol_val, pad_x, cy + 30, bw=bar_w)

        # ── Botones Reanudar y Menú Principal ─────────────────────────────────
        btn_w, btn_h = 170, 40
        gap         = 20
        total_btns  = btn_w * 2 + gap
        btn_start_x = ANCHO // 2 - total_btns // 2
        btn_y       = panel_y + 280

        dibujar_boton("Reanudar",  btn_start_x,            btn_y, btn_w, btn_h,
                      pausa_opcion == 2, (55, 170, 75), (25, 55, 30))
        dibujar_boton("Al Menu",   btn_start_x + btn_w + gap, btn_y, btn_w, btn_h,
                      pausa_opcion == 3, (170, 80, 55), (55, 25, 20))

        # ── Línea separadora sobre instrucciones ──────────────────────────────
        sep2_y = panel_y + panel_h - 80
        pygame.draw.line(pantalla, (50, 60, 130), (panel_x + 30, sep2_y), (panel_x + panel_w - 30, sep2_y), 1)

        # ── Instrucciones (dentro del panel) ─────────────────────────────────
        hint_color = (90, 100, 155)
        fuente_hint = pygame.font.Font(None, 26)
        hints = [
            "Arriba / Abajo : navegar",
            "Izq / Der : ajustar volumen",
            "ENTER : confirmar     ESC : reanudar",
        ]
        for k, h in enumerate(hints):
            ts = fuente_hint.render(h, True, hint_color)
            pantalla.blit(ts, (ANCHO // 2 - ts.get_width() // 2, sep2_y + 10 + k * 22))

    elif estado["estado"] == ESTADO_GAME_OVER:
        # Overlay oscuro
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        pantalla.blit(overlay, (0, 0))

        txt = fuente_grande.render("GAME OVER", True, (255, 60, 60))
        pantalla.blit(txt, (ANCHO // 2 - txt.get_width() // 2, 200))
        txt2 = fuente_media.render(f"Puntaje: {puntaje_total}", True, (255, 255, 255))
        pantalla.blit(txt2, (ANCHO // 2 - txt2.get_width() // 2, 290))
        txt3 = fuente_hud.render("R = Reiniciar   ESC = Salir", True, (180, 180, 180))
        pantalla.blit(txt3, (ANCHO // 2 - txt3.get_width() // 2, 360))

    pygame.display.flip()

pygame.quit()
