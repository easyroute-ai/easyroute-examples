import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { once } from 'node:events';
import { after, before, test } from 'node:test';
import { createProvider, draftText, draftStream, MODEL } from './provider.ts';

const KEY = 'local-fixture-only';
let port = 0;
const calls: Array<{path: string; bearer: string|undefined; body: any}> = [];
function completion(model: string, text: string, finish='stop') {
  return {
    id: 'chatcmpl-fixture', object: 'chat.completion', created: 1234567890, model,
    choices: [{index: 0, message: {role:'assistant', content:text}, finish_reason:finish}],
    usage: {prompt_tokens: 10, completion_tokens: 3, total_tokens: 13}
  };
}

const server = createServer(async (req, res) => {
  let raw = '';
  for await (const chunk of req) raw += chunk;
  const body = JSON.parse(raw);
  calls.push({path: req.url ?? '', bearer: req.headers.authorization, body});
  if (req.url !== '/v1/chat/completions' || req.headers.authorization !== 'Bearer '+KEY) {
    res.writeHead(401, {'Content-Type':'application/json'}); return res.end(JSON.stringify({error:{message:'fixture denied'}}));
  }
  const prompt = body.messages.at(-1).content;
  if (prompt === 'redirect') {
    res.writeHead(302, {Location:'https://example.invalid/never-call'}); return res.end();
  }
  if (prompt === 'server-error') {
    res.writeHead(500, {'Content-Type':'application/json'}); return res.end(JSON.stringify({error:{message:'fixture failure'}}));
  }
  const model = prompt === 'mismatch' ? 'other-model' : body.model;
  if (!body.stream) {
    res.writeHead(200, {'Content-Type':'application/json'});
    const response = completion(model, 'Synthetic draft.', prompt === 'truncated' ? 'length' : 'stop');
    if (prompt === 'missing-model') delete (response as {model?:string}).model;
    return res.end(JSON.stringify(response));
  }
  res.writeHead(200, {'Content-Type':'text/event-stream','Cache-Control':'no-cache'});
  const frame = (choices:any[], usage?: any) => ({id:'fixture-stream',object:'chat.completion.chunk',created:1234567890,model,choices,...(usage ? {usage}: {})});
  const send = (x:any) => { if (prompt === 'missing-model') delete x.model; res.write('data: '+JSON.stringify(x)+'\n\n'); };
  send(frame([{index:0,delta:{role:'assistant',content:'Synthetic '},finish_reason:null}]));
  const second = frame([{index:0,delta:{content:'draft.'},finish_reason:null}]);
  if (prompt === 'mixed-stream') second.model = 'other-model';
  send(second);
  send(frame([{index:0,delta:{},finish_reason:prompt === 'truncated' ? 'length' : 'stop'}]));
  send(frame([], {prompt_tokens:10,completion_tokens:3,total_tokens:13}));
  res.end('data: [DONE]\n\n');
});

before(async () => {
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const addr = server.address();
  if (!addr || typeof addr === 'string') throw Error('fixture listen failed');
  port = addr.port;
});
after(async () => { server.close(); await once(server,'close'); });
const p = () => createProvider({apiKey:KEY,fixtureUrl:'http://127.0.0.1:'+port+'/v1'});

test('actual SDK text completion and usage', async () => {
  const result = await draftText(p(), 'synthetic ticket');
  assert.equal(result.text,'Synthetic draft.');
  assert.equal(result.model,MODEL);
  assert.equal(result.usage.inputTokens,10);
  assert.equal(result.usage.outputTokens,3);
  const call=calls.at(-1)!;
  assert.equal(call.path,'/v1/chat/completions');
  assert.equal(call.bearer,'Bearer '+KEY);
  assert.equal(call.body.model,MODEL);
  assert.equal(call.body.max_completion_tokens,200);
  assert.equal(call.body.max_tokens,undefined);
  assert.equal(call.body.easyroute.timeout_ms,90000);
  assert.equal(call.body.messages.at(-1).content,'synthetic ticket');
});
test('actual SDK streaming SSE and usage', async () => {
  const result=await draftStream(p(),'synthetic stream');
  assert.equal(result.text,'Synthetic draft.');
  assert.equal(result.model,MODEL);
  assert.equal(result.usage.inputTokens,10);
  assert.equal(result.usage.outputTokens,3);
  const body=calls.at(-1)!.body;
  assert.equal(body.stream,true);
  assert.equal(body.stream_options.include_usage,true);
  assert.equal(body.max_completion_tokens,200);
});
test('reject changed model ID for text and stream', async () => {
  await assert.rejects(draftText(p(),'mismatch'),/Unexpected response model ID/);
  await assert.rejects(draftStream(p(),'mismatch'),/Unexpected response model ID/);
});
test('reject missing or inconsistent model metadata', async () => {
  await assert.rejects(draftText(p(),'missing-model'),/Unexpected response model ID/);
  await assert.rejects(draftStream(p(),'missing-model'),/Unexpected response model ID/);
  await assert.rejects(draftStream(p(),'mixed-stream'),/Unexpected response model ID/);
});
test('reject incomplete output', async () => {
  await assert.rejects(draftText(p(),'truncated'),/Incomplete/);
  await assert.rejects(draftStream(p(),'truncated'),/Incomplete/);
});
test('no retries for a 500 response', async () => {
  const before=calls.length;
  await assert.rejects(draftText(p(),'server-error'));
  assert.equal(calls.length,before+1);
});
test('does not follow redirects', async () => {
  const before=calls.length;
  await assert.rejects(draftText(p(),'redirect'));
  assert.equal(calls.length,before+1);
});
test('fixture rejects arbitrary host or true secret', () => {
  assert.throws(()=>createProvider({apiKey:KEY,fixtureUrl:'https://example.invalid/v1'}),/Fixture mode/);
  assert.throws(()=>createProvider({apiKey:'not-a-fixture-key',fixtureUrl:'http://127.0.0.1:'+port+'/v1'}),/Fixture mode/);
});
