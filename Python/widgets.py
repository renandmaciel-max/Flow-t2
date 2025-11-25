#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Widgets customizados para o Gestor de Tarefas
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QFrame)
from PyQt5.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt5.QtGui import QFont, QColor, QPainter, QPainterPath, QBrush, QPen, QPalette
import utils


class BadgeWidget(QLabel):
    """Badge colorido para exibir prioridade ou status"""
    
    def __init__(self, texto, cor, parent=None):
        super().__init__(parent)
        self.setText(texto)
        self.cor = cor
        self.setup_ui()
    
    def setup_ui(self):
        self.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(8)
        font.setBold(True)
        self.setFont(font)
        
        # Estilo do badge
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {self.cor};
                color: white;
                padding: 3px 6px;
                border-radius: 10px;
                font-weight: bold;
            }}
        """)
        self.setContentsMargins(3, 1, 3, 1)


class CardWidget(QFrame):
    """Card customizado para exibir tarefa"""
    
    def __init__(self, tarefa, parent=None):
        super().__init__(parent)
        self.tarefa = tarefa
        self.setup_ui()
    
    def setup_ui(self):
        # Estilo do card
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 10px;
                padding: 12px;
            }
            QFrame:hover {
                border: 1px solid #2196F3;
                box-shadow: 0 4px 12px rgba(0,0,0,0.12);
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(6)
        self.setLayout(layout)
        
        # Cabeçalho com título e prioridade
        header_layout = QHBoxLayout()
        
        titulo_label = QLabel(self.tarefa.get('titulo', ''))
        titulo_font = QFont()
        titulo_font.setPointSize(10)
        titulo_font.setBold(True)
        titulo_label.setFont(titulo_font)
        header_layout.addWidget(titulo_label)
        
        header_layout.addStretch()
        
        # Badge de prioridade
        prioridade = self.tarefa.get('prioridade', 'normal')
        cor_prioridade = utils.obter_cor_prioridade(prioridade)
        badge = BadgeWidget(prioridade.upper(), cor_prioridade)
        header_layout.addWidget(badge)
        
        layout.addLayout(header_layout)
        
        # Descrição (se houver)
        descricao = self.tarefa.get('descricao', '')
        if descricao:
            desc_label = QLabel(descricao)
            desc_label.setWordWrap(True)
            desc_label.setStyleSheet("color: #666666; font-size: 10px;")
            layout.addWidget(desc_label)
        
        # Informações adicionais
        info_layout = QHBoxLayout()
        
        # Prazo
        prazo_str = self.tarefa.get('prazo', '')
        if prazo_str:
            prazo_formatado = utils.formatar_prazo(prazo_str)
            prazo_label = QLabel(prazo_formatado)
            prazo_label.setStyleSheet("color: #666666; font-size: 9px;")
            info_layout.addWidget(prazo_label)
        
        info_layout.addStretch()
        
        # Status
        status = self.tarefa.get('status', 'pendente')
        status_label = QLabel(status.replace('_', ' ').title())
        status_label.setStyleSheet("color: #666666; font-size: 9px;")
        info_layout.addWidget(status_label)
        
        layout.addLayout(info_layout)
        
        # Aplicar cor de fundo baseada no status
        cor_fundo, cor_borda = utils.obter_cor_status(status, prazo_str)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {cor_fundo};
                border: 2px solid {cor_borda};
                border-radius: 12px;
                padding: 16px;
            }}
            QFrame:hover {{
                border: 2px solid {cor_borda};
                box-shadow: 0 4px 12px rgba(0,0,0,0.12);
            }}
        """)


class StatsCard(QFrame):
    """Card de estatística para dashboard"""
    
    def __init__(self, titulo, valor, cor, parent=None):
        super().__init__(parent)
        self.titulo = titulo
        self.valor = valor
        self.cor = cor
        self.valor_label = None
        self.setup_ui()
    
    def setup_ui(self):
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-left: 4px solid {self.cor};
                border-radius: 6px;
                padding: 12px;
            }}
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(4)
        self.setLayout(layout)
        
        # Valor
        self.valor_label = QLabel(str(self.valor))
        valor_font = QFont()
        valor_font.setPointSize(18)
        valor_font.setBold(True)
        self.valor_label.setFont(valor_font)
        self.valor_label.setStyleSheet(f"color: {self.cor};")
        layout.addWidget(self.valor_label)
        
        # Título
        titulo_label = QLabel(self.titulo)
        titulo_label.setStyleSheet("color: #666666; font-size: 10px;")
        layout.addWidget(titulo_label)
    
    def atualizar_valor(self, novo_valor):
        """Atualiza o valor exibido"""
        self.valor = novo_valor
        if self.valor_label:
            self.valor_label.setText(str(novo_valor))


