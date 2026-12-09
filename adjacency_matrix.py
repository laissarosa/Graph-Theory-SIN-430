"""
adjacency_matrix.py

Implementação de grafo (direcionado ou não, com ou sem pesos) usando matriz de adjacência.
"""

from typing import Dict, List, Optional, Tuple

from graph import Graph


class AdjacencyMatrixGraph(Graph):
    """Representação de grafo por matriz de adjacência."""

    def __init__(self, num_vertices: int, directed: bool = False):
        super().__init__(num_vertices, directed)
        n = num_vertices + 1
        # _matrix[u][v] == 1 se existe o arco u -> v. Um peso 0.0 é válido,
        # por isso a existência da aresta não pode ser inferida do peso.
        # No caso não direcionado, Graph.add_edge grava os dois sentidos.
        self._matrix: List[bytearray] = [bytearray(n) for _ in range(n)]
        # Pesos só das arestas existentes. Não direcionado: chave
        # (min(u, v), max(u, v)). Direcionado: chave (u, v).
        self._weights: Dict[Tuple[int, int], float] = {}

    def _key(self, u: int, v: int) -> Tuple[int, int]:
        #  Deixou de ser estático: a chave depende de self.directed.
        if self.directed or u < v:
            return (u, v)
        return (v, u)

    def _get_weight(self, u: int, v: int) -> Optional[float]:
        if not self._matrix[u][v]:
            return None
        return self._weights[self._key(u, v)]

    def _set_weight(self, u: int, v: int, weight: float) -> None:
        self._matrix[u][v] = 1
        self._weights[self._key(u, v)] = weight

    def neighbors(self, v: int) -> List[int]:
        """Vizinhos de saída de v."""
        self.check_vertex(v)
        row = self._matrix[v]
        return [w for w in range(1, self.num_vertices + 1) if row[w]]

    def weighted_neighbors(self, v: int) -> List[Tuple[int, float]]:
        """Pares (vizinho de saída, peso) de v."""
        self.check_vertex(v)
        row = self._matrix[v]
        pesos = self._weights
        return [
            (w, pesos[self._key(v, w)])
            for w in range(1, self.num_vertices + 1)
            if row[w]
        ]

    def weighted_predecessors(self, v: int) -> List[Tuple[int, float]]:
        """
         Pares (predecessor, peso) de v: varre a COLUNA v da matriz,
        O(n). No não direcionado a matriz é simétrica e o resultado coincide
        com weighted_neighbors(v).
        """
        self.check_vertex(v)
        matriz = self._matrix
        pesos = self._weights
        return [
            (u, pesos[self._key(u, v)])
            for u in range(1, self.num_vertices + 1)
            if matriz[u][v]
        ]
