"""Offline ASAV v2 editor. Python 3.10+."""
from __future__ import annotations
import argparse
import copy
import json
import math
import os
from pathlib import Path
import queue
import shutil
import struct
import sys
import tempfile
import threading
import uuid
import zipfile
from datetime import datetime

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'vendor' / 'gta6-save-decrypt'))
import gta6_save_tool as codec
DEFAULT_ROOT = HERE.parent / '00000000-0000-0000-0000-00007952987a'


def loads(text):
    def reject(value):
        raise ValueError('Invalid number: ' + value)
    return json.loads(text, parse_constant=reject)


def dumps(value, pretty=False):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      indent=2 if pretty else None, separators=None if pretty else (',', ':'))


def companion(raw):
    out = bytearray(296)
    struct.pack_into('<III', out, 0, 6, len(raw), codec.joaat_signed(raw, 0))
    for a, b, c, d in [(16,24,32,40), (24,28,340,344), (28,32,24,28), (32,36,28,32), (36,292,40,296)]:
        out[a:b] = raw[c:d]
    h = 0
    for a, b in [(16,24), (36,292), (24,28), (28,32), (32,36), (8,12)]:
        h = codec.joaat_signed(out[a:b], h)
    struct.pack_into('<I', out, 12, h)
    return bytes(out)


def versions(container):
    return sorted((p for p in container.iterdir() if p.is_dir() and p.name.startswith('v') and p.name[1:].isdigit()),
                  key=lambda p: int(p.name[1:]), reverse=True)


def discover(root):
    result = []
    for folder in sorted(root.iterdir()):
        if folder.is_dir() and '~' in folder.name:
            for v in versions(folder):
                if all((v / n).is_file() for n in ('0', '1', 'manifest')):
                    result.append(v / '0')
                    break
    return result


def decode(raw):
    hdr = codec.parse_header(raw)
    if hdr['version'] != 2 or not hdr['checksum_ok']:
        raise ValueError('Unsupported version or invalid ASAV header checksum.')
    if hdr['mode'] == 3:
        _, body, report = codec.decrypt_save(raw, log=lambda _: None)
        if not report['ok']:
            raise ValueError('Save failed integrity checks.')
        return loads(body), 'story', hdr
    if hdr['mode'] == 1 and hdr['flags'] == 0:
        if hdr['stored'] != len(raw) or hdr['decoded'] != len(raw):
            raise ValueError('Invalid uncompressed container size.')
        body = raw[368:]
        if body.lstrip().startswith(b'{'):
            return loads(body), 'settings', hdr
        return {'RawProfileHex': body.hex(' ')}, 'profile', hdr
    raise ValueError('Unsupported ASAV storage mode.')


def encode(doc, kind, template):
    original, original_kind, _ = decode(template)
    if kind != original_kind:
        raise ValueError('Document type has changed.')
    if doc == original:
        return template
    if kind == 'story':
        if set(doc) != set(original):
            raise ValueError('Root blocks cannot be added or removed.')
        ordered = {k: doc[k] for k in original}
        out, ok = codec.encrypt_save(dumps(ordered).encode('utf-8'), template, log=lambda _: None)
        if not ok:
            raise ValueError('Output failed ASAV verification.')
    else:
        if kind == 'settings':
            payload = dumps(doc, pretty=True).encode('utf-8')
        else:
            if set(doc) != {'RawProfileHex'}:
                raise ValueError('Profile must contain only RawProfileHex.')
            payload = bytes.fromhex(doc['RawProfileHex'])
            if len(payload) != len(template) - 368:
                raise ValueError('Binary profile length cannot be changed.')
        h = bytearray(template[:368])
        struct.pack_into('<I', h, 28, 368 + len(payload))
        struct.pack_into('<I', h, 360, 368 + len(payload))
        struct.pack_into('<I', h, 352, codec.header_checksum(bytes(h)))
        out = bytes(h) + payload
    check, check_kind, _ = decode(out)
    if check_kind != kind or check != doc:
        raise ValueError('Read-back verification failed. Write cancelled.')
    return out


def get_at(doc, path):
    for key in path:
        doc = doc[key]
    return doc


def set_at(doc, path, value):
    get_at(doc, path[:-1])[path[-1]] = value


def check_type(old, new):
    if type(old) is not type(new):
        if type(old) is float and type(new) is int:
            new = float(new)
        else:
            raise ValueError('Keep the original value type: ' + type(old).__name__)
    if isinstance(new, float) and not math.isfinite(new):
        raise ValueError('The number must be finite.')
    return new


def leaves(doc, path=()):
    if isinstance(doc, dict):
        for k, v in doc.items():
            yield from leaves(v, path + (k,))
    elif isinstance(doc, list):
        for i, v in enumerate(doc):
            yield from leaves(v, path + (i,))
    else:
        yield path, doc


class Document:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.raw = self.path.read_bytes()
        self.doc, self.kind, self.header = decode(self.raw)
        self.original = copy.deepcopy(self.doc)
        self.sidecar = self.path.with_name('1').read_bytes()
        if companion(self.raw) != self.sidecar:
            raise ValueError('Files 0 and 1 do not match. Close the game and retry.')

    @property
    def dirty(self):
        return self.doc != self.original

    def commit(self, backup_dir=None):
        if not self.dirty:
            return self.path, None
        version = self.path.parent
        container = version.parent
        latest = versions(container)[0]
        def unchanged():
            return (versions(container)[0] == version and self.path.read_bytes() == self.raw
                    and self.path.with_name('1').read_bytes() == self.sidecar)
        if not unchanged():
            raise ValueError('The game or another program changed this slot. Reopen it.')
        out = encode(self.doc, self.kind, self.raw)
        backup_dir = Path(backup_dir) if backup_dir else HERE / 'backups'
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup = backup_dir / (container.name.split('~')[0] + '-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6] + '.zip')
        with zipfile.ZipFile(backup, 'x', zipfile.ZIP_DEFLATED) as archive:
            for p in version.iterdir():
                if p.is_file():
                    archive.writestr(p.name, p.read_bytes())
        stage = Path(tempfile.mkdtemp(prefix='.editor-', dir=container))
        try:
            for p in version.iterdir():
                if p.is_file():
                    shutil.copy2(p, stage / p.name)
            for name, data in [('0', out), ('1', companion(out))]:
                with (stage / name).open('wb') as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            Document(stage / '0')
            if not unchanged():
                raise ValueError('Slot changed during preparation. Write cancelled.')
            target = container / ('v' + str(int(latest.name[1:]) + 1))
            stage.rename(target)
            return target / '0', backup
        finally:
            if stage.exists():
                shutil.rmtree(stage)


def validate_schema(old,new):
    check_type(old,new)
    if isinstance(old,dict):
        if set(old) != set(new):
            raise ValueError('JSON field structure has changed.')
        for k in old:
            validate_schema(old[k],new[k])
    elif isinstance(old,list):
        if len(old) != len(new):
            raise ValueError('JSON array length has changed.')
        for a,b in zip(old,new):
            validate_schema(a,b)


def main():
    parser = argparse.ArgumentParser(description='GTA VI local ASAV editor')
    parser.add_argument('--list',action='store_true')
    parser.add_argument('--export',nargs=2,metavar=('SAVE_0','JSON'))
    args = parser.parse_args()
    if args.list:
        for p in discover(DEFAULT_ROOT):
            print(p)
    elif args.export:
        doc = Document(args.export[0])
        Path(args.export[1]).write_text(dumps(doc.doc,pretty=True),'utf-8')
    else:
        from qt_editor import main as qt_main
        qt_main()


if __name__ == '__main__':
    main()
