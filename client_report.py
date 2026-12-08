"""Local, printable customer report. Only selected, human-readable facts."""
from html import escape
from datetime import datetime

AREAS = ('Armazenamento', 'Desligamentos', 'Erros do Windows', 'Erros de disco')
LABELS = {
    'Armazenamento': 'Saúde e espaço do HD / SSD',
    'Desligamentos': 'Desligamentos inesperados',
    'Erros do Windows': 'Estabilidade do Windows',
    'Erros de disco': 'Falhas de armazenamento',
}
STATES = {
    'OK': ('Sem alerta', 'ok'),
    'Atenção': ('Atenção', 'warning'),
    'Crítico': ('Prioridade alta', 'critical'),
    'Indisponível': ('Não verificado', 'unknown'),
    'Aguardando': ('Não verificado', 'unknown'),
}

def rows(value):
    return value if isinstance(value, list) else [value] if isinstance(value, dict) else []

def value(data, key, default):
    item = data.get(key) or {}
    return item.get('value') if item.get('ok') and item.get('value') is not None else default

def num(v):
    try:
        return float(v)
    except (ValueError, TypeError):
        return None

def findings(data, evaluate):
    result = []
    for key in AREAS:
        state, message, advice = evaluate(key, data.get(key))
        status, style = STATES.get(state, STATES['Indisponível'])
        note = 'Não foi possível concluir esta verificação.'
        action = 'Peça ao técnico uma verificação complementar.'
        if state in ('OK', 'Atenção', 'Crítico'):
            if key == 'Armazenamento':
                storage = value(data, key, {})
                storage = storage if isinstance(storage, dict) else {}
                low = []
                for d in rows(storage.get('Volumes')):
                    total, free = num(d.get('Total_GB')), num(d.get('Livre_GB'))
                    if total and free is not None and (free / total < .10 or free < 5):
                        low.append(str(d.get('DeviceID') or 'uma unidade'))
                disk_state, _, _ = evaluate(key, {'ok': True, 'value': dict(storage, Volumes=[])})
                parts, actions = [], []
                if disk_state in ('Crítico', 'Atenção'):
                    parts.append('Foram encontrados sinais de desgaste ou falha no armazenamento.')
                    actions.append('Faça backup dos arquivos importantes e solicite avaliação do HD ou SSD.')
                elif disk_state == 'OK':
                    parts.append('Os indicadores de saúde consultados não apresentaram alertas.')
                else:
                    parts.append('A saúde de todos os discos ainda não pôde ser confirmada.')
                    actions.append('Solicite uma verificação complementar do armazenamento.')
                if low:
                    parts.append('Pouco espaço livre em ' + ', '.join(low) + '.')
                    actions.append('Libere espaço com segurança; falta de espaço não significa defeito físico.')
                if 'não foram verificados integralmente' in message and disk_state in ('Atenção', 'Crítico'):
                    parts.append('Parte dos indicadores não pôde ser verificada.')
                note = ' '.join(parts)
                action = ' '.join(actions) or 'Mantenha os arquivos importantes em backup.'
            elif key == 'Desligamentos':
                note = ('Há registros de desligamentos incorretos ou falhas do sistema. Isso não identifica a causa.'
                        if state != 'OK' else 'Não foram encontrados registros de desligamento inesperado na consulta.')
                action = ('Se o computador desliga sozinho, trava ou reinicia, solicite avaliação técnica.'
                          if state != 'OK' else 'Nenhuma ação urgente indicada por este histórico.')
            elif key == 'Erros do Windows':
                note = ('O Windows registrou erros que merecem avaliação.'
                        if state != 'OK' else 'Não foram encontrados erros importantes nos registros consultados.')
                action = ('Solicite avaliação se houver travamentos ou falhas frequentes.'
                          if state != 'OK' else 'Mantenha o sistema atualizado.')
            else:
                note = ('Há registros de falhas de leitura, comunicação ou outros alertas de armazenamento.'
                        if state != 'OK' else 'Não foram encontrados alertas de armazenamento nos registros consultados.')
                action = ('Faça backup e solicite avaliação do armazenamento.'
                          if state != 'OK' else 'Nenhuma ação urgente indicada por este histórico.')
        result.append((LABELS[key], state, status, style, note, action))
    return result

