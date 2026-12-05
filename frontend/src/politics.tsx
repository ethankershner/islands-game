/** Politics: who sits in each faction, how it decides, and the record of what they did
 * (votes with every member's ballot, decrees, calls to war, joins and expulsions). */

import { Fragment, useEffect, useState } from "react";
import { type Ballot, type FactionRoster, type PoliticalAct, type PoliticsView, api } from "./api";

type Kind = "vote" | "decree" | "urge" | "member" | "treasury";
const KINDS: [Kind, string][] = [
  ["vote", "Votes"],
  ["decree", "Decrees"],
  ["urge", "Calls to war"],
  ["member", "Members"],
  ["treasury", "Treasury grants"],
];

/** Which filter an entry falls under: grants from the treasury are routine, so apart. */
const kindOf = (a: PoliticalAct): Kind =>
  a.kind === "faction_transfer" ? "treasury" : a.type === "answer" ? "urge" : a.type;
const MARK: Record<Ballot["vote"], string> = { yes: "✔", no: "✖", abstain: "–", silent: "·" };
const ORDER: Ballot["vote"][] = ["yes", "no", "abstain", "silent"];

function Who({ id, name, onProfile }: { id: number; name: string; onProfile: (id: number) => void }) {
  return (
    <button className="link" onClick={() => onProfile(id)}>
      {name}
    </button>
  );
}

function Said({ say }: { say?: string | null }) {
  return say ? <q className="said">{say}</q> : null;
}

/** A tally: yes against no, with the share needed marked. */
function Tally({ yes, no, need }: { yes: number; no: number; need?: number | null }) {
  const cast = yes + no;
  const pct = cast ? (100 * yes) / cast : 0;
  return (
    <div className="tally" title={`${Math.round(pct)}% yes of votes cast${need ? `; ${need}% needed` : ""}`}>
      <div className="tally-yes" style={{ width: `${pct}%` }} />
      {need ? <div className="tally-need" style={{ left: `${need}%` }} /> : null}
    </div>
  );
}

function Ballots({ ballots, onProfile }: { ballots: Ballot[]; onProfile: (id: number) => void }) {
  const sorted = [...ballots].sort((a, b) => ORDER.indexOf(a.vote) - ORDER.indexOf(b.vote));
  return (
    <ul className="ballots">
      {sorted.map((b) => (
        <li key={b.id} className={`ballot ballot-${b.vote}`}>
          <span className="mark" aria-label={b.vote}>
            {MARK[b.vote]}
          </span>{" "}
          <Who id={b.id} name={b.name} onProfile={onProfile} />
          {b.vote === "abstain" && <span className="muted small"> abstained</span>}
          {b.vote === "silent" && <span className="muted small"> did not vote</span>}
          {b.say && (
            <>
              {" "}
              <Said say={b.say} />
            </>
          )}
        </li>
      ))}
    </ul>
  );
}

function count(ballots: Ballot[], v: Ballot["vote"]) {
  return ballots.filter((b) => b.vote === v).length;
}

