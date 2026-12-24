from io import BytesIO
from openpyxl import load_workbook
from database import get_connection


def importar_empresas(arquivo):

    workbook = load_workbook(
        BytesIO(arquivo),
        read_only=True,
        data_only=True
    )

    conn = None

    try:
        planilha = workbook.active

        conn = get_connection()
        cursor = conn.cursor()

        # Carregar os registros existentes
        def carregar_tabela(tabela):

            cursor.execute(
                f"SELECT ID, Descritivo FROM dbo.{tabela}"
            )

            return {
                str(descritivo).strip().casefold(): id_
                for id_, descritivo in cursor.fetchall()
            }

        setores = carregar_tabela("SetorEconomico")
        subsetores = carregar_tabela("SubSetor")
        segmentos = carregar_tabela("Segmento")
        classificacoes = carregar_tabela("SegmentoClassificacao")

        # Carregar empresas já cadastradas
        cursor.execute("""
            SELECT Codigo
            FROM dbo.Empresa
        """)

        empresas_existentes = {
            str(row[0]).strip().casefold()
            for row in cursor.fetchall()
        }

        setor_atual = None
        subsetor_atual = None
        segmento_atual = None

        total_inseridos = 0
        total_duplicados = 0
        linhas_ignoradas = []

        sql = """
            INSERT INTO dbo.Empresa (
                Nome,
                Codigo,
                SegmentoClassificacaoID,
                SetorEconomicoID,
                SubsetorID,
                SegmentoID
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """

        for linha in range(3, 367):

            def obter_valor(coluna):

                valor = planilha[f"{coluna}{linha}"].value

                if valor is None:
                    return None

                valor = str(valor).strip()

                return valor if valor else None

            setor = obter_valor("A")
            subsetor = obter_valor("B")
            segmento = obter_valor("C")
            nome = obter_valor("D")
            codigo = obter_valor("E")
            classificacao = obter_valor("F")

            # Ignorar cabeçalhos
            if (
                nome and nome.upper() == "NOME DE PREGÃO"
            ) or (
                codigo and codigo.upper() == "CÓDIGO"
            ):
                setor_atual = None
                subsetor_atual = None
                segmento_atual = None
                continue

            # Atualizar hierarquia
            if setor:
                setor_atual = setor
                subsetor_atual = None
                segmento_atual = None

            if subsetor:
                subsetor_atual = subsetor
                segmento_atual = None

            if segmento:
                segmento_atual = segmento

            # Ignorar linhas sem empresa
            if not nome or not codigo:
                linhas_ignoradas.append(linha)
                continue

            # Validar tamanho
            if len(nome) > 255 or len(codigo) > 50:
                raise ValueError(
                    f"Linha {linha}: nome ou código excede "
                    "o tamanho permitido."
                )

            chave_codigo = codigo.casefold()

            # Evitar duplicidade
            if chave_codigo in empresas_existentes:
                total_duplicados += 1
                continue

            # Localizar chaves estrangeiras
            setor_id = setores.get(
                setor_atual.casefold()
            ) if setor_atual else None

            subsetor_id = subsetores.get(
                subsetor_atual.casefold()
            ) if subsetor_atual else None

            segmento_id = segmentos.get(
                segmento_atual.casefold()
            ) if segmento_atual else None

            classificacao_id = classificacoes.get(
                classificacao.casefold()
            ) if classificacao else None

            # Validar FKs obrigatórias
            if not all([
                setor_id,
                subsetor_id,
                segmento_id
            ]):
                raise ValueError(
                    f"Linha {linha}: classificação obrigatória "
                    f"não encontrada. "
                    f"Setor={setor_atual}, "
                    f"Subsetor={subsetor_atual}, "
                    f"Segmento={segmento_atual}"
                )

            # Não aceitar classificação desconhecida
            if classificacao and classificacao_id is None:
                raise ValueError(
                    f"Linha {linha}: classificação "
                    f"'{classificacao}' não cadastrada."
                )

            cursor.execute(
                sql,
                (
                    nome,
                    codigo,
                    classificacao_id,
                    setor_id,
                    subsetor_id,
                    segmento_id
                )
            )

            empresas_existentes.add(chave_codigo)

            total_inseridos += 1

        conn.commit()

        return {
            "status": "sucesso",
            "mensagem": "Importação das empresas concluída.",
            "total_inseridos": total_inseridos,
            "total_duplicados": total_duplicados,
            "linhas_ignoradas": linhas_ignoradas
        }

    except Exception:
        if conn:
            conn.rollback()
        raise

    finally:
        workbook.close()

        if conn:
            conn.close()