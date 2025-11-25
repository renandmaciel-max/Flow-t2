#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script Python para iniciar Gestor de Tarefas (sem janela CMD)
Arquivo .pyw não mostra console no Windows
"""

import os
import sys
import subprocess

def main():
    # Navega para pasta do projeto
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # Verifica requirements.txt
    if not os.path.exists("requirements.txt"):
        return
    
    # Verifica PyQt5
    try:
        from PyQt5.QtWidgets import QApplication
    except ImportError:
        # Tenta instalar silenciosamente
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                         check=True, creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
            from PyQt5.QtWidgets import QApplication
        except:
            return
    
    # Importa e executa o aplicativo
    try:
        from gestor_tarefas import main as app_main
        app_main()
    except Exception as e:
        # Em caso de erro, mostra mensagem (opcional)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    try:
        main()
    except:
        pass

