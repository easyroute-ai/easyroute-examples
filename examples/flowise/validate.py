import json, pathlib,re
P=pathlib.Path(__file__).parent
f=json.loads((P/'EasyRoute-support-triage.Chatflow.json').read_text()); nodes={n['id']:n['data'] for n in f['nodes']}
assert len(nodes)==3 and len(f['edges'])==2
assert {n['name'] for n in nodes.values()}=={'promptTemplate','chatOpenAICustom','llmChain'}
for e in f['edges']:
 s,t=nodes[e['source']],nodes[e['target']];assert e['sourceHandle'] in [a['id'] for a in s['outputAnchors']]; a=next(a for a in t['inputAnchors'] if a['id']==e['targetHandle']); assert t['inputs'][a['name']]=='{{'+e['source']+'.data.instance}}'
m=nodes['chatOpenAICustom_0']; p=nodes['promptTemplate_0']; c=nodes['llmChain_0'];
assert m['inputs']['basepath']=='https://api.easyroute.space/v1' and m['inputs']['modelName']=='deepseek-v4.1-flash'
assert m['version']==4 and m['inputs']['streaming'] is False and m['inputs']['maxTokens']==160
assert not any(k in m or k in m['inputs'] for k in ('credential','openAIApiKey','apiKey'));assert m['inputs']['baseOptions']==''
assert json.loads(p['inputs']['promptValues'])=={'message':'{{question}}'} and re.findall(r'\{([^{}]+)\}', p['inputs']['template'])==['message']; assert c['outputs']['output']=='llmChain'
assert 'ORDER_STATUS' in p['inputs']['template'] and 'Do not pretend' in p['inputs']['template']
print('PASS: 3 nodes, 2 valid edges and instance references, fixed model and HTTPS base URL, explicit limits, prompt binding, no credential or action nodes. Static schema validation only; no Flowise runtime/import or inference call executed.')
