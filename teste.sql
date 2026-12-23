SELECT
    @@VERSION AS Versao,
    @@SERVERNAME AS Servidor,
    DB_NAME() AS BancoAtual;