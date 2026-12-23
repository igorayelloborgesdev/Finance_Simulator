
import yfinance as yf
import pandas as pd

from datetime import date, timedelta
from database import get_connection


def importar_ibov(data_inicio="1995-01-01"):

    data_final = (date.today() + timedelta(days=1)).isoformat()

    df = yf.download(
        "^BVSP",
        start=data_inicio,
        end=data_final,
        interval="1d",
        auto_adjust=False,
        progress=False,
        multi_level_index=False
    )

    if df.empty:
        return 0

    df = df[["Open", "High", "Low", "Close", "Volume"]].copy()

    df.columns = [
        "Abertura",
        "Alta",
        "Baixa",
        "Fechamento",
        "Volume"
    ]

    df = df.reset_index()

    df["Data"] = pd.to_datetime(df["Date"]).dt.date
    df.drop(columns=["Date"], inplace=True)

    df.dropna(inplace=True)

    registros = []

    for row in df.itertuples(index=False):
        registros.append((
            row.Data,
            float(row.Abertura),
            float(row.Alta),
            float(row.Baixa),
            float(row.Fechamento),
            int(row.Volume)
        ))

    sql = """
    MERGE INTO IBOV_Historico AS destino
    USING (
        SELECT
            ? AS Data,
            ? AS Abertura,
            ? AS Alta,
            ? AS Baixa,
            ? AS Fechamento,
            ? AS Volume
    ) AS origem
    ON destino.Data = origem.Data

    WHEN MATCHED THEN
        UPDATE SET
            Abertura = origem.Abertura,
            Alta = origem.Alta,
            Baixa = origem.Baixa,
            Fechamento = origem.Fechamento,
            Volume = origem.Volume

    WHEN NOT MATCHED THEN
        INSERT (
            Data, Abertura, Alta, Baixa, Fechamento, Volume
        )
        VALUES (
            origem.Data, origem.Abertura, origem.Alta,
            origem.Baixa, origem.Fechamento, origem.Volume
        );
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.fast_executemany = True
        cursor.executemany(sql, registros)

        conn.commit()

        return len(registros)

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def consultar_ibov(data_inicio=None, data_fim=None, limite=100):

    sql = """
    SELECT TOP (?)
        Data,
        Abertura,
        Alta,
        Baixa,
        Fechamento,
        Volume
    FROM IBOV_Historico
    WHERE (? IS NULL OR Data >= ?)
      AND (? IS NULL OR Data <= ?)
    ORDER BY Data DESC
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            sql,
            limite,
            data_inicio, data_inicio,
            data_fim, data_fim
        )

        colunas = [
            "data",
            "abertura",
            "alta",
            "baixa",
            "fechamento",
            "volume"
        ]

        return [
            dict(zip(colunas, row))
            for row in cursor.fetchall()
        ]

    finally:
        conn.close()


def consultar_ultimo():

    sql = """
    SELECT TOP 1
        Data,
        Abertura,
        Alta,
        Baixa,
        Fechamento,
        Volume
    FROM IBOV_Historico
    ORDER BY Data DESC
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(sql)

        row = cursor.fetchone()

        if not row:
            return None

        return {
            "data": row[0],
            "abertura": row[1],
            "alta": row[2],
            "baixa": row[3],
            "fechamento": row[4],
            "volume": row[5]
        }

    finally:
        conn.close()
