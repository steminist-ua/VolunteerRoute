import type { CSSProperties } from "react";
const paths: Record<string,string> = {
  route:"M6 18h.01M18 6h.01M6 15a3 3 0 1 0 0 6 3 3 0 0 0 0-6Zm12-12a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM9 18h6a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h6",
  map:"m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3V6Zm6-3v15m6-12v15",
  bookmark:"M6 4h12v17l-6-4-6 4V4Z", clock:"M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Zm0-15v5l3 2",
  layers:"m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5", chart:"M4 4v16h16M9 15v-3m5 3V8m5 7V5",
  info:"M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Zm0-11v6m0-10h.01",
  sun:"M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5m-7 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z",
  moon:"M21 13a9 9 0 1 1-10-10 7 7 0 0 0 10 10Z", chevron:"m9 18 6-6-6-6",
  down:"m6 9 6 6 6-6", plus:"M12 5v14M5 12h14", minus:"M5 12h14", x:"m6 6 12 12M6 18 18 6",
  grip:"M9 5h.01M15 5h.01M9 12h.01M15 12h.01M9 19h.01M15 19h.01",
  pin:"M20 10c0 5-8 11-8 11s-8-6-8-11a8 8 0 1 1 16 0Zm-5 0a3 3 0 1 0-6 0 3 3 0 0 0 6 0Z",
  target:"M12 2v4m0 12v4M2 12h4m12 0h4m-3 0a7 7 0 1 0-14 0 7 7 0 0 0 14 0Zm-5 0a2 2 0 1 0-4 0 2 2 0 0 0 4 0Z",
  arrow:"M4 12h15m-6-6 6 6-6 6", spark:"m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5L12 2Z",
  download:"M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5", check:"m5 12 4 4L19 6",
  sliders:"M5 4v5m0 4v7m7-16v9m0 4v3m7-16v2m0 4v10M3 9h4m3 8h4m3-11h4",
  car:"M5 17h14m-14 0v3m14-3v3M3 13l2-6h14l2 6v4H3v-4Zm0 0h18M7 15h.01m10 0h.01",
  signal:"M9 3h6a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm3 15v3m0-14h.01m0 4h.01m0 4h.01",
  road:"m2 20 5-16m15 16-5-16m-5 2v3m0 3v3m0 3v2",
  logout:"M10 4H4v16h6m-1-8h12m-5-5 5 5-5 5", menu:"M4 6h16M4 12h16M4 18h16",
  user:"M20 21v-3a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v3M12 10a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z",
  external:"M14 3h7v7m0-7-9 9m8 1v7H4V4h7", search:"m20 20-4-4m2-5a7 7 0 1 1-14 0 7 7 0 0 1 14 0Z",
  shield:"m12 22 7-5a4 4 0 0 0 2-3V5l-9-3-9 3v9a4 4 0 0 0 2 3l7 5Z",
};
export function Icon({name,size=20,style}: {name:string;size?:number;style?:CSSProperties}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={style}><path d={paths[name] ?? paths.info}/></svg>;
}
