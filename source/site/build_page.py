import json
t=open('template.html').read()
t=t.replace('/*GEO*/null',open('geo.json').read()).replace('/*DATA*/null',open('data.json').read())
open('index.html','w').write(t); print(len(t))
