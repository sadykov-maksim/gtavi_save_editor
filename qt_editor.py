"""Qt desktop editor, GTA VI inspired palette. No game artwork is redistributed."""
import copy,json,sys,zipfile
from pathlib import Path
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G
import editor as core
import features
from friendly import known_names,title,description

STYLE='''
QWidget {background:#12101e; color:#f5efff; font-family:"Segoe UI"; font-size:13px;}
QMainWindow {background:#12101e;}
QLabel {background:transparent;}
QFrame#hero {border-radius:18px; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #472853,stop:0.55 #272542,stop:1 #18414a);}
QLabel#brand {font-size:33px;font-weight:900;color:#ff99cc; background:transparent;}
QLabel#subtitle {color:#d7bddc;background:transparent;}
QLabel#section {font-size:22px;font-weight:700;}
QLabel#muted {color:#b2a7c5;}
QGroupBox {border:1px solid #403249;border-radius:12px;margin-top:14px;padding:16px;background:#20192c;font-size:16px;font-weight:600;}
QGroupBox::title {subcontrol-origin:margin;left:16px;padding:0 8px;color:#ffadd7;}
QPushButton {background:#30263f;border:1px solid #4b3b58;border-radius:8px;padding:9px 14px;}
QPushButton:hover {border-color:#f889c6;background:#49304e;}
QPushButton:disabled {color:#71677c;background:#211b2b;}
QPushButton#primary {background:#f28abb;color:#23152e;border:0;font-weight:700;}
QPushButton#mint {background:#73dfd0;color:#102e35;font-weight:700;}
QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit,QPlainTextEdit {background:#181322;border:1px solid #51415d;border-radius:7px;padding:7px;selection-background-color:#954c83;}
QTabWidget::pane {border:0;}
QTabBar::tab {background:#231d31;padding:11px 20px;margin:0 5px 10px 0;border-radius:7px;}
QTabBar::tab:selected {background:#734b77;color:#fff;}
QTreeWidget {border:1px solid #3b3048;background:#191522;alternate-background-color:#211a2c;border-radius:9px;}
QHeaderView::section {background:#30253e;padding:8px;border:0;color:#d8bfdc;}
QScrollArea {border:0;}
QScrollBar:vertical {width:10px;background:#1a1424;}
QScrollBar::handle:vertical {background:#665077;border-radius:5px;min-height:30px;}
QStatusBar {color:#bcb0ce;}
QToolTip {background:#392b46;color:white;border:1px solid #e89dc8;padding:8px;}
'''

class Signals(C.QObject):
    done=C.Signal(object,object)
class Job(C.QRunnable):
    def __init__(self,fn):
        super().__init__();self.fn=fn;self.signals=Signals()
    def run(self):
        try:self.signals.done.emit(self.fn(),None)
        except Exception as ex:self.signals.done.emit(None,str(ex))

