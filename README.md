# PC Doctor | Advanced Diagnostics

## v0.5 — Windows 10/11

Ferramenta portátil de triagem técnica em português, com interface escura, diagnóstico interpretado e inventário de componentes. Somente leitura.

### Executar sem instalar Python

Abra [Actions](https://github.com/mauriciiodev/pc-doctor/actions), selecione uma compilação bem-sucedida da versão desejada, baixe PCDoctor-Windows em Artifacts, extraia todo o ZIP e execute PCDoctor.exe como administrador para obter mais informações. Nenhuma instalação adicional necessária.

### Recursos

- Resumo com estados Sem alerta, Atenção, Crítico e Não verificado, explicações e recomendações.
- Inventário: CPU, módulos RAM, GPU, placa-mãe e discos, conforme dados do Windows.
- Leitura SMART direta (smartmontools 7.5 incluído no executável), além dos contadores nativos.
- Temperatura, desgaste, vida restante estimada, horas de uso, ciclos, setores realocados/pendentes e erros de mídia quando informados pelo dispositivo.
- Aviso de pouco espaço livre (menos de 10% ou menos de 5 GiB).
- Histórico separado de eventos 41, 6008 e 1001; eventos de disco e do sistema.
- Detalhes técnicos e exportação HTML local.
- Relatório para cliente separado, em linguagem simples, com campos opcionais de identificação do atendimento e impressão ou salvamento em PDF pelo navegador. Não inclui registros técnicos brutos, números de série ou nome do computador.

### Relatórios

Depois de concluir o diagnóstico, escolha **Relatório técnico** para exportar os dados detalhados ou **Relatório para cliente** para gerar um resumo com situação geral, verificações e recomendações. O resumo é salvo como HTML local e aberto no navegador; use **Imprimir / Salvar PDF** para gerar um PDF ou imprimir. Revise os dados de atendimento antes de entregar ao cliente.

### Limitações

Sem alerta significa ausência de alertas nos dados consultados, não garantia de saúde. Identificação não é teste físico. Firmware, adaptadores e drivers podem omitir dados; SMART pode não estar acessível. Os dados do smartctl são associados ao inventário pelo número de série, quando inequívoco; leituras sem correspondência são mostradas separadamente. Desgaste é uma estimativa do fabricante, não previsão de tempo até falha. O programa não ativa SMART, não executa autotestes internos, não realiza reparos e não altera configurações. Eventos 41 e 6008 podem representar a mesma ocorrência. Até 300 registros por consulta; logs retidos e filtros limitam cobertura. Relatórios podem conter informações internas, incluindo números de série: revise antes de compartilhar.

### Desenvolvimento e terceiros

Python 3, Tkinter e PowerShell 5.1; Iniciar.bat para execução do código-fonte. GitHub Actions gera o executável com PyInstaller, valida regras de interpretação e sintaxe PowerShell. O utilitário smartctl e a base de discos vêm da distribuição oficial smartmontools 7.5; o ZIP contém licença e código-fonte correspondente em third-party. Consulte [smartmontools](https://github.com/smartmontools/smartmontools/releases/tag/RELEASE_7_5). Validação funcional no hardware real ainda necessária.
