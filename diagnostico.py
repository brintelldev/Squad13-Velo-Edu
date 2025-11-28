"""
Módulo diagnostico.py - Agente de Diagnóstico (O Médico).

Este agente recebe os relatórios dos dois analistas (Desempenho e Engajamento)
e formula uma hipótese inicial sobre a situação do aluno usando IA.
"""

from typing import Dict, Any, Optional
from .base import Agent, AgentResponse
import sys
import os

# Adiciona o diretório pai ao path para importar ai_helper
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from ai_helper import AIHelper
    AI_DISPONIVEL = True
except ImportError:
    AI_DISPONIVEL = False


class AgenteDiagnostico(Agent):
    """
    Especialista em formular hipóteses diagnósticas.
    
    Este agente:
    - Recebe relatórios dos analistas de desempenho e engajamento
    - Sintetiza as informações
    - Formula uma hipótese inicial sobre o problema
    - Prepara o diagnóstico para validação
    """
    
    def __init__(self, usar_ia: bool = True):
        """
        Inicializa o agente de diagnóstico.
        
        Args:
            usar_ia: Se True, usa LLM para gerar diagnósticos. Se False ou se IA não disponível, usa regras.
        """
        # Inicializa a superclasse Agent com um nome descritivo
        super().__init__("Agente de Diagnóstico")
        self.usar_ia = usar_ia and AI_DISPONIVEL
        self.ai_helper = None
        
        if self.usar_ia:
            try:
                self.ai_helper = AIHelper()
            except Exception as e:
                # Se falhar ao inicializar IA, desativa e usa regras
                self.usar_ia = False
                print(f"Aviso: IA não disponível, usando regras. Erro: {str(e)}", file=sys.stderr)
    
    def analisar(self, dados: Dict[str, Any]) -> AgentResponse:
        """
        Formula uma hipótese diagnóstica baseada nos relatórios dos analistas.
        
        Args:
            dados: Dicionário contendo:
                - 'relatorio_desempenho': Resposta do AnalisadorDesempenho
                - 'relatorio_engajamento': Resposta do AnalisadorEngajamento
                - 'detalhes_desempenho': Detalhes da análise de desempenho
                - 'detalhes_engajamento': Detalhes da análise de engajamento
                
        Returns:
            AgentResponse: Hipótese diagnóstica
        """
        try:
            # Extrai os relatórios dos analistas
            relatorio_desempenho = dados.get('relatorio_desempenho', AgentResponse(
                agent_name="", status="", resultado="", detalhes={}
            )).resultado if isinstance(dados.get('relatorio_desempenho'), AgentResponse) else ""
            relatorio_engajamento = dados.get('relatorio_engajamento', AgentResponse(
                agent_name="", status="", resultado="", detalhes={}
            )).resultado if isinstance(dados.get('relatorio_engajamento'), AgentResponse) else ""
            detalhes_desempenho = dados.get('detalhes_desempenho', {})
            detalhes_engajamento = dados.get('detalhes_engajamento', {})
            
            # Tenta usar IA se disponível, senão usa regras
            if self.usar_ia and self.ai_helper:
                try:
                    hipotese = self.ai_helper.gerar_diagnostico(
                        relatorio_desempenho,
                        relatorio_engajamento,
                        detalhes_desempenho,
                        detalhes_engajamento
                    )
                except Exception as e:
                    # Fallback para regras se IA falhar
                    print(f"Aviso: Erro ao usar IA, usando regras. Erro: {str(e)}", file=sys.stderr)
                    hipotese = self._formular_hipotese(detalhes_desempenho, detalhes_engajamento)
            else:
                # Usa lógica baseada em regras
                hipotese = self._formular_hipotese(detalhes_desempenho, detalhes_engajamento)
            
            return AgentResponse(
                agent_name=self.nome,
                status="sucesso",
                resultado=hipotese,
                detalhes={
                    "desempenho": detalhes_desempenho,
                    "engajamento": detalhes_engajamento,
                    "usou_ia": self.usar_ia and self.ai_helper is not None
                }
            )
        
        except Exception as e:
            return AgentResponse(
                agent_name=self.nome,
                status="erro",
                resultado=f"Erro ao formular diagnóstico: {str(e)}",
                detalhes={"erro": str(e)}
            )
    
    def _formular_hipotese(
        self,
        detalhes_desempenho: Dict[str, Any],
        detalhes_engajamento: Dict[str, Any]
    ) -> str:
        """
        Formula a hipótese diagnóstica baseada nos dados.
        
        Args:
            detalhes_desempenho: Detalhes da análise de desempenho
            detalhes_engajamento: Detalhes da análise de engajamento
            
        Returns:
            str: Hipótese diagnóstica
        """
        queda_rendimento = detalhes_desempenho.get('queda_rendimento', 0)
        percentual_presenca = detalhes_engajamento.get('percentual_presenca', 100)
        disciplinas_criticas = detalhes_desempenho.get('disciplinas_criticas', [])
        ausencias_disciplina = detalhes_engajamento.get('padroes_ausencia', {}).get('ausencias_por_disciplina', {})
        
        # Lógica para formular a hipótese
        if queda_rendimento > 2.0 and percentual_presenca < 70:
            # Queda significativa e baixa frequência geral
            hipotese = "Queda de rendimento geral por desengajamento."
        elif disciplinas_criticas and len(disciplinas_criticas) == 1:
            # Problema concentrado em uma disciplina
            disciplina_problema = disciplinas_criticas[0]
            if disciplina_problema in ausencias_disciplina:
                hipotese = f"Dificuldade específica em {disciplina_problema} com ausências concentradas."
            else:
                hipotese = f"Dificuldade específica em {disciplina_problema}."
        elif queda_rendimento > 1.5:
            # Queda moderada
            hipotese = "Queda de rendimento com padrão de ausências seletivas."
        else:
            # Desempenho estável ou leve queda
            hipotese = "Desempenho relativamente estável com possível desengajamento em disciplinas específicas."
        
        return hipotese

