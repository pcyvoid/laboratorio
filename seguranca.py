"""Funções de hash de senha (a única parte do sistema que conhece o algoritmo)."""

from werkzeug.security import check_password_hash, generate_password_hash


def gerar_hash(senha):
    return generate_password_hash(senha)


def verificar_hash(senha_hash, senha):
    return check_password_hash(senha_hash, senha)
