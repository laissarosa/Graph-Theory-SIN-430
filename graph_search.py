"""
graph_search.py

Classe GraphSearch: todas as buscas e algoritmos construídos sobre elas
(BFS, DFS, Dijkstra, Bellman-Ford, Floyd-Warshall, componentes conexas,
distância e diâmetro). Recebe um Graph e usa apenas a sua interface pública,
então funciona com qualquer representação e com grafos direcionados ou não.

O Dijkstra é uma busca de melhor-primeiro (a BFS é o caso de pesos iguais a 1).
Ele é escrito uma única vez, em dijkstra(). O que muda entre as duas
versões é só como as estimativas de distância são guardadas e o mínimo é
extraído, e isso é isolado em dois pares de métodos privados:
    vetor: _vector_pop   (varredura linear)         -> O(n^2 + m)
    heap : _heap_pop / _heap_decrease (heap binário
           com vetor de posições, decrease-key)     -> O((n + m) log n)

 Grafos direcionados: BFS, DFS e Dijkstra seguem os arcos de SAÍDA
(neighbors / weighted_neighbors) e por isso já funcionam sem alterações.
Novidades: Bellman-Ford (pesos negativos, detecção de ciclo negativo),
Floyd-Warshall (todos os pares) e componentes fracamente conexas.
"""

from collections import deque
from typing import Dict, List, Optional, Set, Tuple

from graph import Graph


