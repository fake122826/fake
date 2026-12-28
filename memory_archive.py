"""Pure local memory archive validation and deterministic retrieval."""
import re

def validate_archive(items):
    if not isinstance(items,list) or len(items)>20:
        raise ValueError('记忆档案格式不正确，最多20条')
    records=[]
    for i,item in enumerate(items,1):
        if not isinstance(item,str) or not 1<=len(item.strip())<=300:
            raise ValueError('每条记忆需要1–300字')
        text=item.strip()
        records.append({'id':f'U{i:02d}', 'text':text, 'keys':[]})
    return records

def find_memory(query,records):
    query=query.strip()
    results=[]
    for r in records:
        if any(k in query for k in r.get('keys',[]) if k):
            results.append((100,r));continue
        # Chinese character bigrams keep matches grounded in exact source text.
        normalized=re.sub(r'[^\w\u4e00-\u9fff]','',query)
        source=re.sub(r'[^\w\u4e00-\u9fff]','',r['text'])
        q={normalized[i:i+2] for i in range(len(normalized)-1)}
        score=sum(x in source for x in q if x not in {'我们','你们','他们','什么','记得','记忆','时候','一起','一个','我的','你的'})
        if score>=2 or (len(normalized)>=2 and normalized in source):
            results.append((score,r))
    return [r for _,r in sorted(results,key=lambda a:a[0],reverse=True)]


def validate_history(items):
    if items is None:return []
    if not isinstance(items,list) or len(items)>8:raise ValueError('会话历史格式无效')
    result=[]
    for item in items:
        if not isinstance(item,dict) or item.get('role') not in ('user','assistant') or not isinstance(item.get('content'),str):
            raise ValueError('会话历史格式无效')
        text=item['content'].strip()
        if not text or len(text)>600:raise ValueError('会话历史长度无效')
        result.append({'role':item['role'],'content':text})
    return result
