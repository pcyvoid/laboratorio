# Sistema de Gerenciamento de Laboratório

## Sobre o projeto

Este projeto consiste no desenvolvimento de um sistema web para gerenciamento de atividades e organização de um laboratório de pesquisa. A aplicação foi desenvolvida utilizando Python, Flask e MySQL, com o objetivo de facilitar o acompanhamento de alunos, o controle de presenças e a organização das atividades realizadas no laboratório.

O sistema possui diferentes níveis de acesso para professores e alunos, permitindo que cada usuário tenha acesso às funcionalidades correspondentes ao seu perfil.

## Funcionalidades

### Professor
- Cadastro e remoção de alunos.
- Organização dos alunos em bolsistas e voluntários.
- Registro de presença dos alunos.
- Visualização e confirmação de solicitações de presença.
- Gerenciamento do checklist compartilhado de atividades.
- Cadastro e remoção de atividades.
- Adição e remoção de avisos no calendário do laboratório.
- Visualização das informações dos alunos e suas respectivas presenças.

### Aluno
- Acesso individual por meio de login.
- Solicitação de presença, informando data e horário.
- Acompanhamento do histórico de presenças.
- Visualização do status das solicitações de presença.
- Adição, conclusão e remoção de atividades no checklist.
- Visualização do calendário do laboratório e dos avisos cadastrados.

## Tecnologias utilizadas

- **Python:** linguagem utilizada no desenvolvimento da aplicação.
- **Flask:** framework utilizado para criação da aplicação web e gerenciamento das rotas.
- **MySQL:** sistema gerenciador de banco de dados utilizado para armazenar as informações.
- **HTML:** estruturação das páginas da aplicação.
- **Tailwind CSS:** estilização da interface.
- **Werkzeug:** recursos de segurança e geração de hashes de senhas.

## Estrutura do projeto

```text
laboratorio_final/
│
├── templates/
│   ├── login.html
│   ├── aluno.html
│   └── professor.html
│
├── app.py
├── database.py
├── excecoes.py
├── models.py
├── repositories.py
├── seguranca.py
├── services.py
│
├── requirements.txt
├── .gitignore
└── README.md
```

### Organização dos arquivos Python

- **app.py:** arquivo principal da aplicação, responsável pelas rotas, autenticação e comunicação entre as camadas do sistema.
- **database.py:** responsável pela conexão com o MySQL, criação do banco de dados e gerenciamento das tabelas.
- **models.py:** contém as classes e entidades utilizadas para representar os usuários, presenças, atividades e avisos.
- **repositories.py:** responsável pelas operações de acesso e persistência dos dados no banco de dados.
- **services.py:** concentra as regras de negócio e a comunicação entre os repositórios e a aplicação.
- **seguranca.py:** contém as funções de geração e verificação de hashes das senhas.
- **excecoes.py:** define as exceções personalizadas utilizadas no tratamento de erros do sistema.
- **templates/:** contém as páginas HTML utilizadas na interface da aplicação.

## Requisitos para execução

Para executar o projeto localmente, é necessário possuir:

- Python instalado.
- MySQL Server instalado e em execução.
- Git instalado (opcional, para clonar o repositório).

## Instalação e execução

### 1. Clonar o repositório

```bash
git clone https://github.com/SEU-USUARIO/SEU-REPOSITORIO.git
```

Entre na pasta do projeto:

```bash
cd laboratorio_final
```

### 2. Criar o ambiente virtual

```bash
python -m venv .venv
```

### 3. Ativar o ambiente virtual

No Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Instalar as dependências

```bash
python -m pip install -r requirements.txt
```

### 5. Configurar as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto e configure as informações de conexão com o banco de dados:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=sua_senha
DB_NAME=laboratorio
```

Substitua os valores pelas configurações do seu ambiente.

**Importante:** o arquivo `.env` contém informações confidenciais e não deve ser enviado ao GitHub.

### 6. Executar a aplicação

Com o ambiente virtual ativado e o MySQL em execução, execute:

```bash
python app.py
```

A aplicação estará disponível no endereço:

```text
http://127.0.0.1:5000/
```

Na primeira execução, o sistema realiza a criação do banco de dados e das tabelas necessárias.

## Banco de dados

O sistema utiliza o MySQL para armazenar informações relacionadas a:

- Usuários;
- Presenças;
- Atividades;
- Avisos do calendário.

A conexão é configurada por meio de variáveis de ambiente, permitindo que as credenciais sejam definidas localmente sem precisar expô-las no código-fonte.

## Observações

Este projeto foi desenvolvido apenas com finalidade acadêmica, para o estudo de conceitos de programação orientada a objetos.

As credenciais de demonstração e os mecanismos de inicialização do banco de dados devem ser revisados antes de qualquer implantação em ambiente de produção.