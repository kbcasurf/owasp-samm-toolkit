# owasp-samm-toolkit

> A lightweight **OWASP SAMM v2** toolkit: run a maturity assessment, compute
> scores per practice and business function, generate a prioritised improvement
> **roadmap**, and render a Markdown **report** with an SVG maturity radar.

[![CI](https://github.com/kbcasurf/owasp-samm-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/kbcasurf/owasp-samm-toolkit/actions/workflows/ci.yml)

---

## What this demonstrates

Running an AppSec program the way a **SAMM assessment** actually works — not just
operating scanners, but **measuring maturity, setting targets, and producing an
actionable roadmap**. It models the full SAMM v2 structure:

- **5 business functions** → **15 security practices** → **2 streams each** → **3 maturity levels**
- Answers are fractions per practice/stream/level (`0 / 0.25 / 0.5 / 0.75 / 1.0`)
- Scores roll up: stream → practice → business function → overall (all on a 0–3 scale)
- A **target profile** drives gap analysis and a ranked roadmap

No heavy dependencies — pure Python + PyYAML. The radar chart is generated as
hand-built **SVG** (no matplotlib), so output embeds cleanly on GitHub.

## Install

Requires **Python 3.9+**.

```bash
pip install -e .        # exposes the `samm-tool` command
# or run without installing:
python -m samm_tool --help
```

## Usage

```bash
# 1. Create a blank assessment (+ a target profile)
samm-tool init -o assessment.yaml --target target.yaml --target-level 2.0

# 2. Fill in assessment.yaml, then see the scores
samm-tool score assessment.yaml

# 3. Get a prioritised improvement roadmap
samm-tool roadmap assessment.yaml --target target.yaml

# 4. Generate a Markdown report + SVG radar
samm-tool report assessment.yaml --target target.yaml --outdir reports
```

## Web interview app

For live interviews, use the browser-based interface instead of hand-editing
`assessment.yaml`. This section is a complete manual for it.

This is an additional way to use the toolkit — the YAML/CLI workflow above
keeps working exactly as documented, and doesn't require Flask.

### Instalação e inicialização

```bash
pip install -e ".[web]"   # instala o Flask (dependência opcional)
samm-tool web              # inicia em http://127.0.0.1:5000
```

Opções do comando `web`:

| Flag | Padrão | Descrição |
|---|---|---|
| `--host` | `127.0.0.1` | endereço de rede onde o servidor escuta |
| `--port` | `5000` | porta TCP |
| `--debug` | desativado | ativa o modo debug do Flask (reload automático, tracebacks detalhados) |

### 1. Criar uma conta (Cadastro)

Acesse `http://127.0.0.1:5000` (redireciona para `/login` se você não estiver
logado) e clique em **Cadastre-se**. Preencha:

- **Nome** — seu nome
- **Cargo** — seu papel (ex.: AppSec Analyst)
- **Organização** — a empresa/time a que **você** pertence (não é a
  organização avaliada — isso é pedido depois, por avaliação)
- **E-mail** — usado como login; precisa ser único
- **Senha** — mínimo de 8 caracteres, sem outras regras de complexidade

Ao cadastrar, você já entra logado automaticamente e é levado direto ao
dashboard (**Minhas avaliações**). Um e-mail já cadastrado gera uma mensagem
de erro e o formulário é reexibido sem criar a conta.

### 2. Entrar / Sair

- **Entrar** (`/login`): e-mail e senha.
- **Sair**: botão **Sair** no canto superior direito, disponível em qualquer
  página enquanto você estiver logado.

A sessão usa um cookie assinado pelo Flask (chave gerada uma vez e persistida
em `instance/secret_key`); ela não expira automaticamente além do
comportamento padrão do navegador.

### 3. Dashboard ("Minhas avaliações")

A tela inicial (`/`) mostra:

- Um cartão **Entrevista em andamento**, com o botão **Continuar**, se você
  tiver uma avaliação ainda não concluída.
- O botão **Nova avaliação**, para começar uma nova entrevista.
- A lista de **Avaliações concluídas**, cada uma linkando para sua página de
  resultado.

> **Nota:** o dashboard só exibe a avaliação em andamento mais recente. Se
> você clicar em "Nova avaliação" com uma entrevista já em andamento, a
> anterior continua salva no banco, mas deixa de aparecer no dashboard —
> finalize uma entrevista antes de iniciar outra para não perder o acesso a
> ela pela interface.

### 4. Iniciar uma nova avaliação

Em **Nova avaliação** (`/assessments/new`), preencha os dados da entrevista:

- **Organização** — a organização/empresa sendo avaliada
- **Projeto** — o projeto ou produto em escopo
- **Entrevistado** — nome de quem está sendo entrevistado
- **Data** — data da entrevista

Ao confirmar (**Iniciar entrevista**), a avaliação é criada com status "em
andamento" e você é levado direto para a primeira pergunta do questionário.

### 5. Responder o questionário

O questionário cobre as **15 práticas SAMM**, cada uma com **2 streams (A e
B)** — 30 telas no total, sempre na mesma ordem (prática × stream, nunca
embaralhada). Cada tela mostra:

- O código e nome da prática (ex.: `SM · Strategy & Metrics`) e o stream
  atual, com o número da pergunta no topo ("Pergunta X de 30")
- Os **3 níveis de maturidade** dessa prática/stream, cada um com seu
  objetivo descrito
- Para cada nível, uma escolha entre 5 respostas:

| Resposta | Valor numérico |
|---|---|
| Não | 0.0 |
| Pouco | 0.25 |
| Parcialmente | 0.5 |
| Majoritariamente | 0.75 |
| Sim | 1.0 |

Navegação:

- **Avançar** salva as 3 respostas da tela atual e avança para a próxima.
  As 3 respostas são obrigatórias — a tela não avança sem elas.
- **Voltar** (disponível a partir da 2ª pergunta) volta para a tela anterior
  sem perder o que já foi respondido; as respostas já salvas aparecem
  pré-selecionadas ao revisitar uma tela.

Cada resposta é gravada no banco assim que você clica em **Avançar** — não há
um botão "salvar" separado, nem risco de perder respostas já dadas. Se você
fechar o navegador no meio da entrevista, pode voltar mais tarde, entrar de
novo e clicar em **Continuar** no dashboard: você retoma exatamente na
próxima pergunta ainda não respondida.

Ao responder a última das 30 telas, a avaliação é marcada como concluída
automaticamente e você é redirecionado para a página de resultado.

### 6. Página de resultado

Depois de concluída, a avaliação sempre mostra (`/assessments/<id>/result`):

- **Maturidade geral** — média das 15 práticas, na escala 0–3
- O **radar de maturidade** (SVG), com a pontuação atual sobreposta à meta
  padrão (nível 2.0 em todas as práticas — o mesmo padrão usado por
  `samm-tool roadmap`/`report` sem `--target`)
- Tabela de **pontuação por função de negócio** (Governance, Design,
  Implementation, Verification, Operations)
- Tabela de **pontuação por prática** (as 15 práticas, cada uma 0–3)
- **Roteiro de melhoria** — lista priorizada pelo maior gap em relação à
  meta, com as ações concretas (nível a alcançar em cada stream) para fechar
  cada gap; se todas as práticas já atingem a meta, isso é indicado
  explicitamente em vez de uma lista vazia
- Links para baixar **report.md** e **radar.svg**, gerados pelos mesmos
  módulos usados pelo fluxo `samm-tool report` da CLI

Avaliações concluídas são somente leitura — não há edição de respostas pela
interface depois de concluídas.

### Onde os dados ficam

Tudo fica em `instance/`, criado na pasta de onde você rodou `samm-tool web`
(ignorado pelo git — nunca é versionado):

- `instance/samm.db` — banco SQLite com usuários, avaliações e respostas
- `instance/secret_key` — chave usada para assinar os cookies de sessão
  (gerada uma única vez, com permissão restrita ao dono do arquivo)
- `instance/reports/<id>/report.md` e `radar.svg` — gerados na primeira vez
  que a página de resultado de cada avaliação é aberta, e reutilizados pelos
  links de download

### Segurança

- Senhas com hash PBKDF2 (`werkzeug.security`), nunca armazenadas em texto
  puro
- Proteção CSRF em todo formulário que altera dados (cadastro, login,
  logout, nova avaliação, questionário)
- Cada avaliação só é acessível pelo usuário que a criou — qualquer
  tentativa de acessar a avaliação de outro usuário retorna 404
- Texto livre enviado pelo usuário (nome, cargo, organização, projeto,
  entrevistado) nunca é renderizado como HTML bruto — sempre com escape
  automático do Jinja2, prevenindo XSS

## Example

A worked, fictional assessment lives in [`examples/`](examples/); the generated
output is committed in [`reports/`](reports/):

- 📊 [`reports/report.md`](reports/report.md) — full report
- 🕸️ [`reports/radar.svg`](reports/radar.svg) — maturity radar (current vs target)

Regenerate it with:

```bash
samm-tool report examples/example-assessment.yaml \
  --target examples/target-profile.yaml --outdir reports
```

## Assessment format

```yaml
meta:
  organization: Acme FinTech
  assessor: Jane Doe
  date: 2026-07-20
answers:
  SM: {A: {1: 1.0, 2: 0.25, 3: 0.0}, B: {1: 0.5, 2: 0.25, 3: 0.0}}
  # ... all 15 practice codes (SM PC EG TA SR SA SB SD DM AA RT ST IM EM OM)
```

## Target profile format

The `roadmap` and `report` commands take an optional `--target` profile: a
per-practice maturity goal on the 0–3 scale. Generate one with
`init --target`, or hand-write it — any practice you omit falls back to
`--target-level` (default `2.0`).

```yaml
targets:
  SM: 2.0
  SB: 3.0   # aim higher where the team is strong
  EG: 1.5   # pragmatic floor for lower-priority practices
  # ... any of the 15 practice codes; omitted ones use --target-level
```

## Scoring model

| Level | Formula | Range |
|---|---|---|
| Stream | sum of its 3 level fractions | 0.0–3.0 |
| Practice | mean of streams A and B | 0.0–3.0 |
| Business function | mean of its 3 practices | 0.0–3.0 |
| Overall | mean of all 15 practices | 0.0–3.0 |

## Development

```bash
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Attribution

The SAMM model text is summarised from the **OWASP SAMM v2** project
(CC BY-SA 4.0). See [`NOTICE`](NOTICE). This toolkit's code is MIT-licensed
(see [`LICENSE`](LICENSE)) and is an independent, unofficial helper — not an
official OWASP release.
