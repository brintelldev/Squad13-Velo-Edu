# Integração com IA - VeloEdu Challenge

Este projeto agora inclui integração com Inteligência Artificial usando OpenAI GPT através do LangChain.

## 🚀 Configuração

### 1. Instalar dependências

As dependências já estão no `requirements.txt`. Certifique-se de ter instalado:

```bash
pip install -r requirements.txt
```

### 2. Configurar API Key da OpenAI

1. Obtenha uma chave de API da OpenAI em: https://platform.openai.com/api-keys

2. Crie um arquivo `.env` na raiz do projeto:

```bash
OPENAI_API_KEY=sua_chave_api_aqui
```

**Importante:** O arquivo `.env` não deve ser commitado no Git (já está no .gitignore).

### 3. Variáveis de ambiente opcionais

Você pode configurar opcionalmente no `.env`:

```bash
OPENAI_MODEL=gpt-4o-mini
OPENAI_TEMPERATURE=0.3
```

## 🤖 Como Funciona

### Agentes com IA

Os seguintes agentes agora usam IA quando disponível:

1. **AgenteDiagnostico** - Gera hipóteses diagnósticas mais ricas e contextualizadas
2. **ValidadorHipoteses** - Valida hipóteses com análise crítica inteligente
3. **ConselheiroAcademico** - Gera recomendações personalizadas baseadas no contexto

### Fallback Automático

O sistema possui **fallback automático**:
- Se a API key não estiver configurada → usa regras baseadas em lógica
- Se a API falhar → automaticamente usa regras como backup
- O sistema continua funcionando mesmo sem IA

### Melhorias Opcionais

Os analisadores de **Desempenho** e **Engajamento** podem opcionalmente melhorar seus relatórios com IA (desativado por padrão para economizar chamadas de API).

## 📊 Uso

O uso é **transparente** - o sistema funciona exatamente como antes:

```bash
python analisar_aluno.py --id alu_101
```

Se a API key estiver configurada, o sistema usará IA automaticamente. Caso contrário, usará as regras baseadas em lógica.

## 🔍 Verificando se IA está sendo usada

O JSON de resposta inclui um campo `usou_ia` nos detalhes dos agentes que usam IA:

```json
{
  "processoDeAnalise": {
    "hipoteseInicial": "...",
    "validacaoDaHipotese": "..."
  },
  "acaoRecomendada": {
    "playbookId": "...",
    ...
  }
}
```

## ⚙️ Desabilitar IA

Se você quiser desabilitar a IA e usar apenas regras, você pode:

1. Não configurar a variável `OPENAI_API_KEY`
2. Ou modificar o código para passar `usar_ia=False` na inicialização dos agentes

## 💡 Benefícios da IA

- **Diagnósticos mais precisos**: Análise contextual mais rica
- **Validação crítica**: Identifica nuances e exceções que regras simples podem perder
- **Recomendações personalizadas**: Ações mais adequadas ao contexto específico do aluno
- **Linguagem natural**: Relatórios mais claros e profissionais (quando habilitado)

## 🛠️ Estrutura Técnica

- **ai_helper.py**: Módulo helper com funções para interagir com OpenAI via LangChain
- **Agentes atualizados**: Todos os agentes principais agora suportam IA com fallback
- **Modular**: A IA é opcional e não quebra a funcionalidade existente

## 📝 Notas

- O modelo padrão é `gpt-4o-mini` (mais econômico)
- A temperatura padrão é `0.3` (mais determinístico, menos criativo)
- Cada análise faz 3 chamadas de API (diagnóstico, validação, recomendação)
- O custo é baixo devido ao uso do modelo mini

## 🐛 Troubleshooting

**Erro: "OPENAI_API_KEY não encontrada"**
- Verifique se o arquivo `.env` existe e contém a chave
- Certifique-se de que o `python-dotenv` está instalado

**Erro: "Rate limit exceeded"**
- Você atingiu o limite de chamadas da API
- Aguarde alguns minutos ou verifique seu plano OpenAI

**Sistema usando regras mesmo com API key configurada**
- Verifique os logs para mensagens de erro
- O sistema automaticamente faz fallback se houver problemas com a API

