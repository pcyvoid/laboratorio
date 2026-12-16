import os
from contextlib import contextmanager

import mysql.connector

from seguranca import gerar_hash

try:  # opcional: carrega o arquivo .env se python-dotenv estiver instalado
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class Database:
    """Responsável por tudo que envolve o banco de dados MySQL.

    Encapsula a conexão e a criação das tabelas, escondendo os detalhes de
    acesso ao banco do restante da aplicação.

    As credenciais vêm de variáveis de ambiente (com valores padrão para
    desenvolvimento local): DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME.
    """

    def __init__(self):
        self._config = {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", "3306")),
            "user": os.getenv("DB_USER", "root"),
            "password": os.getenv("DB_PASSWORD", ""),
        }
        self._nome_bd = os.getenv("DB_NAME", "laboratorio")

        self._criar_banco()
        self._criar_tabelas()
        self._popular_usuarios_iniciais()

    def _criar_banco(self):
        """Cria o schema (database) se ele ainda não existir."""
        conexao = mysql.connector.connect(**self._config)
        try:
            cursor = conexao.cursor()
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{self._nome_bd}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.close()
        finally:
            conexao.close()

    @contextmanager
    def cursor(self):
        """Abre uma conexão e entrega um cursor que devolve linhas como dict.

        Ao sair do bloco `with`: faz commit se deu tudo certo, rollback se
        houve exceção, e sempre fecha o cursor e a conexão.
        """
        conexao = mysql.connector.connect(database=self._nome_bd, **self._config)
        cursor = conexao.cursor(dictionary=True)
        try:
            yield cursor
            conexao.commit()
        except Exception:
            conexao.rollback()
            raise
        finally:
            cursor.close()
            conexao.close()

    def _criar_tabelas(self):
        with self.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS presencas (
                    idPresenca INT AUTO_INCREMENT PRIMARY KEY,
                    idAluno    VARCHAR(50) NOT NULL,
                    data       VARCHAR(10) NOT NULL,
                    hora       VARCHAR(5)  NOT NULL,
                    status     ENUM('Pendente', 'Confirmada') NOT NULL DEFAULT 'Confirmada',
                    FOREIGN KEY (idAluno) REFERENCES usuarios (idUsuario) ON DELETE CASCADE
                ) ENGINE=InnoDB
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS avisos (
                    idAviso INT AUTO_INCREMENT PRIMARY KEY,
                    data    DATE NOT NULL,
                    texto   VARCHAR(200) NOT NULL
                ) ENGINE=InnoDB
            """)
            # Migração: bancos criados antes desta versão não têm a coluna status.
            cur.execute(
                "SELECT COUNT(*) AS total FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'presencas' AND COLUMN_NAME = 'status'",
                (self._nome_bd,),
            )
            if cur.fetchone()["total"] == 0:
                cur.execute(
                    "ALTER TABLE presencas ADD COLUMN "
                    "status ENUM('Pendente', 'Confirmada') NOT NULL DEFAULT 'Confirmada'"
                )

    def _popular_usuarios_iniciais(self):
        """Cria usuários de teste (senha 1234) na 1ª execução."""
        with self.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM usuarios")
            total = cur.fetchone()["total"]
            if total == 0:
                cur.executemany(
                    "INSERT INTO usuarios (idUsuario, nomeUsuario, senhaUsuario, tipoUsuario, curso) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    [
                        ("1", "Prof. Marcos", gerar_hash("1234"), "Professor", None),
                        ("2", "Ana", gerar_hash("1234"), "AlunoBolsista", "Ciência da Computação"),
                    ],
                )
