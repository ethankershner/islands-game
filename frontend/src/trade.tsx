/** The observer's trade dashboard: how much trade is between captains rather than with
 * the Mainland Company, the biggest flows between captains, and who makes and who buys
 * each good. Read from the trade ledger (rules/tradelog.py). */

import { Fragment, useEffect, useState } from "react";
import { type TradeSummary, type TradeWho, api } from "./api";
import { Spark } from "./charts";

const WINDOWS = [25, 50, 120];
const COMPANY = 0;

function Who({ w, onProfile }: { w: { id: number; name: string }; onProfile: (id: number) => void }) {
  if (w.id === COMPANY) return <span className="muted">{w.name}</span>;
  return (
    <button className="link" onClick={() => onProfile(w.id)}>
      {w.name}
    </button>
  );
}

function People({ label, list, onProfile }: { label: string; list: TradeWho[]; onProfile: (id: number) => void }) {
  if (list.length === 0) return null;
  return (
    <div className="small">
      <span className="muted">{label}:</span>{" "}
      {list.map((w, i) => (
        <span key={w.id}>
          {i > 0 && ", "}
          <Who w={w} onProfile={onProfile} /> {w.qty}
        </span>
      ))}
    </div>
  );
}

export function TradeDashboard({ tide, onProfile }: { tide: number; onProfile: (id: number) => void }) {
  const [tides, setTides] = useState(50);
  const [data, setData] = useState<TradeSummary | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  useEffect(() => {
    api.observerTrade(tides).then(setData, () => {});
  }, [tides, tide]);
  if (!data) return <p className="muted">Reading the ledger…</p>;
  const share = data.captain_share;
  return (
    <div className="trade-dash">
      <div className="row wrap">
        <b>Between captains: {share === null ? "–" : `${share}%`}</b>
        <span className="muted small">of all trade value, last</span>
        {WINDOWS.map((t) => (
          <button key={t} className={tides === t ? "on" : ""} onClick={() => setTides(t)}>
            {t}
          </button>
        ))}
        <span className="muted small">Tides</span>
        <Spark values={data.series.map((p) => p.share)} />
      </div>
      <div className="tally" title={`${share ?? 0}% between captains`}>
        <div className="tally-yes" style={{ width: `${share ?? 0}%` }} />
      </div>
      <p className="small">
        Captains traded <b>{data.captains}</b> gold with each other; the Mainland Company sold them{" "}
        <b>{data.company_sold}</b> and bought <b>{data.company_bought}</b>.
      </p>
      <table className="market">
        <thead>
          <tr>
            <th>Good</th>
            <th title="Made by refineries">Made</th>
            <th title="Units traded between captains (average price)">Captains</th>
            <th title="Units the Company sold to captains">Co. sold</th>
            <th title="Units the Company bought from captains">Co. bought</th>
          </tr>
        </thead>
        <tbody>
          {data.goods.map((g) => (
            <Fragment key={g.resource}>
              <tr className="clickable" onClick={() => setOpen(open === g.resource ? null : g.resource)}>
                <td>
                  {open === g.resource ? "▾ " : "▸ "}
                  {g.resource}
                </td>
                <td>{g.made || ""}</td>
                <td>
                  {g.captains || ""}
                  {g.captain_price !== null && <span className="muted small"> @{g.captain_price}</span>}
                </td>
                <td>{g.company_sold || ""}</td>
                <td>{g.company_bought || ""}</td>
              </tr>
              {open === g.resource && (
                <tr>
                  <td colSpan={5}>
                    <People label="Made by" list={g.makers} onProfile={onProfile} />
                    <People label="Bought by" list={g.buyers} onProfile={onProfile} />
                    <People label="Bought from" list={g.sources} onProfile={onProfile} />
                  </td>
                </tr>
              )}
            </Fragment>
          ))}
        </tbody>
      </table>
      <h4>Biggest flows between captains</h4>
      {data.flows.length === 0 ? (
        <p className="muted">No captain has traded with another yet.</p>
      ) : (
        <ul className="list">
          {data.flows.map((f, i) => (
            <li key={i}>
              <span>
                <Who w={{ id: f.seller, name: f.seller_name }} onProfile={onProfile} /> →{" "}
                <Who w={{ id: f.buyer, name: f.buyer_name }} onProfile={onProfile} />
              </span>
              <span className="muted">
                {f.qty} {f.resource} for {f.value} gold
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
