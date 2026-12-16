"""Hierarquia de exceções do sistema.

Todas herdam de LaboratorioError, então o app pode tratar qualquer erro de
regra de negócio num único lugar (errorhandler) e cada subclasse define o
código HTTP correspondente.
"""


class LaboratorioError(Exception):
    """Base de todos os erros de regra de negócio."""

    codigo_http = 400


class ValidacaoError(LaboratorioError):
    """Dado inválido (campo vazio, tamanho excedido, data inválida...)."""


class AutenticacaoError(LaboratorioError):
    """ID ou senha incorretos."""

    codigo_http = 401


class PermissaoNegadaError(LaboratorioError):
    """O usuário não tem permissão para executar a ação."""

    codigo_http = 403


class UsuarioJaExisteError(LaboratorioError):
    """Tentativa de cadastrar um ID que já está em uso."""

    codigo_http = 409
