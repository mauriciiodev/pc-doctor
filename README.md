# PC Doctor | Advanced Diagnostics

Versao 0.1 - Windows 10/11, Python 3 com Tkinter e PowerShell 5.1. Sem bibliotecas externas.

Extraia o ZIP e execute Iniciar.bat. Se necessario, instale Python de python.org com Tcl/Tk. Clique em Executar diagnostico. Para consultas negadas, abra o terminal como administrador e execute `py -3 pc_doctor.py` na pasta do projeto.

Coleta somente leitura: hardware, discos fisicos, volumes, contadores de confiabilidade do Windows, eventos de desligamento, erros do sistema e de armazenamento. Exporta HTML local. Os relatórios podem conter nomes de computadores e outros dados internos; revise antes de compartilhar.

Limites: controladores podem ocultar dados SMART; zero ou valor ausente nao comprova saude. Contador Wear e desgaste, nao vida restante. Ate 300 eventos por consulta; filtros e logs retidos limitam cobertura. Eventos 41 e 6008 podem corresponder ao mesmo desligamento. Nao executa reparos, autotestes ou smartctl nesta versao. Validacao de sintaxe feita em Linux; consultas reais e interface ainda precisam ser testadas no Windows.
