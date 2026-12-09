"""
adjacency_list.py

Implementação de grafo (direcionado ou não, com ou sem pesos) usando lista de adjacência.
"""

from typing import Dict, List, Optional, Tuple

from graph import Graph


class AdjacencyListGraph(Graph):
    """
    Lista em que cada posição contém um dicionário {vizinho: peso}.
    O dicionário garante a unicidade das arestas e guarda o peso de cada uma.

     Em grafos direcionados mantém-se também a lista REVERSA _radj
    (_radj[v] = {predecessor: peso}), atualizada em O(1) a cada inserção.
    Ela permite consultar os arcos de entrada de v sem varrer o grafo.
    Em grafos não direcionados _adj já é simétrico, então _radj não é criada
    (não gasta memória) e os predecessores são os próprios vizinhos.
    """

    def __init__(self, num_vertices: int, directed: bool = False):
        super().__init__(num_vertices, directed)
        self._adj: List[Dict[int, float]] = [dict() for _ in range(num_vertices + 1)]
        self._radj: Optional[List[Dict[int, float]]] = (
            [dict() for _ in range(num_vertices + 1)] if directed else None
        )

    def _get_weight(self, u: int, v: int) -> Optional[float]:
        return self._adj[u].get(v)

    def _set_weight(self, u: int, v: int, weight: float) -> None:
        # Grava só o arco u -> v; a simetria é responsabilidade de Graph.add_edge.
        self._adj[u][v] = weight
        if self._radj is not None: 
            self._radj[v][u] = weight

    def neighbors(self, v: int) -> List[int]:
        """Vizinhos de saída de v."""
        self.check_vertex(v)
        return list(self._adj[v])

    def weighted_neighbors(self, v: int) -> List[Tuple[int, float]]:
        """Pares (vizinho de saída, peso) de v."""
        self.check_vertex(v)
        return list(self._adj[v].items())

    def weighted_predecessors(self, v: int) -> List[Tuple[int, float]]:
        """Pares (predecessor, peso) de v, em O(grau de entrada)."""
        self.check_vertex(v)
        origem = self._radj if self.directed else self._adj
        return list(origem[v].items())
