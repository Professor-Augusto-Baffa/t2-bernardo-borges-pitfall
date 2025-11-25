import pygame
import sys, time, random, heapq
from pyswip import Prolog, Functor, Variable, Query

import pathlib
current_path = str(pathlib.Path().resolve())

elapsed_time = 0
auto_play_tempo = 0.5
auto_play = True  # desligar para controlar manualmente
show_map = False

scale = 60
size_x = 12
size_y = 12
width = size_x * scale   # Largura Janela
height = size_y * scale  # Altura Janela

player_pos = (1, 1, 'norte')
energia = 0
pontuacao = 0

# controle de retorno à origem com A*
return_mode = False
return_actions = []

mapa = [['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', ''],
        ['', '', '', '', '', '', '', '', '', '', '', '']]

visitados = []
certezas = []

pl_file = (current_path + '\\main.pl').replace('\\', '/')
prolog = Prolog()
prolog.consult(pl_file)

last_action = ""


def decisao():

    acao = ""

    acoes = list(prolog.query("executa_acao(X)"))
    if len(acoes) > 0:
        acao = acoes[0]['X']

    return acao


def exec_prolog(a):
    global last_action
    if a != "":
        list(prolog.query(a))
    last_action = a


def update_prolog():
    global player_pos, mapa, energia, pontuacao, visitados, show_map, certezas

    list(prolog.query("atualiza_obs, verifica_player"))

    x = Variable()
    y = Variable()
    visitado = Functor("visitado", 2)
    visitado_query = Query(visitado(x, y))
    visitados.clear()
    while visitado_query.nextSolution():
        visitados.append((x.value, y.value))
    visitado_query.closeQuery()

    x = Variable()
    y = Variable()
    certeza = Functor("certeza", 2)
    certeza_query = Query(certeza(x, y))
    certezas.clear()
    while certeza_query.nextSolution():
        certezas.append((x.value, y.value))
    certeza_query.closeQuery()

    if show_map:
        x = Variable()
        y = Variable()
        z = Variable()
        tile = Functor("tile", 3)
        tile_query = Query(tile(x, y, z))
        while tile_query.nextSolution():
            mapa[y.get_value() - 1][x.get_value() - 1] = str(z.value)
        tile_query.closeQuery()

    else:

        y_idx = 0
        for j in mapa:
            x_idx = 0
            for _ in j:
                mapa[y_idx][x_idx] = ''
                x_idx += 1
            y_idx += 1

        x = Variable()
        y = Variable()
        z = Variable()
        memory = Functor("memory", 3)
        memory_query = Query(memory(x, y, z))
        while memory_query.nextSolution():
            for s in z.value:

                if str(s) == 'brisa':
                    mapa[y.get_value() - 1][x.get_value() - 1] += 'P'
                elif str(s) == 'palmas':
                    mapa[y.get_value() - 1][x.get_value() - 1] += 'T'
                elif str(s) == 'passos':
                    mapa[y.get_value() - 1][x.get_value() - 1] += 'D'
                elif str(s) == 'reflexo':
                    mapa[y.get_value() - 1][x.get_value() - 1] += 'U'
                elif str(s) == 'brilho':
                    mapa[y.get_value() - 1][x.get_value() - 1] += 'O'

        memory_query.closeQuery()

    x = Variable()
    y = Variable()
    z = Variable()

    posicao = Functor("posicao", 3)
    position_query = Query(posicao(x, y, z))
    position_query.nextSolution()
    player_pos = (x.value, y.value, str(z.value))
    position_query.closeQuery()

    x = Variable()
    energia_fun = Functor("energia", 1)
    energia_query = Query(energia_fun(x))
    energia_query.nextSolution()
    energia = x.value
    energia_query.closeQuery()

    x = Variable()
    pontuacao_fun = Functor("pontuacao", 1)
    pontuacao_query = Query(pontuacao_fun(x))
    pontuacao_query.nextSolution()
    pontuacao = x.value
    pontuacao_query.closeQuery()

    # print(mapa)
    # print(player_pos)

def is_walkable(x, y):
    if x < 1 or x > size_x or y < 1 or y > size_y:
        return False

    if (x, y) not in visitados and (x, y) != (1, 1):
        return False

    row = y - 1
    col = x - 1
    if not (0 <= row < size_y and 0 <= col < size_x):
        return False

    cell = mapa[row][col]

    if (x, y) in certezas:
        # poço
        if 'P' in cell:
            return False
        # monstros
        if 'D' in cell or 'd' in cell:
            return False

    return True