class CircularProgressWidget(QWidget):
    """Widget de gráfico circular de progresso"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rotinas_total = 0
        self.rotinas_concluidas = 0
        self.tarefas_total = 0
        self.tarefas_concluidas = 0
        # Aumenta bastante a área mínima do gráfico para ocupar quase todo o espaço
        self.setMinimumHeight(450)
        # Permite que o widget cresça quando houver espaço
        self.setSizePolicy(self.sizePolicy().Expanding, self.sizePolicy().Expanding)
        self.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border-radius: 8px;
                padding: 20px;
            }
        """)
    
    def atualizar_dados(self, rotinas_total, rotinas_concluidas, tarefas_total, tarefas_concluidas):
        """Atualiza os dados do gráfico"""
        self.rotinas_total = rotinas_total
        self.rotinas_concluidas = rotinas_concluidas
        self.tarefas_total = tarefas_total
        self.tarefas_concluidas = tarefas_concluidas
        # Forçar atualização visual
        self.update()
        self.repaint()
    
    def paintEvent(self, event):
        """Desenha os gráficos circulares de progresso"""
        try:
            width = self.width()
            height = self.height()
            
            # Verificar se o widget tem tamanho válido
            if width <= 0 or height <= 0:
                return
            
            painter = QPainter(self)
            if not painter.isActive():
                return
                
            painter.setRenderHint(QPainter.Antialiasing)
            
            # Calcular percentuais
            perc_rotinas = (self.rotinas_concluidas / self.rotinas_total * 100) if self.rotinas_total > 0 else 0
            perc_tarefas = (self.tarefas_concluidas / self.tarefas_total * 100) if self.tarefas_total > 0 else 0
            
            # Cores
            cor_rotinas = QColor(33, 150, 243)  # Azul #2196F3
            cor_rotinas_fundo = QColor(240, 240, 240)  # Cinza claro
            cor_tarefas = QColor(76, 175, 80)  # Verde #4CAF50
            cor_tarefas_fundo = QColor(240, 240, 240)  # Cinza claro
            
            # Tamanho do círculo (quase 3x o original)
            circle_size = 260
            line_width = 22
            
            # Espaçamento entre os círculos (maior para manter proporção)
            spacing = 140
            total_width = (circle_size * 2) + spacing
            start_x = max(20, (width - total_width) / 2)
            center_y = height / 2 - 10  # Ajuste vertical
            
            # Desenhar círculo de Rotinas (esquerda)
            center_x_rotinas = start_x + (circle_size / 2)
            self._draw_circle(painter, center_x_rotinas, center_y, circle_size, 
                             line_width, perc_rotinas, cor_rotinas, cor_rotinas_fundo)
            
            # Definir cores de texto conforme tema (claro/escuro)
            bg_color = self.palette().color(QPalette.Window)
            is_dark = bg_color.lightness() < 128
            texto_cor = QColor(255, 255, 255) if is_dark else QColor(51, 51, 51)
            label_cor = QColor(200, 200, 200) if is_dark else QColor(102, 102, 102)

            # Texto Rotinas
            painter.setPen(texto_cor)
            font = QFont("Arial", 11, QFont.Bold)
            painter.setFont(font)
            text_rotinas = f"{self.rotinas_concluidas}/{self.rotinas_total}"
            text_rect = painter.fontMetrics().boundingRect(text_rotinas)
            painter.drawText(int(center_x_rotinas - text_rect.width()/2), 
                            int(center_y + text_rect.height()/2), text_rotinas)
            
            # Label "Rotinas" abaixo do círculo
            font_label = QFont("Arial", 9)
            painter.setFont(font_label)
            painter.setPen(label_cor)
            label_rotinas = "Rotinas"
            label_rect = painter.fontMetrics().boundingRect(label_rotinas)
            painter.drawText(int(center_x_rotinas - label_rect.width()/2), 
                            int(center_y + circle_size/2 + 20), label_rotinas)
            
            # Desenhar círculo de Tarefas (direita)
            center_x_tarefas = start_x + circle_size + spacing + (circle_size / 2)
            self._draw_circle(painter, center_x_tarefas, center_y, circle_size, 
                             line_width, perc_tarefas, cor_tarefas, cor_tarefas_fundo)
            
            # Texto Tarefas
            painter.setPen(texto_cor)
            font = QFont("Arial", 11, QFont.Bold)
            painter.setFont(font)
            text_tarefas = f"{self.tarefas_concluidas}/{self.tarefas_total}"
            text_rect = painter.fontMetrics().boundingRect(text_tarefas)
            painter.drawText(int(center_x_tarefas - text_rect.width()/2), 
                            int(center_y + text_rect.height()/2), text_tarefas)
            
            # Label "Tarefas" abaixo do círculo
            font_label = QFont("Arial", 9)
            painter.setFont(font_label)
            painter.setPen(label_cor)
            label_tarefas = "Tarefas"
            label_rect = painter.fontMetrics().boundingRect(label_tarefas)
            painter.drawText(int(center_x_tarefas - label_rect.width()/2), 
                            int(center_y + circle_size/2 + 20), label_tarefas)
            
        except Exception as e:
            # Em caso de erro, apenas não desenha (evita crash)
            import traceback
            print(f"Erro ao desenhar gráfico: {e}")
            traceback.print_exc()
            return
    
    def _draw_circle(self, painter, center_x, center_y, size, line_width, percentage, 
                    color_fill, color_bg):
        """Desenha um círculo de progresso"""
        radius = size / 2
        
        # Desenhar fundo (círculo completo)
        pen_bg = QPen(color_bg, line_width)
        pen_bg.setCapStyle(Qt.RoundCap)
        painter.setPen(pen_bg)
        painter.setBrush(Qt.NoBrush)
        rect_bg = QPainterPath()
        rect_bg.addEllipse(center_x - radius, center_y - radius, size, size)
        painter.drawEllipse(int(center_x - radius), int(center_y - radius), 
                           int(size), int(size))
        
        # Desenhar progresso (arco)
        if percentage > 0:
            pen_fill = QPen(color_fill, line_width)
            pen_fill.setCapStyle(Qt.RoundCap)
            painter.setPen(pen_fill)
            
            # Converter percentual para ângulo
            # PyQt5 usa ângulos em 1/16 de grau
            # Começamos do topo (-90°) e vamos no sentido horário
            start_angle = -90 * 16  # Topo do círculo
            span_angle = int(percentage * 3.6 * 16)  # 360° = 100% = 5760 unidades
            
            # drawArc precisa do retângulo que contém o círculo
            painter.drawArc(int(center_x - radius), int(center_y - radius),
                          int(size), int(size),
                          start_angle, span_angle)


