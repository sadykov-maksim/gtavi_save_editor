import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import copy,sys,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import editor as e,features as f,qt_editor as q
from PySide6 import QtWidgets as W
def main():
    if not e.DEFAULT_ROOT.is_dir():
        print('SKIP: local save fixture not present; player saves are not bundled.');return
    p=next(p for p in e.discover(e.DEFAULT_ROOT) if 'SARC0015' in str(p))
    source=e.Document(p);g,m=f.inspect(source.doc)
    assert len(g['characters'])==2
    want={c['key']:{k:100 for k in c['capacities']} for c in g['characters']}
    requests=[dict(x,newValue=min(x['max'],x['value']+10)) for x in m if x['kind'] in ('cash','bank','savings') and not x.get('experimental')]
    new=f.apply(source.doc,want,requests)
    g2,m2=f.inspect(new)
    assert all(v['value']==100 and v['consistent'] for c in g2['characters'] for v in c['capacities'].values())
    for req in requests:assert next(x for x in m2 if f.money.same_item(x,req))['value']==req['newValue']
    try:f.apply(source.doc,{'lucia':{'healthmax':101}});raise AssertionError('bad capacity accepted')
    except f.growth.fl.FeatureError:pass
    with tempfile.TemporaryDirectory() as temp:
     root=Path(temp);ver=root/source.path.parent.parent.name/source.path.parent.name;shutil.copytree(source.path.parent,ver)
     d=e.Document(ver/'0');d.doc=new;out,backup=d.commit(root/'backups');assert e.Document(out).doc==new
     assert (ver/'0').read_bytes()==source.raw
     assert backup.is_file()
    print('Features: both characters, four copies, money mirrors, range limits, disk roundtrip OK')
    app=W.QApplication([]);q.setup_fonts();app.setStyle('Fusion');app.setStyleSheet(q.STYLE);win=q.Window();win.loaded(source);win.show();app.processEvents()
    assert not win.tabs.isTabVisible(1);assert len(win.cap_inputs)==8;assert len(win.money_inputs)>=1
    win.max_caps('lucia');assert all(s.value()==100 for (w,k),(s,c) in win.cap_inputs.items() if w=='lucia')
    win.mode.setCurrentIndex(1);app.processEvents();assert win.tabs.isTabVisible(1);assert all(s.value()==100 for (w,k),(s,c) in win.cap_inputs.items() if w=='lucia')
    win.mode.setCurrentIndex(0);app.processEvents();win.grab().save(str(e.HERE/'qt_preview.png'))
    flag=[]
    win.work(lambda:42,lambda v:flag.append(v))
    import time
    deadline=time.monotonic()+5
    while not flag and time.monotonic()<deadline:app.processEvents();time.sleep(0.01)
    assert flag==[42] and not win.busy
    assert p.read_bytes()==source.raw
    win.doc=None;win.close();print('Qt: compact/detailed, state preservation, forms, render OK')

if __name__=='__main__':main()
