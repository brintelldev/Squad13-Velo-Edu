"""
Módulo desempenho.py - Analisador de Desempenho (Especialista em Notas).

Este agente é responsável por analisar exclusivamente as notas do aluno,
identificando tendências de queda, inconsistências e desempenho abaixo da média.
"""

from typing import Dict, Any, List, Optional
from .base import Agent, AgentResponse
import pandas as pd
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


class AnalisadorDesempenho(Agent):
    """
    Especialista em análise de notas e desempenho acadêmico.
    
    Este agente examina:
    - Média geral do semestre atual
    - Comparação com semestres anteriores
    - Queda de rendimento por disciplina
    - Desempenho abaixo da média
    """
    
    def __init__(self, melhorar_relatorio_com_ia: bool = False):
        """
        Inicializa o analisador de desempenho.
        
        Args:
            melhorar_relatorio_com_ia: Se True, usa IA para melhorar o relatório (opcional, padrão: False)
        """
        super().__init__("Analisador de Desempenho")
        self.melhorar_com_ia = melhorar_relatorio_com_ia and AI_DISPONIVEL
        self.ai_helper = None
        
        if self.melhorar_com_ia:
            try:
                self.ai_helper = AIHelper()
            except Exception:
                self.melhorar_com_ia = False
    
    def analisar(self, dados: Dict[str, Any]) -> AgentResponse:
        """
        Analisa as notas do aluno e identifica padrões de desempenho.
        
        Args:
            dados: Dicionário contendo:
                - 'notas_atuais': Lista de notas do semestre atual
                - 'notas_anteriores': Lista de notas do semestre anterior
                - 'disciplinas': Lista de disciplinas com suas notas
                
        Returns:
            AgentResponse: Análise estruturada do desempenho
        """
        try:
            # Extrai os dados necessários
            notas_atuais = dados.get('notas_atuais', [])
            notas_anteriores = dados.get('notas_anteriores', [])
            disciplinas = dados.get('disciplinas', {})
            
            # Calcula a média geral do semestre atual
            media_atual = self._calcular_media(notas_atuais)
            
            # Calcula a média geral do semestre anterior
            media_anterior = self._calcular_media(notas_anteriores)
            
            # Identifica disciplinas críticas (notas baixas)
            disciplinas_criticas = self._identificar_disciplinas_criticas(disciplinas)
            
            # Calcula a queda de rendimento
            queda_rendimento = media_anterior - media_atual
            
            # Monta o resultado
            resultado = self._montar_resultado(
                media_atual,
                media_anterior,
                queda_rendimento,
                disciplinas_criticas
            )
            
            # Opcionalmente melhora o relatório com IA
            if self.melhorar_com_ia and self.ai_helper:
                try:
                    contexto = {
                        "media_atual": media_atual,
                        "media_anterior": media_anterior,
                        "queda_rendimento": queda_rendimento,
                        "disciplinas_criticas": disciplinas_criticas
                    }
                    resultado = self.ai_helper.melhorar_relatorio(
                        resultado,
                        contexto,
                        "desempenho"
                    )
                except Exception:
                    # Se falhar, mantém o relatório original
                    pass
            
            return AgentResponse(
                agent_name=self.nome,
                status="sucesso",
                resultado=resultado,
                detalhes={
                    "media_atual": media_atual,
                    "media_anterior": media_anterior,
                    "queda_rendimento": queda_rendimento,
                    "disciplinas_criticas": disciplinas_criticas
                }
            )
        
        except Exception as e:
            return AgentResponse(
                agent_name=self.nome,
                status="erro",
                resultado=f"Erro ao analisar desempenho: {str(e)}",
                detalhes={"erro": str(e)}
            )
    
    def _calcular_media(self, notas: List[float]) -> float:
        """
        Calcula a média aritmética de uma lista de notas.
        
        Args:
            notas: Lista de notas
            
        Returns:
            float: Média das notas (0.0 se lista vazia)
        """
        if not notas:
            return 0.0
        return sum(notas) / len(notas)
    
    def _identificar_disciplinas_criticas(self, disciplinas: Dict[str, List[float]]) -> List[str]:
        """
        Identifica disciplinas com desempenho crítico (média < 6.0).
        
        Args:
            disciplinas: Dicionário com nome da disciplina e suas notas
            
        Returns:
            List[str]: Lista de disciplinas críticas
        """
        criticas = []
        for disciplina, notas in disciplinas.items():
            media_disciplina = self._calcular_media(notas)
            if media_disciplina < 6.0:
                criticas.append(disciplina)
        return criticas
    
    def _montar_resultado(
        self,
        media_atual: float,
        media_anterior: float,
        queda: float,
        criticas: List[str]
    ) -> str:
        """
        Monta o texto do resultado da análise.
        
        Args:
            media_atual: Média do semestre atual
            media_anterior: Média do semestre anterior
            queda: Diferença entre as médias
            criticas: Disciplinas críticas
            
        Returns:
            str: Texto formatado do resultado
        """
        resultado = f"Detectada queda de {queda:.1f} pontos na média geral, "
        resultado += f"de {media_anterior:.1f} para {media_atual:.1f}. "
        
        if criticas:
            resultado += f"Disciplinas críticas identificadas: {', '.join(criticas)}."
        else:
            resultado += "Nenhuma disciplina com desempenho crítico."
        
        return resultado

