import requests
import json

API_BASE = "https://api.cartolafc.globo.com"
HEADERS = {"User-Agent": "Mozilla/5.0"}

TEAM_ID = 49516202

def get_team_lineup(team_id):
    """Busca o elenco escalado do time (titulares e técnico)"""
    url = f"{API_BASE}/time/id/{team_id}"
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    data = resp.json()

    nome_time = data.get("time", {}).get("nome", "Time não encontrado")
    atletas = data.get("atletas", [])
    reservas = data.get("reservas", [])

    print(f"\n🔸 Time: {nome_time}")
    print("🔹 Titulares escalados:\n")

    for atleta in atletas:
        nome = atleta["apelido"]
        posicao = atleta["posicao_id"]
        clube = atleta["clube_id"]
        print(f"- {nome} (Clube ID: {clube}, Posição ID: {posicao})")

    if reservas:
        print("\n🔹 Reservas:")
        for atleta in reservas:
            print(f"- {atleta['apelido']}")

    tecnico = next((a for a in atletas if a["posicao_id"] == 6), None)
    if tecnico:
        print(f"\n👔 Técnico: {tecnico['apelido']}")
    else:
        print("\n👔 Técnico não encontrado")

if __name__ == "__main__":
    get_team_lineup(TEAM_ID)
