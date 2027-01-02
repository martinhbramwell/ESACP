// icons.js: the pictures of the nodes on the control plane (moved out of main.js, ESACP#783, #219)

// ── SVG icons ─────────────────────────────────────────────────────────────────
// base64-encoded SVGs used as Cytoscape background-image per node type.

export function svgB64(svg) {
  return 'data:image/svg+xml;base64,' + btoa(svg)
}

// Standard dev/spoke VM — small computer monitor
// width/height MUST match the viewBox so Cytoscape's background-fit:contain uses
// the correct aspect ratio. Without them the browser defaults to 300×150 intrinsic.
export const ICON_DEV = svgB64(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 56" width="64" height="56">' +
  '<rect x="4" y="6" width="56" height="38" rx="3" fill="#1a3a5a" stroke="#a0c4ff" stroke-width="2"/>' +
  '<rect x="7" y="9" width="50" height="32" rx="2" fill="#0a1520"/>' +
  '<rect x="22" y="44" width="20" height="5" fill="#2a4a6a"/>' +
  '<rect x="16" y="49" width="32" height="3" rx="1" fill="#2a4a6a"/>' +
  '</svg>'
)

// Master VM — rack server (3 rack units, more imposing)
export const ICON_MASTER = svgB64(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 60" width="64" height="60">' +
  '<rect x="4" y="6"  width="56" height="13" rx="2" fill="#1a3a5a" stroke="#4fc3f7" stroke-width="2"/>' +
  '<rect x="4" y="21" width="56" height="13" rx="2" fill="#1a3a5a" stroke="#4fc3f7" stroke-width="2"/>' +
  '<rect x="4" y="36" width="56" height="13" rx="2" fill="#1a3a5a" stroke="#4fc3f7" stroke-width="2"/>' +
  '<circle cx="14" cy="12" r="3.5" fill="#4fc3f7"/>' +
  '<circle cx="14" cy="27" r="3.5" fill="#4fc3f7"/>' +
  '<circle cx="14" cy="42" r="3.5" fill="#4fc3f7"/>' +
  '<rect x="23" y="9"  width="30" height="7" rx="1" fill="#0a1520"/>' +
  '<rect x="23" y="24" width="30" height="7" rx="1" fill="#0a1520"/>' +
  '<rect x="23" y="39" width="30" height="7" rx="1" fill="#0a1520"/>' +
  '<rect x="18" y="52" width="28" height="6" rx="1" fill="#1a3a5a" stroke="#4fc3f7" stroke-width="1"/>' +
  '</svg>'
)

// Slave VM — stacked disk cylinders (replication storage)
export const ICON_SLAVE = svgB64(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 60" width="64" height="60">' +
  '<ellipse cx="32" cy="13" rx="24" ry="7" fill="#163a2a" stroke="#66bb99" stroke-width="2"/>' +
  '<rect x="8" y="13" width="48" height="11" fill="#163a2a"/>' +
  '<line x1="8" y1="13" x2="8" y2="24" stroke="#66bb99" stroke-width="2"/>' +
  '<line x1="56" y1="13" x2="56" y2="24" stroke="#66bb99" stroke-width="2"/>' +
  '<ellipse cx="32" cy="24" rx="24" ry="7" fill="#0d2a1a" stroke="#66bb99" stroke-width="2"/>' +
  '<rect x="8" y="24" width="48" height="11" fill="#163a2a"/>' +
  '<line x1="8" y1="24" x2="8" y2="35" stroke="#66bb99" stroke-width="2"/>' +
  '<line x1="56" y1="24" x2="56" y2="35" stroke="#66bb99" stroke-width="2"/>' +
  '<ellipse cx="32" cy="35" rx="24" ry="7" fill="#0d2a1a" stroke="#66bb99" stroke-width="2"/>' +
  '<rect x="8" y="35" width="48" height="11" fill="#163a2a"/>' +
  '<line x1="8" y1="35" x2="8" y2="46" stroke="#66bb99" stroke-width="2"/>' +
  '<line x1="56" y1="35" x2="56" y2="46" stroke="#66bb99" stroke-width="2"/>' +
  '<ellipse cx="32" cy="46" rx="24" ry="7" fill="#0d2a1a" stroke="#66bb99" stroke-width="2"/>' +
  '</svg>'
)

// Stockroom template tile — spec sheet icon
export const ICON_TEMPLATE = svgB64(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 50" width="60" height="50">' +
  '<rect x="3" y="3" width="54" height="44" rx="3" fill="#0d1b2e" stroke="#556677" stroke-width="1.5"/>' +
  '<rect x="3" y="3" width="54" height="15" rx="3" fill="#1a2535" stroke="#556677" stroke-width="1.5"/>' +
  '<rect x="3" y="10" width="54" height="8" fill="#1a2535"/>' +
  '<rect x="9" y="24" width="38" height="4" rx="1" fill="#2a3a4a"/>' +
  '<rect x="9" y="32" width="28" height="4" rx="1" fill="#2a3a4a"/>' +
  '<rect x="9" y="40" width="18" height="4" rx="1" fill="#1e2a38"/>' +
  '</svg>'
)

// Container: a box with ribs, inside a server
export const ICON_CONTAINER = svgB64(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 50" width="60" height="50">' +
  '<rect x="5" y="9" width="50" height="32" rx="2" fill="#1a3a5a" stroke="#a0c4ff" stroke-width="2"/>' +
  '<path d="M15 14v22M25 14v22M35 14v22M45 14v22" stroke="#a0c4ff" stroke-width="2"/>' +
  '</svg>'
)
