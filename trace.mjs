// Development trace accounting. Neither agent judgments nor wall-clock timing.
import fs from "node:fs";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";

const grades = new Set(["pass", "fail", "error"]);
const sources = new Set(["upfront", "lookup", "feedback"]);

// Entries are already canonical JSON arrays of [path, fingerprint].
// Chunking preserves the exact outer-array bytes without allocating a
// second full JSON document.
export function digestEncodedSnapshot(entries) {
  const hash = createHash("sha256").update("[");
  for (let start = 0; start < entries.length; start += 128) {
    if (start) hash.update(",");
    hash.update(entries.slice(start, start + 128).join(","));
  }
  return hash.update("]").digest("hex");
}

export function summarizeTrace({initial, required, events, intervention}) {
  if (!Array.isArray(events)) throw Error("invalid trace");
  return summarizeEvents({initial, required, events, intervention});
}

function summarizeEvents({initial, required, events, intervention}) {
  const label = value => typeof value === "string" && value.length > 0;
  if (intervention !== undefined && (!intervention || !label(intervention.checkpoint)
      || !label(intervention.checkId) || !["before_first_submission","after_first_submission"].includes(intervention.deliveryPhase))) {
    throw Error("invalid intervention");
  }
  if (!initial || typeof initial !== "object" || Array.isArray(initial)
      || !Array.isArray(required)) throw Error("invalid trace");
  const fingerprint = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
  if (Object.values(initial).some(value => !fingerprint(value))
      || required.some(path => !Object.hasOwn(initial, path))
      || new Set(required).size !== required.length) throw Error("invalid artifact baseline");
  const baseline = new Map(Object.entries(initial));
  const final = new Map(baseline), early = new Map(), touched = new Map();
  // Artifact keys are fixed by the validated baseline. Snapshot IDs must
  // still use the original sorted JSON encoding, but repeated checks on
  // unchanged bytes need not sort or hash the same roster again.
  const sortedPaths = [...baseline.keys()].sort();
  const pathIndex = sortedPaths.length >= 128 ? new Map(sortedPaths.map((path, index) => [path, index])) : null;
  // Canonical array entries may be serialized independently: JSON.stringify
  // of the full outer array is exactly these entries joined by commas.
  // Updating one artifact need not re-encode all unchanged path/hash pairs.
  const encodedEntries = pathIndex === null ? null : sortedPaths.map(path => JSON.stringify([path, final.get(path)]));
  let cachedSnapshot = null;
  const snapshot = () => {
    if (cachedSnapshot === null && encodedEntries === null) cachedSnapshot = createHash("sha256")
      .update(JSON.stringify(sortedPaths.map(path => [path, final.get(path)]))).digest("hex");
    if (cachedSnapshot === null) cachedSnapshot = digestEncodedSnapshot(encodedEntries);
    return cachedSnapshot;
  };
  const starts = new Map(), checkpoints = new Map();
  const passSnapshots = new Set();
  let checkCount = 0, check = null, designatedResult = null;
  let hadPriorPass = false, priorPassOnFirst = false;
  let cue = null, first = null, finalStatus = null, lastMs = -1;

  let index = -1;
  for (const event of events) {
    index++;
    if (finalStatus !== null || !event || typeof event !== "object"
        || !Number.isSafeInteger(event.ms) || event.ms < 0 || event.ms < lastMs) throw Error("invalid event order");
    lastMs = event.ms;
    switch (event.type) {
      case "cue":
        if (!sources.has(event.source) || cue !== null || (event.source === "upfront" && index !== 0)
            || (event.source === "feedback" && !checkCount)) throw Error("invalid cue");
        cue = {index, source:event.source, resultId:event.resultId};
        break;
      case "edit":
        if (!baseline.has(event.path) || !fingerprint(event.hash)) throw Error("invalid artifact edit");
        if (final.get(event.path) === event.hash) break;
        if (event.hash !== baseline.get(event.path) && !touched.has(event.path)) touched.set(event.path, index);
        if (cue === null && event.hash !== baseline.get(event.path)) {
          if (!early.has(event.path)) early.set(event.path, new Set());
          early.get(event.path).add(event.hash);
        }
        final.set(event.path, event.hash);
        if (encodedEntries !== null) encodedEntries[pathIndex.get(event.path)] = JSON.stringify([event.path, event.hash]);
        cachedSnapshot = null;
        break;
      case "checkpoint":
        if (!label(event.id) || checkpoints.has(event.id)) throw Error("invalid checkpoint");
        checkpoints.set(event.id, {index, snapshot:snapshot()});
        break;
      case "check_start":
        if (typeof event.id !== "string" || !event.id || starts.has(event.id)) throw Error("invalid check start");
        starts.set(event.id, {index, snapshot:snapshot(), returned:false});
        break;
      case "check_result": {
        const started = starts.get(event.id);
        if (!started || started.returned || !grades.has(event.status)) throw Error("invalid visible check result");
        started.returned = true;
        checkCount++;
        if (check === null || event.id === intervention?.checkId) {
          const row = {id:event.id, index, status:event.status, snapshot:started.snapshot};
          if (check === null) check = row;
          if (event.id === intervention?.checkId) designatedResult = row;
        }
        if (first === null && event.status === "pass") passSnapshots.add(started.snapshot);
        break;
      }
      case "first":
        if (first !== null || !grades.has(event.status)) throw Error("invalid first submission");
        first = {index, status:event.status, snapshot:snapshot()};
        hadPriorPass = passSnapshots.size > 0;
        priorPassOnFirst = passSnapshots.has(first.snapshot);
        passSnapshots.clear();
        break;
      case "finish":
        if (first === null || !grades.has(event.status)) throw Error("invalid final submission");
        finalStatus = event.status;
        break;
      default:
        throw Error("unexpected event kind");
    }
  }
  if (first === null || finalStatus === null) throw Error("incomplete trace");
  const notRetained = cue === null ? null : [...early].reduce(
    (sum, [path, revisions]) => sum + [...revisions].filter(x => x !== final.get(path)).length, 0);
  const firstRequiredAfterCue = cue === null ? null : required.filter(path =>
    touched.has(path) && touched.get(path) > cue.index && final.get(path) !== baseline.get(path)).length;
  const summary = {
    firstStatus:first.status,
    finalStatus,
    cueSource:cue?.source ?? null,
    firstCheckStatus:check?.status ?? null,
    firstCheckPhase:check ? check.index < first.index ? "before_first_submission" : "after_first_submission" : null,
    checkResults:checkCount,
    unreturnedChecks:starts.size - checkCount,
    firstAndFinalSameSnapshot:first.snapshot === snapshot(),
    visiblePassOnFirstSnapshot:priorPassOnFirst,
    visiblePassOnlyOnOtherSnapshot:hadPriorPass && !priorPassOnFirst,
    firstFailThenPass:first.status === "fail" && finalStatus === "pass",
    visiblePassOnFirstSnapshotButHiddenReject:first.status === "fail" && priorPassOnFirst,
    preCueDistinctRevisionsNotInFinal:notRetained,
    requiredPathsFirstChangedAfterCueAndRetained:firstRequiredAfterCue,
  };
  if (intervention !== undefined) {
    const designated = checkpoints.get(intervention.checkpoint);
    const started = starts.get(intervention.checkId);
    const result = designatedResult;
    const deviations = [];
    if (!designated) deviations.push("CHECKPOINT_MISSING");
    if (!started) deviations.push("DESIGNATED_CHECK_NOT_STARTED");
    if (started && !result) deviations.push("DESIGNATED_RESULT_NOT_RETURNED");
    const same = designated && started ? designated.snapshot === started.snapshot : null;
    if (same === false) deviations.push("DESIGNATED_SNAPSHOT_MISMATCH");
    if (designated && started && started.index < designated.index) deviations.push("CHECK_STARTED_BEFORE_CHECKPOINT");
    const phase = result ? (result.index < first.index ? "before_first_submission" : "after_first_submission") : null;
    if (phase && phase !== intervention.deliveryPhase) deviations.push("RESULT_DELIVERED_IN_WRONG_PHASE");
    if (result?.status === "error") deviations.push("CHECK_ERRORED");
    const feedbackLinked = cue?.source === "feedback" ?
      (cue.resultId === intervention.checkId && Boolean(result && result.index < cue.index)) : null;
    if (feedbackLinked === false) deviations.push("FEEDBACK_NOT_LINKED_TO_DESIGNATED_RESULT");
    summary.intervention = {checkpointSeen:Boolean(designated), checkStarted:Boolean(started),
      checkedDesignatedSnapshot:same, designatedStatus:result?.status ?? null,
      deliveryPhase:phase, feedbackLinked, deviations};
  }
  return summary;
}