def astar_path_to_origin():
    start = (player_pos[0], player_pos[1])
    goal = (1, 1)

    if start == goal:
        return [start]

    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}
    closed = set()

    while open_set:
        _, current = heapq.heappop(open_set)
        if current in closed:
            continue
        if current == goal:
            # reconstrói caminho
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            return path

        closed.add(current)
        x, y = current
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = x + dx, y + dy
            if not is_walkable(nx, ny):
                continue
            neighbor = (nx, ny)
            tentative_g = g_score[current] + 1
            if neighbor in g_score and tentative_g >= g_score[neighbor]:
                continue
            came_from[neighbor] = current
            g_score[neighbor] = tentative_g
            h = abs(nx - goal[0]) + abs(ny - goal[1])
            f = tentative_g + h
            heapq.heappush(open_set, (f, neighbor))

    return None


def path_to_actions(path, initial_dir):
    """
    Converte uma lista de posições em uma sequência de ações Prolog
    respeitando a orientação atual.
    """
    actions = []
    dir_atual = initial_dir
    ordem = ['norte', 'leste', 'sul', 'oeste']

    for (x, y), (nx, ny) in zip(path[:-1], path[1:]):
        if nx > x:
            alvo = 'leste'
        elif nx < x:
            alvo = 'oeste'
        elif ny > y:
            alvo = 'norte'
        else:
            alvo = 'sul'

        i = ordem.index(dir_atual)
        j = ordem.index(alvo)
        diff = (j - i) % 4

        if diff == 1:
            actions.append("virar_direita")
        elif diff == 3:
            actions.append("virar_esquerda")
        elif diff == 2:
            actions.append("virar_direita")
            actions.append("virar_direita")

        dir_atual = alvo
        actions.append("andar")

    return actions


def iniciar_retorno_origem():
    """
    Inicializa o modo de retorno à origem usando A* para encontrar o menor caminho
    conhecido e seguro até (1,1).
    """
    global return_mode, return_actions

    # garante que o mapa/memória estejam atualizados
    update_prolog()

    path = astar_path_to_origin()
    if not path or len(path) <= 1:
        # nenhum caminho útil encontrado
        return_mode = False
        return_actions = []
        return

    actions = path_to_actions(path, player_pos[2])
    return_actions = actions
    return_mode = True


def executar_retorno_origem():
    """
    Executa passo a passo as ações geradas para o retorno à origem.
    """
    global return_mode, return_actions

    if not return_actions:
        return_mode = False
        return

    a = return_actions.pop(0)
    exec_prolog(a)
    update_prolog()

    # se morrer no caminho, encerra o modo retorno
    if player_pos[2] == 'morto':
        return_mode = False


