import pandas as pd
import requests
import pywhatkit
from datetime import datetime
import schedule
import time

API_BASE = "https://api.cartolafc.globo.com"
HEADERS = {"User-Agent": "Mozilla/5.0"}

# ---------------- CONFIGURAÇÃO ----------------
team_ids = [
    26332741,
    12116853,
    16144327,
    49516202,
    47636513,
    49388213,
    49516123,
    50263126
]

posicoes = {1: "Goleiro", 2: "Lateral", 3: "Zagueiro", 4: "Meio Campo", 5: "Atacante", 6: "Técnico"}


def enviar_parciais_rodada(rodada_desejada, grupo_id, confrontos_path="Confrontos.xlsx"):
    """Executa todo o processo: pega pontos, calcula regras e envia mensagem para WhatsApp"""

    # ---------------- FUNÇÕES INTERNAS ----------------
    def get_parciais():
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

    def get_team_data(team_id):
        url = f"{API_BASE}/time/id/{team_id}"
        resp = requests.get(url, headers=HEADERS)
        resp.raise_for_status()
        data = resp.json()
        atletas = data.get("atletas", [])
        reservas = data.get("reservas", [])
        capitao_id = data.get("capitao_id", None)
        reserva_luxo_id = data.get("reserva_luxo_id", None)
        nome_time = data.get("time", {}).get("nome", f"Time {team_id}")
        return atletas, reservas, capitao_id, reserva_luxo_id, nome_time

    def calcular_total_com_regras(titulares, reservas, parciais, capitao_id, reserva_luxo_id):
        titulares_copy = [t.copy() for t in titulares]
        reservas_copy = [r.copy() for r in reservas]

        # Aplicar pontos e capitão
        for a in titulares_copy + reservas_copy:
            info = parciais.get(a["atleta_id"], {"pontos": 0})
            pontos = info["pontos"]
            if a["atleta_id"] == capitao_id:
                pontos *= 1.5
            a["pontos_ajustados"] = pontos

        # Substituição de reservas
        for idx, titular in enumerate(titulares_copy):
            status = titular.get("status_id")
            jogou = parciais.get(titular["atleta_id"], {}).get("entrou_em_campo", False)
            if status in [3,5] and not jogou:
                reserva = next(
                    (r for r in reservas_copy if r["posicao_id"] == titular["posicao_id"] and r.get("status_id") in [3,5]),
                    None
                )
                if reserva:
                    titulares_copy[idx] = reserva

        # Reserva-luxo
        if reserva_luxo_id:
            reserva_luxo = next((r for r in reservas_copy if r["atleta_id"] == reserva_luxo_id), None)
            if reserva_luxo:
                posicao_rl = reserva_luxo["posicao_id"]
                titulares_mesma_pos = [t for t in titulares_copy if t["posicao_id"] == posicao_rl]
                if titulares_mesma_pos and all(parciais.get(t["atleta_id"], {}).get("entrou_em_campo", False) for t in titulares_mesma_pos):
                    pior_titular = min(titulares_mesma_pos, key=lambda x: x["pontos_ajustados"])
                    if reserva_luxo["pontos_ajustados"] > pior_titular["pontos_ajustados"]:
                        titulares_copy.remove(pior_titular)
                        titulares_copy.append(reserva_luxo)

        total = round(sum(a["pontos_ajustados"] for a in titulares_copy),2)
        return total

    def get_time_total(team_id, parciais):
        titulares, reservas, capitao_id, reserva_luxo_id, nome_time = get_team_data(team_id)
        total = calcular_total_com_regras(titulares, reservas, parciais, capitao_id, reserva_luxo_id)
        return nome_time, total, titulares  # Retorna também titulares para contar quem jogou

    # ---------------- EXECUÇÃO ----------------
    # Ler confrontos
    df = pd.read_excel(confrontos_path, sheet_name="Confrontos")
    df_rodada = df[df['Rodada'] == rodada_desejada]

    # Pegar pontos dos times
    parciais = get_parciais()
    time_pontos = {}
    for tid in team_ids:
        nome, pontos, titulares = get_time_total(tid, parciais)
        time_pontos[tid] = (nome, pontos, titulares)

    # Montar mensagem
    mensagem = f"*Parciais da Rodada {rodada_desejada}*\n\n"
    for idx, row in df_rodada.iterrows():
        mand_id = row['Mandante']
        vis_id = row['Visitante']
        
        nome_mand, pontos_mand, titulares_mand = time_pontos.get(mand_id, (f"Time {mand_id}", 0, []))
        nome_vis, pontos_vis, titulares_vis = time_pontos.get(vis_id, (f"Time {vis_id}", 0, []))

        # Contar jogadores que entraram em campo
        jogando_mand = sum(1 for t in titulares_mand if parciais.get(t["atleta_id"], {}).get("entrou_em_campo", False))
        jogando_vis = sum(1 for t in titulares_vis if parciais.get(t["atleta_id"], {}).get("entrou_em_campo", False))

        pontos_mand_str = f"*{str(round(pontos_mand,2)).replace('.',',')}* ({jogando_mand}/11 jogando)"
        pontos_vis_str = f"*{str(round(pontos_vis,2)).replace('.',',')}* ({jogando_vis}/11 jogando)"

        mensagem += f"{nome_mand} {pontos_mand_str} x {pontos_vis_str} {nome_vis}\n"

    # Exibir no terminal
    print(mensagem)

    # Enviar mensagem para grupo
    agora = datetime.now()
    hora = agora.hour
    minuto = agora.minute + 1
    pywhatkit.sendwhatmsg_to_group(grupo_id, mensagem, hora, minuto)


#ID dos grupos
# "DqlypSQxsPEEgD4GdhWC1Z"  -> La Lagoa
# "HTzRJE64V7IG6V9mxMLiPQ" -> GOT
def agendamento():
    enviar_parciais_rodada(33, "HTzRJE64V7IG6V9mxMLiPQ")


schedule.every(5).minutes.do(agendamento)

while True:
    schedule.run_pending()
    time.sleep(1)