/** One entry of the record. */
export function Act({ a, onProfile, open }: { a: PoliticalAct; onProfile: (id: number) => void; open?: boolean }) {
  const by = <Who id={a.by} name={a.by_name} onProfile={onProfile} />;
  if (a.type === "vote") {
    const ballots = a.ballots ?? [];
    const yes = count(ballots, "yes");
    const no = count(ballots, "no");
    const pending = a.passed === null || a.passed === undefined;
    return (
      <div className="act act-vote">
        <div>
          <span className="muted small">T{a.tide}</span> <b>{a.faction}</b> {pending ? "is voting on" : "voted on"}:{" "}
          <b>{a.text}</b>{" "}
          {pending ? (
            <span className="tag">closes T{a.closes}</span>
          ) : (
            <span className={`tag ${a.passed ? "tag-passed" : "tag-war"}`}>{a.passed ? "passed" : "failed"}</span>
          )}
        </div>
        <div className="small">
          Proposed by {by} on Tide {a.opened}. {yes} yes · {no} no · {count(ballots, "abstain")} abstained ·{" "}
          {count(ballots, "silent")} silent
          {a.need ? ` (needs ${a.need}% of votes cast)` : ""}
        </div>
        <Tally yes={yes} no={no} need={a.need} />
        <details open={open}>
          <summary className="small">How each member voted</summary>
          <Ballots ballots={ballots} onProfile={onProfile} />
        </details>
      </div>
    );
  }
  if (a.type === "urge" || a.type === "answer") {
    const to = a.to !== undefined && a.to_name ? <Who id={a.to} name={a.to_name} onProfile={onProfile} /> : null;
    return (
      <div className={`act act-${a.type}`}>
        <span className="muted small">T{a.tide}</span> {by}{" "}
        {a.type === "urge" ? (
          <>
            urged {to} ({a.faction}) to war: <Said say={a.say} />
          </>
        ) : (
          <>
            {a.yes ? "agreed to" : "refused"} {to}&rsquo;s call to war: <Said say={a.say} />
          </>
        )}
        <div className="muted small">{a.text}</div>
      </div>
    );
  }
  if (a.type === "decree") {
    return (
      <div className={`act act-decree${a.kind === "declare_war" ? " act-war" : ""}`}>
        <span className="muted small">T{a.tide}</span> {by}{" "}
        <span className="muted small">{a.faction ? `for ${a.faction}` : "(independent)"}</span>: <b>{a.text}</b>
      </div>
    );
  }
  return (
    <div className="act act-member">
      <span className="muted small">T{a.tide}</span> {by} {a.text}
    </div>
  );
}

function HowItDecides({ f }: { f: FactionRoster }) {
  const monarch = f.members.find((m) => m.leader);
  if (f.type === "kingdom")
    return (
      <p className="small">
        A Kingdom: the Monarch{monarch ? `, ${monarch.name},` : ""} decides alone (war, peace, treaties, taxes,
        expulsions). Members can only urge; a warlike vassal urges the Monarch to war, who agrees if the Kingdom's
        fleet is strong enough.
      </p>
    );
  return (
    <p className="small">
      A Commonwealth: any member proposes, and the vote stays open 2 Tides. Votes cast decide: more than half to pass,
      60% for war or breaking a treaty. Abstaining and staying silent count neither way. Warlike members vote for war;
      peaceful ones vote against a war on friends, back a sure win, and otherwise abstain.
    </p>
  );
}

function Temper({ value }: { value: number | null }) {
  if (value === null) return null;
  const word = value >= 80 ? "fierce" : value >= 60 ? "hawkish" : value >= 30 ? "middling" : "dovish";
  return (
    <span className="temper" title={`aggression ${value}%`}>
      <span className="temper-bar">
        <span style={{ width: `${value}%` }} />
      </span>{" "}
      <span className="muted small">{word}</span>
    </span>
  );
}