def load():
    global sys_font, clock, img_wall, img_grass, img_start, img_finish, img_path
    global img_gold, img_health, img_pit, img_bat, img_enemy1, img_enemy2, img_floor
    global bw_img_gold, bw_img_health, bw_img_pit, bw_img_bat, bw_img_enemy1, bw_img_enemy2, bw_img_floor
    global img_player_up, img_player_down, img_player_left, img_player_right, img_tomb

    sys_font = pygame.font.Font(pygame.font.get_default_font(), 20)
    clock = pygame.time.Clock()

    img_wall = pygame.image.load('wall.jpg')
    img_wall_size = (width / size_x, height / size_y)
    img_wall = pygame.transform.scale(img_wall, img_wall_size)

    img_player_up = pygame.image.load('player_up.png')
    img_player_up_size = (width / size_x, height / size_y)
    img_player_up = pygame.transform.scale(img_player_up, img_player_up_size)

    img_player_down = pygame.image.load('player_down.png')
    img_player_down_size = (width / size_x, height / size_y)
    img_player_down = pygame.transform.scale(img_player_down, img_player_down_size)

    img_player_left = pygame.image.load('player_left.png')
    img_player_left_size = (width / size_x, height / size_y)
    img_player_left = pygame.transform.scale(img_player_left, img_player_left_size)

    img_player_right = pygame.image.load('player_right.png')
    img_player_right_size = (width / size_x, height / size_y)
    img_player_right = pygame.transform.scale(img_player_right, img_player_right_size)

    img_tomb = pygame.image.load('tombstone.png')
    img_tomb_size = (width / size_x, height / size_y)
    img_tomb = pygame.transform.scale(img_tomb, img_tomb_size)

    img_grass = pygame.image.load('grass.jpg')
    img_grass_size = (width / size_x, height / size_y)
    img_grass = pygame.transform.scale(img_grass, img_grass_size)

    img_floor = pygame.image.load('floor.png')
    img_floor_size = (width / size_x, height / size_y)
    img_floor = pygame.transform.scale(img_floor, img_floor_size)

    img_gold = pygame.image.load('gold.png')
    img_gold_size = (width / size_x, height / size_y)
    img_gold = pygame.transform.scale(img_gold, img_gold_size)

    img_pit = pygame.image.load('pit.png')
    img_pit_size = (width / size_x, height / size_y)
    img_pit = pygame.transform.scale(img_pit, img_pit_size)

    img_enemy1 = pygame.image.load('enemy1.png')
    img_enemy1_size = (width / size_x, height / size_y)
    img_enemy1 = pygame.transform.scale(img_enemy1, img_enemy1_size)

    img_enemy2 = pygame.image.load('enemy2.png')
    img_enemy2_size = (width / size_x, height / size_y)
    img_enemy2 = pygame.transform.scale(img_enemy2, img_enemy2_size)

    img_bat = pygame.image.load('bat.png')
    img_bat_size = (width / size_x, height / size_y)
    img_bat = pygame.transform.scale(img_bat, img_bat_size)

    img_health = pygame.image.load('health.png')
    img_health_size = (width / size_x, height / size_y)
    img_health = pygame.transform.scale(img_health, img_health_size)

    bw_img_floor = pygame.image.load('bw_floor.png')
    bw_img_floor_size = (width / size_x, height / size_y)
    bw_img_floor = pygame.transform.scale(bw_img_floor, bw_img_floor_size)

    bw_img_gold = pygame.image.load('bw_gold.png')
    bw_img_gold_size = (width / size_x, height / size_y)
    bw_img_gold = pygame.transform.scale(bw_img_gold, bw_img_gold_size)

    bw_img_pit = pygame.image.load('bw_pit.png')
    bw_img_pit_size = (width / size_x, height / size_y)
    bw_img_pit = pygame.transform.scale(bw_img_pit, bw_img_pit_size)

    bw_img_enemy1 = pygame.image.load('bw_enemy1.png')
    bw_img_enemy1_size = (width / size_x, height / size_y)
    bw_img_enemy1 = pygame.transform.scale(bw_img_enemy1, bw_img_enemy1_size)

    bw_img_enemy2 = pygame.image.load('bw_enemy2.png')
    bw_img_enemy2_size = (width / size_x, height / size_y)
    bw_img_enemy2 = pygame.transform.scale(bw_img_enemy2, bw_img_enemy2_size)

    bw_img_bat = pygame.image.load('bw_bat.png')
    bw_img_bat_size = (width / size_x, height / size_y)
    bw_img_bat = pygame.transform.scale(bw_img_bat, bw_img_bat_size)

    bw_img_health = pygame.image.load('bw_health.png')
    bw_img_health_size = (width / size_x, height / size_y)
    bw_img_health = pygame.transform.scale(bw_img_health, bw_img_health_size)


def update(dt, screen):

    global elapsed_time, return_mode

    elapsed_time += dt

    if (elapsed_time / 1000) > auto_play_tempo:

        if auto_play and player_pos[2] != 'morto':
            if return_mode:
                executar_retorno_origem()
            else:
                a = decisao()
                if a == "voltar":
                    iniciar_retorno_origem()
                elif a != "":
                    exec_prolog(a)
                    update_prolog()

        elapsed_time = 0


def key_pressed(event):

    global show_map
    # leitura do teclado
    if event.type == pygame.KEYDOWN:

        if not auto_play and player_pos[2] != 'morto':
            if event.key == pygame.K_LEFT:  # tecla esquerda
                exec_prolog("virar_esquerda")
                update_prolog()

            elif event.key == pygame.K_RIGHT:  # tecla direita
                exec_prolog("virar_direita")
                update_prolog()

            elif event.key == pygame.K_UP:  # tecla cima
                exec_prolog("andar")
                update_prolog()

            if event.key == pygame.K_SPACE:
                exec_prolog("pegar")
                update_prolog()

        if event.key == pygame.K_m:
            show_map = not show_map
            update_prolog()


