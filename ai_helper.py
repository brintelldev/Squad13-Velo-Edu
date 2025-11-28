"""
Módulo ai_helper.py - Helper para integração com IA usando LangChain e OpenAI.

Este módulo fornece funções utilitárias para usar LLMs nos agentes,
mantendo a arquitetura existente e adicionando capacidades de IA.
"""

import os
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from openai import OpenAI
from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()


class AIHelper:
    """
    Classe helper para interações com LLM usando LangChain.
    """
    
    def __init__(self, model_name: str = "gpt-4o-mini", temperature: float = 0.3):
        """
        Inicializa o helper de IA.
        
        Args:
            model_name: Nome do modelo OpenAI a usar (padrão: gpt-4o-mini)
            temperature: Temperatura para geração (0.0-1.0, menor = mais determinístico)
        """
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY não encontrada. "
                "Configure a variável de ambiente OPENAI_API_KEY ou crie um arquivo .env"
            )
        
        # Cliente LangChain
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=temperature,
            api_key=api_key
        )
        
        # Cliente OpenAI direto (para uso alternativo)
        self.client = OpenAI(api_key=api_key)
        self.model_name = model_name
        self.temperature = temperature
    
    def gerar_diagnostico(
        self,
        relatorio_desempenho: str,
        relatorio_engajamento: str,
        detalhes_desempenho: Dict[str, Any],
        detalhes_engajamento: Dict[str, Any]
    ) -> str:
        """
        Gera um diagnóstico inteligente usando LLM.
        
        Args:
            relatorio_desempenho: Relatório textual de desempenho
            relatorio_engajamento: Relatório textual de engajamento
            detalhes_desempenho: Detalhes estruturados de desempenho
            detalhes_engajamento: Detalhes estruturados de engajamento
            
        Returns:
            str: Diagnóstico gerado pelo LLM
        """
        messages = [
            SystemMessage(content="""Você é um especialista em análise acadêmica e diagnóstico pedagógico.
Sua função é analisar dados de desempenho e engajamento de alunos e formular hipóteses diagnósticas precisas e acionáveis.

Considere:
- Padrões de queda de rendimento
- Relação entre frequência e desempenho
- Disciplinas críticas e suas implicações
- Contexto geral do aluno

Seja objetivo, específico e focado em identificar a causa raiz do problema."""),
            HumanMessage(content=f"""Analise os seguintes dados de um aluno e formule uma hipótese diagnóstica:

RELATÓRIO DE DESEMPENHO:
{relatorio_desempenho}

DETALHES DE DESEMPENHO:
- Média atual: {detalhes_desempenho.get('media_atual', 'N/A')}
- Média anterior: {detalhes_desempenho.get('media_anterior', 'N/A')}
- Queda de rendimento: {detalhes_desempenho.get('queda_rendimento', 0):.2f} pontos
- Disciplinas críticas: {', '.join(detalhes_desempenho.get('disciplinas_criticas', [])) or 'Nenhuma'}

RELATÓRIO DE ENGAJAMENTO:
{relatorio_engajamento}

DETALHES DE ENGAJAMENTO:
- Percentual de presença: {detalhes_engajamento.get('percentual_presenca', 0):.1f}%
- Total de ausências: {detalhes_engajamento.get('padroes_ausencia', {}).get('total_ausencias', 0)}

Formule uma hipótese diagnóstica clara e específica (máximo 2-3 frases).""")
        ]
        
        try:
            response = self.llm.invoke(messages)
            return response.content.strip()
        except Exception as e:
            # Fallback para diagnóstico básico se a API falhar
            return f"Erro ao gerar diagnóstico com IA: {str(e)}"
    
    def validar_hipotese(
        self,
        hipotese: str,
        detalhes_desempenho: Dict[str, Any],
        detalhes_engajamento: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Valida uma hipótese usando análise crítica com LLM.
        
        Args:
            hipotese: Hipótese a ser validada
            detalhes_desempenho: Detalhes de desempenho
            detalhes_engajamento: Detalhes de engajamento
            
        Returns:
            Dict com 'confirmada', 'nuances', 'evidencias' e 'resultado'
        """
        messages = [
            SystemMessage(content="""Você é um validador crítico de hipóteses pedagógicas (advogado do diabo).
Sua função é analisar hipóteses diagnósticas e:
1. Verificar se são suportadas pelos dados
2. Identificar nuances e exceções
3. Refutar generalizações incorretas
4. Adicionar contexto importante

Seja rigoroso mas construtivo. Se a hipótese estiver incorreta ou incompleta, explique por quê."""),
            HumanMessage(content=f"""Valide criticamente a seguinte hipótese diagnóstica:

HIPÓTESE:
{hipotese}

DADOS DISPONÍVEIS:
- Média atual: {detalhes_desempenho.get('media_atual', 'N/A')}
- Média anterior: {detalhes_desempenho.get('media_anterior', 'N/A')}
- Queda de rendimento: {detalhes_desempenho.get('queda_rendimento', 0):.2f} pontos
- Disciplinas críticas: {', '.join(detalhes_desempenho.get('disciplinas_criticas', [])) or 'Nenhuma'}
- Percentual de presença: {detalhes_engajamento.get('percentual_presenca', 0):.1f}%
- Ausências por disciplina: {detalhes_engajamento.get('padroes_ausencia', {}).get('ausencias_por_disciplina', {})}

Responda em formato JSON com:
{{
    "confirmada": true/false,
    "nuances": ["nuance1", "nuance2"],
    "evidencias": ["evidencia1", "evidencia2"],
    "resultado": "texto resumido da validação"
}}""")
        ]
        
        try:
            response = self.llm.invoke(messages)
            # Tenta parsear JSON da resposta
            import json
            import re
            
            # Extrai JSON da resposta (pode ter texto antes/depois)
            json_match = re.search(r'\{.*\}', response.content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return result
            else:
                # Fallback: estrutura básica
                return {
                    "confirmada": True,
                    "nuances": [],
                    "evidencias": [response.content],
                    "resultado": response.content.strip()
                }
        except Exception as e:
            # Fallback para validação básica
            return {
                "confirmada": True,
                "nuances": [f"Erro ao validar com IA: {str(e)}"],
                "evidencias": [],
                "resultado": f"Hipótese mantida. Erro na validação com IA: {str(e)}"
            }
    
    def gerar_recomendacao(
        self,
        diagnostico: str,
        id_aluno: str,
        nome_aluno: str,
        detalhes_desempenho: Dict[str, Any],
        detalhes_engajamento: Dict[str, Any],
        playbook_opcoes: Dict[str, Dict[str, str]]
    ) -> Dict[str, str]:
        """
        Gera uma recomendação personalizada usando LLM.
        
        Args:
            diagnostico: Diagnóstico validado
            id_aluno: ID do aluno
            nome_aluno: Nome do aluno
            detalhes_desempenho: Detalhes de desempenho
            detalhes_engajamento: Detalhes de engajamento
            playbook_opcoes: Opções de playbook disponíveis
            
        Returns:
            Dict com 'playbook_id', 'titulo', 'canal', 'template_mensagem' e 'justificativa'
        """
        # Formata opções do playbook
        opcoes_texto = "\n".join([
            f"- {pid}: {info['titulo']} - {info['descricao']}"
            for pid, info in playbook_opcoes.items()
        ])
        
        messages = [
            SystemMessage(content="""Você é um conselheiro acadêmico especializado em intervenções pedagógicas.
Sua função é recomendar a ação mais apropriada baseada no diagnóstico do aluno.

Considere:
- A gravidade e especificidade do problema
- O contexto do aluno (desempenho, frequência, disciplinas afetadas)
- A efetividade de cada tipo de intervenção
- A necessidade de escalonamento (de tutoria simples a avaliação especializada)"""),
            HumanMessage(content=f"""Recomende a ação mais apropriada para o aluno:

ALUNO: {nome_aluno} (ID: {id_aluno})

DIAGNÓSTICO:
{diagnostico}

CONTEXTO:
- Média atual: {detalhes_desempenho.get('media_atual', 'N/A')}
- Queda de rendimento: {detalhes_desempenho.get('queda_rendimento', 0):.2f} pontos
- Disciplinas críticas: {', '.join(detalhes_desempenho.get('disciplinas_criticas', [])) or 'Nenhuma'}
- Frequência: {detalhes_engajamento.get('percentual_presenca', 0):.1f}%

OPÇÕES DE INTERVENÇÃO:
{opcoes_texto}

Responda APENAS com o ID do playbook mais apropriado (ex: PB_PEDAG_01). 
Justifique brevemente sua escolha em uma frase.""")
        ]
        
        try:
            response = self.llm.invoke(messages)
            resposta = response.content.strip()
            
            # Extrai o ID do playbook da resposta
            playbook_id = None
            for pid in playbook_opcoes.keys():
                if pid in resposta:
                    playbook_id = pid
                    break
            
            # Se não encontrou, usa lógica de fallback
            if not playbook_id:
                playbook_id = self._escolher_playbook_fallback(
                    detalhes_desempenho, detalhes_engajamento
                )
            
            playbook = playbook_opcoes.get(playbook_id, list(playbook_opcoes.values())[0])
            
            # Gera mensagem personalizada
            mensagem = self._gerar_mensagem_personalizada(
                playbook, id_aluno, nome_aluno, diagnostico
            )
            
            return {
                "playbook_id": playbook_id,
                "titulo": playbook['titulo'],
                "canal": playbook['canal'],
                "template_mensagem": mensagem,
                "justificativa": resposta
            }
        except Exception as e:
            # Fallback para escolha baseada em regras
            playbook_id = self._escolher_playbook_fallback(
                detalhes_desempenho, detalhes_engajamento
            )
            playbook = playbook_opcoes.get(playbook_id, list(playbook_opcoes.values())[0])
            
            return {
                "playbook_id": playbook_id,
                "titulo": playbook['titulo'],
                "canal": playbook['canal'],
                "template_mensagem": playbook['template'].replace('[Nome]', nome_aluno).replace('{id_aluno}', id_aluno),
                "justificativa": f"Recomendação gerada com fallback devido a erro: {str(e)}"
            }
    
    def _escolher_playbook_fallback(
        self,
        detalhes_desempenho: Dict[str, Any],
        detalhes_engajamento: Dict[str, Any]
    ) -> str:
        """Lógica de fallback para escolha de playbook."""
        queda_rendimento = detalhes_desempenho.get('queda_rendimento', 0)
        percentual_presenca = detalhes_engajamento.get('percentual_presenca', 100)
        disciplinas_criticas = detalhes_desempenho.get('disciplinas_criticas', [])
        
        if queda_rendimento > 3.0 and percentual_presenca < 50:
            return "PB_PEDAG_04"
        elif len(disciplinas_criticas) == 1 and percentual_presenca > 70:
            return "PB_PEDAG_02"
        elif len(disciplinas_criticas) > 1 and percentual_presenca < 70:
            return "PB_PEDAG_01"
        else:
            return "PB_PEDAG_03"
    
    def _gerar_mensagem_personalizada(
        self,
        playbook: Dict[str, str],
        id_aluno: str,
        nome_aluno: str,
        diagnostico: str
    ) -> str:
        """Gera uma mensagem personalizada usando o template do playbook."""
        # Por enquanto, usa o template básico
        # Em uma versão mais avançada, poderia usar LLM para personalizar
        mensagem = playbook['template']
        mensagem = mensagem.replace('[Nome]', nome_aluno)
        mensagem = mensagem.replace('{id_aluno}', id_aluno)
        return mensagem
    
    def melhorar_relatorio(
        self,
        relatorio_base: str,
        contexto: Dict[str, Any],
        tipo_relatorio: str = "desempenho"
    ) -> str:
        """
        Melhora um relatório básico usando LLM para torná-lo mais rico em linguagem natural.
        
        Args:
            relatorio_base: Relatório básico gerado por regras
            contexto: Contexto adicional (métricas, detalhes)
            tipo_relatorio: Tipo do relatório ('desempenho' ou 'engajamento')
            
        Returns:
            str: Relatório melhorado
        """
        messages = [
            SystemMessage(content="""Você é um especialista em comunicação acadêmica.
Sua função é transformar relatórios técnicos em textos claros, profissionais e acionáveis,
mantendo a precisão dos dados mas tornando a comunicação mais natural e compreensível."""),
            HumanMessage(content=f"""Melhore o seguinte relatório de {tipo_relatorio}, tornando-o mais claro e profissional,
mas mantendo todas as informações técnicas:

RELATÓRIO ORIGINAL:
{relatorio_base}

CONTEXTO ADICIONAL:
{contexto}

Gere uma versão melhorada (2-3 frases, máximo) que seja clara e profissional.""")
        ]
        
        try:
            response = self.llm.invoke(messages)
            return response.content.strip()
        except Exception as e:
            # Retorna o relatório original se houver erro
            return relatorio_base
    
    def chamar_openai_direto(self, prompt: str, model: str = "gpt-4o-mini") -> str:
        """
        Método alternativo que usa a API direta da OpenAI (sem LangChain).
        
        Args:
            prompt: Texto do prompt para enviar ao modelo
            model: Nome do modelo a usar (padrão: gpt-4o-mini)
            
        Returns:
            str: Resposta do modelo
        """
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            raise Exception(f"Erro ao chamar API OpenAI: {str(e)}")

