#!/bin/bash

# Parar e remover o container existente
docker stop assetsindicators
docker rm assetsindicators

# Construir a imagem
docker build -t assetsindicators-app .

# Executar o container
docker run --name assetsindicators --link sqlserver:sqlserver -p 8004:8004 -d assetsindicators-app