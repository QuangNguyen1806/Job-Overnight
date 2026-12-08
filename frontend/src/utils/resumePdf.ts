import { jsPDF } from 'jspdf'

// Lays out plain resume text (name, contact lines, sections, entries, bullets)
// as a one-page PDF in a classic serif style, shrinking the type to fit if needed.

type Block =
  | { kind: 'name'; text: string }
  | { kind: 'contact'; text: string }
  | { kind: 'heading'; text: string }
  | { kind: 'entry'; left: string; right: string }
  | { kind: 'bullet'; text: string }
  | { kind: 'label'; label: string; text: string }
  | { kind: 'text'; text: string }

const SECTIONS = new Set([
  'education', 'experience', 'work experience', 'professional experience',
  'relevant experience', 'projects', 'personal projects', 'technical projects',
  'skills', 'technical skills', 'skills & interests', 'certifications',
  'awards', 'honors', 'honors & awards', 'activities', 'leadership',
  'leadership & activities', 'summary', 'professional summary', 'objective',
  'languages', 'publications', 'volunteer experience', 'volunteering',
  'coursework', 'relevant coursework', 'interests', 'involvement',
])

const MONTH = '(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\\.?'
const POINT = `(?:${MONTH}\\s+\\d{4}|\\d{1,2}/\\d{4}|\\d{4})`
// "June 2025 - August 2026", "2021 – Present", "Expected May 2027", "May 2027"
const DATE_AT_END = new RegExp(
  `\\s+((?:expected\\s+)?${POINT}(?:\\s*(?:-|–|—|to)\\s*(?:${POINT}|present|current|now))?)\\s*$`,
  'i',
)
const LINK_AT_END = /\s+((?:https?:\/\/)?(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|io|dev|app|org|net|me|ai|co)(?:\/\S*)?)\s*$/i
const BULLET = /^\s*(?:[•·▪◦●‣∙*]|-(?=\s)|)\s*/
const LABEL = /^([A-Z][A-Za-z0-9 &/+.-]{1,40}):\s+(.+)$/

function clean(text: string) {
  return text
    .split('\u0000').join('')
    .replace(//g, '•')
    .replace(/[‘’]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/\t/g, ' ')
}

function isHeading(line: string) {
  const plain = line.replace(/:$/, '').trim()
  if (!plain || plain.length > 40 || BULLET.test(line)) return false
  if (SECTIONS.has(plain.toLowerCase())) return true
  // Short all-caps lines such as "TECHNICAL SKILLS".
  return /^[A-Z][A-Z &/]+$/.test(plain) && plain.split(/\s+/).length <= 4
}

export function parseResume(text: string): Block[] {
  const lines = clean(text).split('\n').map((l) => l.replace(/\s+$/, ''))
  const blocks: Block[] = []
  let inHeader = true

  for (const raw of lines) {
    const line = raw.trim()
    if (!line) continue

    if (isHeading(line)) {
      inHeader = false
      blocks.push({ kind: 'heading', text: line.replace(/:$/, '') })
      continue
    }

    if (inHeader) {
      blocks.push(blocks.length === 0 ? { kind: 'name', text: line } : { kind: 'contact', text: line })
      continue
    }

    if (BULLET.test(raw)) {
      blocks.push({ kind: 'bullet', text: line.replace(BULLET, '') })
      continue
    }

    const date = line.match(DATE_AT_END)
    const link = date ? null : line.match(LINK_AT_END)
    const right = date ?? link
    if (right && right.index && right.index > 0) {
      // Date ranges use an en dash, as in "June 2025 – August 2026".
      const side = date ? right[1].replace(/\s*(?:-|—|to)\s*/i, ' – ') : right[1]
      blocks.push({ kind: 'entry', left: line.slice(0, right.index).trim(), right: side })
      continue
    }

    const previous = blocks[blocks.length - 1]
    const label = line.match(LABEL)

    // A wrapped line from the original resume continues the bullet or label above it.
    if (!label && previous && (previous.kind === 'bullet' || previous.kind === 'label')) {
      previous.text += ' ' + line
      continue
    }

    if (label) {
      blocks.push({ kind: 'label', label: label[1] + ':', text: label[2] })
      continue
    }

    blocks.push({ kind: 'text', text: line })
  }

  return blocks
}

// Splits text into lines; the first line can be narrower (after a bold label).
function wrap(doc: jsPDF, text: string, firstWidth: number, width: number) {
  const words = text.split(/\s+/).filter(Boolean)
  const lines: string[] = []
  let current = ''
  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word
    const limit = lines.length === 0 ? firstWidth : width
    if (current && doc.getTextWidth(candidate) > limit) {
      lines.push(current)
      current = word
    } else {
      current = candidate
    }
  }
  if (current) lines.push(current)
  return lines
}

