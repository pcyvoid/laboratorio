from abc import ABC, abstractmethod
from datetime import date, datetime

from excecoes import ValidacaoError
from seguranca import gerar_hash, verificar_hash

FORMATO_DATA = "%d/%m/%Y"
TAMANHO_MIN_SENHA = 4

def _texto_obrigatorio(valor, campo, maximo):
    """Valida e normaliza um texto obrigatório (sem espaços nas pontas)."""
    texto = (valor or "").strip()
    if not texto:
        raise ValidacaoError(f"{campo} não pode ficar vazio.")
    if len(texto) > maximo:
        raise ValidacaoError(f"{campo} deve ter no máximo {maximo} caracteres.")
    return texto

# ======================================================================
# USUÁRIOS
#
#   Usuario (abstrata)
#   ├── Professor
#   └── Aluno (abstrata)
#       ├── AlunoBolsista
#       └── AlunoVoluntario
# ======================================================================

class Usuario(ABC):
    """Classe abstrata que representa um usuário do sistema.

    Encapsula os dados comuns e obriga, via métodos abstratos, que cada
    subclasse diga como se comporta (polimorfismo no lugar de if/elif por
    tipo espalhados pelo código).

    A senha nunca é guardada em texto puro: só o hash fica no objeto, e só
    esta classe sabe comparar/alterar a senha.
    """

    def __init__(self, id_usuario, nome, senha_hash):
        self._id = _texto_obrigatorio(id_usuario, "O ID", 50)
        self._nome = _texto_obrigatorio(nome, "O nome", 100)
        self._senha_hash = senha_hash

    @classmethod
    def com_senha(cls, id_usuario, nome, senha, *args, **kwargs):
        """Cria um usuário NOVO a partir da senha em texto puro.

        Funciona para qualquer subclasse (os argumentos extras, como o curso
        do aluno, são repassados ao construtor da classe que chamou).
        """
        cls.validar_senha(senha)
        return cls(id_usuario, nome, gerar_hash(senha), *args, **kwargs)

    @staticmethod
    def validar_senha(senha):
        if not senha or len(senha) < TAMANHO_MIN_SENHA:
            raise ValidacaoError(f"A senha deve ter pelo menos {TAMANHO_MIN_SENHA} caracteres.")

    # --- dados encapsulados -------------------------------------------

    @property
    def id(self):
        return self._id

    @property
    def nome(self):
        return self._nome

    @nome.setter
    def nome(self, novo_nome):
        self._nome = _texto_obrigatorio(novo_nome, "O nome", 100)

    @property
    def senha_hash(self):
        """Somente o hash é exposto (para persistência), nunca a senha."""
        return self._senha_hash

    @property
    def curso(self):
        return None  # só o Aluno tem curso

    def senha_confere(self, senha_informada):
        return verificar_hash(self._senha_hash, senha_informada)

    def alterar_senha(self, nova_senha):
        self.validar_senha(nova_senha)
        self._senha_hash = gerar_hash(nova_senha)

    # --- comportamento que cada subclasse define ----------------------

    @abstractmethod
    def tipo(self):
        """Nome do tipo, usado para gravar/comparar no banco."""

    @abstractmethod
    def papel(self):
        """Grupo de acesso ('Professor' ou 'Aluno'), usado nas permissões."""

    @abstractmethod
    def rota_padrao(self):
        """Nome da rota Flask para onde esse usuário vai após o login."""

    @abstractmethod
    def pode_remover_aluno(self):
        """Se o usuário pode remover alunos do laboratório."""

    def carga_horaria_minima_semanal(self):
        return 0

    def rotulo(self):
        """Texto amigável para exibir na interface."""
        return self.tipo()

    # --- métodos especiais --------------------------------------------

    def __eq__(self, outro):
        if not isinstance(outro, Usuario):
            return NotImplemented
        return type(self) is type(outro) and self._id == outro._id

    def __hash__(self):
        return hash((type(self), self._id))

    def __str__(self):
        return f"{self._nome} ({self.rotulo()})"

    def __repr__(self):
        return f"{type(self).__name__}(id={self._id!r}, nome={self._nome!r})"

class Professor(Usuario):
    def tipo(self):
        return "Professor"

    def papel(self):
        return "Professor"

    def rota_padrao(self):
        return "professor"

    def pode_remover_aluno(self):
        return True

class Aluno(Usuario):
    """Classe abstrata: todo aluno é bolsista ou voluntário."""

    def __init__(self, id_usuario, nome, senha_hash, curso=None):
        super().__init__(id_usuario, nome, senha_hash)
        self.curso = curso  # passa pelo setter (validação)

    @property
    def curso(self):
        return self._curso

    @curso.setter
    def curso(self, valor):
        texto = (valor or "").strip()
        if len(texto) > 100:
            raise ValidacaoError("O curso deve ter no máximo 100 caracteres.")
        self._curso = texto or None

    def papel(self):
        return "Aluno"

    def rota_padrao(self):
        return "aluno"

    def pode_remover_aluno(self):
        return False

    @abstractmethod
    def carga_horaria_minima_semanal(self):
        """Cada tipo de aluno tem sua própria carga mínima."""

