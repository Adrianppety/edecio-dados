import os
import random
import time


ARQUIVO_RANKING = "ranking.txt"
LINHAS = 4
COLUNAS = 4
SIMBOLOS = ["A", "B", "C", "D", "E", "F", "G", "H"]


def criar_baralho():
    cartas = SIMBOLOS * 2
    random.shuffle(cartas)
    return [cartas[i:i + COLUNAS] for i in range(0, LINHAS * COLUNAS, COLUNAS)]


def criar_matriz_visivel():
    return [["*" for _ in range(COLUNAS)] for _ in range(LINHAS)]


def mostrar_tabuleiro(visivel):
    print("\n    1   2   3   4")
    print("  " + "---+" * COLUNAS)
    for i, linha in enumerate(visivel, start=1):
        print(f"{i} " + "| " + " | ".join(linha) + " |")
        print("  " + "---+" * COLUNAS)


def ler_coordenada(mensagem, visivel, encontrada, excluida=None):
    while True:
        texto = input(mensagem).strip()
        partes = texto.replace(",", " ").split()

        if len(partes) != 2:
            print("Digite a linha e a coluna separadas por espaco.")
            continue

        try:
            linha = int(partes[0]) - 1
            coluna = int(partes[1]) - 1
        except ValueError:
            print("Use apenas numeros.")
            continue

        if not (0 <= linha < LINHAS and 0 <= coluna < COLUNAS):
            print("Coordenada fora do tabuleiro.")
        elif excluida is not None and (linha, coluna) == excluida:
            print("Escolha uma segunda carta diferente da primeira.")
        elif encontrada[linha][coluna]:
            print("Essa carta ja foi encontrada.")
        else:
            return linha, coluna


def ler_nome():
    while True:
        nome = input("Digite seu nome: ").strip()
        if nome:
            return nome[:30]
        print("O nome nao pode ficar vazio.")


def salvar_pontuacao(nome, pontos):
    with open(ARQUIVO_RANKING, "a", encoding="utf-8") as arquivo:
        arquivo.write(f"{nome};{pontos}\n")


def ler_ranking():
    jogadores = []

    if not os.path.exists(ARQUIVO_RANKING):
        return jogadores

    with open(ARQUIVO_RANKING, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            if ";" not in linha:
                continue
            nome, pontos = linha.rstrip("\n").rsplit(";", 1)
            try:
                jogadores.append((nome, int(pontos)))
            except ValueError:
                continue

    return sorted(jogadores, key=lambda jogador: jogador[1], reverse=True)


def mostrar_ranking():
    jogadores = ler_ranking()
    print("\n===== RANKING =====")

    if not jogadores:
        print("Nenhum jogador registrado.")
        return

    for posicao, (nome, pontos) in enumerate(jogadores, start=1):
        print(f"{posicao}. {nome} - {pontos} pontos")


def jogar():
    nome = ler_nome()
    baralho = criar_baralho()
    visivel = criar_matriz_visivel()
    encontrada = [[False for _ in range(COLUNAS)] for _ in range(LINHAS)]

    pares_encontrados = 0
    tentativas = 0
    erros = 0
    inicio = time.time()

    print("\nEncontre todos os pares do jogo da memoria.")
    print("Informe uma carta no formato: linha coluna (exemplo: 1 3)")

    while pares_encontrados < len(SIMBOLOS):
        mostrar_tabuleiro(visivel)

        linha1, coluna1 = ler_coordenada("Primeira carta: ", visivel, encontrada)
        visivel[linha1][coluna1] = baralho[linha1][coluna1]
        mostrar_tabuleiro(visivel)

        linha2, coluna2 = ler_coordenada(
            "Segunda carta: ", visivel, encontrada, excluida=(linha1, coluna1)
        )
        visivel[linha2][coluna2] = baralho[linha2][coluna2]
        mostrar_tabuleiro(visivel)

        tentativas += 1

        if baralho[linha1][coluna1] == baralho[linha2][coluna2]:
            print("Par encontrado!")
            encontrada[linha1][coluna1] = True
            encontrada[linha2][coluna2] = True
            pares_encontrados += 1
        else:
            erros += 1
            print("Nao formaram um par.")
            time.sleep(1)
            visivel[linha1][coluna1] = "*"
            visivel[linha2][coluna2] = "*"

    tempo = int(time.time() - inicio)
    pontos = max(0, 1000 - (tentativas * 25) - (tempo * 2))
    print(f"\nParabens, {nome}! Voce encontrou todos os pares.")
    print(f"Tempo: {tempo} segundos")
    print(f"Tentativas: {tentativas}")
    print(f"Erros: {erros}")
    print(f"Pontuacao: {pontos}")

    salvar_pontuacao(nome, pontos)
    mostrar_ranking()


def menu():
    while True:
        print("\n===== JOGO DA MEMORIA =====")
        print("1 - Jogar")
        print("2 - Exibir ranking")
        print("3 - Sair")
        opcao = input("Escolha uma opcao: ").strip()

        if opcao == "1":
            jogar()
        elif opcao == "2":
            mostrar_ranking()
        elif opcao == "3":
            print("Encerrando o programa.")
            break
        else:
            print("Opcao invalida.")


if __name__ == "__main__":
    menu()