def build_report(data, evaluate, summary, started, period, customer='', technician='', reference=''):
    state, _, _, _ = summary(data)
    entries = findings(data, evaluate)
    status, style = STATES.get(state, STATES['Indisponível'])
    if state == 'Crítico':
        headline = 'Seu computador precisa de atendimento prioritário'
        explanation = 'Foram encontrados alertas importantes. Siga as recomendações antes de continuar usando o equipamento intensivamente.'
    elif state == 'Atenção':
        headline = 'Seu computador precisa de atenção'
        explanation = 'Foram encontrados pontos que merecem acompanhamento ou manutenção.'
    elif state == 'OK':
        headline = 'Nenhum alerta relevante identificado'
        explanation = 'Os indicadores consultados não apontaram problemas prioritários neste diagnóstico inicial.'
    else:
        headline = 'Diagnóstico parcialmente concluído'
        explanation = 'Não foi possível verificar todos os indicadores necessários. Recomenda-se uma avaliação complementar.'
    if state in ('Crítico', 'Atenção') and (
        any(e[1] in ('Indisponível', 'Aguardando') for e in entries)
        or 'não foram verificados integralmente' in evaluate('Armazenamento', data.get('Armazenamento'))[1]
    ):
        explanation += ' Algumas verificações ficaram incompletas.'
    try:
        date = datetime.fromisoformat(started).strftime('%d/%m/%Y às %H:%M')
    except (TypeError, ValueError):
        date = 'Não informada'
    metadata = [('Data do diagnóstico', date), ('Histórico consultado', f'Últimos {int(period)} dias')]
    for label, text in [('Cliente', customer), ('Responsável técnico', technician), ('Nº do atendimento', reference)]:
        if str(text or '').strip():
            metadata.append((label, str(text).strip()))
    meta = ''.join(f'<div><span>{escape(k)}</span><strong>{escape(v)}</strong></div>' for k,v in metadata)
    table = ''.join(f'<tr><th scope="row">{escape(label)}</th><td><span class="pill {css}">{escape(label_status)}</span></td><td>{escape(note)}</td></tr>'
                    for label, _, label_status, css, note, _ in entries)
    priorities = sorted(entries, key=lambda e: {'Crítico':0,'Atenção':1,'Indisponível':2,'Aguardando':2,'OK':3}.get(e[1],2))
    actions = list(dict.fromkeys(e[5] for e in priorities if e[1] != 'OK'))
    if not actions:
        actions = ['Mantenha seus arquivos importantes em backup.', 'Mantenha o Windows atualizado e observe mudanças no funcionamento.']
    recommendations = ''.join('<li>'+escape(a)+'</li>' for a in actions)
    return '''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PC Doctor | Relatório para cliente</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef2f6;color:#172334;font:14px/1.45 "Segoe UI",Arial,sans-serif}
.sheet{max-width:840px;margin:28px auto;padding:32px 36px;background:white;border:1px solid #d9e3ee;border-radius:12px}
header{display:flex;justify-content:space-between;align-items:center;padding-bottom:15px;border-bottom:2px solid #087eaf}
.brand{font-weight:800;font-size:24px;color:#036b9a;letter-spacing:.04em}.sub{font-size:12px;color:#546474}
button{background:#036b9a;color:white;border:0;padding:10px 16px;border-radius:6px;font-weight:700;cursor:pointer}
h1{font-size:27px;margin:20px 0 6px;line-height:1.15}h2{font-size:17px;margin:20px 0 9px}
.meta{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 20px;margin:14px 0}
.meta span{display:block;font-size:11px;color:#586779}.meta strong{overflow-wrap:anywhere}
.hero{border:1px solid #d8e3ed;border-left:5px solid currentColor;border-radius:6px;padding:14px 16px;margin:16px 0}
.hero h2{margin:5px 0 4px;font-size:22px}.hero p{margin:0;color:#344559}
.ok{color:#14653b}.warning{color:#8b5600}.critical{color:#aa2538}.unknown{color:#526579}
.pill{display:inline-block;font-weight:700;white-space:nowrap;border:1px solid currentColor;border-radius:5px;padding:2px 7px;font-size:12px}
table{border-collapse:collapse;width:100%;font-size:13px}thead{background:#edf4fa}th,td{text-align:left;padding:10px 8px;border-bottom:1px solid #e0e7ee;vertical-align:top}
tbody th{font-weight:600;width:27%}tbody td:nth-child(2){width:19%}
ul{padding-left:21px;margin:6px 0}li{margin:4px 0}
footer{border-top:1px solid #d9e3ee;padding-top:10px;margin-top:18px;color:#526579;font-size:11px}
@page{size:A4;margin:12mm}@media print{body{background:white;font-size:12px}.sheet{max-width:none;margin:0;padding:0;border:0;border-radius:0}button{display:none}header{padding-bottom:8px}h1{font-size:24px;margin-top:12px}.hero{margin:10px 0;padding:9px 12px}.meta{margin:8px 0}h2{margin-top:13px}th,td{padding:6px}tr,.hero,li{break-inside:avoid}footer{margin-top:10px}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
@media(max-width:600px){.sheet{margin:0;padding:18px;border:0}.meta{grid-template-columns:1fr}th,td{padding:6px}.pill{white-space:normal}}
</style></head><body><main class="sheet">
<header><div><div class="brand">PC DOCTOR</div><div class="sub">Diagnóstico e atendimento técnico</div></div>
<button type="button" onclick="window.print()">Imprimir / Salvar PDF</button></header>
<h1>Relatório de atendimento</h1><div class="sub">Diagnóstico inicial do computador</div>
<div class="meta">'''+meta+'''</div>
<section class="hero '''+style+'''"><span class="pill '''+style+'''">'''+escape(status)+'''</span><h2>'''+escape(headline)+'''</h2><p>'''+escape(explanation)+'''</p></section>
<h2>O que foi verificado</h2><table><thead><tr><th>Verificação</th><th>Resultado</th><th>O que significa</th></tr></thead><tbody>'''+table+'''</tbody></table>
<h2>O que recomendamos</h2><ul>'''+recommendations+'''</ul>
<footer>Este documento apresenta uma avaliação inicial com os indicadores disponíveis e até 300 registros por consulta. Não substitui testes físicos, nem garante ausência de falhas. Nenhum reparo foi executado automaticamente. PC Doctor — Relatório para cliente.</footer>
</main></body></html>'''

