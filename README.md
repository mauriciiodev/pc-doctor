# PC Doctor | Advanced Diagnostics

## v0.2 — Windows 10/11

Ferramenta de triagem técnica com interface escura, diagnóstico interpretado e inventário de componentes. Somente leitura.

### Executar sem instalar Python

Abra [Actions](https://github.com/mauriciiodev/pc-doctor/actions), selecione a compilação bem-sucedida mais recente, baixe PCDoctor-Windows em Artifacts, extraia o ZIP e execute PCDoctor.exe. Algumas consultas podem exigir administrador.

### Recursos

- Resumo com estados OK, Atenção, Crítico e Indisponível, explicações e recomendações.
- Inventário: CPU, módulos RAM, GPU, placa-mãe e discos, conforme dados do Windows.
- Saúde e contadores de armazenamento disponíveis; eventos de disco, sistema e desligamento.
- Detalhes técnicos e exportação HTML local.

### Limitações

OK significa ausência de alertas nos dados consultados, não garantia de saúde. Identificação de hardware não é teste físico. Firmware e drivers podem omitir ou informar incorretamente fabricantes, modelos e contadores. Wear é desgaste, não vida restante. Limites de temperatura e desgaste são indicativos e variam por modelo. Eventos 41 e 6008 podem corresponder à mesma ocorrência. Até 300 registros por consulta; logs retidos e filtros limitam cobertura. Nenhum reparo automático. SMART avançado e autotestes ainda não implementados. Relatórios podem conter informações internas: revise antes de compartilhar.

### Desenvolvimento

Python 3 com Tkinter e PowerShell 5.1; Iniciar.bat para execução do código-fonte. GitHub Actions gera executável portátil com PyInstaller. A versão precisa de validação funcional no Windows.
