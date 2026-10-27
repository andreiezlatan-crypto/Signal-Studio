# -*- coding: utf-8 -*-
"""Run with AEDT 2026 Tools > Run Script, after Add All Eye Measurements.

Exports existing Legend tables and available report properties. No simulation,
report edits, project saves or waveform re-exports. Uses embedded AEDT Python;
no external PyAEDT installation. Native execution still requires Windows AEDT.
API reference: PyAEDT Standard.export_table_to_file / ExportTableToFile(...,'Legend').
"""
import codecs
import datetime
import json
import os
import re
import uuid

try:_text=unicode
except NameError:_text=str


def _properties(node,depth=0,budget=None):
    if budget is None:budget=[100]
    if depth>3 or budget[0]<=0:return {'truncated':True}
    budget[0]-=1;out={'properties':{},'children':{}}
    try:
        for name in node.GetPropNames():
            if any(word in _text(name).lower() for word in ('interval','cross','delay','time','offset','auto','measure','thin','source','solution')):
                try:out['properties'][_text(name)]=_text(node.GetPropValue(name))[:4096]
                except Exception as exc:out['properties'][_text(name)]='Unavailable: '+_text(exc)
    except Exception as exc:out['property_error']=_text(exc)
    try:
        for name in node.GetChildNames():
            if budget[0]<=0:break
            try:out['children'][_text(name)]=_properties(node.GetChildObject(name),depth+1,budget)
            except Exception as exc:out['children'][_text(name)]={'error':_text(exc)}
    except Exception as exc:out['children_error']=_text(exc)
    return out


def export_reference(desktop,destination=None):
    project=desktop.GetActiveProject()
    if project is None:raise RuntimeError('Open the AEDT project first.')
    design=project.GetActiveDesign()
    if design is None:raise RuntimeError('Activate the circuit design first.')
    module=design.GetModule('ReportSetup')
    parent=destination or project.GetPath() or os.path.expanduser('~')
    folder=os.path.join(parent,'SignalStudio_eye_reference_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6])
    os.makedirs(folder)
    manifest={'project':_text(project.GetName()),'design':_text(design.GetName()),'reports':[],
              'scope':'Existing native Legend tables only. Missing properties remain explicitly unavailable.'}
    for index,name in enumerate(module.GetAllReportNames()):
        item={'report':_text(name)}
        safe=re.sub(r'[^A-Za-z0-9_.-]+','_',_text(name))[:100]
        path=os.path.join(folder,'%03d_%s_legend.csv'%(index,safe))
        try:
            module.ExportTableToFile(name,path,'Legend')
            item['legend']=os.path.basename(path)
            if not os.path.isfile(path):item['export_error']='AEDT did not create a Legend CSV.'
        except Exception as exc:item['export_error']=_text(exc)
        try:
            # AEDT 2026 may require escaped slashes in the internal plot name.
            try:node=module.GetChildObject(name)
            except Exception:node=module.GetChildObject(_text(name).replace('\\','\\\\').replace('/','\\/'))
            item['settings']=_properties(node)
        except Exception as exc:item['settings_unavailable']=_text(exc)
        manifest['reports'].append(item)
    with codecs.open(os.path.join(folder,'report_settings.json'),'w','utf-8') as handle:
        handle.write(json.dumps(manifest,indent=2,ensure_ascii=False))
    with codecs.open(os.path.join(folder,'READ_ME.txt'),'w','utf-8') as handle:
        handle.write('Native AEDT Legend export. These tables are reference values, not Signal Studio calculations.\n'
                     'If eye values are absent, first use Trace Characteristics > Add All Eye Measurements on the desired eye report, then rerun.\n'
                     'Some internal histogram/refinement settings may not be exposed by AEDT; missing properties are recorded, not guessed.\n')
    return folder


if __name__=='__main__':
    if 'oDesktop' not in globals():
        import ScriptEnv
        ScriptEnv.Initialize('Ansoft.ElectronicsDesktop')
    result=export_reference(oDesktop)
    try:oDesktop.AddMessage('','',0,'Signal Studio eye reference exported: '+result)
    except Exception:print(result)