def self_test():
    def ev(key, item):
        if not item or not item.get('ok'):
            return ('Indisponível', 'falha interna PRIVATE_SERIAL', '')
        if key == 'Armazenamento':
            return ('Atenção', 'Pouco espaço livre.', '') if item['value'].get('Volumes') else ('OK', '', '')
        return ('Atenção', 'PRIVATE_LOG', '') if key == 'Desligamentos' else ('OK', '', '')
    data = {k:{'ok':True,'value':[]} for k in AREAS}
    data['Armazenamento']['value']={'Discos':[{'Serial':'PRIVATE_SERIAL'}],'Volumes':[{'DeviceID':'C:', 'Total_GB':100, 'Livre_GB':4}]}
    data['Hardware']={'ok':True,'value':{'Computador':'PRIVATE_HOST'}}
    data['Erros do Windows']['value']=[{'Message':'PRIVATE_LOG'}]
    def sm(d):return ('Atenção','','','')
    report=build_report(data,ev,sm,'2026-12-08T15:00:00',30,'<Cliente>','Técnico & Cia')
    assert '&lt;Cliente&gt;' in report and 'Técnico &amp; Cia' in report
    assert 'PRIVATE_' not in report and 'Pouco espaço livre' in report and 'não significa defeito físico' in report
    assert 'Seu computador precisa de atenção' in report and '08/12/2026' in report
    assert 'Imprimir / Salvar PDF' in report
    data['Armazenamento']={'ok':False,'value':'PRIVATE_SERIAL'}
    report=build_report(data,ev,sm,'2026-12-08T15:00:00',30)
    assert 'Algumas verificações ficaram incompletas' in report and 'PRIVATE_' not in report
