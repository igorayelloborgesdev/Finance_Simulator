from io import BytesIO
from openpyxl import load_workbook
from database import get_connection


def importar_setor_economico(arquivo):
    """
    Importa os setores econômicos do Excel.

    Coluna: A
    Linha inicial: 3
    Linha final: 359

    Ignora:
        - Células vazias
        - SETOR ECONÔMICO
        - Registros duplicados
    """

    workbook = load_workbook(
        BytesIO(arquivo),
        read_only=True,
        data_only=True
    )

    registros = []
    setores_encontrados = set()

    try:
        planilha = workbook.active

        for linha in range(3, 360):

            valor = planilha[f"A{linha}"].value

            if valor is None:
                continue

            descritivo = str(valor).strip()

            # Ignorar células vazias
            if not descritivo:
                continue

            # Ignorar cabeçalho
            if descritivo.upper() == "SETOR ECONÔMICO":
                continue

            # Validar tamanho da coluna
            if len(descritivo) > 255:
                continue

            # Evitar duplicados dentro do Excel
            if descritivo.upper() in setores_encontrados:
                continue

            setores_encontrados.add(descritivo.upper())

            registros.append({
                "Descritivo": descritivo
            })

    finally:
        workbook.close()

    if not registros:
        return {
            "status": "sucesso",
            "mensagem": "Nenhum setor econômico encontrado.",
            "total": 0
        }

    conn = get_connection()

    try:
        cursor = conn.cursor()

        sql = """
            IF NOT EXISTS (
                SELECT 1
                FROM dbo.SetorEconomico
                WHERE Descritivo = ?
            )
            BEGIN
                INSERT INTO dbo.SetorEconomico
                    (Descritivo)
                VALUES
                    (?)
            END
        """

        valores = [
            (
                registro["Descritivo"],
                registro["Descritivo"]
            )
            for registro in registros
        ]

        cursor.executemany(sql, valores)

        conn.commit()

        return {
            "status": "sucesso",
            "mensagem": "Importação dos setores econômicos concluída.",
            "total": len(registros),
            "registros": registros
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()