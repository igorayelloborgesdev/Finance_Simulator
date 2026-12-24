from io import BytesIO
from openpyxl import load_workbook
from database import get_connection


def importar_segmento(arquivo):
    """
    Importa os segmentos do Excel.

    Coluna: C
    Linha inicial: 3
    Linha final: 359

    Ignora:
        - Células vazias
        - SEGMENTO
        - Registros duplicados
    """

    workbook = load_workbook(
        BytesIO(arquivo),
        read_only=True,
        data_only=True
    )

    registros = []
    segmentos_encontrados = set()

    try:
        planilha = workbook.active

        for linha in range(3, 360):

            valor = planilha[f"C{linha}"].value

            if valor is None:
                continue

            descritivo = str(valor).strip()

            # Ignorar células vazias
            if not descritivo:
                continue

            # Ignorar cabeçalho
            if descritivo.upper() == "SEGMENTO":
                continue

            # Validar tamanho da coluna
            if len(descritivo) > 255:
                continue

            # Evitar duplicados dentro do Excel
            if descritivo.upper() in segmentos_encontrados:
                continue

            segmentos_encontrados.add(descritivo.upper())

            registros.append({
                "Descritivo": descritivo
            })

    finally:
        workbook.close()

    if not registros:
        return {
            "status": "sucesso",
            "mensagem": "Nenhum segmento encontrado.",
            "total": 0
        }

    conn = get_connection()

    try:
        cursor = conn.cursor()

        sql = """
            IF NOT EXISTS (
                SELECT 1
                FROM dbo.Segmento
                WHERE Descritivo = ?
            )
            BEGIN
                INSERT INTO dbo.Segmento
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
            "mensagem": "Importação dos segmentos concluída.",
            "total": len(registros),
            "registros": registros
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()