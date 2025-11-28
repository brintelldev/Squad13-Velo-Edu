#!/usr/bin/env python3
"""
Script principal: analisar_aluno.py

Este é o ponto de entrada do sistema VeloEdu Challenge.
Ele recebe um ID de aluno e um arquivo CSV com dados acadêmicos,
e retorna uma análise completa em formato JSON.

#!Uso:
   # Usando arquivo padrão (historico_academico.csv):
   python analisar_aluno.py --id alu_101
   
   # Usando outro arquivo CSV:
   python analisar_aluno.py --arquivo meu_arquivo.csv --id alu_101
   
   # Ou definir via variável de ambiente:
   # Windows: set VELO_CSV_ARQUIVO=meu_arquivo.csv
   # Linux/Mac: export VELO_CSV_ARQUIVO=meu_arquivo.csv
"""

import argparse
import json
import sys
import os
from pathlib import Path

# Adiciona o diretório pai ao path para importar Velo_Challenge como pacote
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Importa do pacote Velo_Challenge
try:
    from Velo_Challenge import CoordenadorAnalise  # type: ignore
except ImportError:
    # Fallback: se estiver executando do diretório atual, importa diretamente
    from coordenador import CoordenadorAnalise  # type: ignore

# Arquivo CSV padrão ou pasta CSVs - pode ser alterado aqui ou via variável de ambiente
# Usa caminho relativo ao diretório do script
script_dir = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_CSV_PADRAO = os.getenv('VELO_CSV_ARQUIVO', os.path.join(script_dir, 'CSVs'))

def main():
    """
    Função principal que orquestra a execução do programa.
    """
    # Configura o parser de argumentos
    parser = argparse.ArgumentParser(
        description='Analisa dados acadêmicos de um aluno usando um sistema multiagente'
    )
    
    parser.add_argument(
        '--arquivo',
        default=ARQUIVO_CSV_PADRAO,
        help=f'Caminho para o arquivo CSV consolidado OU pasta CSVs com arquivos separados (padrão: {ARQUIVO_CSV_PADRAO})'
    )
    
    parser.add_argument(
        '--id',
        required=True,
        help='ID do aluno a ser analisado'
    )
    
    # Faz o parse dos argumentos
    args = parser.parse_args()
    
    # Valida se o arquivo/pasta existe
    if not os.path.exists(args.arquivo):
        print(f"Erro: Arquivo ou pasta '{args.arquivo}' não encontrado.", file=sys.stderr)
        sys.exit(1)
    
    try:
        # Cria uma instância do coordenador
        coordenador = CoordenadorAnalise(args.arquivo)
        
        # Executa a análise
        resultado = coordenador.analisar({'id_aluno': args.id})
        
        # Verifica se a análise foi bem-sucedida
        if resultado.status == "erro":
            print(f"Erro na análise: {resultado.resultado}", file=sys.stderr)
            sys.exit(1)
        
        # Imprime o JSON final
        json_final = resultado.detalhes
        json_str = json.dumps(json_final, indent=2, ensure_ascii=False)
        # Força flush para garantir que a saída seja exibida
        print(json_str, flush=True)
        
    except Exception as e:
        print(f"Erro ao executar análise: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')  # Garante encoding UTF-8
    main()

