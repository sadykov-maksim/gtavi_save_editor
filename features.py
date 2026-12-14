"""Adapter for Save Garage's GPL v3 + NOTICE feature modules (see reference)."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'reference'))
import growth,money
import editor as core

CAPTIONS={'healthmax':'Health','staminamax':'Stamina','meleestaminamax':'Melee stamina','specialabilitymax':'Focus'}

def blob(doc):
    return core.codec.build_jsav(core.dumps(doc).encode('utf-8'))

def inspect(doc):
    b=blob(doc)
    return growth.read(b),money.scan(b)['items']

def apply(doc,capacities=None,cash=None):
    b=blob(doc)
    if capacities:
        b,_=growth.apply(b,capacities)
    if cash:
        existing=money.scan(b)['items']; changes=[]
        for request in cash:
            item=next((x for x in existing if x['inv']==request['inv'] and x['idx']==request['idx'] and x['kind']==request['kind']),None)
            if item is None or item.get('experimental') or item['kind'] not in ('cash','bank','savings'):
                raise ValueError('This account is not available for standard editing.')
            value=request['newValue']
            if type(value) is not int or not 0<=value<=item['max']:
                raise ValueError('Amount exceeds this account limit.')
            changes.append({'inv':item['inv'],'idx':item['idx'],'value':item['value'],'newValue':value})
        b,_=money.patch(b,changes)
        after=money.scan(b)['items']
        for request in cash:
            found=next((x for x in after if money.same_item(x,request)),None)
            if found is None or found['value']!=request['newValue']:
                raise ValueError('Money failed verification.')
    _,body=core.codec.parse_jsav(b)
    return core.loads(body)
