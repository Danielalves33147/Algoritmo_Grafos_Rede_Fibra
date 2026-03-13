import csv
import math
import heapq
import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
from itertools import combinations


class Bairro:
    def __init__(
        self,
        id_,
        nome,
        x,
        y,
        clientes_potenciais,
        dist_centro,
        dificuldade_obra,
        tipo_regiao,
        tem_caixa_distribuicao,
        demanda_mbps,
        risco_manutencao,
        prioridade_estrategica,
        receita_media_cliente,
        indice_inadimplencia,
    ):
        self.id = id_
        self.nome = nome
        self.x = x
        self.y = y
        self.clientes_potenciais = clientes_potenciais
        self.dist_centro = dist_centro
        self.dificuldade_obra = dificuldade_obra
        self.tipo_regiao = tipo_regiao
        self.tem_caixa_distribuicao = tem_caixa_distribuicao
        self.demanda_mbps = demanda_mbps
        self.risco_manutencao = risco_manutencao
        self.prioridade_estrategica = prioridade_estrategica
        self.receita_media_cliente = receita_media_cliente
        self.indice_inadimplencia = indice_inadimplencia

    def retorno_estimado(self):
        return round(
            self.clientes_potenciais
            * self.receita_media_cliente
            * (1 - self.indice_inadimplencia),
            2,
        )


class Ligacao:
    def __init__(self, origem, destino, distancia, custo):
        self.origem = origem
        self.destino = destino
        self.distancia = distancia
        self.custo = custo
        self.selecionada = False


class ConfigEmpresa:
    def __init__(
        self,
        custo_base_ativacao,
        custo_por_unidade_distancia,
        raio_max_conexao,
        desconto_caixa_distribuicao,
        teto_custo_economico,
    ):
        self.custo_base_ativacao = custo_base_ativacao
        self.custo_por_unidade_distancia = custo_por_unidade_distancia
        self.raio_max_conexao = raio_max_conexao
        self.desconto_caixa_distribuicao = desconto_caixa_distribuicao
        self.teto_custo_economico = teto_custo_economico