class ProgressChartWidget(CircularProgressWidget):
    """Alias para compatibilidade"""
    pass


class ToastNotification(QWidget):
    """Widget de notificação toast"""
    
    def __init__(self, mensagem, tipo='info', parent=None):
        super().__init__(parent)
        self.mensagem = mensagem
        self.tipo = tipo
        self.setup_ui()
        self.setup_animacao()
    
    def setup_ui(self):
        self.setWindowFlags(Qt.ToolTip | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_DeleteOnClose)
        
        cores = {
            'info': '#2196F3',
            'success': '#4CAF50',
            'warning': '#FF9800',
            'error': '#F44336'
        }
        cor = cores.get(self.tipo, '#2196F3')
        
        # Tamanho triplicado: padding de 8px -> 24px, font de 11px -> 33px
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {cor};
                color: white;
                border-radius: 18px;
                padding: 24px 36px;
                font-weight: bold;
                min-width: 300px;
                min-height: 80px;
            }}
        """)
        
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        
        label = QLabel(self.mensagem)
        label.setStyleSheet("color: white; font-size: 33px;")  # 3x: 11px -> 33px
        layout.addWidget(label)
        
        # Timer para auto-dismiss
        self.timer = QTimer()
        self.timer.timeout.connect(self.fechar)
        self.timer.setSingleShot(True)
        self.timer.start(5000)  # 5 segundos
    
    def setup_animacao(self):
        """Configura animação de entrada"""
        self.setWindowOpacity(0.0)
        self.animacao = QPropertyAnimation(self, b"windowOpacity")
        self.animacao.setDuration(300)
        self.animacao.setStartValue(0.0)
        self.animacao.setEndValue(1.0)
        self.animacao.setEasingCurve(QEasingCurve.OutCubic)
        self.animacao.start()
    
    def fechar(self):
        """Fecha o toast com animação"""
        self.animacao = QPropertyAnimation(self, b"windowOpacity")
        self.animacao.setDuration(300)
        self.animacao.setStartValue(1.0)
        self.animacao.setEndValue(0.0)
        self.animacao.setEasingCurve(QEasingCurve.InCubic)
        self.animacao.finished.connect(self.deleteLater)
        self.animacao.start()
    
    def mostrar(self, parent=None):
        """Mostra o toast no canto superior direito"""
        if parent:
            # Posiciona no canto superior direito do parent
            parent_rect = parent.geometry()
            x = parent_rect.right() - self.width() - 20
            y = parent_rect.top() + 20
            self.move(x, y)
        self.show()
        self.animacao.start()