class GraphSearch:
    """Buscas e caminhos mínimos sobre um Graph."""

    INF = float("inf")

    def __init__(self, graph: Graph):
        self._graph = graph

    # ---- Buscas sem pesos ----

    def bfs(self, start: int) -> Dict:
        """
        Busca em largura (ignora pesos). Retorna {'parent': ..., 'level': ...}
        apenas com os vértices alcançáveis de start (pai da raiz = None).
        Em grafos direcionados segue os arcos de saída.
        """
        g = self._graph
        g.check_vertex(start)
        parent: Dict[int, Optional[int]] = {start: None}
        level: Dict[int, int] = {start: 0}
        queue = deque([start])

        while queue:
            u = queue.popleft()
            for w in g.neighbors(u):
                if w not in level:
                    level[w] = level[u] + 1
                    parent[w] = u
                    queue.append(w)

        return {"parent": parent, "level": level}

    def dfs(self, start: int) -> Dict:
        """
        Busca em profundidade iterativa (evita o limite de recursão do Python).
        O pai de um vértice é definido quando ele é desempilhado (visitado de
        fato), o que garante uma árvore de DFS verdadeira. Em grafos
        direcionados segue os arcos de saída.
        """
        g = self._graph
        g.check_vertex(start)
        parent: Dict[int, Optional[int]] = {}
        level: Dict[int, int] = {}
        stack = [(start, None)]  # (vértice, quem o empilhou)

        while stack:
            u, pai = stack.pop()
            if u in parent:  # já visitado por outro caminho
                continue
            parent[u] = pai
            level[u] = 0 if pai is None else level[pai] + 1
            for w in g.neighbors(u):
                if w not in parent:
                    stack.append((w, u))

        return {"parent": parent, "level": level}

    # ---- Algoritmos construídos sobre a BFS ----

    def connected_components(self) -> List[List[int]]:
        """
        Componentes conexas, da maior para a menor.

         Em grafos direcionados são as componentes FRACAMENTE conexas
        (conexas se a direção dos arcos é ignorada). Uma BFS só pelos arcos de
        saída não serviria: ela devolve o conjunto de vértices alcançáveis,
        que pode se sobrepor a outros e não é uma partição do grafo.
        """
        visited: Set[int] = set()
        components: List[List[int]] = []

        for v in range(1, self._graph.num_vertices + 1):
            if v not in visited:
                component = self._bfs_set([v], self._weak_neighbors)
                visited.update(component)
                components.append(component)

        components.sort(key=len, reverse=True)
        return components

    def distance(self, u: int, v: int) -> Optional[int]:
        """
        Distância em número de arestas (BFS, ignora pesos); None se não há caminho.
        Em grafos direcionados é a distância de u para v (seguindo os arcos).
        """
        self._graph.check_vertex(u)
        self._graph.check_vertex(v)
        return self.bfs(u)["level"].get(v)

    def diameter(self) -> int:
        """
        Diâmetro exato: maior distância (em arestas) entre vértices conectados.
        Em grafos direcionados, maior distância finita de u para v.
        """
        return max(max(self.bfs(v)["level"].values())
                   for v in range(1, self._graph.num_vertices + 1))

    def diameter_approx(self) -> int:
        """
        Diâmetro aproximado com duas BFS (limite inferior do valor exato).
         Em grafos direcionados continua sendo um limite inferior
        (toda BFS mede distâncias reais), mas a heurística das duas BFS só
        tem boa justificativa em grafos não direcionados.
        """
        nivel_a = self.bfs(1)["level"]
        a = max(nivel_a, key=nivel_a.get)
        return max(self.bfs(a)["level"].values())

    # ---- Caminhos mínimos ponderados: Dijkstra ----

    def dijkstra(self, start: int, use_heap: bool = True) -> Dict:
        """
        Dijkstra a partir de start, com heap (use_heap=True) ou com vetor.
        O laço principal é o mesmo nos dois casos. Em grafos direcionados
        segue os arcos de saída.

        Retorna {'dist': {v: distância}, 'parent': {v: pai}} apenas com os
        vértices alcançáveis (a árvore de caminhos mínimos).
        Lança ValueError se houver peso negativo (use bellman_ford ou
        floyd_warshall nesse caso).
        """
        g = self._graph
        g.check_vertex(start)
        if g.has_negative_weight:
            raise ValueError(
                "O grafo possui arestas com peso negativo: o Dijkstra não é "
                "aplicável. Use bellman_ford() ou floyd_warshall().")

        n = g.num_vertices
        dist: List[float] = [self.INF] * (n + 1)  # índice 0 não é usado
        parent: List[Optional[int]] = [None] * (n + 1)

        if use_heap:
            heap: List[int] = []
            pos: List[int] = [-1] * (n + 1)
            pop_min = lambda: self._heap_pop(dist, heap, pos)
            decrease = lambda v, d: self._heap_decrease(dist, heap, pos, v, d)
        else:
            done: List[bool] = [False] * (n + 1)
            pop_min = lambda: self._vector_pop(dist, done)
            decrease = dist.__setitem__

        decrease(start, 0.0)
        while (item := pop_min()) is not None:
            u, d = item
            for w, peso in g.weighted_neighbors(u):
                nova = d + peso
                if nova < dist[w]:
                    decrease(w, nova)
                    parent[w] = u

        alcancaveis = {v: d for v, d in enumerate(dist) if d < self.INF}
        return {"dist": alcancaveis, "parent": {v: parent[v] for v in alcancaveis}}

    def shortest_path(self, u: int, v: int, use_heap: bool = True) -> Tuple[Optional[float], Optional[List[int]]]:
        """Distância e caminho mínimo de u até v (Dijkstra); (None, None) se não há."""
        self._graph.check_vertex(v)
        tree = self.dijkstra(u, use_heap)
        if v not in tree["dist"]:
            return None, None
        return tree["dist"][v], self.path_from_parents(tree["parent"], v)

    @staticmethod
    def path_from_parents(parent: Dict[int, Optional[int]],
                          target: int) -> Optional[List[int]]:
        """Reconstrói o caminho raiz -> target a partir do mapa de pais."""
        if target not in parent:
            return None
        caminho: List[int] = []
        atual: Optional[int] = target
        while atual is not None:
            caminho.append(atual)
            atual = parent[atual]
        caminho.reverse()
        return caminho

    # ---- Dijkstra com vetor: mínimo por varredura linear ----

    @staticmethod
    def _vector_pop(dist: List[float], done: List[bool]) -> Optional[Tuple[int, float]]:
        """Remove e devolve (v, dist) do vértice não finalizado de menor estimativa."""
        melhor, u = GraphSearch.INF, -1
        for v in range(1, len(dist)):
            if not done[v] and dist[v] < melhor:
                melhor, u = dist[v], v
        if u == -1:  # os restantes são inalcançáveis
            return None
        done[u] = True
        return u, melhor

    # ---- Dijkstra com heap: heap binário com decrease-key ----
    # heap guarda vértices; pos[v] é a posição de v no heap (-1 se ausente).
    # Com pos, diminuir a chave de v custa O(log n), sem entradas repetidas.

    @staticmethod
    def _heap_decrease(dist: List[float], heap: List[int], pos: List[int], v: int, new_dist: float) -> None:
        dist[v] = new_dist
        if pos[v] == -1:  # ainda não está no heap: insere no fim
            heap.append(v)
            pos[v] = len(heap) - 1
        GraphSearch._sift_up(dist, heap, pos, pos[v])

    @staticmethod
    def _heap_pop(dist: List[float], heap: List[int], pos: List[int]) -> Optional[Tuple[int, float]]:
        if not heap:
            return None
        topo = heap[0]
        ultimo = heap.pop()
        pos[topo] = -1
        if heap:
            heap[0] = ultimo
            pos[ultimo] = 0
            GraphSearch._sift_down(dist, heap, pos, 0)
        return topo, dist[topo]

    @staticmethod
    def _sift_up(dist: List[float], heap: List[int], pos: List[int], i: int) -> None:
        v = heap[i]
        dv = dist[v]
        while i > 0:
            pai = (i - 1) // 2
            vp = heap[pai]
            if dist[vp] <= dv:
                break
            heap[i] = vp
            pos[vp] = i
            i = pai
        heap[i] = v
        pos[v] = i

    @staticmethod
    def _sift_down(dist: List[float], heap: List[int], pos: List[int], i: int) -> None:
        tamanho = len(heap)
        v = heap[i]
        dv = dist[v]
        while True:
            filho = 2 * i + 1
            if filho >= tamanho:
                break
            if filho + 1 < tamanho and dist[heap[filho + 1]] < dist[heap[filho]]:
                filho += 1
            vf = heap[filho]
            if dist[vf] >= dv:
                break
            heap[i] = vf
            pos[vf] = i
            i = filho
        heap[i] = v
        pos[v] = i


    def bellman_ford(self, target: int) -> Dict:
 
        g = self._graph
        g.check_vertex(target)
        n = g.num_vertices

        dist: List[float] = [self.INF] * (n + 1)
        succ: List[Optional[int]] = [None] * (n + 1)
        dist[target] = 0.0  

        changed: List[int] = [target]  
        for _ in range(n):  
            if not changed:  # otimização: nada mudou, já convergiu
                break
            changed = self._bellman_ford_round(dist, succ, changed)

        # Se após a iteração n ainda há mudanças, existe ciclo negativo.
        negative_cycle = bool(changed)

        infinitos: Set[int] = set()
        if negative_cycle:
            # Em 'changed' há ao menos um vértice de cada ciclo negativo que
            # alcança target. Quem alcança esses vértices tem distância -inf.
            infinitos = set(self._bfs_set(changed, g.predecessors))

        validos = [v for v in range(1, n + 1)
                   if dist[v] < self.INF and v not in infinitos]
        return {
            "dist": {v: dist[v] for v in validos},
            "parent": {v: succ[v] for v in validos},
            "negative_cycle": negative_cycle,
            "negative_infinity": infinitos,
        }

    def _bellman_ford_round(self, dist: List[float], succ: List[Optional[int]],
                            changed: List[int]) -> List[int]:
        """
         Uma iteração do Bellman-Ford. Para cada w em 'changed',
        tenta melhorar cada predecessor v pelo arco v -> w de peso c:
        dist[v] > dist[w] + c. Devolve os vértices que melhoraram (sem repetir,
        na ordem em que melhoraram).
        """
        g = self._graph
        proximos: Dict[int, None] = {}  
        for w in changed:
            dw = dist[w]
            for v, custo in g.weighted_predecessors(w):
                nova = dw + custo
                if nova < dist[v]:
                    dist[v] = nova
                    succ[v] = w
                    proximos[v] = None
        return list(proximos)

    @staticmethod
    def path_to_root(parent: Dict[int, Optional[int]],
                     source: int) -> Optional[List[int]]:
      
        if source not in parent:
            return None
        caminho: List[int] = []
        atual: Optional[int] = source
        while atual is not None:
            caminho.append(atual)
            atual = parent[atual]
        return caminho

    def shortest_path_bellman_ford(self, u: int, v: int) -> Tuple[Optional[float], Optional[List[int]]]:
      
        self._graph.check_vertex(u)
        resultado = self.bellman_ford(v)
        if u in resultado["negative_infinity"]:
            return -self.INF, None
        if u not in resultado["dist"]:
            return None, None
        return resultado["dist"][u], self.path_to_root(resultado["parent"], u)


    def floyd_warshall(self) -> Dict:
        """
        Floyd-Warshall: distância e caminho mínimo entre todos os pares.
        Aceita pesos negativos. Complexidade O(n^3) de tempo.

        Otimização de memória: a recorrência D^k[i][j] = min(D^(k-1)[i][j],
        D^(k-1)[i][k] + D^(k-1)[k][j]) usa só a linha e a coluna k da
        iteração anterior, que não mudam durante a iteração k (D[k][k] = 0).
        Logo uma única matriz D, atualizada no lugar, basta: O(n^2) de
        memória em vez de O(n^3). A matriz pred guarda a árvore de caminhos
        mínimos de cada origem: pred[i][j] é o predecessor de j no caminho
        mínimo que sai de i.

        Ciclo negativo: existe se algum D[i][i] < 0. A checagem é feita ao
        fim de cada iteração k (custo O(n)) e o algoritmo para na primeira
        detecção, o que também evita que os valores cresçam sem limite.
        """
        g = self._graph
        n = g.num_vertices

        dist: List[List[float]] = [[self.INF] * (n + 1) for _ in range(n + 1)]
        pred: List[List[int]] = [[0] * (n + 1) for _ in range(n + 1)]  # 0 = sem predecessor

        for u in range(1, n + 1):
            dist[u][u] = 0.0
            for v, peso in g.weighted_neighbors(u):
                dist[u][v] = peso
                pred[u][v] = u

        negative_cycle = False
        for k in range(1, n + 1):
            dist_k, pred_k = dist[k], pred[k]
            for i in range(1, n + 1):
                dik = dist[i][k]
                if dik == self.INF:  # i não chega em k: nada a melhorar por k
                    continue
                dist_i, pred_i = dist[i], pred[i]
                for j in range(1, n + 1):
                    nova = dik + dist_k[j]
                    if nova < dist_i[j]:
                        dist_i[j] = nova
                        pred_i[j] = pred_k[j]  # entra em j pelo mesmo predecessor de k -> j
            if any(dist[v][v] < 0 for v in range(1, n + 1)):
                negative_cycle = True
                break

        return {"dist": dist, "parent": pred, "negative_cycle": negative_cycle}

    @staticmethod
    def _floyd_check(resultado: Dict) -> None:
        if resultado["negative_cycle"]:
            raise ValueError(
                "O grafo possui ciclo negativo: as distâncias não estão definidas.")

    @staticmethod
    def floyd_warshall_distance(resultado: Dict, u: int, v: int) -> Optional[float]:
        GraphSearch._floyd_check(resultado)
        d = resultado["dist"][u][v]
        return None if d == GraphSearch.INF else d

    @staticmethod
    def floyd_warshall_path(resultado: Dict, u: int, v: int) -> Optional[List[int]]:
        GraphSearch._floyd_check(resultado)
        if resultado["dist"][u][v] == GraphSearch.INF:
            return None
        pred = resultado["parent"][u]
        caminho = [v]
        atual = v
        while atual != u:  # sobe pela árvore de u até chegar em u
            atual = pred[atual]
            caminho.append(atual)
        caminho.reverse()
        return caminho

    @staticmethod
    def floyd_warshall_tree(resultado: Dict, source: int) -> Dict[int, Optional[int]]:
        GraphSearch._floyd_check(resultado)
        n = len(resultado["dist"]) - 1
        dist, pred = resultado["dist"][source], resultado["parent"][source]
        return {v: (pred[v] or None) for v in range(1, n + 1) if dist[v] < GraphSearch.INF}

    # =====================================================================
    #  Componentes fracamente conexas (auxiliares de connected_components)
    # =====================================================================

    def _weak_neighbors(self, v: int) -> List[int]:
        """
         Vizinhos de v ignorando a direção dos arcos: saída + entrada.
        Em grafos não direcionados é o mesmo que neighbors(v).
        """
        g = self._graph
        if g.directed:
            return g.neighbors(v) + g.predecessors(v)
        return g.neighbors(v)

    def _bfs_set(self, seeds: List[int], neighbors_fn) -> List[int]:
        """
        BFS auxiliar de uso geral: devolve, na ordem de visita, todos os
        vértices alcançáveis a partir de 'seeds' (inclusive elas) andando pela
        vizinhança dada por neighbors_fn(v). Vale para várias sementes e para
        qualquer sentido: arcos de entrada, de saída ou ambos. O(n + m).
        """
        vistos = dict.fromkeys(seeds)  # dict como conjunto ordenado
        fila = deque(vistos)
        while fila:
            u = fila.popleft()
            for w in neighbors_fn(u):
                if w not in vistos:
                    vistos[w] = None
                    fila.append(w)
        return list(vistos)
