const paths = {
  clock: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M12 6v6h4",
  calendar: "M3 5h18v16H3z M7 3v4m10-4v4M3 10h18",
  sort: "M7 3v18m-4-4 4 4 4-4M17 21V3m-4 4 4-4 4 4",
  checks: "M2 12l5 5L18 6 M10 15l3 3L23 8",

  ticket: "M3 5h18v5a2 2 0 0 0 0 4v5H3v-5a2 2 0 0 0 0-4z M14 5v2m0 4v2m0 4v2",
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  inbox: "M3 12l3-8h12l3 8v7H3z M3 12h5l2 3h4l2-3h5",
  layers: "M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5",
  link: "M10 14l4-4 M8 10l-3 3a4.25 4.25 0 0 0 6 6l3-3 M16 14l3-3a4.25 4.25 0 0 0-6-6l-3 3",
  users: "M13 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 20a7 5 0 0 1 14 0 M17 5a4 4 0 0 1 0 7m1 3q4 1 4 5",
  account: "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M4 21a8 6 0 0 1 16 0",
  sidebar: "M2 4h20v16H2z M9 4v16",
  logout: "M10 3H4v18h6 M10 12h11m-5-5 5 5-5 5",
  globe: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M2 12h20 M12 2q-9 10 0 20 9-10 0-20",
  menu: "M3 6h18M3 12h18M3 18h18",
  down: "M6 9l6 6 6-6", back: "M20 12H4m7-7-7 7 7 7", forward: "M4 12h16m-7-7 7 7-7 7",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6",
  refresh: "M20 10a8 8 0 1 0-1 7 M20 4v6h-6",
  check: "M4 12l5 5L20 6", close: "M5 5l14 14M5 19 19 5", plus: "M4 12h16M12 4v16",
  notice: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 7v6m0 4v.1",
  filter: "M2 8h5m5 0h10M2 16h10m5 0h5 M7 6h5v4H7z M12 14h5v4h-5z",
  clip: "M21 11l-9 9a6 6 0 0 1-8-9l8-8a4 4 0 0 1 6 6l-8 8a2 2 0 0 1-3-3l8-8",
  send: "M2 3l20 9-20 9 3-9zM5 12h17",
  trash: "M3 6h18M9 6V3h6v3m-10 0 1 15h12l1-15m-9 4v7m4-7v7",
  edit: "M4 15 16 3l5 5L9 20l-6 1z M13 6l5 5",
  copy: "M8 8h13v13H8z M4 16H3V3h12v1",
  key: "M14 12a6 6 0 1 0-3-3L2 18v4h4v-3h3v-3z M17 7v.1",
  off: "M12 2v10 M6 5a9 9 0 1 0 12 0",
  trend: "M3 18l7-7 4 4 7-9 M15 6h6v6",
  pie: "M10 3a9 9 0 1 0 11 11H10z M14 2v8h8a9 9 0 0 0-8-8",
};

export function svg(tag, attributes, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

export function icon(name) {
  return svg("svg", { class: "icon icon-" + name, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
    "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": true },
  svg("path", { d: paths[name] }));
}