def carregar_bairros(caminho):
    bairros = {}

    with open(caminho, newline="", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            id_ = int(linha["id"])
            bairros[id_] = Bairro(
                id_=id_,
                nome=linha["nome"].strip(),
                x=int(linha["x"]),
                y=int(linha["y"]),
                clientes_potenciais=int(linha["clientes_potenciais"]),
                dist_centro=float(linha["dist_centro"]),
                dificuldade_obra=float(linha["dificuldade_obra"]),
                tipo_regiao=linha["tipo_regiao"].strip().upper(),
                tem_caixa_distribuicao=linha["tem_caixa_distribuicao"].strip().upper() == "SIM",
                demanda_mbps=float(linha["demanda_mbps"]),
                risco_manutencao=float(linha["risco_manutencao"]),
                prioridade_estrategica=int(linha["prioridade_estrategica"]),
                receita_media_cliente=float(linha["receita_media_cliente"]),
                indice_inadimplencia=float(linha["indice_inadimplencia"]),
            )

    return bairros


def carregar_config(caminho):
    with open(caminho, newline="", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)
        linha = next(leitor)

        return ConfigEmpresa(
            custo_base_ativacao=float(linha["custo_base_ativacao"]),
            custo_por_unidade_distancia=float(linha["custo_por_unidade_distancia"]),
            raio_max_conexao=float(linha["raio_max_conexao"]),
            desconto_caixa_distribuicao=float(linha["desconto_caixa_distribuicao"]),
            teto_custo_economico=float(linha["teto_custo_economico"]),
        )


def calcular_distancia(b1, b2):
    return math.sqrt((b2.x - b1.x) ** 2 + (b2.y - b1.y) ** 2)


def fator_tipo_regiao(tipo1, tipo2):
    if tipo1 == "RESIDENCIAL" and tipo2 == "RESIDENCIAL":
        return 1.10
    if tipo1 == "COMERCIAL" or tipo2 == "COMERCIAL":
        return 0.95
    return 1.00


def calcular_custo_ligacao(b1, b2, distancia, config, tipo_grafo):
    media_dificuldade = (b1.dificuldade_obra + b2.dificuldade_obra) / 2.0
    media_risco = (b1.risco_manutencao + b2.risco_manutencao) / 2.0
    fator_tipo = fator_tipo_regiao(b1.tipo_regiao, b2.tipo_regiao)

    custo = config.custo_base_ativacao + (
        distancia
        * config.custo_por_unidade_distancia
        * media_dificuldade
        * fator_tipo
        * media_risco
    )

    if b1.tem_caixa_distribuicao or b2.tem_caixa_distribuicao:
        custo *= config.desconto_caixa_distribuicao

    if tipo_grafo == "COMERCIAL_PRIORITARIO":
        if b1.tipo_regiao == "COMERCIAL" or b2.tipo_regiao == "COMERCIAL":
            custo *= 0.90
        elif b1.tipo_regiao == "MISTA" or b2.tipo_regiao == "MISTA":
            custo *= 0.96

    return round(custo, 2)


def ligacao_viavel(b1, b2, distancia):
    if distancia > 260:
        return False

    media_dificuldade = (b1.dificuldade_obra + b2.dificuldade_obra) / 2.0
    media_risco = (b1.risco_manutencao + b2.risco_manutencao) / 2.0

    if media_dificuldade > 1.55:
        return False

    if media_risco > 1.55:
        return False

    if not b1.tem_caixa_distribuicao and not b2.tem_caixa_distribuicao and distancia > 210:
        return False

    return True


def gerar_ligacoes(bairros, config, tipo_grafo):
    ids = sorted(bairros.keys())
    ligacoes = []

    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            b1 = bairros[ids[i]]
            b2 = bairros[ids[j]]

            distancia = calcular_distancia(b1, b2)

            if not ligacao_viavel(b1, b2, distancia):
                continue

            custo = calcular_custo_ligacao(b1, b2, distancia, config, tipo_grafo)

            if tipo_grafo == "ECONOMICO" and custo > config.teto_custo_economico:
                continue

            ligacoes.append(Ligacao(b1.id, b2.id, round(distancia, 2), custo))

    return ligacoes


class DSU:
    def __init__(self, elementos):
        self.parent = {e: e for e in elementos}
        self.rank = {e: 0 for e in elementos}

    def find(self, x):
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a, b):
        ra = self.find(a)
        rb = self.find(b)

        if ra == rb:
            return False

        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra

        self.parent[rb] = ra

        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1

        return True


def kruskal(bairros, ligacoes):
    for lig in ligacoes:
        lig.selecionada = False

    dsu = DSU(bairros.keys())
    ligacoes_ordenadas = sorted(ligacoes, key=lambda l: l.custo)

    arvore = []
    custo_total = 0.0

    for lig in ligacoes_ordenadas:
        if dsu.union(lig.origem, lig.destino):
            lig.selecionada = True
            arvore.append(lig)
            custo_total += lig.custo

    componentes = {dsu.find(bid) for bid in bairros.keys()}
    conectado = len(componentes) == 1

    return arvore, round(custo_total, 2), conectado


def construir_adjacencia(ligacoes):
    adj = {}
    for lig in ligacoes:
        adj.setdefault(lig.origem, []).append((lig.destino, lig.custo))
        adj.setdefault(lig.destino, []).append((lig.origem, lig.custo))
    return adj


def prim(bairros, ligacoes, inicio=0):
    for lig in ligacoes:
        lig.selecionada = False

    adj = construir_adjacencia(ligacoes)
    visitados = set()
    heap = []
    arvore = []
    custo_total = 0.0

    if inicio not in bairros:
        return [], 0.0, False

    visitados.add(inicio)

    for vizinho, custo in adj.get(inicio, []):
        heapq.heappush(heap, (custo, inicio, vizinho))

    while heap and len(visitados) < len(bairros):
        custo, origem, destino = heapq.heappop(heap)

        if destino in visitados:
            continue

        visitados.add(destino)

        for lig in ligacoes:
            if (
                (lig.origem == origem and lig.destino == destino)
                or (lig.origem == destino and lig.destino == origem)
            ):
                lig.selecionada = True
                arvore.append(lig)
                custo_total += lig.custo
                break

        for prox, custo_prox in adj.get(destino, []):
            if prox not in visitados:
                heapq.heappush(heap, (custo_prox, destino, prox))

    conectado = len(visitados) == len(bairros)
    return arvore, round(custo_total, 2), conectado