def draw_screen(screen):

    screen.fill((0, 0, 0))

    y = 0
    for j in mapa:
        x = 0
        for _ in j:

            if (x + 1, 12 - y) in visitados:
                screen.blit(img_floor, (x * img_floor.get_width(), y * img_floor.get_height()))
            else:
                screen.blit(bw_img_floor, (x * bw_img_floor.get_width(), y * bw_img_floor.get_height()))

            if mapa[11 - y][x].find('P') > -1:
                if (x + 1, 12 - y) in certezas:
                    screen.blit(img_pit, (x * img_pit.get_width(), y * img_pit.get_height()))
                else:
                    screen.blit(bw_img_pit, (x * bw_img_pit.get_width(), y * bw_img_pit.get_height()))

            if mapa[11 - y][x].find('T') > -1:
                if (x + 1, 12 - y) in certezas:
                    screen.blit(img_bat, (x * img_bat.get_width(), y * img_bat.get_height()))
                else:
                    screen.blit(bw_img_bat, (x * bw_img_bat.get_width(), y * bw_img_bat.get_height()))

            if mapa[11 - y][x].find('D') > -1:
                if (x + 1, 12 - y) in certezas:
                    screen.blit(img_enemy1, (x * img_enemy1.get_width(), y * img_enemy1.get_height()))
                else:
                    screen.blit(bw_img_enemy1, (x * bw_img_enemy1.get_width(), y * bw_img_enemy1.get_height()))

            if mapa[11 - y][x].find('d') > -1:
                if (x + 1, 12 - y) in certezas:
                    screen.blit(img_enemy2, (x * img_enemy2.get_width(), y * img_enemy2.get_height()))
                else:
                    screen.blit(bw_img_enemy2, (x * bw_img_enemy2.get_width(), y * bw_img_enemy2.get_height()))

            if mapa[11 - y][x].find('U') > -1:
                if (x + 1, 12 - y) in certezas:
                    screen.blit(img_health, (x * img_health.get_width(), y * img_health.get_height()))
                else:
                    screen.blit(bw_img_health, (x * bw_img_health.get_width(), y * bw_img_health.get_height()))

            if mapa[11 - y][x].find('O') > -1:
                if (x + 1, 12 - y) in certezas:
                    screen.blit(img_gold, (x * img_gold.get_width(), y * img_gold.get_height()))
                else:
                    screen.blit(bw_img_gold, (x * bw_img_gold.get_width(), y * bw_img_gold.get_height()))

            if x == player_pos[0] - 1 and y == 12 - player_pos[1]:
                if player_pos[2] == 'norte':
                    screen.blit(img_player_up, (x * img_player_up.get_width(), y * img_player_up.get_height()))
                elif player_pos[2] == 'sul':
                    screen.blit(img_player_down, (x * img_player_down.get_width(), y * img_player_down.get_height()))
                elif player_pos[2] == 'leste':
                    screen.blit(img_player_right, (x * img_player_right.get_width(), y * img_player_right.get_height()))
                elif player_pos[2] == 'oeste':
                    screen.blit(img_player_left, (x * img_player_left.get_width(), y * img_player_left.get_height()))
                else:
                    screen.blit(img_tomb, (x * img_tomb.get_width(), y * img_tomb.get_height()))
            x += 1
        y += 1

    t = sys_font.render("Pontuação: " + str(pontuacao), False, (255, 255, 255))
    screen.blit(t, t.get_rect(top=height + 5, left=40))

    t = sys_font.render(last_action, False, (255, 255, 255))
    screen.blit(t, t.get_rect(top=height + 5, left=width / 2 - 40))

    t = sys_font.render("Energia: " + str(energia), False, (255, 255, 255))
    screen.blit(t, t.get_rect(top=height + 5, left=width - 140))


def main_loop(screen):
    global clock
    running = True

    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
                break

            key_pressed(e)

        # Calcula tempo transcorrido desde a última atualização
        dt = clock.tick()

        # Atualiza posição dos objetos da tela
        update(dt, screen)

        # Desenha objetos na tela
        draw_screen(screen)

        # Pygame atualiza o seu estado
        pygame.display.update()


update_prolog()

pygame.init()
pygame.display.set_caption('INF1771 Trabalho 2 - Agente Lógico')
screen = pygame.display.set_mode((width, height + 30))
load()

main_loop(screen)
pygame.quit()