from abc import ABC, abstractmethod

from mysql.connector import errorcode, errors

from database import Database
from excecoes import UsuarioJaExisteError
from models import (
    Professor, AlunoBolsista, AlunoVoluntario,
    Presenca, Atividade, Aviso,
)

# "Ponteiros para função" em Python: o tipo gravado no banco escolhe qual
# construtor chamar, sem if/elif.
_FABRICA_USUARIO = {
    "Professor": lambda l: Professor(l["idUsuario"], l["nomeUsuario"], l["senhaUsuario"]),
    "AlunoBolsista": lambda l: AlunoBolsista(l["idUsuario"], l["nomeUsuario"], l["senhaUsuario"], l["curso"]),
    "AlunoVoluntario": lambda l: AlunoVoluntario(l["idUsuario"], l["nomeUsuario"], l["senhaUsuario"], l["curso"]),
}
_TIPOS_ALUNO = ("AlunoBolsista", "AlunoVoluntario")


class RepositorioBase(ABC):
    """Comportamento comum a todos os repositórios.

    Cada subclasse só informa a tabela/colunas e como montar o objeto de
    domínio a partir de uma linha (`_criar_entidade`); listar, buscar e
    remover já vêm prontos daqui.
    """

    _TABELA = ""        # nome da tabela
    _COLUNA_ID = ""     # chave primária
    _COLUNA_DONO = ""   # coluna que aponta para o aluno dono (se houver)
    _ORDEM = ""         # ORDER BY padrão do listar()
    _FILTRO_FIXO = ""   # condição SQL sempre aplicada (ex.: só alunos)

    def __init__(self, database: Database):
        self._db = database  # referência compartilhada com os outros repositórios

    @abstractmethod
    def _criar_entidade(self, linha):
        """Converte uma linha do banco no objeto de domínio."""

    def _condicoes(self, id_entidade=None, id_dono=None):
        condicoes, parametros = [], []
        if self._FILTRO_FIXO:
            condicoes.append(self._FILTRO_FIXO)
        if id_entidade is not None:
            condicoes.append(f"{self._COLUNA_ID} = %s")
            parametros.append(id_entidade)
        if id_dono is not None and self._COLUNA_DONO:
            condicoes.append(f"{self._COLUNA_DONO} = %s")
            parametros.append(id_dono)
        clausula = (" WHERE " + " AND ".join(condicoes)) if condicoes else ""
        return clausula, tuple(parametros)

    def listar(self, id_dono=None):
        clausula, parametros = self._condicoes(id_dono=id_dono)
        with self._db.cursor() as cur:
            cur.execute(f"SELECT * FROM {self._TABELA}{clausula} ORDER BY {self._ORDEM}", parametros)
            linhas = cur.fetchall()
        entidades = (self._criar_entidade(l) for l in linhas)
        return [e for e in entidades if e is not None]

    def buscar_por_id(self, id_entidade):
        clausula, parametros = self._condicoes(id_entidade=id_entidade)
        with self._db.cursor() as cur:
            cur.execute(f"SELECT * FROM {self._TABELA}{clausula}", parametros)
            linha = cur.fetchone()
        return None if linha is None else self._criar_entidade(linha)

    def remover(self, id_entidade, id_dono=None):
        if id_entidade is None:
            raise ValueError("É preciso informar o id a remover.")
        clausula, parametros = self._condicoes(id_entidade, id_dono)
        with self._db.cursor() as cur:
            cur.execute(f"DELETE FROM {self._TABELA}{clausula}", parametros)


class UsuarioRepositorio(RepositorioBase):
    """Único lugar que sabe montar SQL de usuários."""

    _TABELA = "usuarios"
    _COLUNA_ID = "idUsuario"
    _ORDEM = "nomeUsuario"

    def _criar_entidade(self, linha):
        fabrica = _FABRICA_USUARIO.get(linha["tipoUsuario"])
        return fabrica(linha) if fabrica else None

    def adicionar(self, usuario):
        try:
            with self._db.cursor() as cur:
                cur.execute(
                    "INSERT INTO usuarios (idUsuario, nomeUsuario, senhaUsuario, tipoUsuario, curso) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (usuario.id, usuario.nome, usuario.senha_hash, usuario.tipo(), usuario.curso),
                )
        except errors.IntegrityError as erro:
            if erro.errno == errorcode.ER_DUP_ENTRY:
                raise UsuarioJaExisteError(f"Já existe um usuário com o ID '{usuario.id}'.") from erro
            raise


class AlunoRepositorio(UsuarioRepositorio):
    """Especialização que só enxerga alunos (bolsistas e voluntários)."""

    _FILTRO_FIXO = "tipoUsuario IN (" + ", ".join(f"'{t}'" for t in _TIPOS_ALUNO) + ")"


class PresencaRepositorio(RepositorioBase):
    """Único lugar que sabe montar SQL de presenças no laboratório."""

    _TABELA = "presencas"
    _COLUNA_ID = "idPresenca"
    _COLUNA_DONO = "idAluno"
    _ORDEM = "idPresenca DESC"

    def _criar_entidade(self, linha):
        return Presenca(
            linha["idAluno"], linha["data"], linha["hora"], linha["idPresenca"], linha["status"]
        )

    def adicionar(self, presenca):
        with self._db.cursor() as cur:
            cur.execute(
                "INSERT INTO presencas (idAluno, data, hora, status) VALUES (%s, %s, %s, %s)",
                (presenca.id_aluno, presenca.data, presenca.hora, presenca.status),
            )

    def atualizar_status(self, presenca):
        with self._db.cursor() as cur:
            cur.execute(
                "UPDATE presencas SET status = %s WHERE idPresenca = %s",
                (presenca.status, presenca.id),
            )

    def listar_por_aluno(self, id_aluno):
        return self.listar(id_dono=id_aluno)


class AtividadeRepositorio(RepositorioBase):
    """Único lugar que sabe montar SQL do checklist de atividades."""

    _TABELA = "atividades"
    _COLUNA_ID = "idAtividade"
    _COLUNA_DONO = "idAluno"
    _ORDEM = "idAtividade"

    def _criar_entidade(self, linha):
        return Atividade(
            linha["idAluno"], linha["descricao"], linha["concluida"], linha["idAtividade"]
        )

    def adicionar(self, atividade):
        with self._db.cursor() as cur:
            cur.execute(
                "INSERT INTO atividades (idAluno, descricao, concluida) VALUES (%s, %s, %s)",
                (atividade.id_aluno, atividade.descricao, int(atividade.concluida)),
            )

    def alternar_concluida(self, id_atividade):
        with self._db.cursor() as cur:
            cur.execute(
            "UPDATE atividades SET concluida = NOT concluida WHERE idAtividade = %s",
            (id_atividade,),
        )

class AvisoRepositorio(RepositorioBase):
    """Único lugar que sabe montar SQL dos avisos do calendário."""

    _TABELA = "avisos"
    _COLUNA_ID = "idAviso"
    _ORDEM = "data, idAviso"

    def _criar_entidade(self, linha):
        return Aviso(linha["data"], linha["texto"], linha["idAviso"])

    def adicionar(self, aviso):
        with self._db.cursor() as cur:
            cur.execute(
                "INSERT INTO avisos (data, texto) VALUES (%s, %s)",
                (aviso.dia, aviso.texto),
            )