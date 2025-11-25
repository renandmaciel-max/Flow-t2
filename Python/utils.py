#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Funções auxiliares para o Gestor de Tarefas
"""

import uuid
from datetime import datetime, timedelta


def gerar_id():
    """Gera um ID único para tarefa"""
    return str(uuid.uuid4())


def calcular_dias_restantes(prazo_str):
    """
    Calcula dias restantes até o prazo
    Retorna: (dias, status)
    status: 'vencido', 'hoje', 'proximo', 'futuro', 'sem_prazo'
    """
    if not prazo_str:
        return None, 'sem_prazo'
    
    try:
        prazo = datetime.strptime(prazo_str, "%Y-%m-%d %H:%M")
        agora = datetime.now()
        diferenca = prazo - agora
        
        dias = diferenca.days
        horas = diferenca.seconds // 3600
        
        if diferenca.total_seconds() < 0:
            # Vencido
            dias_abs = abs(dias)
            return -dias_abs, 'vencido'
        elif dias == 0 and horas <= 24:
            # Vence hoje
            return 0, 'hoje'
        elif dias <= 3:
            # Próximo (1-3 dias)
            return dias, 'proximo'
        else:
            # Futuro
            return dias, 'futuro'
    except:
        return None, 'sem_prazo'


def formatar_prazo(prazo_str):
    """
    Formata o prazo para exibição
    Retorna string formatada
    """
    if not prazo_str:
        return "Sem prazo"
    
    dias, status = calcular_dias_restantes(prazo_str)
    
    try:
        prazo = datetime.strptime(prazo_str, "%Y-%m-%d %H:%M")
        data_formatada = prazo.strftime("%d/%m/%Y %H:%M")
        
        if status == 'vencido':
            return f"Vencido há {abs(dias)} dias ({data_formatada})"
        elif status == 'hoje':
            hora = prazo.strftime("%H:%M")
            return f"Vence hoje às {hora}"
        elif status == 'proximo':
            return f"Vence em {dias} dias ({data_formatada})"
        elif status == 'futuro':
            return f"Vence em {dias} dias ({data_formatada})"
        else:
            return data_formatada
    except:
        return prazo_str


def migrar_dados_antigos(dados):
    """
    Migra dados do formato antigo para o novo formato
    """
    atividades = dados.get('atividades', [])
    atividades_migradas = []
    
    for atividade in atividades:
        # Verifica se já está no formato novo
        if 'id' in atividade:
            atividades_migradas.append(atividade)
            continue
        
        # Migra formato antigo
        nova_atividade = {
            'id': gerar_id(),
            'titulo': atividade.get('atividade', atividade.get('titulo', '')),
            'descricao': atividade.get('descricao', ''),
            'hora': atividade.get('hora', ''),
            'observacoes': atividade.get('observacoes', ''),
            'status': 'concluida' if atividade.get('completa', False) else 'pendente',
            'prazo': atividade.get('prazo', ''),
            'data_criacao': atividade.get('data_criacao', datetime.now().strftime("%Y-%m-%d")),
            'data_conclusao': atividade.get('data_conclusao', None),
            'prioridade': atividade.get('prioridade', 'normal'),
            'categoria': atividade.get('categoria', ''),
            'rotina': atividade.get('rotina', True if atividade.get('hora') else False),
            'recorrente': atividade.get('recorrente', False),
            'tags': atividade.get('tags', [])
        }
        
        # Se estava completa, define data de conclusão
        if atividade.get('completa', False) and not nova_atividade['data_conclusao']:
            nova_atividade['data_conclusao'] = datetime.now().strftime("%Y-%m-%d")
        
        atividades_migradas.append(nova_atividade)
    
    return atividades_migradas


def validar_tarefa(tarefa):
    """
    Valida uma tarefa
    Retorna: (valido, mensagem_erro)
    """
    if not tarefa.get('titulo', '').strip():
        return False, "Título é obrigatório"
    
    # Se é rotina, precisa ter hora
    if tarefa.get('rotina', False) and not tarefa.get('hora', '').strip():
        return False, "Rotinas precisam ter hora definida"
    
    # Se tem prazo, validar formato
    prazo = tarefa.get('prazo', '')
    if prazo:
        try:
            datetime.strptime(prazo, "%Y-%m-%d %H:%M")
        except:
            return False, "Formato de prazo inválido. Use: YYYY-MM-DD HH:MM"
    
    return True, ""


def obter_cor_status(status, prazo_str=None):
    """
    Retorna cor de fundo e borda baseado no status e prazo
    """
    if status == 'concluida':
        return '#E8F5E9', '#4CAF50'  # Verde claro, verde
    
    if status == 'em_progresso':
        return '#E3F2FD', '#2196F3'  # Azul claro, azul
    
    # Para pendente, verificar prazo
    if prazo_str:
        dias, status_prazo = calcular_dias_restantes(prazo_str)
        
        if status_prazo == 'vencido':
            return '#FFEBEE', '#F44336'  # Vermelho claro, vermelho
        elif status_prazo == 'hoje':
            return '#FFF9C4', '#FBC02D'  # Amarelo claro, amarelo
        elif status_prazo == 'proximo':
            return '#FFF3E0', '#FF9800'  # Laranja claro, laranja
    
    # Pendente sem prazo ou futuro
    return '#F5F5F5', '#9E9E9E'  # Cinza claro, cinza


def obter_cor_prioridade(prioridade):
    """
    Retorna cor do badge de prioridade
    """
    cores = {
        'baixa': '#9E9E9E',      # Cinza
        'normal': '#2196F3',     # Azul
        'alta': '#FF9800',        # Laranja
        'urgente': '#F44336'      # Vermelho
    }
    return cores.get(prioridade, '#9E9E9E')


def ordenar_tarefas(tarefas, criterio='prazo'):
    """
    Ordena tarefas por critério
    """
    if criterio == 'prazo':
        def key_func(t):
            prazo = t.get('prazo', '')
            if not prazo:
                return (1, datetime.max)  # Sem prazo vai para o final
            try:
                return (0, datetime.strptime(prazo, "%Y-%m-%d %H:%M"))
            except:
                return (1, datetime.max)
        return sorted(tarefas, key=key_func)
    
    elif criterio == 'prioridade':
        ordem_prioridade = {'urgente': 0, 'alta': 1, 'normal': 2, 'baixa': 3}
        def key_func(t):
            return ordem_prioridade.get(t.get('prioridade', 'normal'), 2)
        return sorted(tarefas, key=key_func)
    
    elif criterio == 'titulo':
        return sorted(tarefas, key=lambda t: t.get('titulo', '').lower())
    
    elif criterio == 'data_criacao':
        def key_func(t):
            data = t.get('data_criacao', '')
            if not data:
                return datetime.min
            try:
                return datetime.strptime(data, "%Y-%m-%d")
            except:
                return datetime.min
        return sorted(tarefas, key=key_func, reverse=True)
    
    return tarefas

