#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Gestor de Tarefas
Interface PyQt5 moderna com sidebar e layout de cards
"""

import json
import os
import sys
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QMessageBox, 
                             QDialog, QLineEdit, QTextEdit, QFormLayout,
                             QStackedWidget, QListWidget, QListWidgetItem,
                             QComboBox, QDateTimeEdit, QTimeEdit,
                             QScrollArea, QRadioButton, QButtonGroup, QCheckBox,
                             QGroupBox, QSpinBox, QFrame)
from PyQt5.QtCore import Qt, QTimer, QDateTime, QTime, QSize
from PyQt5.QtGui import QFont, QPalette, QColor
import utils
from widgets import BadgeWidget, CardWidget, StatsCard, ToastNotification, ProgressChartWidget


class GestorTarefas(QMainWindow):
    def __init__(self):
        super().__init__()
        try:
            self.arquivo_json = os.path.join(os.path.dirname(__file__), "atividades.json")
            self.tarefas = []
            self.configuracoes = {
                'notificacoes_antecipadas': 15,
                'tema': 'escuro'  # Sempre modo escuro
            }
            
            # Sistema de notificações
            self.notificacoes_hoje = set()
            self.dia_atual = None
            self.toasts = []
            
            # Filtros
            self.filtro_status = 'todos'
            self.filtro_prioridade = 'todos'
            self.busca_texto = ''
            self.ordenacao = 'prazo'
            
            self.init_ui()
            self.carregar_tarefas()
            # Aplicar tema configurado (claro/escuro) após carregar configurações
            self.aplicar_tema_atual()
            # Atualizar interface após UI estar completamente criada
            # Usar QTimer para garantir que todos os widgets estejam prontos
            QTimer.singleShot(100, self.atualizar_interface)
            
            # Timers
            self.timer_atualizacao = QTimer()
            self.timer_atualizacao.timeout.connect(self.verificar_atualizacoes)
            self.timer_atualizacao.start(5000)
            
            self.timer_notificacao = QTimer()
            self.timer_notificacao.timeout.connect(self.verificar_notificacoes)
            self.timer_notificacao.start(60000)
            
            self.timer_prazos = QTimer()
            self.timer_prazos.timeout.connect(self.verificar_prazos)
            self.timer_prazos.start(300000)
            
            self.verificar_notificacoes()
            self.verificar_prazos()
        except Exception as e:
            import traceback
            erro_msg = f"Erro na inicialização:\n{str(e)}\n\n{traceback.format_exc()}"
            print(erro_msg)
            try:
                QMessageBox.critical(self, "Erro", erro_msg)
            except:
                pass
            raise
    
    def init_ui(self):
        """Inicializa a interface com sidebar"""
        self.setWindowTitle("Gestor de Tarefas")
        self.setGeometry(100, 100, 1000, 640)
        
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout horizontal principal (sidebar + conteúdo)
        main_layout = QHBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        central_widget.setLayout(main_layout)
        
        # Área de conteúdo (stacked widget) - criar primeiro
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color: #f6f7f9;")
        
        # Criar páginas
        self.dashboard_widget = self.criar_pagina_dashboard()
        self.rotinas_widget = self.criar_pagina_rotinas()
        self.tarefas_widget = self.criar_pagina_tarefas()
        self.config_widget = self.criar_pagina_config()
        
        self.stack.addWidget(self.dashboard_widget)
        self.stack.addWidget(self.rotinas_widget)
        self.stack.addWidget(self.tarefas_widget)
        self.stack.addWidget(self.config_widget)
        
        # Sidebar (agora pode conectar ao stack)
        self.criar_sidebar(main_layout)
        
        main_layout.addWidget(self.stack, 1)
        
        # Status bar
        self.statusBar().showMessage("Pronto")
    
    def criar_sidebar(self, parent_layout):
        """Cria sidebar de navegação"""
        self.sidebar = QListWidget()
        self.sidebar.setMaximumWidth(220)
        self.sidebar.setStyleSheet("""
            QListWidget {
                background-color: #FFFFFF;
                border: none;
                border-right: 1px solid #E0E0E0;
            }
            QListWidget::item {
                padding: 12px 16px;
                border: none;
                font-size: 13px;
                color: #333333;
            }
            QListWidget::item:selected {
                background-color: #E3F2FD;
                color: #2196F3;
                font-weight: bold;
            }
            QListWidget::item:hover {
                background-color: #F5F5F5;
            }
        """)
        
        # Itens do menu
        itens = [
            ("🏠 Dashboard", 0),
            ("⏰ Rotinas", 1),
            ("✓ Tarefas", 2),
            ("⚙️ Configurações", 3)
        ]
        
        for texto, idx in itens:
            item = QListWidgetItem(texto)
            item.setSizeHint(QSize(200, 48))
            self.sidebar.addItem(item)
        
        self.sidebar.setCurrentRow(0)
        self.sidebar.currentRowChanged.connect(self.on_nav_changed)
        
        parent_layout.addWidget(self.sidebar)
    
    def on_nav_changed(self, index):
        """Callback quando muda de página"""
        self.stack.setCurrentIndex(index)
        # Atualiza a interface quando muda de página
        if index == 0:  # Dashboard - sempre atualizar para mostrar dados atualizados
            # Recarregar tarefas do arquivo para garantir dados atualizados
            self.carregar_tarefas()
            self.atualizar_dashboard()
        elif index == 1:  # Página Rotinas
            self.atualizar_rotinas()
        elif index == 2:  # Página Tarefas
            self.atualizar_tarefas()
    
    def criar_pagina_dashboard(self):
        """Cria página Dashboard"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        widget.setLayout(layout)
        
        # Título
        titulo = QLabel("Dashboard")
        titulo.setObjectName("title")
        titulo.setStyleSheet("""
            QLabel#title {
                font-size: 20px;
                font-weight: 700;
                color: #333333;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(titulo)
        
        # Cards de resumo
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)
        
        # Card Rotinas Diárias
        card_rotinas = QFrame()
        card_rotinas.setObjectName("card")
        card_rotinas.setStyleSheet("""
            QFrame#card {
                background-color: #FFFFFF;
                border-radius: 8px;
                padding: 16px;
            }
        """)
        card_rotinas_layout = QVBoxLayout()
        card_rotinas.setLayout(card_rotinas_layout)
        
        label_rotinas = QLabel("Rotinas Diárias")
        label_rotinas.setStyleSheet("font-size: 14px; font-weight: 600; color: #333333; margin-bottom: 8px;")
        card_rotinas_layout.addWidget(label_rotinas)
        
        # Lista simples para exibir rotinas (mais robusto que layouts dinâmicos)
        self.rotinas_list_dash = QListWidget()
        self.rotinas_list_dash.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: #F7F8FA;
                padding: 6px;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 4px 6px;
                color: #333333;
                font-size: 12px;
            }
            QListWidget::item:selected {
                background-color: #E3F2FD;
                color: #1976D2;
                border-radius: 4px;
            }
        """)
        self.rotinas_list_dash.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.rotinas_list_dash.setMinimumHeight(180)
        card_rotinas_layout.addWidget(self.rotinas_list_dash, 1)
        
        btn_add_rotina_dash = QPushButton("+ Adicionar rotina")
        btn_add_rotina_dash.setStyleSheet("""
            QPushButton {
                color: #2196F3;
                border: none;
                padding: 4px;
                text-align: left;
                font-size: 12px;
            }
            QPushButton:hover {
                color: #1976D2;
            }
        """)
        btn_add_rotina_dash.clicked.connect(lambda: self.sidebar.setCurrentRow(1))
        card_rotinas_layout.addWidget(btn_add_rotina_dash)
        
        cards_layout.addWidget(card_rotinas, 1)
        
        # Card Tarefas
        card_tarefas = QFrame()
        card_tarefas.setObjectName("card")
        card_tarefas.setStyleSheet("""
            QFrame#card {
                background-color: #FFFFFF;
                border-radius: 8px;
                padding: 16px;
            }
        """)
        card_tarefas_layout = QVBoxLayout()
        card_tarefas.setLayout(card_tarefas_layout)
        
        label_tarefas = QLabel("Tarefas")
        label_tarefas.setStyleSheet("font-size: 14px; font-weight: 600; color: #333333; margin-bottom: 8px;")
        card_tarefas_layout.addWidget(label_tarefas)
        
        self.tarefas_count_dash = QLabel("0 tarefas no total")
        self.tarefas_count_dash.setStyleSheet("font-size: 12px; color: #666666;")
        card_tarefas_layout.addWidget(self.tarefas_count_dash)
        
        card_tarefas_layout.addStretch()
        
        btn_add_tarefa_dash = QPushButton("+ Adicionar tarefa")
        btn_add_tarefa_dash.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        btn_add_tarefa_dash.clicked.connect(self.nova_tarefa)
        card_tarefas_layout.addWidget(btn_add_tarefa_dash)
        
        cards_layout.addWidget(card_tarefas, 1)
        
        layout.addLayout(cards_layout)
        
        # Gráfico de progresso
        try:
            self.grafico_progresso = ProgressChartWidget()
            self.grafico_progresso.setStyleSheet("""
                QWidget {
                    background-color: #FFFFFF;
                    border-radius: 8px;
                    padding: 16px;
                }
            """)
            layout.addWidget(self.grafico_progresso)
        except Exception as e:
            print(f"Erro ao criar gráfico: {e}")
            import traceback
            traceback.print_exc()
            # Criar um widget simples como fallback
            self.grafico_progresso = QLabel("Gráfico não disponível")
            self.grafico_progresso.setStyleSheet("""
                QLabel {
                    background-color: #FFFFFF;
                    border-radius: 8px;
                    padding: 16px;
                    color: #666666;
                }
            """)
            layout.addWidget(self.grafico_progresso)
        
        layout.addStretch()
        
        return widget
    
    def criar_pagina_rotinas(self):
        """Cria página Rotinas"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        widget.setLayout(layout)
        
        # Título
        titulo = QLabel("Rotinas")
        titulo.setObjectName("title")
        titulo.setStyleSheet("""
            QLabel#title {
                font-size: 20px;
                font-weight: 700;
                color: #333333;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(titulo)
        
        # Lista de rotinas
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                background-color: transparent;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background-color: rgba(255, 255, 255, 0.25);
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: rgba(255, 255, 255, 0.4);
            }
        """)
        
        scroll_widget = QWidget()
        self.rotinas_list_layout = QVBoxLayout()
        self.rotinas_list_layout.setSpacing(8)
        self.rotinas_list_layout.setContentsMargins(0, 0, 0, 0)
        scroll_widget.setLayout(self.rotinas_list_layout)
        
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll, 1)
        
        # Adicionar rotina
        add_layout = QHBoxLayout()
        
        self.rotina_input = QLineEdit()
        self.rotina_input.setPlaceholderText("Nova rotina (ex: Exercício)")
        self.rotina_input.setStyleSheet("""
            QLineEdit {
                padding: 8px 12px;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 2px solid #2196F3;
            }
        """)
        add_layout.addWidget(self.rotina_input, 1)
        
        btn_add_rotina = QPushButton("+ Adicionar rotina")
        btn_add_rotina.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        btn_add_rotina.clicked.connect(self.adicionar_rotina)
        add_layout.addWidget(btn_add_rotina)
        
        layout.addLayout(add_layout)
        
        return widget
    
    def criar_pagina_tarefas(self):
        """Cria página Tarefas"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        widget.setLayout(layout)
        
        # Título e menu
        header_layout = QHBoxLayout()
        
        titulo = QLabel("Tarefas")
        titulo.setObjectName("title")
        titulo.setStyleSheet("""
            QLabel#title {
                font-size: 20px;
                font-weight: 700;
                color: #333333;
                margin-bottom: 8px;
            }
        """)
        header_layout.addWidget(titulo)
        
        header_layout.addStretch()
        
        # Menu hamburger (placeholder)
        btn_menu = QPushButton("☰")
        btn_menu.setStyleSheet("""
            QPushButton {
                border: none;
                background: transparent;
                font-size: 18px;
                padding: 4px 8px;
            }
            QPushButton:hover {
                background-color: #F5F5F5;
                border-radius: 4px;
            }
        """)
        header_layout.addWidget(btn_menu)
        
        layout.addLayout(header_layout)
        
        # Lista de tarefas
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none; background-color: transparent;")
        
        scroll_widget = QWidget()
        self.tarefas_list_layout = QVBoxLayout()
        self.tarefas_list_layout.setSpacing(8)
        scroll_widget.setLayout(self.tarefas_list_layout)
        
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll, 1)
        
        # Adicionar tarefa
        btn_add_tarefa = QPushButton("+ Adicionar tarefa")
        btn_add_tarefa.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        btn_add_tarefa.clicked.connect(self.nova_tarefa)
        layout.addWidget(btn_add_tarefa)
        
        return widget
    
    def criar_pagina_config(self):
        """Cria página Configurações"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        widget.setLayout(layout)
        
        # Título
        titulo = QLabel("Configurações")
        titulo.setObjectName("title")
        titulo.setStyleSheet("""
            QLabel#title {
                font-size: 20px;
                font-weight: 700;
                color: #333333;
                margin-bottom: 8px;
            }
        """)
        layout.addWidget(titulo)

        # Grupo: Aparência (modo escuro fixo)
        grupo_tema = QGroupBox("Aparência")
        grupo_tema.setStyleSheet("QGroupBox { font-weight: 600; }")
        tema_layout = QHBoxLayout()
        grupo_tema.setLayout(tema_layout)
        
        lbl_tema = QLabel("Tema:")
        lbl_tema.setStyleSheet("font-size: 13px; color: #333333;")
        tema_layout.addWidget(lbl_tema)
        
        lbl_tema_valor = QLabel("Escuro (fixo)")
        lbl_tema_valor.setStyleSheet("font-size: 13px; color: #666666; font-style: italic;")
        tema_layout.addWidget(lbl_tema_valor)
        
        tema_layout.addStretch()
        layout.addWidget(grupo_tema)

        # Grupo: Notificações
        grupo_notif = QGroupBox("Notificações")
        grupo_notif.setStyleSheet("QGroupBox { font-weight: 600; }")
        notif_layout = QVBoxLayout()
        grupo_notif.setLayout(notif_layout)

        self.chk_notificacoes = QCheckBox("Ativar notificações de prazos e rotinas")
        self.chk_notificacoes.setChecked(self.configuracoes.get('notificacoes_ativas', True))
        self.chk_notificacoes.setStyleSheet("font-size: 12px;")
        notif_layout.addWidget(self.chk_notificacoes)

        linha_antecipadas = QHBoxLayout()
        lbl_minutos = QLabel("Avisar antes (minutos):")
        lbl_minutos.setStyleSheet("font-size: 13px;")
        linha_antecipadas.addWidget(lbl_minutos)

        self.spin_notif_antecipadas = QSpinBox()
        self.spin_notif_antecipadas.setRange(0, 240)
        self.spin_notif_antecipadas.setSingleStep(5)
        self.spin_notif_antecipadas.setValue(self.configuracoes.get('notificacoes_antecipadas', 15))
        linha_antecipadas.addWidget(self.spin_notif_antecipadas)

        linha_antecipadas.addStretch()
        notif_layout.addLayout(linha_antecipadas)

        layout.addWidget(grupo_notif)

        layout.addStretch()

        # Botões de ação
        botoes_layout = QHBoxLayout()
        botoes_layout.addStretch()

        btn_salvar = QPushButton("Salvar configurações")
        btn_salvar.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        btn_salvar.clicked.connect(self.salvar_configuracoes)
        botoes_layout.addWidget(btn_salvar)

        layout.addLayout(botoes_layout)
        
        return widget
    
    def aplicar_tema_claro(self):
        """Aplica tema claro"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f6f7f9;
            }
            QWidget {
                background-color: #f6f7f9;
                color: #333333;
            }
            QLabel {
                background-color: transparent;
            }
            QPushButton {
                background-color: transparent;
                color: #2196F3;
                border: none;
                padding: 6px 12px;
                border-radius: 6px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #E3F2FD;
            }
            QLineEdit, QTextEdit, QComboBox, QSpinBox {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                padding: 6px;
                border-radius: 6px;
                font-size: 11px;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus {
                border: 2px solid #2196F3;
            }
        """)
        # Ajusta fundo principal/stacks
        if hasattr(self, 'stack'):
            self.stack.setStyleSheet("background-color: #f6f7f9;")
        # Ajusta sidebar para versão clara
        if hasattr(self, 'sidebar'):
            self.sidebar.setStyleSheet("""
                QListWidget {
                    background-color: #FFFFFF;
                    border: none;
                    border-right: 1px solid #E0E0E0;
                }
                QListWidget::item {
                    padding: 12px 16px;
                    border: none;
                    font-size: 13px;
                    color: #333333;
                }
                QListWidget::item:selected {
                    background-color: #E3F2FD;
                    color: #2196F3;
                    font-weight: bold;
                }
                QListWidget::item:hover {
                    background-color: #F5F5F5;
                }
            """)
        # Cards e listas em modo claro
        from PyQt5.QtWidgets import QFrame as _QFrame, QListWidget as _QListWidget  # import local
        from widgets import ProgressChartWidget as _ProgChart
        try:
            for card in self.findChildren(_QFrame, "card"):
                card.setStyleSheet("""
                    QFrame#card {
                        background-color: #FFFFFF;
                        border-radius: 8px;
                        padding: 16px;
                        border: 1px solid #E0E0E0;
                    }
                """)
            # Lista de rotinas / outras listas
            for lst in self.findChildren(_QListWidget):
                lst.setStyleSheet("""
                    QListWidget {
                        border: none;
                        background-color: #F7F8FA;
                        padding: 6px;
                        border-radius: 4px;
                        color: #333333;
                    }
                    QListWidget::item {
                        padding: 4px 6px;
                        color: #333333;
                        font-size: 12px;
                    }
                    QListWidget::item:selected {
                        background-color: #E3F2FD;
                        color: #1976D2;
                        border-radius: 4px;
                    }
                """)
            # Gráfico de progresso (dashboard)
            for g in self.findChildren(_ProgChart):
                g.setStyleSheet("""
                    QWidget {
                        background-color: #FFFFFF;
                        border-radius: 8px;
                        padding: 16px;
                    }
                """)
        except Exception:
            pass

    def aplicar_tema_escuro(self):
        """Aplica tema escuro"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #121212;
            }
            QWidget {
                background-color: #121212;
                color: #E0E0E0;
            }
            QLabel {
                background-color: transparent;
                color: #E0E0E0;
            }
            QPushButton {
                background-color: transparent;
                color: #64B5F6;
                border: none;
                padding: 6px 12px;
                border-radius: 6px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #1E1E1E;
            }
            QLineEdit, QTextEdit, QComboBox, QSpinBox {
                background-color: #1E1E1E;
                border: 1px solid #424242;
                padding: 6px;
                border-radius: 6px;
                font-size: 11px;
                color: #E0E0E0;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus {
                border: 2px solid #64B5F6;
            }
            QListWidget {
                background-color: #1A1A1A;
                color: #E0E0E0;
            }
        """)
        # Fundo principal escuro (stack e páginas)
        if hasattr(self, 'stack'):
            self.stack.setStyleSheet("background-color: #121212;")
        for pg in ['dashboard_widget', 'rotinas_widget', 'tarefas_widget', 'config_widget']:
            if hasattr(self, pg):
                getattr(self, pg).setStyleSheet("background-color: #121212;")
        # Sidebar escura
        if hasattr(self, 'sidebar'):
            self.sidebar.setStyleSheet("""
                QListWidget {
                    background-color: #1A1A1A;
                    border: none;
                    border-right: 1px solid #333333;
                }
                QListWidget::item {
                    padding: 12px 16px;
                    border: none;
                    font-size: 13px;
                    color: #E0E0E0;
                }
                QListWidget::item:selected {
                    background-color: #263238;
                    color: #64B5F6;
                    font-weight: bold;
                }
                QListWidget::item:hover {
                    background-color: #1F1F1F;
                }
            """)
        # Cards, listas, scrolls e textos em modo escuro
        from PyQt5.QtWidgets import QFrame as _QFrame, QListWidget as _QListWidget, QLabel as _QLabel, QCheckBox as _QCheckBox, QScrollArea as _QScrollArea, QWidget as _QWidget  # import local
        from widgets import ProgressChartWidget as _ProgChart
        try:
            # Garantir que todos os widgets dentro de scrolls tenham fundo escuro
            for w in self.findChildren(_QWidget):
                # Se o widget está dentro de um QScrollArea, aplicar fundo escuro
                parent = w.parent()
                while parent:
                    if isinstance(parent, _QScrollArea):
                        w.setStyleSheet("background-color: #121212;")
                        break
                    parent = parent.parent()
            for card in self.findChildren(_QFrame, "card"):
                card.setStyleSheet("""
                    QFrame#card {
                        background-color: #1E1E1E;
                        border-radius: 8px;
                        padding: 16px;
                        border: 1px solid #333333;
                    }
                """)
            # Lista de rotinas do dashboard e outras listas
            for lst in self.findChildren(_QListWidget):
                lst.setStyleSheet("""
                    QListWidget {
                        border: none;
                        background-color: #181818;
                        padding: 6px;
                        border-radius: 4px;
                        color: #E0E0E0;
                    }
                    QListWidget::item {
                        padding: 4px 6px;
                        color: #E0E0E0;
                        font-size: 12px;
                    }
                    QListWidget::item:selected {
                        background-color: #263238;
                        color: #64B5F6;
                        border-radius: 4px;
                    }
                """)
            # Áreas de scroll (ex.: lista de rotinas)
            for sa in self.findChildren(_QScrollArea):
                sa.setStyleSheet("""
                    QScrollArea {
                        border: none;
                        background-color: #121212;
                    }
                    QScrollArea > QWidget {
                        background-color: #121212;
                    }
                    QScrollBar:vertical {
                        background-color: transparent;
                        width: 10px;
                        border-radius: 5px;
                    }
                    QScrollBar::handle:vertical {
                        background-color: rgba(255, 255, 255, 0.25);
                        border-radius: 5px;
                        min-height: 20px;
                    }
                    QScrollBar::handle:vertical:hover {
                        background-color: rgba(255, 255, 255, 0.4);
                    }
                """)
                # Garantir que o widget interno também tenha fundo escuro
                if sa.widget():
                    sa.widget().setStyleSheet("background-color: #121212;")

            # Gráfico de progresso (dashboard)
            for g in self.findChildren(_ProgChart):
                g.setStyleSheet("""
                    QWidget {
                        background-color: #181818;
                        border-radius: 8px;
                        padding: 16px;
                    }
                """)
            # Deixar textos em cor clara (labels e checkboxes)
            for lbl in self.findChildren(_QLabel):
                ss = lbl.styleSheet() or ""
                lbl.setStyleSheet(ss + "; color: #E0E0E0;")
            for cb in self.findChildren(_QCheckBox):
                ss = cb.styleSheet() or ""
                cb.setStyleSheet(ss + "; color: #E0E0E0;")
        except Exception:
            pass

    def aplicar_tema_atual(self):
        """Aplica o tema - sempre escuro"""
        self.aplicar_tema_escuro()

    def salvar_configuracoes(self):
        """Salva configurações editadas na aba Configurações"""
        # Tema sempre escuro
        self.configuracoes['tema'] = 'escuro'

        # Notificações
        self.configuracoes['notificacoes_ativas'] = self.chk_notificacoes.isChecked()
        self.configuracoes['notificacoes_antecipadas'] = int(self.spin_notif_antecipadas.value())

        # Persiste no JSON junto com tarefas
        self.salvar_tarefas()

        # Aplica o tema imediatamente (sempre escuro)
        self.aplicar_tema_escuro()

        self.statusBar().showMessage("Configurações salvas", 2000)
    
    def atualizar_data(self):
        """Atualiza data"""
        pass
    
    def carregar_tarefas(self):
        """Carrega tarefas do JSON"""
        try:
            if os.path.exists(self.arquivo_json):
                with open(self.arquivo_json, 'r', encoding='utf-8') as f:
                    dados = json.load(f)
                    atividades = dados.get('atividades', [])
                    # Verificar se precisa migrar (só se houver atividades e não tiverem 'id')
                    if atividades and len(atividades) > 0 and 'id' not in atividades[0]:
                        atividades = utils.migrar_dados_antigos(dados)
                    self.tarefas = atividades if atividades else []
                    self.configuracoes = dados.get('configuracoes', self.configuracoes)
                    return True
            else:
                # Criar arquivo vazio se não existir
                self.tarefas = []
                dados = {
                    'atividades': [],
                    'configuracoes': self.configuracoes
                }
                with open(self.arquivo_json, 'w', encoding='utf-8') as f:
                    json.dump(dados, f, ensure_ascii=False, indent=2)
                return True
        except Exception as e:
            import traceback
            erro_msg = f"Erro ao carregar tarefas:\n{str(e)}\n\n{traceback.format_exc()}"
            print(erro_msg)
            try:
                QMessageBox.critical(self, "Erro", erro_msg)
            except:
                pass
            self.tarefas = []
            return False
    
    def salvar_tarefas(self):
        """Salva tarefas"""
        try:
            dados = {
                'atividades': self.tarefas,
                'configuracoes': self.configuracoes
            }
            with open(self.arquivo_json, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)
            self.statusBar().showMessage("Tarefas salvas!", 2000)
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao salvar:\n{e}")
    
    def atualizar_interface(self):
        """Atualiza toda a interface"""
        try:
            self.atualizar_dashboard()
        except Exception as e:
            print(f"Erro ao atualizar dashboard: {e}")
            import traceback
            traceback.print_exc()
        
        try:
            self.atualizar_rotinas()
        except Exception as e:
            print(f"Erro ao atualizar rotinas: {e}")
            import traceback
            traceback.print_exc()
        
        try:
            self.atualizar_tarefas()
        except Exception as e:
            print(f"Erro ao atualizar tarefas: {e}")
            import traceback
            traceback.print_exc()
    
    def atualizar_dashboard(self):
        """Atualiza dashboard"""
        # Verificar se os widgets existem - se não existirem, não fazer nada (ainda não foram criados)
        if not hasattr(self, 'rotinas_list_dash') or self.rotinas_list_dash is None:
            return  # Widget ainda não foi criado, será atualizado depois

        # Se for QListWidget, use clear(); caso contrário, limpar layout
        try:
            # Tenta usar como QListWidget
            self.rotinas_list_dash.clear()
            is_list_widget = True
        except AttributeError:
            is_list_widget = False

        if not is_list_widget:
            # Limpar rotinas existentes - método mais simples e confiável
            while self.rotinas_list_dash.count() > 0:
                item = self.rotinas_list_dash.takeAt(0)
                if item:
                    widget = item.widget()
                    if widget:
                        widget.deleteLater()
        
        # Adicionar rotinas (todas, sem limitação) - apenas visualização
        rotinas = [t for t in self.tarefas if t.get('rotina', False)]
        rotinas = sorted(rotinas, key=lambda t: t.get('hora', ''))
        
        if not rotinas:
            # Se não houver rotinas, mostrar mensagem
            if is_list_widget:
                vazio = QListWidgetItem("Nenhuma rotina cadastrada")
                font = QFont()
                font.setPointSize(10)
                vazio.setFont(font)
                vazio.setForeground(QColor("#999999"))
                self.rotinas_list_dash.addItem(vazio)
            else:
                item = QLabel("Nenhuma rotina cadastrada")
                item.setStyleSheet("font-size: 11px; color: #999999; padding: 4px 0px; font-style: italic;")
                self.rotinas_list_dash.addWidget(item)
        else:
            for rotina in rotinas:
                titulo = rotina.get('titulo', '')
                hora = rotina.get('hora', '')
                texto = f"{hora} - {titulo}" if hora else titulo
                status = rotina.get('status', 'pendente')

                if is_list_widget:
                    item = QListWidgetItem(texto)
                    fonte = QFont()
                    fonte.setPointSize(11)
                    if status == 'concluida':
                        fonte.setStrikeOut(True)
                        item.setForeground(QColor("#4CAF50"))
                        item.setText(f"✓ {texto}")
                    item.setFont(fonte)
                    self.rotinas_list_dash.addItem(item)
                else:
                    w = QLabel(texto)
                    w.setWordWrap(True)
                    w.setMinimumHeight(20)
                    if status == 'concluida':
                        w.setStyleSheet("""
                            font-size: 11px; 
                            color: #4CAF50; 
                            text-decoration: line-through;
                            padding: 3px 0px;
                        """)
                        w.setText(f"✓ {texto}")
                    else:
                        w.setStyleSheet("font-size: 11px; color: #333333; padding: 3px 0px;")
                    self.rotinas_list_dash.addWidget(w)
        
        # Atualizar contagem de tarefas
        if hasattr(self, 'tarefas_count_dash') and self.tarefas_count_dash:
            total = len([t for t in self.tarefas if not t.get('rotina', False)])
            self.tarefas_count_dash.setText(f"{total} tarefas no total")
        
        # Atualizar gráfico de progresso
        try:
            # Contar rotinas e tarefas
            rotinas_total = len([t for t in self.tarefas if t.get('rotina', False)])
            rotinas_concluidas = len([t for t in self.tarefas if t.get('rotina', False) and t.get('status') == 'concluida'])
            tarefas_total = len([t for t in self.tarefas if not t.get('rotina', False)])
            tarefas_concluidas = len([t for t in self.tarefas if not t.get('rotina', False) and t.get('status') == 'concluida'])
            
            if hasattr(self, 'grafico_progresso') and self.grafico_progresso:
                # Verificar se tem o método atualizar_dados (não é o fallback)
                if hasattr(self.grafico_progresso, 'atualizar_dados'):
                    self.grafico_progresso.atualizar_dados(
                        rotinas_total, rotinas_concluidas,
                        tarefas_total, tarefas_concluidas
                    )
                    # Forçar atualização visual
                    self.grafico_progresso.update()
                    self.grafico_progresso.repaint()
        except Exception as e:
            print(f"Erro ao atualizar gráfico: {e}")
            import traceback
            traceback.print_exc()
    
    def atualizar_rotinas(self):
        """Atualiza lista de rotinas"""
        # Limpar lista atual
        for i in reversed(range(self.rotinas_list_layout.count())):
            w = self.rotinas_list_layout.itemAt(i).widget()
            if w:
                w.setParent(None)
        
        # Filtrar e ordenar rotinas
        rotinas = [t for t in self.tarefas if t.get('rotina', False)]
        rotinas = sorted(rotinas, key=lambda t: t.get('hora', ''))
        
        # Adicionar todas as rotinas à lista
        for idx, rotina in enumerate(rotinas):
            item_widget = QWidget()
            item_widget.setStyleSheet("""
                QWidget {
                    background-color: transparent;
                    border-radius: 4px;
                    padding: 4px;
                    margin-bottom: 2px;
                }
            """)
            item_layout = QHBoxLayout()
            item_layout.setContentsMargins(8, 6, 8, 6)
            item_layout.setSpacing(8)
            item_widget.setLayout(item_layout)
            
            # Layout vertical para título e observações
            texto_layout = QVBoxLayout()
            texto_layout.setSpacing(2)
            
            # Texto com horário
            titulo = rotina.get('titulo', '')
            hora = rotina.get('hora', '')
            texto_rotina = f"{hora} - {titulo}" if hora else titulo
            
            chk = QCheckBox(texto_rotina)
            chk.setChecked(rotina.get('status') == 'concluida')
            # A cor é definida pelo tema (claro/escuro) em aplicar_tema_*.
            chk.setStyleSheet("font-size: 13px;")
            chk.stateChanged.connect(lambda state, r=rotina: self.toggle_rotina(r, state))
            texto_layout.addWidget(chk)
            
            # Observações (se houver)
            observacoes = rotina.get('observacoes', '').strip()
            if observacoes:
                lbl_obs = QLabel(observacoes)
                # Cor para modo escuro (sempre ativo)
                lbl_obs.setStyleSheet("font-size: 11px; color: #B0B0B0; font-style: italic; padding-left: 20px;")
                lbl_obs.setWordWrap(True)
                texto_layout.addWidget(lbl_obs)
            
            item_layout.addLayout(texto_layout)
            
            item_layout.addStretch()
            
            # Botão Editar
            btn_edit = QPushButton("✏️")
            btn_edit.setStyleSheet("""
                QPushButton {
                    border: none;
                    background: transparent;
                    font-size: 14px;
                    padding: 4px 8px;
                }
                QPushButton:hover {
                    background-color: #E3F2FD;
                    border-radius: 4px;
                }
            """)
            btn_edit.clicked.connect(lambda _, r=rotina: self.editar_tarefa(r))
            item_layout.addWidget(btn_edit)
            
            # Botão Deletar
            btn_del = QPushButton("🗑")
            btn_del.setStyleSheet("""
                QPushButton {
                    border: none;
                    background: transparent;
                    font-size: 14px;
                    padding: 4px 8px;
                }
                QPushButton:hover {
                    background-color: #FFEBEE;
                    border-radius: 4px;
                }
            """)
            btn_del.clicked.connect(lambda _, r=rotina: self.excluir_tarefa(r))
            item_layout.addWidget(btn_del)
            
            self.rotinas_list_layout.addWidget(item_widget)
        
        # Não adicionar stretch - deixa o scroll funcionar naturalmente
    
    def atualizar_tarefas(self):
        """Atualiza lista de tarefas"""
        for i in reversed(range(self.tarefas_list_layout.count())):
            w = self.tarefas_list_layout.itemAt(i).widget()
            if w:
                w.setParent(None)
        
        tarefas = [t for t in self.tarefas if not t.get('rotina', False)]
        tarefas = utils.ordenar_tarefas(tarefas, self.ordenacao)
        
        for idx, tarefa in enumerate(tarefas):
            item_widget = QWidget()
            item_layout = QHBoxLayout()
            item_layout.setContentsMargins(0, 0, 0, 0)
            item_widget.setLayout(item_layout)
            
            # Layout vertical para título e observações
            texto_layout = QVBoxLayout()
            texto_layout.setSpacing(2)
            
            chk = QCheckBox(tarefa.get('titulo', ''))
            chk.setChecked(tarefa.get('status') == 'concluida')
            chk.stateChanged.connect(lambda state, t=tarefa: self.toggle_tarefa(t, state))
            texto_layout.addWidget(chk)
            
            # Observações (se houver)
            observacoes = tarefa.get('observacoes', '').strip()
            if observacoes:
                lbl_obs = QLabel(observacoes)
                # Cor para modo escuro (sempre ativo)
                lbl_obs.setStyleSheet("font-size: 11px; color: #B0B0B0; font-style: italic; padding-left: 20px;")
                lbl_obs.setWordWrap(True)
                texto_layout.addWidget(lbl_obs)
            
            item_layout.addLayout(texto_layout)
            
            item_layout.addStretch()
            
            # Botão Editar
            btn_edit = QPushButton("✏️")
            btn_edit.setStyleSheet("""
                QPushButton {
                    border: none;
                    background: transparent;
                    font-size: 14px;
                    padding: 4px 8px;
                }
                QPushButton:hover {
                    background-color: #E3F2FD;
                    border-radius: 4px;
                }
            """)
            btn_edit.clicked.connect(lambda _, t=tarefa: self.editar_tarefa(t))
            item_layout.addWidget(btn_edit)
            
            # Botão Deletar
            btn_del = QPushButton("🗑")
            btn_del.setStyleSheet("""
                QPushButton {
                    border: none;
                    background: transparent;
                    font-size: 14px;
                    padding: 4px 8px;
                }
                QPushButton:hover {
                    background-color: #FFEBEE;
                    border-radius: 4px;
                }
            """)
            btn_del.clicked.connect(lambda _, t=tarefa: self.excluir_tarefa(t))
            item_layout.addWidget(btn_del)
            
            self.tarefas_list_layout.addWidget(item_widget)
    
    def adicionar_rotina(self):
        """Adiciona nova rotina"""
        texto = self.rotina_input.text().strip()
        if not texto:
            return
        
        nova_rotina = {
            'id': utils.gerar_id(),
            'titulo': texto,
            'descricao': '',
            'hora': '',
            'observacoes': '',
            'status': 'pendente',
            'prazo': '',
            'data_criacao': datetime.now().strftime("%Y-%m-%d"),
            'data_conclusao': None,
            'prioridade': 'normal',
            'categoria': '',
            'rotina': True,
            'recorrente': False,
            'tags': []
        }
        
        self.tarefas.append(nova_rotina)
        self.rotina_input.clear()
        self.salvar_tarefas()
        self.atualizar_interface()
    
    def toggle_rotina(self, rotina, state):
        """Alterna status da rotina"""
        idx = self.tarefas.index(rotina)
        novo_status = 'concluida' if state == Qt.Checked else 'pendente'
        self.tarefas[idx]['status'] = novo_status
        
        if state == Qt.Checked:
            self.tarefas[idx]['data_conclusao'] = datetime.now().strftime("%Y-%m-%d")
        else:
            self.tarefas[idx]['data_conclusao'] = None
        
        self.salvar_tarefas()
        
        # Atualizar interface e dashboard explicitamente
        self.atualizar_rotinas()
        # Sempre atualizar dashboard para refletir mudanças no gráfico
        self.atualizar_dashboard()
    
    def toggle_tarefa(self, tarefa, state):
        """Alterna status da tarefa"""
        idx = self.tarefas.index(tarefa)
        self.tarefas[idx]['status'] = 'concluida' if state == Qt.Checked else 'pendente'
        if state == Qt.Checked:
            self.tarefas[idx]['data_conclusao'] = datetime.now().strftime("%Y-%m-%d")
        else:
            self.tarefas[idx]['data_conclusao'] = None
        self.salvar_tarefas()
        # Atualizar interface e dashboard explicitamente
        self.atualizar_tarefas()
        self.atualizar_dashboard()  # Força atualização do gráfico
    
    def nova_tarefa(self):
        """Abre diálogo para nova tarefa"""
        dialog = DialogTarefa(self)
        if dialog.exec_() == QDialog.Accepted:
            tarefa = dialog.get_tarefa()
            if tarefa:
                valido, erro = utils.validar_tarefa(tarefa)
                if valido:
                    self.tarefas.append(tarefa)
                    self.salvar_tarefas()
                    self.atualizar_interface()
                else:
                    QMessageBox.warning(self, "Aviso", erro)
    
    def editar_tarefa(self, tarefa):
        """Abre diálogo para editar tarefa existente"""
        dialog = DialogTarefa(self, tarefa=tarefa)
        if dialog.exec_() == QDialog.Accepted:
            tarefa_editada = dialog.get_tarefa()
            if tarefa_editada:
                valido, erro = utils.validar_tarefa(tarefa_editada)
                if valido:
                    # Atualizar tarefa existente
                    idx = self.tarefas.index(tarefa)
                    # Preservar ID original
                    tarefa_editada['id'] = tarefa.get('id', utils.gerar_id())
                    self.tarefas[idx] = tarefa_editada
                    self.salvar_tarefas()
                    self.atualizar_interface()
                else:
                    QMessageBox.warning(self, "Aviso", erro)
    
    def excluir_tarefa(self, tarefa):
        """Exclui tarefa"""
        resposta = QMessageBox.question(
            self, "Confirmar", f"Excluir '{tarefa.get('titulo', '')}'?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if resposta == QMessageBox.Yes:
            self.tarefas.remove(tarefa)
            self.salvar_tarefas()
            self.atualizar_interface()
    
    def verificar_atualizacoes(self):
        """Verifica atualizações do arquivo"""
        try:
            modificacao = os.path.getmtime(self.arquivo_json)
            if not hasattr(self, 'ultima_modificacao') or modificacao != self.ultima_modificacao:
                self.ultima_modificacao = modificacao
                self.carregar_tarefas()
                self.atualizar_interface()
        except:
            pass
    
    def verificar_notificacoes(self):
        """Verifica notificações de rotinas"""
        self.resetar_notificacoes_diarias()
        agora = datetime.now()
        hora_atual = agora.strftime('%H:%M')
        
        for tarefa in self.tarefas:
            if not tarefa.get('rotina', False):
                continue
            hora = tarefa.get('hora', '')
            if not hora or tarefa.get('status') == 'concluida':
                continue
            if hora_atual == hora:
                chave = f"{hora}_{tarefa.get('id', '')}"
                if chave not in self.notificacoes_hoje:
                    self.notificacoes_hoje.add(chave)
                    self.mostrar_notificacao_rotina(tarefa)
    
    def verificar_prazos(self):
        """Verifica prazos"""
        agora = datetime.now()
        for tarefa in self.tarefas:
            if tarefa.get('status') == 'concluida':
                continue
            prazo_str = tarefa.get('prazo', '')
            if not prazo_str:
                continue
            try:
                prazo = datetime.strptime(prazo_str, "%Y-%m-%d %H:%M")
                if (prazo - agora).total_seconds() < 0:
                    chave = f"vencido_{tarefa.get('id', '')}"
                    if chave not in self.notificacoes_hoje:
                        self.notificacoes_hoje.add(chave)
                        self.mostrar_toast(f"⚠️ Tarefa vencida: {tarefa.get('titulo', '')}", 'error')
            except:
                pass
    
    def resetar_notificacoes_diarias(self):
        """Reseta notificações"""
        agora = datetime.now()
        chave_dia = agora.strftime('%Y-%m-%d')
        if self.dia_atual != chave_dia:
            self.dia_atual = chave_dia
            self.notificacoes_hoje = set()
    
    def mostrar_notificacao_rotina(self, tarefa):
        """Mostra notificação de rotina"""
        msg = QMessageBox(self)
        msg.setWindowTitle(f"Rotina - {tarefa.get('hora', '')}")
        
        # Texto maior (3x)
        texto = tarefa.get('titulo', '')
        msg.setText(f"<div style='font-size: 36px; padding: 30px;'>{texto}</div>")
        
        msg.setIcon(QMessageBox.Information)
        msg.setStandardButtons(QMessageBox.Ok)
        msg.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Dialog)
        
        # Aumentar tamanho mínimo da janela (3x)
        msg.setMinimumSize(600, 300)  # Tamanho mínimo triplicado
        
        # Estilo para aumentar botão e fonte
        msg.setStyleSheet("""
            QMessageBox {
                min-width: 600px;
                min-height: 300px;
            }
            QPushButton {
                font-size: 18px;
                padding: 15px 30px;
                min-width: 120px;
                min-height: 40px;
            }
            QLabel {
                font-size: 36px;
                padding: 30px;
            }
        """)
        
        msg.exec_()
    
    def mostrar_toast(self, mensagem, tipo='info'):
        """Mostra toast"""
        toast = ToastNotification(mensagem, tipo, self)
        toast.mostrar(self)
        self.toasts.append(toast)


class DialogTarefa(QDialog):
    """Diálogo para criar/editar tarefa"""
    
    def __init__(self, parent=None, tarefa=None):
        super().__init__(parent)
        self.tarefa_original = tarefa
        self.setWindowTitle("Nova Tarefa" if not tarefa else "Editar Tarefa")
        self.setModal(True)
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        form_layout = QFormLayout()
        
        self.input_titulo = QLineEdit()
        self.input_titulo.setPlaceholderText("Título da tarefa")
        if tarefa:
            self.input_titulo.setText(tarefa.get('titulo', ''))
        form_layout.addRow("Título *:", self.input_titulo)
        
        self.input_descricao = QTextEdit()
        self.input_descricao.setPlaceholderText("Descrição (opcional)")
        self.input_descricao.setMaximumHeight(60)
        if tarefa:
            self.input_descricao.setPlainText(tarefa.get('descricao', ''))
        form_layout.addRow("Descrição:", self.input_descricao)
        
        self.input_observacoes = QTextEdit()
        self.input_observacoes.setPlaceholderText("Observações (opcional)")
        self.input_observacoes.setMaximumHeight(60)
        if tarefa:
            self.input_observacoes.setPlainText(tarefa.get('observacoes', ''))
        form_layout.addRow("Observações:", self.input_observacoes)
        
        self.radio_group = QButtonGroup()
        self.radio_rotina = QRadioButton("Rotina Diária")
        self.radio_tarefa = QRadioButton("Tarefa Única")
        self.radio_group.addButton(self.radio_rotina, 0)
        self.radio_group.addButton(self.radio_tarefa, 1)
        
        tipo_layout = QHBoxLayout()
        tipo_layout.addWidget(self.radio_rotina)
        tipo_layout.addWidget(self.radio_tarefa)
        
        if tarefa:
            if tarefa.get('rotina', False):
                self.radio_rotina.setChecked(True)
            else:
                self.radio_tarefa.setChecked(True)
        else:
            self.radio_tarefa.setChecked(True)
        
        self.radio_rotina.toggled.connect(self.toggle_tipo)
        self.radio_tarefa.toggled.connect(self.toggle_tipo)
        form_layout.addRow("Tipo:", tipo_layout)
        
        self.input_hora = QTimeEdit()
        self.input_hora.setDisplayFormat("HH:mm")
        if tarefa and tarefa.get('hora'):
            try:
                hora_parts = tarefa.get('hora', '').split(':')
                if len(hora_parts) == 2:
                    self.input_hora.setTime(QTime(int(hora_parts[0]), int(hora_parts[1])))
            except:
                pass
        form_layout.addRow("Hora (rotina):", self.input_hora)
        self.input_hora.setEnabled(self.radio_rotina.isChecked())
        
        self.input_prazo = QDateTimeEdit()
        self.input_prazo.setDisplayFormat("dd/MM/yyyy HH:mm")
        self.input_prazo.setCalendarPopup(True)
        self.input_prazo.setDateTime(QDateTime.currentDateTime().addDays(1))
        if tarefa and tarefa.get('prazo'):
            try:
                prazo = datetime.strptime(tarefa.get('prazo'), "%Y-%m-%d %H:%M")
                self.input_prazo.setDateTime(QDateTime(prazo))
            except:
                pass
        form_layout.addRow("Prazo (tarefa):", self.input_prazo)
        self.input_prazo.setEnabled(self.radio_tarefa.isChecked())
        
        self.combo_prioridade = QComboBox()
        self.combo_prioridade.addItems(['baixa', 'normal', 'alta', 'urgente'])
        if tarefa:
            self.combo_prioridade.setCurrentText(tarefa.get('prioridade', 'normal'))
        form_layout.addRow("Prioridade:", self.combo_prioridade)
        
        layout.addLayout(form_layout)
        
        botoes_layout = QHBoxLayout()
        botoes_layout.addStretch()
        
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        botoes_layout.addWidget(btn_cancelar)
        
        btn_ok = QPushButton("Salvar")
        btn_ok.clicked.connect(self.accept)
        btn_ok.setStyleSheet("background-color: #4CAF50; color: white; padding: 6px 12px;")
        botoes_layout.addWidget(btn_ok)
        
        layout.addLayout(botoes_layout)
    
    def toggle_tipo(self, checked):
        """Alterna tipo"""
        # Verifica qual botão está marcado
        is_rotina = self.radio_rotina.isChecked()
        self.input_hora.setEnabled(is_rotina)
        self.input_prazo.setEnabled(not is_rotina)
    
    def get_tarefa(self):
        """Retorna tarefa"""
        titulo = self.input_titulo.text().strip()
        if not titulo:
            return None
        
        tarefa = {
            'id': self.tarefa_original.get('id', utils.gerar_id()) if self.tarefa_original else utils.gerar_id(),
            'titulo': titulo,
            'descricao': self.input_descricao.toPlainText().strip(),
            'observacoes': self.input_observacoes.toPlainText().strip(),
            'prioridade': self.combo_prioridade.currentText(),
            'categoria': self.tarefa_original.get('categoria', '') if self.tarefa_original else '',
            'status': self.tarefa_original.get('status', 'pendente') if self.tarefa_original else 'pendente',
            'rotina': self.radio_rotina.isChecked(),
            'recorrente': self.tarefa_original.get('recorrente', False) if self.tarefa_original else False,
            'tags': self.tarefa_original.get('tags', []) if self.tarefa_original else []
        }
        
        if self.radio_rotina.isChecked():
            hora = self.input_hora.time()
            tarefa['hora'] = hora.toString("HH:mm")
            tarefa['prazo'] = ''
        else:
            tarefa['hora'] = ''
            prazo = self.input_prazo.dateTime()
            tarefa['prazo'] = prazo.toString("yyyy-MM-dd HH:mm")
        
        if not self.tarefa_original:
            tarefa['data_criacao'] = datetime.now().strftime("%Y-%m-%d")
            tarefa['data_conclusao'] = None
        else:
            tarefa['data_criacao'] = self.tarefa_original.get('data_criacao', datetime.now().strftime("%Y-%m-%d"))
            tarefa['data_conclusao'] = self.tarefa_original.get('data_conclusao')
        
        return tarefa


def main():
    try:
        app = QApplication(sys.argv)
        app.setStyle('Fusion')
        
        window = GestorTarefas()
        window.show()
        
        sys.exit(app.exec_())
    except Exception as e:
        import traceback
        erro_msg = f"Erro ao iniciar aplicativo:\n{str(e)}\n\n{traceback.format_exc()}"
        print(erro_msg)
        try:
            QMessageBox.critical(None, "Erro Fatal", erro_msg)
        except:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