def bfs(arvore, origem):
    adj = construir_adjacencia(arvore)
    visitados = set()
    fila = deque([origem])
    ordem = []

    while fila:
        atual = fila.popleft()
        if atual in visitados:
            continue

        visitados.add(atual)
        ordem.append(atual)

        vizinhos = sorted(adj.get(atual, []), key=lambda x: x[0])
        for vizinho, _ in vizinhos:
            if vizinho not in visitados:
                fila.append(vizinho)

    return ordem


def existe_aresta(a, b, ligacoes):
    for lig in ligacoes:
        if (lig.origem == a and lig.destino == b) or (lig.origem == b and lig.destino == a):
            return True
    return False


def maior_clique(bairros, ligacoes):
    ids = list(bairros.keys())
    melhor = []

    for tamanho in range(1, len(ids) + 1):
        for grupo in combinations(ids, tamanho):
            eh_clique = True
            for a, b in combinations(grupo, 2):
                if not existe_aresta(a, b, ligacoes):
                    eh_clique = False
                    break
            if eh_clique and len(grupo) > len(melhor):
                melhor = list(grupo)

    return melhor


class Aplicacao:
    def __init__(self, root, bairros, config):
        self.root = root
        self.bairros = bairros
        self.config = config
        self.tipo_grafo = "COMPLETO"
        self.algoritmo_principal = "KRUSKAL"
        self.analise_complementar = "BFS"

        self.ligacoes = gerar_ligacoes(self.bairros, self.config, self.tipo_grafo)
        self.agm = []
        self.custo_total = 0.0
        self.conectado = False
        self.resultado_analise = ""

        self.root.title("Planejamento de Expansao de Fibra com Grafos")
        self.root.geometry("1450x820")
        self.root.resizable(False, False)

        self.frame_principal = tk.Frame(self.root)
        self.frame_principal.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(self.frame_principal, width=980, height=820, bg="white")
        self.canvas.pack(side="left", fill="both")

        self.painel = tk.Frame(self.frame_principal, width=470, bg="#f3f4f6")
        self.painel.pack(side="right", fill="y")
        self.painel.pack_propagate(False)

        self.montar_painel()
        self.desenhar_grafo()

    def montar_painel(self):
        titulo = tk.Label(
            self.painel,
            text="Painel de Analise",
            font=("Arial", 16, "bold"),
            bg="#f3f4f6",
        )
        titulo.pack(pady=(16, 8))

        desc = tk.Label(
            self.painel,
            text="Simulacao de empresa de fibra:\ncarregamento de bairros, geracao do grafo,\nalgoritmo principal e analise complementar",
            font=("Arial", 10),
            justify="left",
            bg="#f3f4f6",
        )
        desc.pack(pady=(0, 12))

        bloco1 = tk.Frame(self.painel, bg="#f3f4f6")
        bloco1.pack(fill="x", padx=16, pady=4)

        tk.Label(bloco1, text="Tipo de grafo:", font=("Arial", 10, "bold"), bg="#f3f4f6").pack(anchor="w")
        self.combo_tipo = ttk.Combobox(
            bloco1,
            state="readonly",
            values=["COMPLETO", "ECONOMICO", "COMERCIAL_PRIORITARIO"],
        )
        self.combo_tipo.set("COMPLETO")
        self.combo_tipo.pack(fill="x", pady=(4, 8))

        tk.Label(bloco1, text="Algoritmo principal:", font=("Arial", 10, "bold"), bg="#f3f4f6").pack(anchor="w")
        self.combo_algoritmo = ttk.Combobox(
            bloco1,
            state="readonly",
            values=["KRUSKAL", "PRIM"],
        )
        self.combo_algoritmo.set("KRUSKAL")
        self.combo_algoritmo.pack(fill="x", pady=(4, 8))

        tk.Label(bloco1, text="Analise complementar:", font=("Arial", 10, "bold"), bg="#f3f4f6").pack(anchor="w")
        self.combo_analise = ttk.Combobox(
            bloco1,
            state="readonly",
            values=["BFS", "CLIQUE"],
        )
        self.combo_analise.set("BFS")
        self.combo_analise.pack(fill="x", pady=(4, 10))

        self.botao = tk.Button(
            bloco1,
            text="Executar Simulacao",
            font=("Arial", 11, "bold"),
            bg="#2563eb",
            fg="white",
            padx=10,
            pady=8,
            command=self.executar_simulacao,
        )
        self.botao.pack(fill="x", pady=(0, 12))

        self.info_var = tk.StringVar()
        self.info_var.set(self.gerar_texto_info())

        self.label_info = tk.Label(
            self.painel,
            textvariable=self.info_var,
            font=("Consolas", 10),
            justify="left",
            anchor="nw",
            bg="#f3f4f6",
        )
        self.label_info.pack(fill="x", padx=16)

        subtitulo = tk.Label(
            self.painel,
            text="Ligacoes escolhidas na rede",
            font=("Arial", 12, "bold"),
            bg="#f3f4f6",
        )
        subtitulo.pack(pady=(16, 6))

        self.tree = ttk.Treeview(
            self.painel,
            columns=("origem", "destino", "custo"),
            show="headings",
            height=11,
        )
        self.tree.heading("origem", text="Origem")
        self.tree.heading("destino", text="Destino")
        self.tree.heading("custo", text="Custo")

        self.tree.column("origem", width=120, anchor="center")
        self.tree.column("destino", width=120, anchor="center")
        self.tree.column("custo", width=100, anchor="center")
        self.tree.pack(padx=12, pady=(0, 10), fill="x")

        subtitulo2 = tk.Label(
            self.painel,
            text="Resultado da analise complementar",
            font=("Arial", 12, "bold"),
            bg="#f3f4f6",
        )
        subtitulo2.pack(pady=(8, 6))

        self.texto_analise = tk.Text(
            self.painel,
            height=10,
            width=50,
            font=("Consolas", 10),
            wrap="word",
            bg="white",
        )
        self.texto_analise.pack(padx=12, pady=(0, 10), fill="x")

        legenda = tk.Label(
            self.painel,
            text=(
                "Legenda:\n"
                "Azul = Comercial\n"
                "Laranja = Mista\n"
                "Verde = Residencial\n"
                "Cinza = Ligacao possivel\n"
                "Verde escuro = Rede selecionada\n"
                "Roxo = Bairro com caixa"
            ),
            font=("Arial", 10),
            justify="left",
            bg="#f3f4f6",
        )
        legenda.pack(padx=16, anchor="w")

    def gerar_texto_info(self):
        return (
            f"Tipo de grafo: {self.tipo_grafo}\n"
            f"Algoritmo principal: {self.algoritmo_principal}\n"
            f"Analise complementar: {self.analise_complementar}\n"
            f"Bairros importados: {len(self.bairros)}\n"
            f"Ligacoes geradas: {len(self.ligacoes)}\n"
            f"Ligacoes selecionadas: {len(self.agm)}\n"
            f"Custo total da rede: {self.custo_total:.2f}\n"
            f"Grafo conectado: {'SIM' if self.conectado else 'NAO'}\n"
            f"Raio maximo: {self.config.raio_max_conexao}\n"
            f"Teto custo economico: {self.config.teto_custo_economico:.2f}"
        )

    def cor_bairro(self, tipo):
        if tipo == "COMERCIAL":
            return "#60a5fa"
        if tipo == "MISTA":
            return "#f59e0b"
        return "#4ade80"

    def nome_bairro(self, id_):
        return self.bairros[id_].nome

    def executar_simulacao(self):
        self.tipo_grafo = self.combo_tipo.get()
        self.algoritmo_principal = self.combo_algoritmo.get()
        self.analise_complementar = self.combo_analise.get()

        self.ligacoes = gerar_ligacoes(self.bairros, self.config, self.tipo_grafo)

        if self.algoritmo_principal == "KRUSKAL":
            self.agm, self.custo_total, self.conectado = kruskal(self.bairros, self.ligacoes)
        else:
            self.agm, self.custo_total, self.conectado = prim(self.bairros, self.ligacoes, inicio=0)

        self.info_var.set(self.gerar_texto_info())

        for item in self.tree.get_children():
            self.tree.delete(item)

        for lig in self.agm:
            self.tree.insert(
                "",
                "end",
                values=(
                    self.nome_bairro(lig.origem),
                    self.nome_bairro(lig.destino),
                    f"{lig.custo:.2f}",
                ),
            )

        self.texto_analise.delete("1.0", tk.END)

        if self.analise_complementar == "BFS":
            ordem = bfs(self.agm, 0)
            nomes = [self.nome_bairro(i) for i in ordem]
            texto = (
                "Busca em Largura a partir do Centro\n\n"
                f"Quantidade alcancada: {len(ordem)} de {len(self.bairros)}\n"
                f"Ordem de visita:\n- " + "\n- ".join(nomes)
            )
        else:
            clique_ids = maior_clique(self.bairros, self.ligacoes)
            nomes = [self.nome_bairro(i) for i in clique_ids]
            texto = (
                "Maior Clique do grafo gerado\n\n"
                f"Tamanho do clique: {len(clique_ids)}\n"
                f"Bairros totalmente conectaveis entre si:\n- " + "\n- ".join(nomes)
            )

        self.resultado_analise = texto
        self.texto_analise.insert(tk.END, texto)

        self.desenhar_grafo()

        if not self.conectado:
            messagebox.showwarning(
                "Aviso",
                "A rede selecionada nao conectou todos os bairros.\n"
                "Isso pode acontecer dependendo do tipo de grafo escolhido."
            )

    def desenhar_grafo(self):
        self.canvas.delete("all")

        self.canvas.create_text(
            490,
            20,
            text="Planejamento de Expansao de Fibra com Grafos",
            font=("Arial", 15, "bold"),
            fill="#111827",
        )

        for lig in self.ligacoes:
            b1 = self.bairros[lig.origem]
            b2 = self.bairros[lig.destino]

            cor = "#cbd5e1"
            largura = 2

            if lig.selecionada:
                cor = "#166534"
                largura = 4

            self.canvas.create_line(
                b1.x,
                b1.y,
                b2.x,
                b2.y,
                fill=cor,
                width=largura,
            )

            mx = (b1.x + b2.x) / 2
            my = (b1.y + b2.y) / 2

            self.canvas.create_rectangle(
                mx - 18,
                my - 10,
                mx + 18,
                my + 10,
                fill="white",
                outline="",
            )
            self.canvas.create_text(
                mx,
                my,
                text=str(int(lig.custo)),
                fill="#1d4ed8",
                font=("Arial", 8, "bold"),
            )

        raio = 24
        for bairro in self.bairros.values():
            cor = self.cor_bairro(bairro.tipo_regiao)

            self.canvas.create_oval(
                bairro.x - raio,
                bairro.y - raio,
                bairro.x + raio,
                bairro.y + raio,
                fill=cor,
                outline="#111827",
                width=2,
            )

            self.canvas.create_text(
                bairro.x,
                bairro.y - 2,
                text=str(bairro.id),
                font=("Arial", 10, "bold"),
                fill="#111827",
            )

            self.canvas.create_text(
                bairro.x,
                bairro.y + 36,
                text=bairro.nome,
                font=("Arial", 9, "bold"),
                fill="#111827",
            )

            self.canvas.create_text(
                bairro.x,
                bairro.y + 50,
                text=f"{bairro.clientes_potenciais} clientes",
                font=("Arial", 8),
                fill="#374151",
            )

            if bairro.tem_caixa_distribuicao:
                self.canvas.create_text(
                    bairro.x,
                    bairro.y - 38,
                    text="Caixa",
                    font=("Arial", 8, "bold"),
                    fill="#7c3aed",
                )


def main():
    try:
        bairros = carregar_bairros("bairros.csv")
        config = carregar_config("config.csv")
    except FileNotFoundError as e:
        messagebox.showerror("Erro", f"Arquivo nao encontrado: {e}")
        return
    except Exception as e:
        messagebox.showerror("Erro", f"Erro ao carregar os dados: {e}")
        return

    if not bairros:
        messagebox.showerror("Erro", "Nenhum bairro foi carregado.")
        return

    root = tk.Tk()
    Aplicacao(root, bairros, config)
    root.mainloop()


if __name__ == "__main__":
    main()