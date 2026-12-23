import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const source = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const config = path.resolve(process.argv[2]);
const manifest = path.join(config, '.agentic-workflow-managed.json');
const allowed = /^(?:skills\/[a-z0-9-]+|agents\/[a-z0-9-]+\.md|rules\/pr-progress\.md)$/;
const exists = p => { try { return fs.lstatSync(p); } catch (e) { if (e.code === 'ENOENT') return null; throw e; } };
function safeDir(p) {
  const parent = path.dirname(p);
  if (parent !== p) safeDir(parent);
  const st = exists(p);
  if (st && (!st.isDirectory() || st.isSymbolicLink())) throw Error(`Unsafe symlink or non-directory: ${p}`);
}
function digest(p) {
  const hash = crypto.createHash('sha256');
  function walk(at, rel) {
    const stat = fs.lstatSync(at);
    if (stat.isSymbolicLink()) throw Error(`Unsafe symlink: ${at}`);
    if (stat.isDirectory()) {
      hash.update(JSON.stringify(['dir', rel]));
      for (const name of fs.readdirSync(at).sort()) walk(path.join(at, name), rel ? `${rel}/${name}` : name);
    } else if (stat.isFile()) {
      hash.update(JSON.stringify(['file', rel, stat.size])); hash.update(fs.readFileSync(at));
    } else throw Error(`Unsafe non-regular source or destination: ${at}`);
  }
  walk(p, ''); return hash.digest('hex');
}
function installLocked() {
  safeDir(config);
  for (const dir of ['skills', 'agents', 'rules']) safeDir(path.join(config, dir));
  const previousStat = exists(manifest);
  if (previousStat && (!previousStat.isFile() || previousStat.isSymbolicLink())) throw Error('Unsafe symlink or non-file manifest');
  const priorFingerprint = previousStat ? digest(manifest) : null;
  const prior = previousStat ? JSON.parse(fs.readFileSync(manifest, 'utf8')) : { version: 1, entries: {} };
  if (prior.version !== 1 || !prior.entries || Array.isArray(prior.entries) || typeof prior.entries !== 'object') throw Error('Invalid installer ownership manifest');
  for (const [rel, value] of Object.entries(prior.entries)) if (!allowed.test(rel) || !/^[a-f0-9]{64}$/.test(value)) throw Error('Invalid ownership entry');
  const inventory = new Map();
  const include = (rel, src) => {
    if (!allowed.test(rel) || inventory.has(rel)) throw Error(`Unexpected or duplicate installer entry: ${rel}`);
    safeDir(path.dirname(src)); inventory.set(rel, { src, hash: digest(src) });
  };
  const readDirs = dir => { safeDir(dir); return exists(dir) ? fs.readdirSync(dir).sort() : []; };
  const skills = dir => { for (const name of readDirs(dir)) { const src = path.join(dir, name); const st = exists(src); if (!st.isDirectory() || st.isSymbolicLink()) throw Error(`Unsafe skill folder: ${src}`); if (!exists(path.join(src, 'SKILL.md'))?.isFile()) throw Error(`Missing SKILL.md: ${src}`); include(`skills/${name}`, src); } };
  for (const name of readDirs(path.join(source, 'plugins'))) {
    const plugin = path.join(source, 'plugins', name); safeDir(plugin);
    skills(path.join(plugin, 'skills'));
    const agents = path.join(plugin, 'agents');
    for (const agent of readDirs(agents)) if (agent.endsWith('.md')) include(`agents/${agent}`, path.join(agents, agent));
  }
  skills(path.join(source, 'user', 'skills'));
  const rule = path.join(source, 'user', 'rules', 'pr-progress.md');
  if (exists(rule)) include('rules/pr-progress.md', rule);
  if (!inventory.size) throw Error('No reviewed local skills or agents or rules found');
  const retirementFile = path.join(source, 'project', 'retired.json');
  safeDir(path.dirname(retirementFile));
  const retiredStat = exists(retirementFile);
  if (retiredStat && (!retiredStat.isFile() || retiredStat.isSymbolicLink())) throw Error('Unsafe retirement manifest');
  const retired = retiredStat ? JSON.parse(fs.readFileSync(retirementFile, 'utf8')).userFiles ?? [] : [];
  if (!Array.isArray(retired) || retired.some(rel => !allowed.test(rel) || inventory.has(rel))) throw Error('Invalid explicit user file retirements');
  for (const rel of Object.keys(prior.entries)) if (!inventory.has(rel) && !retired.includes(rel)) throw Error(`Incomplete source or undeclared retirement: ${rel}`);
  const touched = [];
  for (const rel of new Set([...inventory.keys(), ...Object.keys(prior.entries)])) {
    const dest = path.join(config, rel), wanted = inventory.get(rel), st = exists(dest);
    const current = st ? digest(dest) : null;
    if (st) {
      if (current === wanted?.hash) continue;
      if (current !== prior.entries[rel]) throw Error(`Destination exists and is not managed or was modified: ${rel}`);
    }
    if (st || wanted) touched.push({ rel, dest, wanted, had: !!st, current });
  }
  fs.mkdirSync(config, { recursive: true });
  for (const dir of ['skills', 'agents', 'rules']) fs.mkdirSync(path.join(config, dir), { recursive: true });
  const stage = fs.mkdtempSync(path.join(config, '.agentic-workflow-stage-'));
  const changed = [];
  let preserveStage = false;
  try {
    for (let i=0; i<touched.length; i++) {
      const item=touched[i]; item.backup=path.join(stage, `old-${i}`); item.next=path.join(stage, `new-${i}`);
      if (item.wanted) { fs.cpSync(item.wanted.src,item.next,{recursive:true,errorOnExist:true,force:false}); if (digest(item.next)!==item.wanted.hash) throw Error('Staged copy mismatch'); }
    }
    const next = path.join(stage,'manifest');
    fs.writeFileSync(next,JSON.stringify({version:1,entries:Object.fromEntries([...inventory].map(([rel,v])=>[rel,v.hash]))},null,2)+'\n',{mode:0o600});
    for (const item of touched) {
      safeDir(path.dirname(item.dest));
      const now = exists(item.dest) ? digest(item.dest) : null;
      if (now !== item.current) throw Error(`Destination changed since preflight: ${item.rel}`);
      if (item.had) fs.renameSync(item.dest,item.backup);
      changed.push(item);
      if (item.wanted) fs.renameSync(item.next,item.dest);
    }
    const manifestNow = exists(manifest);
    if ((manifestNow ? digest(manifest) : null) !== priorFingerprint) throw Error('Ownership manifest changed during installation');
    fs.renameSync(next,manifest);
  } catch (e) {
    try {
      for (const item of changed.reverse()) { if (exists(item.dest)) fs.rmSync(item.dest,{recursive:true,force:true}); if (item.had) fs.renameSync(item.backup,item.dest); }
    } catch (rollback) { preserveStage = true; throw Error(`Install and rollback failed; recovery copies retained: ${stage}: ${rollback.message}`); }
    throw e;
  } finally { if (!preserveStage) fs.rmSync(stage,{recursive:true,force:true}); }
  console.log(`Installed ${inventory.size} locally reviewed skill, agent and rule entries.`);
}
function install() {
  safeDir(config);
  fs.mkdirSync(config, {recursive:true});
  const lock = path.join(config, '.agentic-workflow-install.lock');
  const fd = fs.openSync(lock, 'wx', 0o600);
  try { installLocked(); } finally { fs.closeSync(fd); fs.unlinkSync(lock); }
}
try { install(); } catch (error) { console.error(`Local installation refused: ${error.message}`); process.exitCode=1; }
