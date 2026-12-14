"""English labels for known save keys. Key names derive from Save Garage; see reference/NOTICE."""
import re,json
from pathlib import Path
EXPLICIT={
 '$0x177caa16':('Criminal profile','Temperament score, from -100 to +4. The breaking-point level is stored separately.'),
 '$0x749dbb9e':('Character attributes','37 attribute values. Most numeric slot meanings are unknown.'),
 '$0x0834e1d0':('Health','Current health of the active character; 100 is the usual value. This is not bar capacity.'),
 '$0x4802abf7':('Base maximum health','Internal maximum. Use Health to heal, or the capacity controls to extend bars.'),
 '$0x45b925e3':('Armour','Current armour for this equipment part. Keep it within the adjacent maximum.'),
 '$0x9f8e2fa0':('Maximum armour','Capacity of this equipment part. Editing it does not grant a vest.'),
 '$0x5a5b3473':('Profile breaking-point level','Story-sensitive level, 0–3. Manual changes are experimental.'),
}
LABELS={'CodeSaveBlocks':'Core game data','ScriptSaveBlocks':'Story and game systems','RawProfileHex':'Binary profile (expert HEX mode)'}
def known_names():
 p=Path(__file__).parent/'known_names.json'
 return json.loads(p.read_text('utf-8')) if p.exists() else {}
def title(key,names):
 key=str(key)
 if key in EXPLICIT:return EXPLICIT[key][0]
 name=names.get(key,key)
 return LABELS.get(name,re.sub(r'(?<=[a-z])(?=[A-Z])',' ',name))
def description(path,names):
 key=str(path[-1])
 if key in EXPLICIT:return EXPLICIT[key][1]
 if key.startswith('$0x') and key not in names:return 'Unknown field. Its purpose has not been identified. Do not infer its meaning from its current value alone.'
 name=names.get(key,key)
 if name in ['Quantities','ItemIds','SlotIds','Guids','ParentGuidIndices','EquippedFlags']:
  return 'Parallel inventory array. Rows are linked by index. Money is stored as items too; changing one number does not synchronize bank and statistics.'
 return 'Field: '+title(key,names)+'. Original name: '+name+'. This value may depend on adjacent fields.'
