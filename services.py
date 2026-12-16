
from excecoes import AutenticacaoError, PermissaoNegadaError, ValidacaoError
from models import (
    Atividade, AlunoBolsista, AlunoVoluntario, Presenca, Aviso,
)

class LaboratorioService:

    _CLASSES_ALUNO = {"AlunoBolsista": AlunoBolsista, "AlunoVoluntario": AlunoVoluntario}

    def __init__(self, usuarios, alunos, presencas, atividades, avisos):
        self._usuarios = usuarios
        self._alunos = alunos
        self._presencas = presencas
        self._atividades = atividades
        self._avisos = avisos

    # --- login e permissões -------------------------------------------

    def autenticar(self, id_usuario, senha):
        usuario = self._usuarios.buscar_por_id(id_usuario)
        if usuario is None or not usuario.senha_confere(senha):
            raise AutenticacaoError("ID ou senha incorretos.")
        return usuario

    def _obter_solicitante(self, id_solicitante):
        usuario = self._usuarios.buscar_por_id(id_solicitante)
        if usuario is None:
            raise PermissaoNegadaError("Usuário não encontrado.")
        return usuario

    # --- professor ----------------------------------------------------

    def listar_alunos_com_presencas(self):
        return [
            {
                "id": a.id,
                "nome": a.nome,
                "curso": a.curso,
                "tipo": a.rotulo(),
                "tipo_codigo": a.tipo(),
                "carga_horaria": a.carga_horaria_minima_semanal(),
                "presencas": [p.to_dict() for p in self._presencas.listar_por_aluno(a.id)],
            }
            for a in self._alunos.listar()
        ]
    
    def cadastrar_aluno(self, id_aluno, nome, senha, curso=None, tipo="AlunoBolsista"):
        classe = self._CLASSES_ALUNO.get(tipo)
        if classe is None:
            raise ValidacaoError("Tipo de aluno inválido.")
        aluno = classe.com_senha(id_aluno, nome, senha, curso)
        self._alunos.adicionar(aluno)
        return aluno

    def remover_aluno(self, id_solicitante, id_aluno):
        solicitante = self._obter_solicitante(id_solicitante)
        if not solicitante.pode_remover_aluno():  
            raise PermissaoNegadaError("Você não tem permissão para remover alunos.")
        self._alunos.remover(id_aluno)

    def registrar_presenca(self, id_aluno):
        if self._alunos.buscar_por_id(id_aluno) is None:
            raise ValidacaoError("Aluno não encontrado.")
        self._presencas.adicionar(Presenca.agora(id_aluno))

    def confirmar_presenca(self, id_presenca):
        presenca = self._presencas.buscar_por_id(id_presenca)
        if presenca is None:
            raise ValidacaoError("Presença não encontrada.")
        presenca.confirmar()
        self._presencas.atualizar_status(presenca)

    def solicitar_presenca(self, id_aluno, dia, hora):
        if self._alunos.buscar_por_id(id_aluno) is None:
            raise ValidacaoError("Aluno não encontrado.")
        self._presencas.adicionar(Presenca.solicitada(id_aluno, dia, hora))

    def adicionar_aviso(self, dia, texto):
        self._avisos.adicionar(Aviso(dia, texto))

    def remover_aviso(self, id_aviso):
        self._avisos.remover(id_aviso)

    def avisos_calendario(self):
        return [
            {"id": a.id, "data": a.dia.isoformat(), "texto": a.texto}
            for a in self._avisos.listar()
        ]

    def eventos_calendario(self):
        """Todas as presenças (confirmadas e pendentes) com os dados do aluno."""
        alunos = {a.id: a for a in self._alunos.listar()}
        eventos = []
        for p in self._presencas.listar():
            aluno = alunos.get(p.id_aluno)
            if aluno is None:
                continue
            eventos.append({
                "data": p.data_como_date().isoformat(),
                "hora": p.hora,
                "nome": aluno.nome,
                "tipo": aluno.tipo(),
                "status": p.status,
                "confirmada": p.confirmada,
            })
        return eventos

    def listar_atividades(self, id_usuario):
        return [
            {
                **atividade.to_dict(),
                "minha": atividade.id_aluno == id_usuario,
            }
            for atividade in self._atividades.listar()
        ]

    def remover_atividade(self, id_atividade, id_aluno=None):
        # Sem id_aluno, a remoção é administrativa (professor).
        # Com id_aluno, o repositório restringe a remoção ao proprietário.
        self._atividades.remover(id_atividade, id_dono=id_aluno)

    # --- aluno --------------------------------------------------------

    def painel_aluno(self, id_aluno):
        presencas = [
            presenca.to_dict()
            for presenca in self._presencas.listar_por_aluno(id_aluno)
        ]
        return presencas, self.listar_atividades(id_aluno)

    def adicionar_atividade(self, id_aluno, descricao):
        self._atividades.adicionar(Atividade(id_aluno, descricao))

    def alternar_atividade(self, id_atividade):
        self._atividades.alternar_concluida(id_atividade)