class AlunoBolsista(Aluno):
    CARGA_HORARIA_SEMANAL = 16  # valor ilustrativo, ajuste à regra do laboratório

    def tipo(self):
        return "AlunoBolsista"

    def carga_horaria_minima_semanal(self):
        return self.CARGA_HORARIA_SEMANAL

    def rotulo(self):
        return "Bolsista"

class AlunoVoluntario(Aluno):
    CARGA_HORARIA_SEMANAL = 8  # valor ilustrativo, ajuste à regra do laboratório

    def tipo(self):
        return "AlunoVoluntario"

    def carga_horaria_minima_semanal(self):
        return self.CARGA_HORARIA_SEMANAL

    def rotulo(self):
        return "Voluntário"

# ======================================================================
# REGISTROS
#
#   Registro (abstrata)
#   ├── Presenca
#   └── Atividade
#       └── AtividadeComPrazo
# ======================================================================

class Registro(ABC):
    """Base dos registros que pertencem a um aluno (id + dono)."""

    def __init__(self, id_aluno, id_registro=None):
        self._id_aluno = id_aluno
        self._id = id_registro

    @property
    def id(self):
        return self._id

    @property
    def id_aluno(self):
        return self._id_aluno

    @abstractmethod
    def to_dict(self):
        """Representação simples, usada pelos templates."""

    def __eq__(self, outro):
        if self is outro:
            return True
        if not isinstance(outro, Registro):
            return NotImplemented
        return type(self) is type(outro) and self._id is not None and self._id == outro._id

    def __hash__(self):
        return hash((type(self), self._id))

    def __repr__(self):
        return f"{type(self).__name__}(id={self._id!r}, aluno={self._id_aluno!r})"

STATUS_PENDENTE = "Pendente"
STATUS_CONFIRMADA = "Confirmada"

class Presenca(Registro):
    """Um registro de dia/hora em que um aluno esteve (ou estará) no laboratório.

    Quando o aluno solicita, nasce 'Pendente'; o professor depois confirma.
    """

    def __init__(self, id_aluno, data, hora, id_presenca=None, status=STATUS_CONFIRMADA):
        super().__init__(id_aluno, id_presenca)
        self._data = data  # texto dd/mm/aaaa
        self._hora = hora  # texto hh:mm
        if status not in (STATUS_PENDENTE, STATUS_CONFIRMADA):
            raise ValidacaoError("Status de presença inválido.")
        self._status = status

    @classmethod
    def agora(cls, id_aluno, momento=None):
        """Presença registrada pelo professor: já nasce confirmada."""
        momento = momento or datetime.now()
        return cls(id_aluno, momento.strftime(FORMATO_DATA), momento.strftime("%H:%M"))

    @classmethod
    def solicitada(cls, id_aluno, dia, hora):
        """Presença pedida pelo aluno para um dia/hora: nasce pendente."""
        if not isinstance(dia, date):
            raise ValidacaoError("Informe uma data válida.")
        try:
            datetime.strptime((hora or "").strip(), "%H:%M")
        except ValueError:
            raise ValidacaoError("Informe uma hora válida (hh:mm).")
        return cls(id_aluno, dia.strftime(FORMATO_DATA), hora.strip(), status=STATUS_PENDENTE)

    @property
    def data(self):
        return self._data

    @property
    def hora(self):
        return self._hora

    @property
    def status(self):
        return self._status

    @property
    def confirmada(self):
        return self._status == STATUS_CONFIRMADA

    def confirmar(self):
        self._status = STATUS_CONFIRMADA

    def data_como_date(self):
        return datetime.strptime(self._data, FORMATO_DATA).date()

    def to_dict(self):
        return {
            "id": self._id,
            "data": self._data,
            "hora": self._hora,
            "status": self._status,
            "confirmada": self.confirmada,
        }

class Atividade(Registro):
    """Um item do checklist de atividades de um aluno."""

    def __init__(self, id_aluno, descricao, concluida=False, id_atividade=None):
        super().__init__(id_aluno, id_atividade)
        self.descricao = descricao  # passa pelo setter (validação)
        self._concluida = bool(concluida)

    @property
    def descricao(self):
        return self._descricao

    @descricao.setter
    def descricao(self, valor):
        self._descricao = _texto_obrigatorio(valor, "A descrição", 500)

    @property
    def concluida(self):
        return self._concluida

    def to_dict(self):
        return {
            "id": self._id,
            "descricao": self._descricao,
            "concluida": self._concluida,
        }


class Aviso:
    """Anotação do professor em uma data do calendário."""

    def __init__(self, dia, texto, id_aviso=None):
        if not isinstance(dia, date):
            raise ValidacaoError("Informe uma data válida para o aviso.")
        self._dia = dia
        self.texto = texto  # passa pelo setter (validação)
        self._id = id_aviso

    @property
    def id(self):
        return self._id

    @property
    def dia(self):
        return self._dia

    @property
    def texto(self):
        return self._texto

    @texto.setter
    def texto(self, valor):
        self._texto = _texto_obrigatorio(valor, "O aviso", 200)
