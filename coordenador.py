"""
Módulo coordenador.py - Coordenador de Análise (O Maestro).

Este agente gerencia todo o fluxo de análise. Ele:
1. Recebe o ID do aluno
2. Convoca os especialistas em paralelo
3. Coleta os resultados
4. Orquestra a validação
5. Monta o relatório final
"""

from typing import Dict, Any, List, Optional
import pandas as pd
from datetime import datetime
import os
from pathlib import Path
from .base import Agent, AgentResponse
from .desempenho import AnalisadorDesempenho
from .engajamento import AnalisadorEngajamento
from .diagnostico import AgenteDiagnostico
from .validador import ValidadorHipoteses
from .conselheiro import ConselheiroAcademico

class CoordenadorAnalise(Agent):
    """
    Maestro que orquestra toda a análise multiagente.
    
    Este agente:
    - Gerencia o fluxo de dados entre os agentes
    - Executa análises em paralelo quando possível
    - Consolida resultados
    - Monta o JSON final
    """
    
    def __init__(self, caminho_dataset: str):
        """
        Inicializa o coordenador.

        Args:
            caminho_dataset: Caminho para o arquivo CSV consolidado OU pasta CSVs com arquivos separados
        """
        # Inicializa a superclasse Agent com um nome legível
        super().__init__("Coordenador de Análise")
        self.caminho_dataset = caminho_dataset
        self.df = None
        self.df_alunos = None
        self.df_notas = None
        self.df_avaliacoes = None
        self.df_frequencias = None
        self.df_materias = None
        self._carregar_dataset()

        # Inicializa os agentes especializados
        self.analisador_desempenho = AnalisadorDesempenho()
        self.analisador_engajamento = AnalisadorEngajamento()
        self.agente_diagnostico = AgenteDiagnostico()
        self.validador_hipoteses = ValidadorHipoteses()
        self.conselheiro_academico = ConselheiroAcademico()
    
    def _carregar_dataset(self):
        """Carrega o dataset CSV (arquivo único ou pasta CSVs)."""
        try:
            caminho = Path(self.caminho_dataset)
            
            # Verifica se é uma pasta ou arquivo
            if caminho.is_dir():
                # Carrega CSVs separados da pasta
                self._carregar_csvs_separados(caminho)
            elif caminho.is_file():
                # Carrega arquivo CSV consolidado (compatibilidade com versão anterior)
                self.df = pd.read_csv(self.caminho_dataset)
            else:
                raise Exception(f"Caminho não encontrado: {self.caminho_dataset}")
        except Exception as e:
            raise Exception(f"Erro ao carregar dataset: {str(e)}")
    
    def _carregar_csvs_separados(self, pasta_csvs: Path):
        """
        Carrega e consolida os CSVs separados da pasta CSVs.
        
        Args:
            pasta_csvs: Caminho para a pasta com os CSVs
        """
        # Carrega cada CSV
        self.df_alunos = pd.read_csv(pasta_csvs / 'aluno.csv')
        self.df_notas = pd.read_csv(pasta_csvs / 'nota.csv')
        self.df_avaliacoes = pd.read_csv(pasta_csvs / 'avaliacao.csv')
        self.df_frequencias = pd.read_csv(pasta_csvs / 'frequencia.csv')
        self.df_materias = pd.read_csv(pasta_csvs / 'materia.csv')
        
        # Consolida os dados fazendo JOINs
        # 1. Nota + Avaliação (para ter semestre e id_materia)
        df_notas_avaliacoes = self.df_notas.merge(
            self.df_avaliacoes,
            on='id_avaliacao',
            how='left'
        )
        
        # 2. Adiciona informações do aluno
        df_completo = df_notas_avaliacoes.merge(
            self.df_alunos,
            on='id_aluno',
            how='left'
        )
        
        # 3. Adiciona nome da matéria
        df_completo = df_completo.merge(
            self.df_materias,
            on='id_materia',
            how='left'
        )
        
        # 4. Adiciona frequência
        df_completo = df_completo.merge(
            self.df_frequencias[['id_aluno', 'id_materia', 'presenca_percentual']],
            on=['id_aluno', 'id_materia'],
            how='left'
        )
        
        # Renomeia colunas para compatibilidade com código existente
        df_completo = df_completo.rename(columns={
            'nome': 'nome_aluno',
            'semestre': 'semestre_letivo',
            'id_materia': 'id_disciplina',
            'nome_materia': 'nome_disciplina'
        })
        
        # Cria coluna tipo_evento (todas as notas são 'prova')
        df_completo['tipo_evento'] = 'prova'
        
        # Para frequência, cria registros de 'aula' baseados no presenca_percentual
        # Vamos criar eventos de presença baseados na frequência
        # Simula múltiplos eventos de aula baseados no percentual de presença
        df_freq_eventos_list = []
        for _, freq_row in self.df_frequencias.iterrows():
            # Cria 10 eventos simulados baseados no percentual
            num_eventos = 10
            num_presentes = int((freq_row['presenca_percentual'] / 100) * num_eventos)
            
            for i in range(num_eventos):
                df_freq_eventos_list.append({
                    'id_aluno': freq_row['id_aluno'],
                    'id_materia': freq_row['id_materia'],
                    'presenca': 1 if i < num_presentes else 0,
                    'tipo_evento': 'aula'
                })
        
        if df_freq_eventos_list:
            df_freq_eventos = pd.DataFrame(df_freq_eventos_list)
            df_freq_eventos = df_freq_eventos.merge(
                self.df_alunos[['id_aluno', 'nome']],
                on='id_aluno',
                how='left'
            )
            df_freq_eventos = df_freq_eventos.merge(
                self.df_materias,
                on='id_materia',
                how='left'
            )
            df_freq_eventos = df_freq_eventos.rename(columns={
                'nome': 'nome_aluno',
                'id_materia': 'id_disciplina',
                'nome_materia': 'nome_disciplina'
            })
            df_freq_eventos['semestre_letivo'] = 1  # Usa semestre 1 como padrão para frequência
            df_freq_eventos['nota'] = None
            
            # Combina notas e frequências
            self.df = pd.concat([df_completo, df_freq_eventos], ignore_index=True)
        else:
            self.df = df_completo
    
    def analisar(self, dados: Dict[str, Any]) -> AgentResponse:
        """
        Orquestra a análise completa de um aluno.
        
        Args:
            dados: Dicionário contendo:
                - 'id_aluno': ID do aluno a analisar
                
        Returns:
            AgentResponse: Resultado completo da análise
        """
        try:
            id_aluno = dados.get('id_aluno')
            
            if not id_aluno:
                raise ValueError("ID do aluno não fornecido")
            
            # Converte para string para consistência
            id_aluno_str = str(id_aluno)
            
            # Extrai dados do aluno
            dados_aluno = self._extrair_dados_aluno(id_aluno_str)
            
            if not dados_aluno:
                raise ValueError(f"Aluno {id_aluno} não encontrado")
            
            # Executa análises em paralelo (simulado sequencialmente)
            resultado_desempenho = self.analisador_desempenho.analisar(
                dados_aluno['dados_desempenho']
            )
            
            resultado_engajamento = self.analisador_engajamento.analisar(
                dados_aluno['dados_engajamento']
            )
            
            # Formular diagnóstico
            resultado_diagnostico = self.agente_diagnostico.analisar({
                'relatorio_desempenho': resultado_desempenho,
                'relatorio_engajamento': resultado_engajamento,
                'detalhes_desempenho': resultado_desempenho.detalhes,
                'detalhes_engajamento': resultado_engajamento.detalhes
            })
            
            # Validar hipótese
            resultado_validacao = self.validador_hipoteses.analisar({
                'hipotese': resultado_diagnostico.resultado,
                'detalhes_desempenho': resultado_desempenho.detalhes,
                'detalhes_engajamento': resultado_engajamento.detalhes
            })
            
            # Recomendar ação
            resultado_acao = self.conselheiro_academico.analisar({
                'diagnostico': resultado_validacao.resultado,
                'id_aluno': id_aluno_str,
                'nome_aluno': dados_aluno['nome_aluno'],
                'detalhes_desempenho': resultado_desempenho.detalhes,
                'detalhes_engajamento': resultado_engajamento.detalhes
            })
            
            # Monta o JSON final
            json_final = self._montar_json_final(
                id_aluno_str,
                dados_aluno,
                resultado_desempenho,
                resultado_engajamento,
                resultado_diagnostico,
                resultado_validacao,
                resultado_acao
            )
            
            return AgentResponse(
                agent_name=self.nome,
                status="sucesso",
                resultado="Análise completa realizada com sucesso",
                detalhes=json_final
            )
        
        except Exception as e:
            return AgentResponse(
                agent_name=self.nome,
                status="erro",
                resultado=f"Erro na orquestração: {str(e)}",
                detalhes={"erro": str(e)}
            )
    
    def _extrair_dados_aluno(self, id_aluno: str) -> Optional[Dict[str, Any]]:
        """
        Extrai todos os dados relevantes do aluno.
        
        Args:
            id_aluno: ID do aluno (pode ser string ou int)
            
        Returns:
            Dict: Dados estruturados do aluno ou None se não encontrado
        """
        # Converte id_aluno para o tipo correto (os CSVs podem usar int ou string)
        # Tenta converter para int primeiro (formato mais comum nos CSVs)
        try:
            id_aluno_int = int(id_aluno)
            # Tenta buscar com int
            dados_aluno_df = self.df[self.df['id_aluno'] == id_aluno_int]
            if dados_aluno_df.empty:
                # Se não encontrar, tenta como string
                dados_aluno_df = self.df[self.df['id_aluno'].astype(str) == str(id_aluno)]
        except (ValueError, TypeError):
            # Se não conseguir converter, usa como string
            dados_aluno_df = self.df[self.df['id_aluno'].astype(str) == str(id_aluno)]
        
        if dados_aluno_df.empty:
            return None
        
        # Extrai informações básicas
        nome_aluno = dados_aluno_df['nome_aluno'].iloc[0] if 'nome_aluno' in dados_aluno_df.columns else 'Aluno'
        
        # Separa por semestre (se houver coluna semestre_letivo)
        if 'semestre_letivo' in dados_aluno_df.columns:
            semestre_atual = dados_aluno_df['semestre_letivo'].max()
            semestres_anteriores = dados_aluno_df[
                dados_aluno_df['semestre_letivo'] < semestre_atual
            ]
        else:
            # Se não houver semestre, assume que tudo é do semestre atual
            semestre_atual = 1
            semestres_anteriores = pd.DataFrame()
        
        # Extrai notas (apenas eventos do tipo 'prova')
        notas_provas = dados_aluno_df[
            (dados_aluno_df['tipo_evento'] == 'prova') &
            (dados_aluno_df['nota'].notna())
        ]
        
        if 'semestre_letivo' in dados_aluno_df.columns:
            notas_atuais = notas_provas[
                notas_provas['semestre_letivo'] == semestre_atual
            ]['nota'].tolist()
            
            notas_anteriores = notas_provas[
                notas_provas['semestre_letivo'] < semestre_atual
            ]['nota'].tolist()
        else:
            # Se não houver semestre, assume que todas as notas são atuais
            notas_atuais = notas_provas['nota'].tolist()
            notas_anteriores = []
        
        # Extrai disciplinas e suas notas
        disciplinas = {}
        for disciplina in dados_aluno_df['id_disciplina'].dropna().unique():
            notas_disciplina = dados_aluno_df[
                (dados_aluno_df['id_disciplina'] == disciplina) &
                (dados_aluno_df['tipo_evento'] == 'prova') &
                (dados_aluno_df['nota'].notna())
            ]['nota'].tolist()
            if notas_disciplina:
                # Usa nome da disciplina se disponível, senão usa ID
                nome_disciplina = dados_aluno_df[
                    dados_aluno_df['id_disciplina'] == disciplina
                ]['nome_disciplina'].iloc[0] if 'nome_disciplina' in dados_aluno_df.columns else str(disciplina)
                disciplinas[nome_disciplina] = notas_disciplina
        
        # Extrai eventos de presença (tipo 'aula' ou dados de frequência)
        eventos = []
        eventos_aula = dados_aluno_df[dados_aluno_df['tipo_evento'] == 'aula']
        
        if not eventos_aula.empty:
            for _, row in eventos_aula.iterrows():
                eventos.append({
                    'presenca': int(row.get('presenca', 0)) if pd.notna(row.get('presenca')) else 0,
                    'disciplina': row.get('id_disciplina', ''),
                    'data': row.get('data_evento', '') if 'data_evento' in row else None
                })
        elif 'presenca_percentual' in dados_aluno_df.columns:
            # Se não houver eventos de aula, usa dados de frequência
            for _, row in dados_aluno_df.drop_duplicates(subset=['id_disciplina']).iterrows():
                presenca_pct = row.get('presenca_percentual', 100)
                # Converte percentual em eventos binários (1 = presente, 0 = ausente)
                # Assumindo que presença >= 75% = presente
                eventos.append({
                    'presenca': 1 if presenca_pct >= 75 else 0,
                    'disciplina': row.get('id_disciplina', ''),
                    'data': None
                })
        
        return {
            'nome_aluno': nome_aluno,
            'semestre_atual': semestre_atual,
            'dados_desempenho': {
                'notas_atuais': notas_atuais,
                'notas_anteriores': notas_anteriores,
                'disciplinas': disciplinas
            },
            'dados_engajamento': {
                'eventos': eventos
            }
        }
    
    def _montar_json_final(
        self,
        id_aluno: str,
        dados_aluno: Dict[str, Any],
        resultado_desempenho: AgentResponse,
        resultado_engajamento: AgentResponse,
        resultado_diagnostico: AgentResponse,
        resultado_validacao: AgentResponse,
        resultado_acao: AgentResponse
    ) -> Dict[str, Any]:
        """
        Monta o JSON final com toda a análise.
        
        Args:
            id_aluno: ID do aluno
            dados_aluno: Dados do aluno
            resultado_desempenho: Resultado do analisador de desempenho
            resultado_engajamento: Resultado do analisador de engajamento
            resultado_diagnostico: Resultado do diagnóstico
            resultado_validacao: Resultado da validação
            resultado_acao: Resultado da ação recomendada
            
        Returns:
            Dict: JSON final estruturado
        """
        # Calcula score de risco de evasão (0-100)
        score_risco = self._calcular_score_risco(
            resultado_desempenho.detalhes,
            resultado_engajamento.detalhes
        )
        
        # Determina diagnóstico chave
        diagnostico_chave = self._determinar_diagnostico_chave(
            resultado_validacao.detalhes
        )
        
        # Monta a justificativa
        justificativa = resultado_validacao.resultado
        
        return {
            "idAluno": id_aluno,
            "dataAnalise": datetime.utcnow().isoformat() + "Z",
            "scoreRiscoEvasao": score_risco,
            "diagnosticoChave": diagnostico_chave,
            "justificativa": justificativa,
            "processoDeAnalise": {
                "relatorioDesempenho": resultado_desempenho.resultado,
                "relatorioEngajamento": resultado_engajamento.resultado,
                "hipoteseInicial": resultado_diagnostico.resultado,
                "validacaoDaHipotese": resultado_validacao.resultado
            },
            "metricasAluno": {
                "mediaGeralSemestreAtual": round(
                    sum(dados_aluno['dados_desempenho']['notas_atuais']) / 
                    len(dados_aluno['dados_desempenho']['notas_atuais']), 1
                ) if dados_aluno['dados_desempenho']['notas_atuais'] else 0.0,
                "mediaGeralSemestreAnterior": round(
                    sum(dados_aluno['dados_desempenho']['notas_anteriores']) / 
                    len(dados_aluno['dados_desempenho']['notas_anteriores']), 1
                ) if dados_aluno['dados_desempenho']['notas_anteriores'] else 0.0,
                "frequenciaPresencaAtual": f"{resultado_engajamento.detalhes['percentual_presenca']:.0f}%",
                "disciplinaCritica": (
                    resultado_desempenho.detalhes['disciplinas_criticas'][0]
                    if resultado_desempenho.detalhes['disciplinas_criticas']
                    else "Nenhuma"
                )
            },
            "acaoRecomendada": {
                "playbookId": resultado_acao.detalhes['playbook_id'],
                "canal": resultado_acao.detalhes['canal'],
                "titulo": resultado_acao.detalhes['titulo'],
                "templateMensagem": resultado_acao.detalhes['template_mensagem']
            }
        }
    
    def _calcular_score_risco(
        self,
        detalhes_desempenho: Dict[str, Any],
        detalhes_engajamento: Dict[str, Any]
    ) -> int:
        """
        Calcula o score de risco de evasão (0-100).
        
        Args:
            detalhes_desempenho: Detalhes de desempenho
            detalhes_engajamento: Detalhes de engajamento
            
        Returns:
            int: Score de risco (0-100)
        """
        score = 0
        
        # Fator de queda de rendimento (até 50 pontos)
        queda = detalhes_desempenho.get('queda_rendimento', 0)
        if queda > 3:
            score += 50
        elif queda > 2:
            score += 40
        elif queda > 1:
            score += 20
        
        # Fator de frequência (até 50 pontos)
        percentual = detalhes_engajamento.get('percentual_presenca', 100)
        if percentual < 50:
            score += 50
        elif percentual < 70:
            score += 30
        elif percentual < 85:
            score += 10
        
        return min(score, 100)
    
    def _determinar_diagnostico_chave(self, detalhes_validacao: Dict[str, Any]) -> str:
        """
        Determina o diagnóstico chave baseado na validação.
        
        Args:
            detalhes_validacao: Detalhes da validação
            
        Returns:
            str: Diagnóstico chave em formato de constante
        """
        if "específica" in detalhes_validacao.get('nuances', []):
            return "DIFICULDADE_PONTUAL_EM_DISCIPLINA_CRITICA"
        elif "geral" in str(detalhes_validacao).lower():
            return "DESENGAJAMENTO_GERAL"
        else:
            return "DESEMPENHO_INSTAVEL"

