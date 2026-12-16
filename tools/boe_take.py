import json,sys
# take.py OUT JSON1 [JSON2 ...] : يجمع أجزاء النص المعروضة في الصفحة (بعد ---، وقبل @@END)
out=sys.argv[1];parts=[]
for f in sys.argv[2:]:
    t=next(x['text'] for x in json.load(open(f)) if '@@END' in x['text']).split('\n---\n',1)[1]
    parts.append(t[:t.index('\n@@END')])
open(out,'w').write(''.join(parts)+'\n')
