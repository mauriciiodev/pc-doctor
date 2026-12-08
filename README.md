# PC Doctor | Advanced Diagnostics

![Versão](https://img.shields.io/badge/vers%C3%A3o-0.5-087EAF)
![Plataforma](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![Distribuição](https://img.shields.io/badge/distribui%C3%A7%C3%A3o-port%C3%A1til-238636)

**Diagnóstico inicial de computadores Windows em um único lugar.**

O PC Doctor é uma ferramenta portátil em português, desenvolvida para apoiar profissionais de suporte técnico, manutenção de computadores e infraestrutura de TI. Centraliza informações de hardware, indicadores de saúde de HDs e SSDs e registros de falhas do Windows, traduzindo os resultados em orientações práticas para técnicos e clientes.

## Download

**[Baixar PC Doctor v0.5 para Windows](https://github.com/mauriciiodev/pc-doctor/actions/runs/48136405930/artifacts/16201917102)**

1. Entre na sua conta do GitHub para baixar o arquivo ZIP.
2. Extraia todo o conteúdo em uma pasta.
3. Execute `PCDoctor.exe` como administrador, quando necessário para ampliar o acesso aos dados.
4. Clique em **Executar diagnóstico**.
5. Consulte os resultados e, se desejar, exporte um relatório.

Não é necessário instalar Python, IDE ou bibliotecas adicionais para executar a versão empacotada. Os artefatos do GitHub Actions têm prazo de retenção; o download acima expira em 08/03/2027. Consulte as [compilações disponíveis](https://github.com/mauriciiodev/pc-doctor/actions) se o link expirar.

## Funcionalidades

| Módulo | O que oferece |
| --- | --- |
| Visão geral | Classificação visual, conclusão automática e recomendações em português |
| Componentes | Identificação de CPU, módulos de RAM, GPU, placa-mãe e discos, conforme dados disponíveis |
| Hardware | Informações do sistema operacional, memória, processador e BIOS |
| Armazenamento | Consulta SMART, temperatura, horas de uso, desgaste e capacidade, quando disponíveis |
| Desligamentos | Histórico de desligamentos incorretos e reinicializações, sem presumir a causa |
| Erros do Windows | Agrupamento e interpretação de registros do sistema |
| Erros de disco | Consulta de registros de armazenamento |
| Relatório técnico | Exportação HTML com detalhes para profissionais de TI |
| Relatório para cliente | Resumo de atendimento com recomendações, impressão e salvamento em PDF pelo navegador |

## Interface e demonstração

Capturas reais da versão 0.5 em execução no Windows 10 Pro. Os resultados apresentados correspondem ao equipamento utilizado no teste; não são valores simulados. O nome interno do computador foi ocultado para preservar a privacidade.

<details>
<summary><strong>Visão geral — antes e depois do diagnóstico</strong></summary>

### Tela inicial

![Tela inicial do PC Doctor](screenshots/01-tela-inicial.png)

### Diagnóstico concluído

![Painel com conclusão e indicadores de diagnóstico](screenshots/02-diagnostico.png)

</details>

<details>
<summary><strong>Inventário de componentes e hardware</strong></summary>

### Componentes

![Identificação de componentes](screenshots/03-componentes.png)

### Hardware

![Informações de hardware e utilização de memória](screenshots/04-hardware.png)

</details>

<details>
<summary><strong>Histórico de falhas e desligamentos</strong></summary>

### Desligamentos

![Histórico de desligamentos](screenshots/05-desligamentos.png)

### Erros do Windows

![Registros de erros e avisos do Windows](screenshots/06-erros-windows.png)

### Erros de disco

![Resultado da consulta de eventos de armazenamento](screenshots/07-erros-disco.png)

</details>

<details>
<summary><strong>Relatórios para clientes e técnicos</strong></summary>

### Relatório para cliente

![Relatório de atendimento em linguagem acessível](screenshots/08-relatorio-cliente.png)

### Relatório técnico

![Relatório técnico com seções expansíveis](screenshots/09-relatorio-tecnico.png)

</details>

## Como interpretar os resultados

| Estado | Significado |
| --- | --- |
| 🟢 Sem alerta | Os indicadores consultados não apresentaram alertas relevantes |
| 🟡 Atenção | Há ocorrências ou condições que merecem acompanhamento |
| 🔴 Crítico | Há indicadores que justificam avaliação prioritária |
| ⚪ Não verificado | Os dados disponíveis não permitiram concluir a verificação |

O programa realiza uma triagem somente de leitura. Uma consulta incompleta não comprova um defeito, e ausência de alertas não garante que o equipamento esteja livre de falhas.

## Relatórios

- **Relatório técnico:** dados detalhados, histórico e recomendações, destinado a profissionais de TI.
- **Relatório para cliente:** conclusão em linguagem simples, identificação opcional do atendimento e recomendações, sem registros brutos, números de série ou nome do computador. Abra o HTML no navegador e use **Imprimir / Salvar PDF**.

Revise as informações antes de compartilhar qualquer relatório.

## Tecnologias

- **Python 3 / Tkinter:** lógica da aplicação e interface gráfica.
- **PowerShell / CIM:** coleta de informações e eventos do Windows.
- **Smartmontools 7.5:** consulta direta de indicadores SMART de dispositivos compatíveis.
- **HTML / CSS:** relatórios locais.
- **PyInstaller:** empacotamento portátil.
- **GitHub Actions:** compilação para Windows e testes automatizados.

## Desenvolvimento

O código-fonte está disponível neste repositório. Para executar a partir do código, é necessário Python 3 com Tkinter e Windows PowerShell 5.1. Use `Iniciar.bat` ou execute `python pc_doctor.py`. A leitura SMART direta também requer os arquivos do Smartmontools no diretório `smarttools/`, incluídos automaticamente na compilação distribuída.

Os testes automatizados verificam regras de interpretação e sintaxe dos comandos PowerShell. A versão 0.5 foi executada em uma máquina Windows 10 Pro; a compatibilidade com outros controladores, dispositivos e configurações ainda requer validação.

## Limitações e segurança

- O PC Doctor não realiza reparos, autotestes internos, alterações de configuração ou ativação de SMART.
- Indicadores SMART dependem do dispositivo, controlador, firmware, adaptador e permissões. Alguns dados podem permanecer indisponíveis.
- A vida útil estimada reflete indicadores de desgaste disponibilizados pelo dispositivo; não é previsão da data de falha.
- A associação entre dados SMART e inventário do Windows usa o número de série quando há correspondência inequívoca.
- Eventos 41 e 6008 podem se referir à mesma ocorrência. A consulta é limitada a até 300 registros por módulo e ao histórico preservado pelo Windows.
- O diagnóstico não substitui testes físicos e procedimentos de manutenção.

O pacote inclui o utilitário [Smartmontools 7.5](https://github.com/smartmontools/smartmontools/releases/tag/RELEASE_7_5), sua licença e o código-fonte correspondente em `third-party/`.

---

Desenvolvido por **Mauricio Fernandes** — [mauriciiodev](https://github.com/mauriciiodev).
