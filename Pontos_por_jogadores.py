import requests

API_BASE = "https://api.cartolafc.globo.com"
TEAM_ID = 49516202
HEADERS = {"User-Agent": "Mozilla/5.0"}

# Mapeamento das posições
posicoes = {
    1: "Goleiro",
    2: "Lateral",
    3: "Zagueiro",
    4: "Meio Campo",
    5: "Atacante",
    6: "Técnico"
}

# Ordem de exibição
ordem_posicoes = ["Goleiro", "Zagueiro", "Lateral", "Meio Campo", "Atacante", "Técnico"]

def get_parciais():
    """Retorna dicionário {atleta_id: {'pontos': float, 'entrou_em_campo': bool}}"""
    url = f"{API_BASE}/atletas/pontuados"
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    data = resp.json()
    
    parciais = {}
    for atleta_id, info in data["atletas"].items():
        parciais[int(atleta_id)] = {
            "pontos": info.get("pontuacao", 0),
            "entrou_em_campo": info.get("entrou_em_campo", False)
        }
    return parciais

def get_team_data():
    """Retorna dados do time: titulares, reservas, capitão e reserva de luxo"""
    url = f"{API_BASE}/time/id/{TEAM_ID}"
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    data = resp.json()
    
    atletas = data.get("atletas", [])
    reservas = data.get("reservas", [])
    capitao_id = data.get("capitao_id", None)
    reserva_luxo_id = data.get("reserva_luxo_id", None)
    
    return atletas, reservas, capitao_id, reserva_luxo_id

def mostrar_jogadores(atletas, parciais, capitao_id, reserva_luxo_id):
    """Mostra informações de cada jogador"""
    for a in atletas:
        posicao = posicoes.get(a["posicao_id"], "Desconhecida")
        nome = a["apelido"]
        pontos = parciais.get(a["atleta_id"], {}).get("pontos", 0)
        entrou = "Sim" if parciais.get(a["atleta_id"], {}).get("entrou_em_campo", False) else "Não"
        capitao = "Sim" if a["atleta_id"] == capitao_id else "Não"
        reserva_luxo = "Sim" if a["atleta_id"] == reserva_luxo_id else "Não"
        print(f"{posicao:<12} | {nome:<20} | {pontos:>5} pts | Capitão: {capitao} | Reserva Luxo: {reserva_luxo} | Jogou: {entrou}")

def main():
    parciais = get_parciais()
    titulares, reservas, capitao_id, reserva_luxo_id = get_team_data()
    
    print("\n🏆 Titulares Escalados:\n")
    # Ordenar por posição
    titulares.sort(key=lambda x: ordem_posicoes.index(posicoes.get(x["posicao_id"], "Desconhecida")))
    mostrar_jogadores(titulares, parciais, capitao_id, reserva_luxo_id)
    
    if reservas:
        print("\n💺 Reservas:\n")
        mostrar_jogadores(reservas, parciais, capitao_id, reserva_luxo_id)

if __name__ == "__main__":
    main()
