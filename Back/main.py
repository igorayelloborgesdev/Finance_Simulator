from fastapi import FastAPI, HTTPException, Query, UploadFile, File
from datetime import date
import pyodbc
import os
from cdi_service import importar_cdi
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from openpyxl import load_workbook
from io import BytesIO
import re

from segmento_classificacao import importar_segmento_classificacao
from setor_economico import importar_setor_economico
from subsetor import importar_subsetor
from segmento import importar_segmento
from segmento_classificacao import importar_segmento_classificacao
from empresa import importar_empresas

from ibov_service import (
    importar_ibov,
    consultar_ibov,
    consultar_ultimo
)

app = FastAPI()

@app.get("/segmentos-classificacao/")
async def get_segmentos_classificacao():
    connection_string = os.getenv("DATABASE_URL")

    try:
        conn = pyodbc.connect(connection_string)

        cursor = conn.cursor()
        cursor.execute("SELECT 1")

        resultado = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        return {
            "status": "ok",
            "mensagem": "Conexão com o banco realizada com sucesso",
            "resultado": resultado
        }

    except Exception as e:
        return {
            "status": "erro",
            "mensagem": str(e)
        }

@app.get("/debug-test")
async def debug_test():
    print("ENTROU NA ROTA DEBUG")

    valor = 10  # BREAKPOINT AQUI

    return {"resultado": valor * 2}


@app.get("/")
def home():
    return {
        "mensagem": "API do Ibovespa funcionando",
        "documentacao": "/docs"
    }


@app.get("/ibov")
def get_ibov(
    data_inicio: date | None = None,
    data_fim: date | None = None,
    limite: int = Query(default=100, ge=1, le=10000)
):

    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=400,
            detail="Data inicial maior que data final"
        )

    dados = consultar_ibov(
        data_inicio,
        data_fim,
        limite
    )

    return {
        "total": len(dados),
        "dados": dados
    }


@app.get("/ibov/ultimo")
def get_ultimo():

    dado = consultar_ultimo()

    if dado is None:
        raise HTTPException(
            status_code=404,
            detail="Nenhum registro encontrado"
        )

    return dado


@app.post("/ibov/importar")
def post_importar():

    try:
        total = importar_ibov("1995-01-01")

        return {
            "status": "sucesso",
            "registros_processados": total
        }

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(erro)
        )


@app.post("/ibov/atualizar")
def post_atualizar():

    try:
        ultimo = consultar_ultimo()

        if ultimo is None:
            data_inicio = "1995-01-01"
        else:
            data_inicio = ultimo["data"].isoformat()

        total = importar_ibov(data_inicio)

        return {
            "status": "sucesso",
            "registros_processados": total,
            "data_consultada": data_inicio
        }

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(erro)
        )
        
@app.post("/cdi/importar")
def importar():
    try:
        return importar_cdi()

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )        
        
@app.post("/importar-setor-economico")
async def importar_setores(
    arquivo: UploadFile = File(...)
):

    if not arquivo.filename or not arquivo.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo deve ser do tipo .xlsx"
        )

    try:
        conteudo = await arquivo.read()

        resultado = importar_setor_economico(
            conteudo
        )

        return resultado

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao importar os setores econômicos."
        )        
        
@app.post("/importar-subsetor")
async def importar_subsetores(
    arquivo: UploadFile = File(...)
):

    if not arquivo.filename or not arquivo.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo deve ser do tipo .xlsx"
        )

    try:
        conteudo = await arquivo.read()

        resultado = importar_subsetor(conteudo)

        return resultado

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao importar os subsetores."
        )        
        
@app.post("/importar-segmento")
async def importar_segmentos(
    arquivo: UploadFile = File(...)
):

    if not arquivo.filename or not arquivo.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo deve ser do tipo .xlsx"
        )

    try:
        conteudo = await arquivo.read()

        resultado = importar_segmento(conteudo)

        return resultado

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao importar os segmentos."
        )        


@app.post("/importar-segmento-classificacao")
async def importar_classificacoes(
    arquivo: UploadFile = File(...)
):

    if not arquivo.filename or not arquivo.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo deve ser do tipo .xlsx"
        )

    try:
        conteudo = await arquivo.read()

        resultado = importar_segmento_classificacao(conteudo)

        return resultado

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao importar as classificações."
        )        
        
@app.post("/importar-empresas")
async def importar_empresas_excel(
    arquivo: UploadFile = File(...)
):

    if not arquivo.filename or not arquivo.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="O arquivo deve ser do tipo .xlsx"
        )

    try:
        conteudo = await arquivo.read()

        resultado = importar_empresas(conteudo)

        return resultado

    except ValueError as erro:
        raise HTTPException(
            status_code=400,
            detail=str(erro)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao importar empresas."
        )        
        