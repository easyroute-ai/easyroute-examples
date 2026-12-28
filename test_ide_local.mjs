/** Run in a directory containing the official npm packages listed in IDE.md. */
import assert from 'node:assert/strict';
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { parseConfigYaml } from '@continuedev/config-yaml';
import { constructLlmApi } from '@continuedev/openai-adapters';
import { Llms } from '@cline/core';
import plugin, { makeCollection, PROVIDER_ID, BASE_URL, DEFAULT_MODEL } from './cline-easyroute-provider.ts';

const TEST_KEY = 'mock-only';
const EXPECTED = 'Hello from the local mock.';
const calls = [];
const server = http.createServer(async (req, res) => {
  const parts = [];
  for await (const part of req) parts.push(part);
  const body = JSON.parse(Buffer.concat(parts).toString());
  calls.push({ path: req.url, auth: req.headers.authorization, body });
  if (req.url !== '/v1/chat/completions' || req.headers.authorization !== `Bearer ${TEST_KEY}`) {
    res.writeHead(401, {'Content-Type':'application/json'});res.end('{"error":{"message":"wrong mock request"}}');return;
  }
  const chunk = (delta, finish = null) => ({ id:'mock',object:'chat.completion.chunk',created:1,model:body.model,choices:[{index:0,delta,finish_reason:finish}] });
  res.writeHead(200, {'Content-Type':'text/event-stream','Cache-Control':'no-cache'});
  for (const event of [chunk({role:'assistant',content:''}),chunk({content:EXPECTED}),chunk({},'stop'),{...chunk({}),choices:[],usage:{prompt_tokens:7,completion_tokens:5,total_tokens:12}}]) res.write(`data: ${JSON.stringify(event)}\n\n`);
  res.end('data: [DONE]\n\n');
});
await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
const local = `http://127.0.0.1:${server.address().port}/v1`;
const message = { role:'user',content:'Synthetic hello only.' };
try {
  const config = parseConfigYaml(await readFile(new URL('./continue.easyroute.yaml',import.meta.url),'utf8'));
  assert.equal(config.models.length,2);
  for (const m of config.models) {
    assert.equal(m.provider,'openai'); assert.equal(m.apiBase,BASE_URL);
    assert.equal(m.apiKey,'${{ secrets.EASYROUTE_API_KEY }}');
    assert.deepEqual(m.roles,['chat']); assert.equal(m.defaultCompletionOptions.maxTokens,2048);
  }
  assert.deepEqual(config.models.map(m=>m.model),[DEFAULT_MODEL,'claude-sonnet-5-6']);
  const cfg=JSON.parse(await readFile(new URL('./cline.easyroute.example.json',import.meta.url),'utf8'));
  assert.equal(cfg.baseUrl,BASE_URL);assert.deepEqual(cfg.modelIds,config.models.map(m=>m.model));
  console.log('PASS Continue official YAML schema and matching Cline settings reference');

  for (const m of config.models) {
    const adapter=constructLlmApi({provider:m.provider,apiBase:local,apiKey:TEST_KEY});
    let text='';
    for await (const chunk of adapter.chatCompletionStream({model:m.model,messages:[message],max_tokens:128,stream:true},new AbortController().signal)) text+=chunk.choices?.[0]?.delta?.content??'';
    assert.equal(text,EXPECTED);
    const wire=calls.at(-1);assert.equal(wire.path,'/v1/chat/completions');assert.equal(wire.auth,`Bearer ${TEST_KEY}`);assert.equal(wire.body.model,m.model);assert.equal(wire.body.stream,true);
  }
  console.log('PASS Continue released OpenAI-compatible streaming adapter, both models');

  let descriptor;
  plugin.setup({registerProvider:d=>{descriptor=d}},{});
  assert.equal(descriptor.name,PROVIDER_ID);assert.equal(descriptor.metadata.apiKeyEnv,'EASYROUTE_API_KEY');
  const registered = await Llms.getProvider(PROVIDER_ID);assert.equal(registered.baseUrl,BASE_URL);
  assert.equal(registered.client,'openai-compatible');assert.equal(registered.protocol,'openai-chat');
  const models=await Llms.getModelsForProvider(PROVIDER_ID);assert.deepEqual(Object.keys(models).sort(),Object.keys(makeCollection().models).sort());
  console.log('PASS Cline released SDK provider registration and advertised catalog');
  const safeFetch = (input, init) => { const url=typeof input==='string'?input:input instanceof URL?input.href:input.url; if(!url.startsWith(`${local}/`))throw Error('Unexpected non-local URL in Cline mock validation'); return fetch(input,init); };
  const providerConfig={providerId:PROVIDER_ID,baseUrl:local,apiKey:TEST_KEY,fetch:safeFetch};
  const registration=await Llms.resolveGatewayProviderRegistration(providerConfig);assert(registration, "Named plugin provider registration did not resolve");
  const gateway = new Llms.DefaultGateway({builtins:false,providers:[registration],providerConfigs:[providerConfig],fetch:safeFetch});
  for(const modelId of config.models.map(m=>m.model)) {
    let text='';
    const stream=await gateway.stream({providerId:PROVIDER_ID,modelId,messages:[{id:'m1',role:'user',createdAt:1,content:[{type:'text',text:message.content}]}],maxTokens:128,signal:new AbortController().signal});
    for await(const e of stream){ if(e.type==='text-delta')text+=e.text; if(e.type==='finish'&&e.error)throw Error(e.error); }
    assert.equal(text,EXPECTED);
    const wire=calls.at(-1);assert.equal(wire.path,'/v1/chat/completions');assert.equal(wire.auth,`Bearer ${TEST_KEY}`);assert.equal(wire.body.model,modelId);assert.equal(wire.body.stream,true);
  }
  console.log('PASS Cline released gateway streaming, both models');
  assert.equal(calls.length,4);console.log('PASS 4 mock requests, correct auth/model/path; no live inference.');
} catch (error) { console.error("FAIL", error?.message ?? String(error)); process.exitCode=1; } finally { Llms.unregisterProvider(PROVIDER_ID); await new Promise(resolve=>server.close(resolve)); }
