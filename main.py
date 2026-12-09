"""
main.py

Programa de exemplo que usa a biblioteca (graph.py, adjacency_list.py,
adjacency_matrix.py, graph_search.py, statistics_report.py) para:
  1. Ler um grafo (com ou sem pesos, direcionado ou não) de um arquivo texto,
     na representação escolhida;
  2. Escrever, em um único arquivo de saída (--saida): estatísticas do
     grafo, tempos de execução, e (se pedidos) resultado de distância,
     de diâmetro, de caminho mínimo ponderado (Dijkstra ou Bellman-Ford) e
     de Floyd-Warshall.
  3. Opcionalmente, gerar a árvore de busca (BFS/DFS) e a árvore do
     Bellman-Ford em arquivos separados, por terem formato tabular próprio.

Uso:
    python main.py caminho/para/grafo.txt [--repr list|matrix] [--saida relatorio.txt] [--direcionado]

Exemplos:
    python main.py grafos/grafo_1.txt --repr list --saida grafo1_lista_relatorio.txt --busca bfs --inicio 1 --distancia 10 20 --diametro exato
    python main.py grafos/grafo_W_1.txt --saida grafoW1.txt --caminho-minimo 10 20 --dijkstra heap
    python main.py grafos/grafo_W_1.txt --direcionado --saida grafoW1_dir.txt --caminho-minimo 10 20
    python main.py grafos/grafo_neg.txt --direcionado --saida neg.txt --bellman-ford 5
    python main.py grafos/grafo_neg.txt --direcionado --saida neg.txt --floyd-warshall 1 5
"""

import argparse
import os
import time

from adjacency_list import AdjacencyListGraph
from adjacency_matrix import AdjacencyMatrixGraph
from graph_search import GraphSearch
from statistics_report import GraphStatistics

REPRESENTACOES = {
    "list": AdjacencyListGraph,
    "matrix": AdjacencyMatrixGraph,
}


def medir(funcao, *args, **kwargs):
    """Executa funcao(*args, **kwargs) e devolve (resultado, segundos)."""
    t0 = time.perf_counter()
    resultado = funcao(*args, **kwargs)
    return resultado, time.perf_counter() - t0


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Análise de estatísticas de um grafo.")
    parser.add_argument("arquivo_entrada", help="Arquivo texto com a descrição do grafo.")
    parser.add_argument(
        "--repr", choices=["list", "matrix"], default="list",
        help="Representação interna do grafo (padrão: list).",
    )
    parser.add_argument(
        "--saida", default="estatisticas.txt",
        help="Arquivo texto de saída com as estatísticas (padrão: estatisticas.txt).",
    )
    parser.add_argument(
        "--busca", choices=["bfs", "dfs"], default=None,
        help="Tipo de busca a executar (bfs ou dfs). Se omitido, não faz busca.",
    )
    parser.add_argument(
        "--inicio", type=int, default=None,
        help="Vértice inicial da busca (obrigatório se --busca for usado).",
    )
    parser.add_argument(
        "--distancia", type=int, nargs=2, metavar=("U", "V"), default=None,
        help="Calcula a distância (em número de arestas, ignora pesos) entre os vértices U e V.",
    )
    parser.add_argument(
        "--diametro", choices=["exato", "aprox"], default=None,
        help="Calcula o diâmetro do grafo (exato ou aproximado).",
    )
    parser.add_argument(
        "--caminho-minimo", type=int, nargs=2, metavar=("U", "V"), default=None,
        dest="caminho_minimo",
        help="Calcula a distância e o caminho mínimo ponderado entre U e V. "
             "Usa Dijkstra; se houver pesos negativos, usa Bellman-Ford automaticamente.",
    )
    parser.add_argument(
        "--dijkstra", choices=["heap", "vetor"], default="heap",
        help="Implementação do Dijkstra usada em --caminho-minimo (padrão: heap).",
    )
    # ----  ----
    parser.add_argument(
        "--direcionado", action="store_true",
        help="Trata o grafo como direcionado: cada linha 'u v [peso]' é o arco u -> v.",
    )
    parser.add_argument(
        "--bellman-ford", type=int, metavar="DEST", default=None, dest="bellman_ford",
        help="Bellman-Ford: distância e caminho mínimo de todos os vértices até DEST "
             "(aceita pesos negativos e detecta ciclo negativo).",
    )
    parser.add_argument(
        "--floyd-warshall", type=int, nargs=2, metavar=("U", "V"), default=None,
        dest="floyd_warshall",
        help="Floyd-Warshall (todos os pares, aceita pesos negativos e detecta ciclo "
             "negativo); imprime a distância e o caminho mínimo de U até V.",
    )
    return parser