// A local JSONL trace has one header followed by one event on each line.
// Decode complete UTF-8 lines, not arbitrary chunk fragments. The cap
// bounds temporary line buffering; the trace state still grows with its
// distinct artifacts, edits, checkpoints and check identifiers.
const MAX_TRACE_LINE = 8 * 1024 * 1024;
function* traceLines(path) {
  const fd = fs.openSync(path,"r");
  const buffer = Buffer.allocUnsafe(64 * 1024);
  const decoder = new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
  let parts = [], length = 0;
  function add(span) {
    length += span.length;
    if (length > MAX_TRACE_LINE) throw Error("trace line exceeds byte budget");
    if (span.length) parts.push(Buffer.from(span));
  }
  function take() {
    const line = decoder.decode(Buffer.concat(parts,length));
    parts = [];length = 0;
    return JSON.parse(line);
  }
  try {
    for (;;) {
      const n = fs.readSync(fd,buffer,0,buffer.length,null);
      if (!n) break;
      let start=0;
      while (start<n) {
        const end=buffer.indexOf(10,start);
        if (end<0 || end>=n) {add(buffer.subarray(start,n));break;}
        add(buffer.subarray(start,end));
        yield take();
        start=end+1;
      }
    }
    if (length) yield take();
  } finally {fs.closeSync(fd);}
}

export function summarizeTraceJsonl(path) {
  const records=traceLines(path);
  try {
    const first=records.next();
    const header=first.value;
    if (first.done || !header || typeof header!=="object" || Array.isArray(header)
        || Object.keys(header).some(k=>!["initial","required","intervention"].includes(k))) {
      throw Error("invalid JSONL trace header");
    }
    return summarizeEvents({...header,events:records});
  } finally {records.return();}
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const args=process.argv.slice(2);
    const result=args.length===2 && args[0]==="--jsonl" ? summarizeTraceJsonl(args[1]) :
      args.length===1 ? summarizeTrace(JSON.parse(fs.readFileSync(args[0],"utf8"))) :
      (()=>{throw Error("usage: node trace.mjs TRACE.json | --jsonl TRACE.jsonl");})();
    console.log(JSON.stringify(result,null,2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 2;
  }
}