const PAGE_WIDTH = 612 // US letter, points
const PAGE_HEIGHT = 792
const MARGIN = 40
const FONT = 'times'

// Draws (or, with draw=false, only measures) the blocks; returns the final y.
function layout(doc: jsPDF, blocks: Block[], size: number, draw: boolean) {
  const width = PAGE_WIDTH - MARGIN * 2
  const right = PAGE_WIDTH - MARGIN
  const lead = size * 1.22
  let y = MARGIN

  const newLine = (height: number) => {
    if (draw && y + height > PAGE_HEIGHT - MARGIN) {
      doc.addPage()
      y = MARGIN
    }
  }
  const set = (style: 'normal' | 'bold', pt: number) => {
    doc.setFont(FONT, style)
    doc.setFontSize(pt)
  }

  blocks.forEach((block, i) => {
    const prev = blocks[i - 1]

    switch (block.kind) {
      case 'name': {
        const pt = size * 2.1
        set('normal', pt)
        y += pt * 0.75
        if (draw) doc.text(block.text, PAGE_WIDTH / 2, y, { align: 'center' })
        y += pt * 0.45
        break
      }
      case 'contact': {
        set('normal', size)
        for (const line of wrap(doc, block.text, width, width)) {
          y += lead
          if (draw) doc.text(line, PAGE_WIDTH / 2, y, { align: 'center' })
        }
        break
      }
      case 'heading': {
        const pt = size * 1.2
        set('bold', pt)
        y += prev ? lead * 1.15 : lead
        newLine(pt * 2)
        y += pt * 0.35
        if (draw) {
          doc.text(block.text, MARGIN, y)
          doc.setLineWidth(0.6)
          doc.line(MARGIN, y + pt * 0.3, right, y + pt * 0.3)
        }
        y += pt * 0.35
        break
      }
      case 'entry': {
        if (prev && prev.kind !== 'heading') y += lead * 0.35
        set('normal', size)
        const rightWidth = doc.getTextWidth(block.right)
        // Bold the role or name; keep ", Company - City" after the first comma regular.
        const comma = block.left.indexOf(', ')
        const bold = comma > 0 ? block.left.slice(0, comma) : block.left
        const rest = comma > 0 ? block.left.slice(comma) : ''
        set('bold', size)
        const boldWidth = doc.getTextWidth(bold)
        set('normal', size)
        const room = width - rightWidth - boldWidth - size
        const restLines = wrap(doc, rest, room, width - size * 2)
        y += lead
        newLine(lead)
        if (draw) {
          doc.text(block.right, right, y, { align: 'right' })
          set('bold', size)
          doc.text(bold, MARGIN, y)
          set('normal', size)
          if (restLines[0]) doc.text(restLines[0], MARGIN + boldWidth, y)
        }
        for (const line of restLines.slice(1)) {
          y += lead
          newLine(lead)
          if (draw) doc.text(line, MARGIN + size * 2, y)
        }
        break
      }
      case 'bullet': {
        set('normal', size)
        const indent = size * 1.4
        const lines = wrap(doc, block.text, width - indent, width - indent)
        lines.forEach((line, n) => {
          y += lead
          newLine(lead)
          if (draw) {
            if (n === 0) doc.text('•', MARGIN + size * 0.4, y)
            doc.text(line, MARGIN + indent, y)
          }
        })
        break
      }
      case 'label': {
        set('bold', size)
        const labelWidth = doc.getTextWidth(block.label) + size * 0.3
        y += lead
        newLine(lead)
        if (draw) doc.text(block.label, MARGIN, y)
        set('normal', size)
        const lines = wrap(doc, block.text, width - labelWidth, width)
        lines.forEach((line, n) => {
          if (n > 0) {
            y += lead
            newLine(lead)
          }
          if (draw) doc.text(line, n === 0 ? MARGIN + labelWidth : MARGIN, y)
        })
        break
      }
      case 'text': {
        set('normal', size)
        for (const line of wrap(doc, block.text, width, width)) {
          y += lead
          newLine(lead)
          if (draw) doc.text(line, MARGIN, y)
        }
        break
      }
    }
  })

  return y
}

export function buildResumePdf(text: string) {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'pt', format: 'letter' })
  const blocks = parseResume(text)

  // Use the largest size that fits on one page; long resumes fall back to 10pt across pages.
  const sizes = [11, 10.5, 10, 9.5, 9]
  const size = sizes.find((s) => layout(doc, blocks, s, false) <= PAGE_HEIGHT - MARGIN) ?? 10

  layout(doc, blocks, size, true)
  return doc
}
