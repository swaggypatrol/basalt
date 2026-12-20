"""Write GEN requests to stdout from a Basalt checkout and a local pack."""
from pathlib import Path
import json, sys
checkout=Path(sys.argv[1]).resolve()
model=Path(sys.argv[2]).resolve()
sys.path.insert(0,str(checkout))
questions={
    'json': 'Create a JSON array of 50 records for a transit simulator. Each object has id, route, start and end with plausible names and a monotonically increasing integer id. No other text.',
    'chinese': '写一段当代中文短篇小说。主人公在一家通宵洗衣店值夜班，一个从未来过的顾客却知道每台机器的名字。以对话和动作推动情节，避免总结，篇幅 1200 字左右。',
    'code': 'Implement an in-memory task scheduler in Python with named queues, cancellation and a stable priority order. Jobs at equal priority must run in insertion order, including after an unrelated cancellation. Explain big-O and give 5 unittest cases. No external services.',
    'math': 'There are 12 labelled seats around a table. Color each blue, green or orange so that consecutive seats have different colors and all three colors occur exactly four times. Count the possibilities. Give two independent methods and a numerical check.',
    'design': 'Design an offline note-taking format for a research group that merges simultaneous edits without losing citations. Work through a concrete three-author conflict, including a moved paragraph, then give a migration plan.',
    'logic': '桌上有 A、B、C、D 四个容器，依次标了红、绿、蓝、黄，但所有标签都错了。真实的红色在蓝色左边，B 里不是黄色，A 和 C 的真实颜色都不是绿色。列出所有可能性并逐项检查。用自然语言解释搜索过程。',
    'sql': 'In PostgreSQL, design a schema for train segments, dated departures and seat reservations. Book adjacent segments with transfers in a single transaction. Give DDL, SQL, a concurrent failure case, and tests for rollback and an expired reservation.',
    'manual': '用中文向一家 10 人工作室的负责人解释如何判断 NVMe SSD 的寿命，按优先级讨论写入量、温度、备份、断电风险和迁移的机会成本。用一个具体的 3 年案例。请避免空话。',
    'switch': 'First output a CSV table of 42 sequentially numbered blue controls. Each row must contain exactly the ID, the word blue, and the value 0. Then write a fresh 600-word fictional story about the inventor of these controls. Finally print a second table with the same format, but numbers from 43 to 84 and the word green.',
    'greedy': 'Write a Python routine finding the shortest path in a weighted acyclic directed graph. Include reasoning about negative edges, a proof and unit tests.',
}
def tokenize():
    from serve.server import tokenizer_of
    from serve.engine.modelfile import tokenizer_files, ModelFile
    from serve.frontend import ChatTemplate
    files=tokenizer_files(ModelFile(str(model)))
    tmpl=ChatTemplate(files['chat_template.jinja'].decode())
    tok=tokenizer_of(files)
    data={}
    for name,question in questions.items():
        msg='\n\n<end_of_background>\nAnswer this independent question. Do not quote the background.\n'+question
        text=tmpl.render([dict(role='user',content=msg)],tools=None,add_generation_prompt=True,reasoning_effort='high')
        assert 'Reasoning strength: 256.' in text
        data[name]=tok.encode(text,parse_special=True)
        assert tok.decode(data[name])==text
    return data

data=tokenize()
prefill=(checkout/'data/bench/museglimmer/prefill.ids').read_text().strip().splitlines()[1]
background=list(map(int,prefill.split(',')))
case_file = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).with_name('cases.json')
cases = json.loads(case_file.read_text(encoding='utf8'))
for case in cases:
    ids=data[case['task']]
    if case['length']:
        pos=len(ids)-3
        while ids[pos]!=200023:
            pos-=1
        pos+=1
        gap=case['length']-len(ids)
        ids=ids[:pos]+(background*((gap+16383)//16384))[:gap]+ids[pos:]
    print('GEN %d temperature=1.0 top_p=0.95 top_k=64 seed=%d %s' %
          (case['cap'],case['seed'],','.join(map(str,ids))))
print('QUIT')
