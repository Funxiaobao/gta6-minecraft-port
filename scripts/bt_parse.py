import sys, json, hashlib

def bdecode(data, i=0):
    c = data[i:i+1]
    if c == b'i':
        j = data.index(b'e', i)
        return int(data[i+1:j]), j+1
    if c == b'l':
        i += 1; out = []
        while data[i:i+1] != b'e':
            v, i = bdecode(data, i); out.append(v)
        return out, i+1
    if c == b'd':
        i += 1; out = {}
        while data[i:i+1] != b'e':
            k, i = bdecode(data, i)
            v, i = bdecode(data, i)
            out[k] = v
        return out, i+1
    if c.isdigit():
        j = data.index(b':', i)
        n = int(data[i:j])
        return data[j+1:j+1+n], j+1+n
    raise ValueError('bad bencode at %d: %r' % (i, data[i:i+20]))

raw = open(sys.argv[1], 'rb').read()
meta, _ = bdecode(raw)
info = meta[b'info']
name = info[b'name'].decode('utf-8', 'replace')
files = []
if b'files' in info:
    for f in info[b'files']:
        p = '/'.join(x.decode('utf-8', 'replace') for x in f[b'path'])
        files.append((p, f[b'length']))
else:
    files.append((name, info[b'length']))

def enc(o):
    if isinstance(o, int): return b'i%de' % o
    if isinstance(o, bytes): return b'%d:%s' % (len(o), o)
    if isinstance(o, list): return b'l' + b''.join(enc(x) for x in o) + b'e'
    if isinstance(o, dict): return b'd' + b''.join(enc(k) + enc(v) for k, v in sorted(o.items())) + b'e'
    raise TypeError

h = hashlib.sha1(enc(info)).hexdigest()
print(json.dumps({
    'torrent_name': name,
    'infohash': h,
    'total_bytes': sum(l for _, l in files),
    'file_count': len(files),
    'encoding': info.get(b'encoding', b'').decode('utf-8', 'replace'),
    'created_by': meta.get(b'created by', b'').decode('utf-8', 'replace'),
    'comment': meta.get(b'comment', b'').decode('utf-8', 'replace')[:400],
    'files': [{'path': p, 'size': l} for p, l in files],
}, ensure_ascii=False, indent=1))