function FactionCard({ f, onProfile }: { f: FactionRoster; onProfile: (id: number) => void }) {
  const [open, setOpen] = useState<number | null>(null);
  return (
    <div className="card">
      <h3>
        {f.type === "kingdom" ? "♛" : "⚖"} {f.name}{" "}
        <span className="muted small">
          {f.type} · founded T{f.founded} · tax {f.tax}% · treasury {f.treasury}
          {f.state !== "active" ? ` · ${f.state}` : ""}
        </span>
      </h3>
      {f.enemies.length > 0 && (
        <p className="small">
          <span className="tag tag-war">at war</span> with {f.enemies.map((e) => e.name).join(", ")}
        </p>
      )}
      <HowItDecides f={f} />
      <table className="market members">
        <thead>
          <tr>
            <th>Member</th>
            <th>Kind</th>
            <th>Temper</th>
            <th>Isl.</th>
          </tr>
        </thead>
        <tbody>
          {f.members.map((m) => (
            <Fragment key={m.id}>
              <tr>
                <td>
                  {m.leader && <span title="Monarch">♛ </span>}
                  <Who id={m.id} name={m.name} onProfile={onProfile} />
                </td>
                <td className="small">{m.npc ? m.archetype : "human"}</td>
                <td>
                  <Temper value={m.aggression} />
                </td>
                <td>
                  {m.islands}
                  {m.thinking.length > 0 && (
                    <button
                      className="link small"
                      aria-expanded={open === m.id}
                      onClick={() => setOpen(open === m.id ? null : m.id)}
                      title="What this captain did last Tide, and why"
                    >
                      {open === m.id ? " ▾" : " ▸"}
                    </button>
                  )}
                </td>
              </tr>
              {open === m.id && (
                <tr>
                  <td colSpan={4}>
                    <ul className="thinking small">
                      {m.thinking.map((t, i) => (
                        <li key={i}>{t}</li>
                      ))}
                    </ul>
                  </td>
                </tr>
              )}
            </Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The whole Politics view. Without pid: the observer's view of every faction. */
export function PoliticsPanel({ pid, tide, onProfile }: { pid?: number; tide: number; onProfile: (id: number) => void }) {
  const [data, setData] = useState<PoliticsView | null>(null);
  const [error, setError] = useState("");
  const [fac, setFac] = useState<number | "all">("all");
  const [kinds, setKinds] = useState<Set<Kind>>(new Set(["vote", "decree", "urge", "member"]));
  useEffect(() => {
    api.politics(pid).then(
      (d) => {
        setData(d);
        setError("");
      },
      (e) => setError(String(e)),
    );
  }, [pid, tide]);
  if (!data) return <p className="muted">{error || "Reading the council minutes…"}</p>;
  const shown = (a: PoliticalAct) => (fac === "all" || a.party === fac) && kinds.has(kindOf(a));
  const record = data.record.filter(shown);
  const open = data.open.filter((a) => fac === "all" || a.party === fac);
  const facs = fac === "all" ? (pid === undefined ? [] : data.factions) : data.factions.filter((f) => f.id === fac);
  return (
    <div className="politics">
      <h2>Politics</h2>
      {pid !== undefined && data.factions.length === 0 && (
        <p className="muted">
          You belong to no faction. You see the world&rsquo;s public acts: declarations, treaties, taxes, who joins and
          leaves. A faction&rsquo;s votes are its own business.
        </p>
      )}
      {pid === undefined && (
        <div className="row wrap" role="tablist" aria-label="Faction">
          <button className={fac === "all" ? "on" : ""} aria-selected={fac === "all"} onClick={() => setFac("all")}>
            All
          </button>
          {data.factions.map((f) => (
            <button key={f.id} className={fac === f.id ? "on" : ""} aria-selected={fac === f.id} onClick={() => setFac(f.id)}>
              {f.type === "kingdom" ? "♛" : "⚖"} {f.name} ({f.members.length})
            </button>
          ))}
        </div>
      )}
      {facs.map((f) => (
        <FactionCard key={f.id} f={f} onProfile={onProfile} />
      ))}
      {open.length > 0 && (
        <>
          <h4>On the table</h4>
          {open.map((a) => (
            <Act key={`o${a.proposal}`} a={a} onProfile={onProfile} open />
          ))}
        </>
      )}
      <h4>The record</h4>
      <div className="row wrap filters">
        {KINDS.map(([k, label]) => (
          <label key={k} className="small">
            <input
              type="checkbox"
              checked={kinds.has(k)}
              onChange={() => {
                const next = new Set(kinds);
                if (next.has(k)) next.delete(k);
                else next.add(k);
                setKinds(next);
              }}
            />{" "}
            {label}
          </label>
        ))}
      </div>
      {record.length === 0 ? (
        <p className="muted">Nothing on the record yet.</p>
      ) : (
        <div className="acts">
          {record.slice(0, 120).map((a, i) => (
            <Act key={`${a.tide}-${a.type}-${a.proposal ?? i}-${i}`} a={a} onProfile={onProfile} />
          ))}
        </div>
      )}
    </div>
  );
}
