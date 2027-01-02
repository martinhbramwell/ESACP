// view_only.js: the rented servers, their containers and the planned sandboxes, shown but never acted on (ESACP#783)
// Every row with view_only comes from GET /api/hosts; names and addresses are in the tenant's private repo.

import { ICON_DEV, ICON_MASTER, ICON_SLAVE, ICON_TEMPLATE, ICON_CONTAINER } from './icons.js'

const STATES = {
  'up':          { label: '',             says: 'up',                             colour: '#4caf50' },
  'down':        { label: '[down]',       says: 'DOWN',                           colour: '#f44336' },
  'unknown':     { label: '[no reading]', says: 'unknown: there is no reading',   colour: '#f0a020' },
  'not-watched': { label: '',             says: 'not watched by the monitor',     colour: '#556677' },
  'planned':     { label: '',             says: 'planned, does not exist yet',    colour: '#778899' },
}

const HOME_OF_ZONE = { console: 'zone-console', development: 'zone-dev', staging: 'zone-staging', production: 'zone-production' }

const labelOf = h => [h.name, h.line, STATES[h.state].label].filter(Boolean).join('\n')

function nodeData(h) {
  const label = labelOf(h)
  return { id: h.id, label, name: h.name, line: h.line, kind: h.kind ?? 'server', rented_role: h.vm_role, state: h.state,
           address: h.address, about: h.about, home: { x: h.x, y: h.y }, zone_id: HOME_OF_ZONE[h.zone],
           view_only: true, provisioned: true }   // provisioned: keeps the lab's "unprovisioned" look away
}

function nodeElement(h) {
  return { group: 'nodes', data: nodeData(h), position: { x: h.x, y: h.y }, classes: 'view-only' }
}

function edgeElements(h) {
  return h.links.map(link => ({
    group: 'edges', classes: 'view-only',
    data: { id: `${h.id}--${link.to}`, source: h.id, target: link.to, label: link.label, planned: h.state === 'planned' ? 'yes' : 'no',
            view_only: true },
  }))
}

export function viewOnlyElements(rows) {
  return { nodes: rows.map(nodeElement), edges: rows.flatMap(edgeElements) }
}

// Called for every row at every poll: a new server appears, a known one gets its new state and text.
export function updateViewOnlyNode(cy, h) {
  const node = cy.getElementById(h.id)
  if (node.empty()) cy.add(nodeElement(h))
  else node.data(nodeData(h))
  edgeElements(h)
    .filter(e => cy.getElementById(e.data.id).empty() && cy.getElementById(e.data.target).nonempty())
    .forEach(e => cy.add(e))
}

// Without news an old "up" must not stay on the page.
export function forgetStates(cy) {
  cy.nodes('.view-only').filter(n => ['up', 'down'].includes(n.data('state'))).forEach(n => {
    n.data('state', 'unknown')
    n.data('label', labelOf(n.data()))
  })
}

// The line above the picture: what is wrong, or that this page only shows.
export function showPageState({ view_only, problem }) {
  if (view_only !== undefined) document.body.classList.toggle('view-only', view_only)
  const line = document.getElementById('page-state')
  line.textContent = problem ? `Attention: ${problem}`
    : view_only ? 'This page only shows. The lab is paused, so nothing can be made, changed or removed here.' : ''
  line.classList.toggle('hidden', !line.textContent)
  line.classList.toggle('problem', Boolean(problem))
}

function add(parent, tag, text, className) {
  const el = document.createElement(tag)
  el.textContent = text
  if (className) el.className = className
  parent.appendChild(el)
  return el
}

// Text goes in as text, never as HTML.
export function renderViewOnly(panel, data) {
  panel.replaceChildren()
  if (data.source) { add(panel, 'p', data.label, 'hint'); return }   // an arrow
  const table = add(panel, 'div', '', 'spec-table')
  for (const [label, value] of [['Name', data.name], ['Where', data.line], ['State', STATES[data.state].says]]) {
    if (!value) continue
    add(table, 'span', label, 'spec-label')
    add(table, 'span', value, 'spec-value')
  }
  if (data.address) {
    const link = add(add(panel, 'div', '', 'spec-url-row'), 'a', data.address, 'spec-url')
    Object.assign(link, { href: data.address, target: '_blank', rel: 'noopener' })
  }
  data.about.forEach(sentence => add(panel, 'p', sentence, 'hint'))
}

const look = (selector, style) => ({ selector: `node.view-only${selector}`, style })

export const VIEW_ONLY_STYLE = [
  look('', { 'background-image': ICON_DEV, 'background-fit': 'contain', 'width': 80, 'height': 70, 'border-width': 2, 'border-style': 'solid' }),
  look('[rented_role = "master"]', { 'background-image': ICON_MASTER }),
  look('[rented_role = "slave"]', { 'background-image': ICON_SLAVE }),
  look('[kind = "container"]', { 'background-image': ICON_CONTAINER, 'width': 50, 'height': 42, 'font-size': '9px' }),
  look('[kind = "template"]', { 'background-image': ICON_TEMPLATE, 'width': 62, 'height': 52 }),
  ...Object.entries(STATES).map(([state, { colour }]) => look(`[state = "${state}"]`, { 'border-color': colour })),
  look('[state = "down"]', { 'color': '#ff8a80', 'border-width': 4 }),
  look('[state = "planned"]', { 'border-style': 'dashed', 'color': '#99aabb', 'background-image-opacity': 0.5 }),
  look(':selected', { 'border-color': '#ffcc00' }),
  { selector: 'edge.view-only', style: { 'line-color': '#2f5f95', 'target-arrow-color': '#2f5f95', 'target-arrow-shape': 'triangle', 'color': '#8fa3b8' } },
  { selector: 'edge.view-only[planned = "yes"]', style: { 'line-style': 'dashed' } },
]
