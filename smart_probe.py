"""Read-only SMART collection. No self-tests, writes or device settings."""
import json
import subprocess
import sys
from pathlib import Path

def run(exe, args, timeout=35):
    p = subprocess.run([str(exe), *args], capture_output=True, encoding='utf-8',
                       errors='replace', timeout=timeout,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                       cwd=str(exe.parent))
    data = json.loads(p.stdout)
    if not isinstance(data, dict):
        raise ValueError('Resposta SMART inválida.')
    return data, p.returncode

def integer(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None

def extract(data, flags=0):
    nv = data.get('nvme_smart_health_information_log') or {}
    ata = data.get('ata_smart_attributes') or {}
    attrs = {x.get('id'): x for x in ata.get('table', []) if isinstance(x, dict)}
    def raw(i):
        return integer((attrs.get(i, {}).get('raw') or {}).get('value'))
    def first(*vs):
        return next((v for v in vs if integer(v) is not None), None)
    wear = first((data.get('endurance_used') or {}).get('current_percent'), nv.get('percentage_used'))
    if wear is not None and not 0 <= wear <= 255:
        wear = None
    passed = (data.get('smart_status') or {}).get('passed')
    passed = passed if isinstance(passed, bool) else None
    critical = integer(nv.get('critical_warning'))
    if passed is False or flags & 0x18 or (critical is not None and critical != 0):
        state = 'Crítico'
    elif flags & 0xe0 or any((v or 0)>0 for v in (raw(5), raw(197), raw(198), nv.get('media_errors'))) or (wear is not None and wear >= 90):
        state = 'Crítico' if wear is not None and wear >= 100 else 'Atenção'
    elif passed is True and not flags & 7 and (bool(attrs) or bool(nv) or bool(data.get('scsi_error_counter_log'))):
        state = 'OK'
    else:
        state = 'Indisponível'
    return {
        'Modelo': data.get('model_name') or data.get('product') or data.get('scsi_model_name'),
        'Serial': data.get('serial_number'),
        'Bytes': (data.get('user_capacity') or {}).get('bytes'),
        'EstadoSMART': state, 'SMART_Aprovado': passed,
        'Temperatura': first((data.get('temperature') or {}).get('current'), nv.get('temperature')),
        'HorasLigado': first((data.get('power_on_time') or {}).get('hours'), nv.get('power_on_hours')),
        'Ciclos': first(data.get('power_cycle_count'), nv.get('power_cycles')),
        'DesgastePercentual': wear,
        'VidaRestante': max(0,100-wear) if wear is not None else None,
        'Realocados': raw(5), 'Pendentes': raw(197), 'Incorrigiveis': raw(198),
        'ErrosMidiaNVMe': integer(nv.get('media_errors')),
        'AvisoCriticoNVMe': critical, 'CodigoSMART': flags,
        'LeituraParcial': bool(flags & 7),
        'Mensagens': (data.get('smartctl') or {}).get('messages', []),
    }

def collect():
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    exe = root / 'smarttools' / 'smartctl.exe'
    if not exe.is_file():
        return {'Discos': [], 'Limitacao': 'Módulo SMART não encontrado no pacote.'}
    try:
        scan, _ = run(exe, ['--scan-open','-j'], 55)
        if not scan.get('devices'):
            scan, _ = run(exe, ['--scan','-j'], 35)
    except Exception as e:
        return {'Discos': [], 'Limitacao': str(e)}
    devices = scan.get('devices') or []
    results = []
    for dev in devices:
        name = dev.get('name')
        if not isinstance(name,str) or not name.startswith('/dev/'):
            continue
        args = ['-j','-a']
        db = exe.parent / 'drivedb.h'
        if db.is_file():
            args += ['-B',str(db)]
        if dev.get('type'):
            args += ['-d',str(dev['type'])]
        try:
            data, flags = run(exe, args+[name])
            record = extract(data, flags)
            record['Dispositivo'] = name
            record['Protocolo'] = dev.get('protocol')
        except Exception as e:
            record = {'Dispositivo':name,'EstadoSMART':'Indisponível','Mensagens':str(e)}
        results.append(record)
    return {'Discos':results, 'Limitacao':None if results else 'Nenhum disco acessível via SMART. Verifique permissões e controlador.'}

def attach(windows, smart):
    """Match by exact nonempty serial; never guess disk identity by model alone."""
    windows['SMART'] = smart
    def key(v):
        return ''.join(str(v or '').split()).casefold()
    disks = windows.get('Discos') or []
    if isinstance(disks, dict): disks=[disks]
    for d in disks:
        serial=key(d.get('Serial'))
        matches=[s for s in smart.get('Discos',[]) if serial and serial==key(s.get('Serial'))]
        peers=[x for x in disks if serial and key(x.get('Serial'))==serial]
        if len(matches)==1 and len(peers)==1:
            d['SMART']=matches[0]
    return windows

def self_test():
    good=extract({'smart_status':{'passed':True},'nvme_smart_health_information_log':{'percentage_used':6,'media_errors':0,'critical_warning':0},'temperature':{'current':37}})
    assert good['EstadoSMART']=='OK' and good['VidaRestante']==94
    assert extract({'smart_status':{'passed':False}},8)['EstadoSMART']=='Crítico'
    assert extract({'smart_status':{'passed':True}},2)['EstadoSMART']=='Indisponível'
    assert extract({'ata_smart_attributes':{'table':[{'id':197,'raw':{'value':4}}]}})['EstadoSMART']=='Atenção'
    assert extract({})['VidaRestante'] is None
    w={'Discos':[{'Serial':'A B'},{'Serial':'xyz'}]}
    attach(w,{'Discos':[{'Serial':'AB','EstadoSMART':'OK'}]})
    assert 'SMART' in w['Discos'][0] and 'SMART' not in w['Discos'][1]