class Window(W.QMainWindow):
    def __init__(self):
        super().__init__();self.doc=None;self.busy=False;self.history=[];self.names=known_names();self.folder=core.DEFAULT_ROOT;self.jobs=[];self.cap_inputs={};self.money_inputs=[]
        self.setWindowTitle('VICE / SAVE — GTA VI');self.resize(980,820);self.setMinimumSize(760,650)
        central=W.QWidget();self.setCentralWidget(central);layout=W.QVBoxLayout(central);layout.setContentsMargins(22,18,22,12);layout.setSpacing(12)
        hero=W.QFrame();hero.setObjectName('hero');h=W.QHBoxLayout(hero);h.setContentsMargins(22,16,22,16)
        labels=W.QVBoxLayout();brand=W.QLabel('VICE / SAVE');brand.setObjectName('brand');labels.addWidget(brand)
        sub=W.QLabel('GTA VI  •  OFFLINE SAVE EDITOR');sub.setObjectName('subtitle');labels.addWidget(sub);h.addLayout(labels);h.addStretch()
        self.mode=W.QComboBox();self.mode.addItems(['Compact','Detailed']);self.mode.currentIndexChanged.connect(self.change_mode);h.addWidget(self.mode);layout.addWidget(hero)
        top=W.QHBoxLayout();self.slots=W.QComboBox();self.slots.setMinimumContentsLength(25);top.addWidget(self.slots,1)
        top.addWidget(self.button('Open',self.open_slot,'mint'));top.addWidget(self.button('Folder…',self.choose_folder));layout.addLayout(top)
        self.banner=W.QLabel('Open a slot. Close the game and runtime before saving.');self.banner.setWordWrap(True);layout.addWidget(self.banner)
        self.tabs=W.QTabWidget();layout.addWidget(self.tabs,1)
        scroll=W.QScrollArea();scroll.setWidgetResizable(True);self.form=W.QWidget();self.form_layout=W.QVBoxLayout(self.form);self.form_layout.setContentsMargins(2,0,10,10);scroll.setWidget(self.form);self.tabs.addTab(scroll,'Characters & money')
        self.raw=W.QWidget();rl=W.QVBoxLayout(self.raw);rl.setContentsMargins(0,0,0,0)
        search=W.QHBoxLayout();self.query=W.QLineEdit();self.query.setPlaceholderText('Search: health, armour, inventory, hash or value');self.query.returnPressed.connect(self.search);search.addWidget(self.query);search.addWidget(self.button('Search',self.search));search.addWidget(self.button('All fields',self.render_tree));rl.addLayout(search)
        self.tree=W.QTreeWidget();self.tree.setHeaderLabels(['Field','Value','Type']);self.tree.setAlternatingRowColors(True);self.tree.setColumnWidth(0,480);self.tree.setColumnWidth(1,240);self.tree.itemExpanded.connect(self.expand);self.tree.itemDoubleClicked.connect(self.edit_item);self.tree.currentItemChanged.connect(self.help_item);rl.addWidget(self.tree)
        self.help=W.QLabel('Select a field for help. Double-click a value to edit it.');self.help.setWordWrap(True);rl.addWidget(self.help)
        tools=W.QHBoxLayout()
        for t,fn in [('Export JSON',self.export_json),('Import JSON',self.import_json),('Restore ZIP',self.restore)]:tools.addWidget(self.button(t,fn))
        rl.addLayout(tools);self.tabs.addTab(self.raw,'All data')
        bottom=W.QHBoxLayout();self.undo_btn=self.button('Undo',self.undo);bottom.addWidget(self.undo_btn);bottom.addStretch();self.save_btn=self.button('Save to game',self.save,'primary');bottom.addWidget(self.save_btn);layout.addLayout(bottom)
        self.statusBar().showMessage('Offline editing • Automatic backups before saving')
        credit=W.QLabel('Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)');credit.setObjectName('muted');credit.setTextInteractionFlags(C.Qt.TextSelectableByMouse);layout.addWidget(credit)
        self.refresh();self.change_mode(0);self.render_form()
        about=W.QAction if hasattr(W,'QAction') else G.QAction
        action=about('About / licenses',self);action.triggered.connect(self.about);self.menuBar().addAction(action)

    def button(self,text,fn,style=None):
        b=W.QPushButton(text);b.clicked.connect(fn)
        if style:b.setObjectName(style)
        return b
    def error(self,ex):W.QMessageBox.critical(self,'Operation cancelled',str(ex))
    def ask(self,text):return W.QMessageBox.question(self,'VICE / SAVE',text)==W.QMessageBox.Yes
    def discard(self):return not self.doc or not self.doc.dirty or self.ask('Discard unapplied changes to the document?')
    def change_mode(self,index):
        self.tabs.setTabVisible(1,index==1)
        if index==0:self.tabs.setCurrentIndex(0)
        self.resize(980 if index==0 else 1320,self.height())
    def work(self,fn,done):
        if self.busy:return
        self.busy=True;self.centralWidget().setEnabled(False);self.statusBar().showMessage('Processing and verifying…')
        job=Job(fn);self.jobs.append(job)
        def finished(result,error):
            self.busy=False;self.centralWidget().setEnabled(True);self.jobs.remove(job)
            if error:self.error(error);self.statusBar().showMessage('Operation cancelled; original files preserved')
            else:
                try:done(result)
                except Exception as ex:self.error(ex)
        job.signals.done.connect(finished);C.QThreadPool.globalInstance().start(job)
    def refresh(self):
        self.paths=core.discover(self.folder) if self.folder.is_dir() else [];self.slots.clear()
        for p in self.paths:
            hdr=core.codec.parse_header(p.read_bytes()[:368]);self.slots.addItem(hdr['slot']+'  /  '+hdr['title']+'  /  '+p.parent.name)
        preferred=next((i for i,p in enumerate(self.paths) if self.doc and p.resolve()==self.doc.path),next((i for i,p in enumerate(self.paths) if p.parent.parent.name.startswith('SARC0015')),0))
        if self.paths:self.slots.setCurrentIndex(preferred)
    def choose_folder(self):
        path=W.QFileDialog.getExistingDirectory(self,'Folder containing SARC containers',str(self.folder))
        if path and self.discard():self.folder=Path(path);self.doc=None;self.history=[];self.refresh();self.render_form();self.render_tree()
    def open_slot(self):
        if self.busy or self.slots.currentIndex()<0 or not self.discard():return
        p=self.paths[self.slots.currentIndex()];self.work(lambda:core.Document(p),self.loaded)
    def loaded(self,doc):
        self.doc=doc;self.history=[];self.refresh();self.render_form();self.render_tree();self.update_status()
    def update_status(self):
        self.banner.setText((self.doc.header['slot']+'  •  '+self.doc.header['title']+'  •  '+('Unsaved changes' if self.doc.dirty else 'Integrity checks passed')) if self.doc else 'Open a slot.')
        self.statusBar().showMessage('Close the game before saving • Only Save to game writes files')
    def clear_form(self):
        while self.form_layout.count():
            item=self.form_layout.takeAt(0)
            if item.widget():item.widget().deleteLater()
    def render_form(self):
        self.clear_form();self.cap_inputs={};self.money_inputs=[]
        if not self.doc:
            self.form_layout.addWidget(W.QLabel('YOUR STORY. YOUR RULES.\n\nSelect a slot above and click Open.'));self.form_layout.addStretch();return
        if self.doc.kind!='story':
            self.form_layout.addWidget(W.QLabel('Profile and settings are available in Detailed mode → All data.'));self.form_layout.addStretch();return
        try:g,m=features.inspect(self.doc.doc)
        except Exception as ex:
            label=W.QLabel('Unrecognized slot structure: '+str(ex));label.setWordWrap(True);self.form_layout.addWidget(label);return
        row=W.QWidget();horizontal=W.QHBoxLayout(row);horizontal.setContentsMargins(0,0,0,0)
        for char in g['characters']:
            who=char['key'];box=W.QGroupBox('LUCIA' if who=='lucia' else 'JASON');f=W.QFormLayout(box)
            for key,c in char['capacities'].items():
                spin=W.QSpinBox();spin.setRange(0,100);spin.setSuffix(' / 100');spin.setValue(min(100,max(0,c['value'])));spin.setEnabled(not c.get('outOfStep') or c.get('canLineUp',False));spin.setToolTip('Bar capacity. Apply synchronizes attributes and statistics. Current value: '+str(c['value']))
                f.addRow(features.CAPTIONS[key]+(' •' if not c['consistent'] else ''),spin);self.cap_inputs[(who,key)]=(spin,c)
            b=self.button('All capacities → 100',lambda checked=False,w=who:self.max_caps(w),'mint');f.addRow(b);horizontal.addWidget(box)
        self.form_layout.addWidget(row)
        note=W.QLabel('Bar capacity, not current fill. • marks conflicting copies; Apply synchronizes them. Focus capacity does not bypass story restrictions.');note.setWordWrap(True);note.setObjectName('muted');self.form_layout.addWidget(note)
        self.form_layout.addWidget(self.button('Apply capacities',self.apply_caps,'primary'))
        if g.get('problem'):
            self.form_layout.addWidget(W.QLabel('Capacities unavailable: '+str(g['problem'])))
        box=W.QGroupBox('MONEY');f=W.QFormLayout(box)
        for item in m:
            if item['kind'] not in ('cash','bank','savings') or item.get('experimental'):continue
            label={'cash':'Cash — '+('Lucia' if item['inv']==0 else 'Jason'),'bank':'BuckMe checking','savings':'Family savings'}[item['kind']]
            spin=W.QSpinBox();spin.setRange(0,item['max']);spin.setValue(item['value']);spin.setPrefix('$ ');spin.setGroupSeparatorShown(True);spin.setToolTip('Account limit: $ '+format(item['max'],','));f.addRow(label,spin);self.money_inputs.append((spin,item))
        info=W.QLabel('Limits come from this save. Inventory, bank ledger and statistics are updated together. Missing wallets are not created.');info.setWordWrap(True);info.setObjectName('muted');f.addRow(info);f.addRow(self.button('Apply money',self.apply_money,'primary'));self.form_layout.addWidget(box)
        self.form_layout.addStretch()
    def max_caps(self,who):
        for (w,k),(spin,c) in self.cap_inputs.items():
            if w==who and spin.isEnabled():spin.setValue(100)
    def replace_doc(self,new):
        if new!=self.doc.doc:self.history.append(copy.deepcopy(self.doc.doc));self.doc.doc=new
        self.render_form();self.render_tree();self.update_status()
    def apply_caps(self):
        want={}
        for (who,k),(spin,c) in self.cap_inputs.items():
            if spin.isEnabled():want.setdefault(who,{})[k]=spin.value()
        doc=copy.deepcopy(self.doc.doc);self.work(lambda:features.apply(doc,capacities=want),self.replace_doc)
    def apply_money(self):
        changes=[dict(item,newValue=spin.value()) for spin,item in self.money_inputs if spin.value()!=item['value']]
        if not changes:return
        doc=copy.deepcopy(self.doc.doc);self.work(lambda:features.apply(doc,cash=changes),self.replace_doc)
    def render_tree(self):
        self.tree.clear()
        if self.doc:
            for k,v in self.doc.doc.items():self.add_item(None,(k,),v)
    def add_item(self,parent,path,value,full=False):
        key=path[-1];label=' / '.join(title(k,self.names) for k in path) if full else title(key,self.names)
        if isinstance(value,dict) and len(value)==1:label+=' — '+title(next(iter(value)),self.names)
        if str(key).startswith('$0x'):label+=' ['+str(key)+']'
        container=isinstance(value,(list,dict));txt=str(len(value))+' items' if container else core.dumps(value)
        item=W.QTreeWidgetItem([label,txt[:500],type(value).__name__]);item.setData(0,C.Qt.UserRole,path)
        (parent.addChild(item) if parent else self.tree.addTopLevelItem(item))
        if container and value:item.addChild(W.QTreeWidgetItem(['…']))
    def expand(self,item):
        path=item.data(0,C.Qt.UserRole)
        if path is None:return
        if item.childCount() and item.child(0).data(0,C.Qt.UserRole) is None:
            item.takeChildren();value=core.get_at(self.doc.doc,path)
            for k,v in (value.items() if isinstance(value,dict) else enumerate(value)):self.add_item(item,path+(k,),v)
    def help_item(self,item,old=None):
        if item and item.data(0,C.Qt.UserRole):self.help.setText(description(item.data(0,C.Qt.UserRole),self.names))
    def edit_item(self,item,column=0):
        path=item.data(0,C.Qt.UserRole)
        if not path:return
        old=core.get_at(self.doc.doc,path)
        if isinstance(old,(dict,list)):return
        text,ok=W.QInputDialog.getMultiLineText(self,title(path[-1],self.names),description(path,self.names)+'\nJSON value:',core.dumps(old))
        if ok:
            try:
                value=core.check_type(old,core.loads(text));new=copy.deepcopy(self.doc.doc);core.set_at(new,path,value);self.replace_doc(new)
            except Exception as ex:self.error(ex)
    def search(self):
        if not self.doc:return
        q=self.query.text().strip().casefold()
        if not q:self.render_tree();return
        self.tree.clear();n=0
        for path,v in core.leaves(self.doc.doc):
            text=' '.join(str(k)+' '+title(k,self.names) for k in path)+' '+core.dumps(v)
            if q in text.casefold():
                n+=1
                if n<=1500:self.add_item(None,path,v,True)
        self.statusBar().showMessage(f'Found: {n} • Shown: {min(n,1500)}')
    def undo(self):
        if self.history:self.doc.doc=self.history.pop();self.render_form();self.render_tree();self.update_status()
    def save(self):
        if not self.doc or not self.doc.dirty:return
        if not self.ask('Close the game and runtime.\nWrite applied changes and create a ZIP backup?\n\nUse the Apply buttons first; un-applied form values are not saved.'):return
        doc=self.doc
        def action():
            path,backup=doc.commit();return core.Document(path),backup
        def done(result):
            self.loaded(result[0]);self.refresh();self.statusBar().showMessage('Saved. Backup: '+str(result[1]))
        self.work(action,done)
    def export_json(self):
        if not self.doc:return
        p,_=W.QFileDialog.getSaveFileName(self,'Export JSON',self.doc.header['slot']+'.json','JSON (*.json)')
        if p:
            try:Path(p).write_text(core.dumps(self.doc.doc,True),'utf-8')
            except Exception as ex:self.error(ex)
    def import_json(self):
        if not self.doc:return
        p,_=W.QFileDialog.getOpenFileName(self,'Import JSON','','JSON (*.json)')
        if p:
            try:new=core.loads(Path(p).read_text('utf-8-sig'));core.validate_schema(self.doc.doc,new);self.replace_doc(new)
            except Exception as ex:self.error(ex)
    def restore(self):
        if not self.doc:return
        p,_=W.QFileDialog.getOpenFileName(self,'Restore backup',str(core.HERE/'backups'),'ZIP (*.zip)')
        if p:
            try:
                with zipfile.ZipFile(p) as z:raw=z.read('0');side=z.read('1')
                doc,kind,hdr=core.decode(raw)
                if kind!=self.doc.kind or hdr['slot']!=self.doc.header['slot'] or core.companion(raw)!=side:raise ValueError('The backup is damaged or belongs to a different slot.')
                self.replace_doc(doc)
            except Exception as ex:self.error(ex)
    def about(self):
        W.QMessageBox.information(self,'VICE / SAVE','Unofficial offline editor. Qt / PySide6. GTA VI inspired palette.\n\nBased on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)\nThis is a modified version of Save Garage, not the official one. NotHGM does not make, check or support this version.\nCopyright (C) 2026 NotHGM and CoreyLyu76. GPL v3 + NOTICE.\nSource and license: save_editor/reference. No warranty.\nCodec: alfizari/GTA-6-Save-decrypt, separately downloaded dependency.')
    def closeEvent(self,event):
        if self.busy:W.QMessageBox.information(self,'Processing','Please wait for the current operation to finish.');event.ignore()
        elif self.discard():event.accept()
        else:event.ignore()

def setup_fonts():
    import os
    fonts=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    for name in ('segoeui.ttf','segoeuib.ttf','seguisb.ttf'):
        if (fonts/name).exists():G.QFontDatabase.addApplicationFont(str(fonts/name))

def main():
    C.QLocale.setDefault(C.QLocale(C.QLocale.English,C.QLocale.UnitedStates));app=W.QApplication(sys.argv);setup_fonts();app.setStyle('Fusion');app.setStyleSheet(STYLE);win=Window();win.show();sys.exit(app.exec())
if __name__=='__main__':main()
