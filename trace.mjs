// Development trace accounting. Neither agent judgments nor wall-clock timing.
import fs from "node:fs";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";

const grades = new Set(["pass", "fail", "error"]);
const sources = new Set(["upfront", "lookup", "feedback"]);

export function summarizeTrace({initial, required, events}) {
  if (!initial || typeof initial !== "object" || Array.isArray(initial)
      || !Array.isArray(required) || !Array.isArray(events)) throw Error("invalid trace");
  const fingerprint = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
  if (Object.values(initial).some(value => !fingerprint(value))
      || required.some(path => !Object.hasOwn(initial, path))
      || new Set(required).size !== required.length) throw Error("invalid artifact baseline");
  const baseline = new Map(Object.entries(initial));
  const final = new Map(baseline), early = new Map(), touched = new Map();
  const snapshot = () => createHash("sha256").update(JSON.stringify([...final].sort(
    ([a],[b]) => a < b ? -1 : a > b ? 1 : 0))).digest("hex");
  const starts = new Map(), checkResults = [];
  let cue = null, first = null, finalStatus = null, lastMs = -1;

  for (const [index, event] of events.entries()) {
    if (finalStatus !== null || !event || typeof event !== "object"
        || !Number.isSafeInteger(event.ms) || event.ms < 0 || event.ms < lastMs) throw Error("invalid event order");
    lastMs = event.ms;
    switch (event.type) {
      case "cue":
        if (!sources.has(event.source) || cue !== null || (event.source === "upfront" && index !== 0)
            || (event.source === "feedback" && !checkResults.length)) throw Error("invalid cue");
        cue = {index, source:event.source};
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
        break;
      case "check_start":
        if (typeof event.id !== "string" || !event.id || starts.has(event.id)) throw Error("invalid check start");
        starts.set(event.id, {snapshot:snapshot(), returned:false});
        break;
      case "check_result": {
        const started = starts.get(event.id);
        if (!started || started.returned || !grades.has(event.status)) throw Error("invalid visible check result");
        started.returned = true;
        checkResults.push({index, status:event.status, snapshot:started.snapshot});
        break;
      }
      case "first":
        if (first !== null || !grades.has(event.status)) throw Error("invalid first submission");
        first = {index, status:event.status, snapshot:snapshot()};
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
  const check = checkResults[0];
  const beforeFirst = checkResults.filter(row => row.index < first.index && row.status === "pass");
  return {
    firstStatus:first.status,
    finalStatus,
    cueSource:cue?.source ?? null,
    firstCheckStatus:check?.status ?? null,
    firstCheckPhase:check ? check.index < first.index ? "before_first_submission" : "after_first_submission" : null,
    checkResults:checkResults.length,
    unreturnedChecks:starts.size - checkResults.length,
    firstAndFinalSameSnapshot:first.snapshot === snapshot(),
    visiblePassOnFirstSnapshot:beforeFirst.some(row => row.snapshot === first.snapshot),
    visiblePassOnlyOnOtherSnapshot:beforeFirst.length > 0 && beforeFirst.every(row => row.snapshot !== first.snapshot),
    firstFailThenPass:first.status === "fail" && finalStatus === "pass",
    visiblePassOnFirstSnapshotButHiddenReject:first.status === "fail" && beforeFirst.some(row => row.snapshot === first.snapshot),
    preCueDistinctRevisionsNotInFinal:notRetained,
    requiredPathsFirstChangedAfterCueAndRetained:firstRequiredAfterCue,
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    if (process.argv.length !== 3) throw Error("usage: node trace.mjs TRACE.json");
    console.log(JSON.stringify(summarizeTrace(JSON.parse(fs.readFileSync(process.argv[2], "utf8"))), null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 2;
  }
}

