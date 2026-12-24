
import requests
import pyodbc

from datetime import date, timedelta
from database import get_connection


BCB_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados"


def consultar_cdi_bcb(data_inicio, data_fim):
    """
    Consulta o CDI no Banco Central em intervalos de até 10 anos.
    Retorna uma lista de registros.
    """

    registros = []
    inicio = data_inicio

    while inicio <= data_fim:

        # Cada consulta cobre no máximo 10 anos-calendário.
        fim_intervalo = date(inicio.year + 10, 1, 1) - timedelta(days=1)
        fim = min(fim_intervalo, data_fim)

        params = {
            "formato": "json",
            "dataInicial": inicio.strftime("%d/%m/%Y"),
            "dataFinal": fim.strftime("%d/%m/%Y")
        }

        response = requests.get(
            BCB_URL,
            params=params,
            timeout=60
        )

        response.raise_for_status()

        dados = response.json()

        if not isinstance(dados, list):
            raise ValueError(f"Resposta inesperada do Banco Central: {dados}")

        for item in dados:
            registros.append({
                "Data": date.fromisoformat(
                    "-".join(reversed(item["data"].split("/")))
                ),
                "Valor": float(item["valor"])
            })

        # Próximo intervalo começa no dia seguinte.
        inicio = fim + timedelta(days=1)

    return registros


def importar_cdi():
    """
    Importa o CDI desde 01/01/1995 até hoje.
    Atualiza os registros existentes e insere os novos.
    """

    data_inicio = date(1995, 1, 1)
    data_fim = date.today()

    registros = consultar_cdi_bcb(data_inicio, data_fim)

    if not registros:
        return {
            "status": "sucesso",
            "mensagem": "Nenhum registro encontrado no Banco Central.",
            "total": 0
        }

    conn = get_connection()

    try:
        cursor = conn.cursor()

        sql = """
            UPDATE CDI_Diario
               SET Valor = ?
             WHERE Data = ?;

            IF @@ROWCOUNT = 0
            BEGIN
                INSERT INTO CDI_Diario (Data, Valor)
                VALUES (?, ?);
            END
        """

        valores = [
            (
                registro["Valor"],
                registro["Data"],
                registro["Data"],
                registro["Valor"]
            )
            for registro in registros
        ]

        cursor.executemany(sql, valores)

        conn.commit()

        return {
            "status": "sucesso",
            "mensagem": "Importação do CDI concluída.",
            "total": len(registros),
            "data_inicio": data_inicio.isoformat(),
            "data_fim": data_fim.isoformat()
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

