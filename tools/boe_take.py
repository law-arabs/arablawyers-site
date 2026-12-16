import json,sys
# take.py OUT JSON1 [JSON2 ...] : يجمع أجزاء النص المعروضة في الصفحة (بعد ---، وقبل @@END)
out=sys.argv[1];parts=[]
for f in sys.argv[2:]:
    t=json.load(open(f))[0]['text'].split('\n---\n',1)[1]
    parts.append(t[:t.index('\n@@END')])
open(out,'w').write(''.join(parts)+'\n')
