from io import BytesIO
from openpyxl import load_workbook
from database import get_connection


def importar_segmento_classificacao(arquivo):
    """
    Importa os segmentos de classificação do Excel.

    Coluna: F
    Linha inicial: 3
    Linha final: 366

    Regras:
        - Ignorar células vazias
        - Ignorar cabeçalhos
        - Sigla: primeiros 10 caracteres
        - Descritivo: texto completo
        - Não duplicar registros
    """

    workbook = load_workbook(
        BytesIO(arquivo),
        read_only=True,
        data_only=True
    )

    registros = []
    classificacoes_encontradas = set()

    try:
        planilha = workbook.active

        for linha in range(3, 367):

            valor = planilha[f"F{linha}"].value

            if valor is None:
                continue

            descritivo = str(valor).strip()

            # Ignorar células vazias
            if not descritivo:
                continue

            # Ignorar cabeçalhos
            if descritivo.upper() in [
                "SEGMENTO",
                "SEGMENTO DE NEGOCIAÇÃO"
            ]:
                continue

            # Validar tamanho do descritivo
            if len(descritivo) > 255:
                continue

            # Sigla com até 10 caracteres
            sigla = descritivo[:10].strip()

            # Evitar duplicados dentro do Excel
            chave = descritivo.casefold()

            if chave in classificacoes_encontradas:
                continue

            classificacoes_encontradas.add(chave)

            registros.append({
                "Sigla": sigla,
                "Descritivo": descritivo
            })

    finally:
        workbook.close()

    if not registros:
        return {
            "status": "sucesso",
            "mensagem": "Nenhuma classificação encontrada.",
            "total": 0
        }

    conn = get_connection()

    try:
        cursor = conn.cursor()

        sql = """
            IF NOT EXISTS (
                SELECT 1
                FROM dbo.SegmentoClassificacao
                WHERE Descritivo = ?
            )
            BEGIN
                INSERT INTO dbo.SegmentoClassificacao
                    (Sigla, Descritivo)
                VALUES
                    (?, ?)
            END
        """

        valores = [
            (
                registro["Descritivo"],
                registro["Sigla"],
                registro["Descritivo"]
            )
            for registro in registros
        ]

        cursor.executemany(sql, valores)

        conn.commit()

        return {
            "status": "sucesso",
            "mensagem": "Importação das classificações concluída.",
            "total": len(registros),
            "registros": registros
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()