def main():
    parser = criar_parser()
    args = parser.parse_args()

    classe_grafo = REPRESENTACOES[args.repr]
    grafo = classe_grafo.from_file(args.arquivo_entrada, directed=args.direcionado)
    busca = GraphSearch(grafo)
    nome_grafo = os.path.splitext(os.path.basename(args.arquivo_entrada))[0]

    # Um único arquivo de saída (args.saida) recebe estatísticas, tempos de
    # execução, distância, diâmetro, caminho mínimo e Bellman-Ford/Floyd-Warshall.
    # Só as árvores (busca e Bellman-Ford) vão para arquivos separados, por
    # terem formato tabular próprio.

    stats = GraphStatistics(grafo, busca.connected_components())
    print(stats.as_text())
    stats.write_to_file(args.saida)
    print(f"Estatísticas escritas em: {args.saida}")

    if args.busca is not None:
        if args.inicio is None:
            parser.error("--inicio é obrigatório quando --busca é usado.")

        algoritmo = busca.bfs if args.busca == "bfs" else busca.dfs
        resultado, tempo_gasto = medir(algoritmo, args.inicio)

        arquivo_busca = f"{nome_grafo}_{args.busca}.txt"
        stats.write_search_tree(resultado, arquivo_busca)
        print(f"Árvore de {args.busca.upper()} escrita em: {arquivo_busca}")
        stats.write_time(args.saida, f"{args.busca.upper()} (início={args.inicio})", tempo_gasto)

    if args.distancia is not None:
        u, v = args.distancia
        d, tempo_gasto = medir(busca.distance, u, v)

        stats.write_distance_report(u, v, d, args.saida)
        stats.write_time(args.saida, f"Distância({u},{v})", tempo_gasto)
        print(f"Distância entre {u} e {v} escrita em: {args.saida}")

    if args.caminho_minimo is not None:
        u, v = args.caminho_minimo
        #  Com pesos negativos o Dijkstra não é válido: em vez de
        # abortar, usa-se o Bellman-Ford.
        if grafo.has_negative_weight:
            print("O grafo possui pesos negativos: usando Bellman-Ford em vez de Dijkstra.")
            (d, caminho), tempo_gasto = medir(busca.shortest_path_bellman_ford, u, v)
            nome_algoritmo = "Bellman-Ford"
        else:
            (d, caminho), tempo_gasto = medir(
                busca.shortest_path, u, v, use_heap=(args.dijkstra == "heap"))
            nome_algoritmo = f"Dijkstra {args.dijkstra}"

        stats.write_shortest_path_report(u, v, d, caminho, args.saida)
        stats.write_time(args.saida, f"Caminho mínimo({u},{v}) [{nome_algoritmo}]", tempo_gasto)
        print(stats.shortest_path_text(u, v, d, caminho), end="")
        print(f"Caminho mínimo entre {u} e {v} escrito em: {args.saida}")

    # ----  Bellman-Ford: todos os vértices até DEST ----
    if args.bellman_ford is not None:
        destino = args.bellman_ford
        resultado, tempo_gasto = medir(busca.bellman_ford, destino)

        arquivo_arvore = f"{nome_grafo}_bellman_ford_{destino}.txt"
        stats.write_bellman_ford_tree(resultado, arquivo_arvore)
        stats.write_bellman_ford_report(destino, resultado, args.saida)
        stats.write_time(args.saida, f"Bellman-Ford (destino={destino})", tempo_gasto)
        print(stats.bellman_ford_text(destino, resultado), end="")
        print(f"Árvore do Bellman-Ford escrita em: {arquivo_arvore}")

    # ----  Floyd-Warshall: todos os pares ----
    if args.floyd_warshall is not None:
        u, v = args.floyd_warshall
        grafo.check_vertex(u)
        grafo.check_vertex(v)
        resultado, tempo_gasto = medir(busca.floyd_warshall)

        stats.write_floyd_warshall_report(u, v, resultado, args.saida)
        stats.write_time(args.saida, "Floyd-Warshall (todos os pares)", tempo_gasto)
        print(stats.floyd_warshall_text(u, v, resultado), end="")
        print(f"Resultado do Floyd-Warshall escrito em: {args.saida}")

    if args.diametro is not None:
        algoritmo = busca.diameter if args.diametro == "exato" else busca.diameter_approx
        d, tempo_gasto = medir(algoritmo)

        stats.write_diameter_report(d, args.diametro, args.saida)
        stats.write_time(args.saida, f"Diâmetro ({args.diametro})", tempo_gasto)
        print(f"Diâmetro escrito em: {args.saida}")


if __name__ == "__main__":
    main()
