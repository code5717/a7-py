import { describe, expect, test } from 'bun:test'
import { readRegistry, renderMarkdown, exportsFor, BASE, ORIGIN } from './content'
import { highlightCode } from './highlight'

function stripHighlightSpans(html: string): string {
  return html.replace(/<span class="tok-[a-z-]+">|<\/span>/g, '')
}

describe('Markdown publication requirements', () => {
  test('literal code survives HTML escaping and raw HTML never becomes executable markup', () => {
    const source = '# Escaping\n\n<script>alert("unsafe")</script>\n\n```a7\nif a < b && b > 0 { io.println("<tag>") }\n```\n\n[x](javascript:alert%281%29)\n'
    const { html } = renderMarkdown(source)
    expect(html).not.toContain('<script>')
    expect(html).not.toContain('href="javascript:')
    expect(html).toContain('&lt;script&gt;')
    const literalCode = html.match(/<code[^>]*>([\s\S]*?)<\/code>/)?.[1]
    expect(literalCode).toContain('<span class="tok-keyword">if</span>')
    expect(literalCode).toContain('&lt;tag&gt;')
    expect(stripHighlightSpans(literalCode ?? '').replace(/&quot;/g, '"').replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&amp;/g, '&').trimEnd())
      .toBe('if a < b && b > 0 { io.println("<tag>") }')
  })

  test('compile-time highlighter tokenizes A7, bash, JSON, and Zig losslessly', () => {
    const a7 = '/* outer /* inner */ */\nidentity($T) :: fn(x: $T, n: i32) $T {\n    @type_set(x)\n    ret x // ok\n}\n'
    const a7Html = highlightCode(a7, 'a7')
    expect(a7Html).toContain('<span class="tok-comment">/* outer /* inner */ */</span>')
    expect(a7Html).toContain('<span class="tok-generic">$T</span>')
    expect(a7Html).toContain('<span class="tok-keyword">fn</span>')
    expect(a7Html).toContain('<span class="tok-type">i32</span>')
    expect(a7Html).toContain('<span class="tok-builtin">@type_set</span>')
    expect(stripHighlightSpans(a7Html)).toBe(a7)

    const bash = 'uv run a7 build examples/001_hello.a7 --profile release # build\n'
    const bashHtml = highlightCode(bash, 'bash')
    expect(bashHtml).toContain('<span class="tok-function">uv</span>')
    expect(bashHtml).toContain('<span class="tok-builtin">--profile</span>')
    expect(bashHtml).toContain('<span class="tok-comment"># build</span>')
    expect(stripHighlightSpans(bashHtml)).toBe(bash)

    const json = '{"status": "ok", "exit_code": 0, "valid": true}'
    const jsonHtml = highlightCode(json, 'json')
    expect(jsonHtml).toContain('<span class="tok-type">&quot;status&quot;</span>')
    expect(jsonHtml).toContain('<span class="tok-number">0</span>')
    expect(jsonHtml).toContain('<span class="tok-literal">true</span>')

    const { html: statusHtml } = renderMarkdown('# Status\n\n| Area | Status |\n| --- | --- |\n| Zig | supported |\n| Refs | limited |\n')
    expect(statusHtml).toContain('<td><span class="status-badge status-supported">supported</span></td>')
    expect(statusHtml).toContain('<td><span class="status-badge status-limited">limited</span></td>')
  })

  test('nested instructions, blockquotes and tables retain their document structure', () => {
    const { html } = renderMarkdown('# Structures\n\n1. Install\n   - Get Python\n   - Get Zig\n2. Compile\n\n> Compile trusted source only.\n\n| Input | Output |\n| --- | --- |\n| `.a7` | native binary |\n')
    expect(html).toMatch(/<ol>[\s\S]*<li>[\s\S]*<ul>[\s\S]*Get Python[\s\S]*<\/ul>[\s\S]*<\/li>[\s\S]*<\/ol>/)
    expect(html).toContain('<blockquote>')
    expect(html).toContain('<thead>')
    expect(html).toContain('<tbody>')
    expect(html).toContain('<code>.a7</code>')
  })

  test('repeated headings receive unique stable link targets', () => {
    const markdown = '# Reference\n\n## Functions\n\nFirst.\n\n## Functions\n\nSecond.\n\n## Functions 1\n\nNamed suffix.\n'
    const first = renderMarkdown(markdown)
    const second = renderMarkdown(markdown)
    expect(first.headings).toEqual(second.headings)
    expect(new Set(first.headings.map(heading => heading.id)).size).toBe(first.headings.length)
    for (const heading of first.headings) expect(first.html).toContain(`id="${heading.id}"`)
  })
})

test('registry preserves old routes and covers all twelve approved reference topics', async () => {
  const docs = await readRegistry()
  const slugs = new Set(docs.map(doc => doc.slug))
  for (const slug of ['index', 'start', 'language', 'stdlib', 'compiler', 'status', 'release', 'agent-usage', 'project', 'tour', 'examples']) expect(slugs.has(slug)).toBe(true)
  for (const topic of ['syntax', 'declarations', 'types', 'operators', 'control-flow', 'functions', 'arrays-strings', 'aggregate-types', 'generics', 'memory', 'modules', 'builtins']) expect(slugs.has(`language/${topic}`)).toBe(true)
  expect(slugs.size).toBe(docs.length)
  expect(BASE).toBe('/a7-py')
  for (const doc of docs) {
    expect(doc.html.match(/<h1(?:\s|>)/g)?.length).toBe(1)
    expect(doc.title.trim().length).toBeGreaterThan(0)
    expect(doc.summary.trim().length).toBeGreaterThan(0)
    const ids = Array.from(doc.html.matchAll(/\bid="([^"]+)"/g), match => match[1])
    expect(new Set(ids).size).toBe(ids.length)
  }
})


test('each published document has matching discovery, manifest and sitemap records', async () => {
  const docs = await readRegistry()
  const exports = exportsFor(docs)
  const manifest = JSON.parse(exports['docs/manifest.json'])
  expect(manifest.schemaVersion).toBe(1)
  expect(manifest.pages.length).toBe(docs.length)
  expect(exportsFor(docs)).toEqual(exports)
  for (const doc of docs) {
    const page = manifest.pages.find((page: { id: string }) => page.id === doc.slug)
    expect(page?.title).toBe(doc.title)
    expect(page?.sections).toEqual(doc.headings)
    expect(exports['llms.txt']).toContain(`](${ORIGIN}/docs/${doc.slug}.md)`)
    expect(exports['llms-full.txt'].split(`Source: ${ORIGIN}/docs/${doc.slug}.md`).length - 1).toBe(1)
    expect(exports['sitemap.xml']).toContain(`<loc>${page.url}</loc>`)
    expect(page.sources.length).toBeGreaterThan(0)
    for (const feature of doc.features) {
      const entry = manifest.features.find((entry: { id: string }) => entry.id === feature.id)
      expect(entry.documentationUrl).toBe(page.url)
      expect(entry.markdownUrl).toBe(page.markdown)
      expect(feature.qualification.length).toBeGreaterThan(0)
      expect(feature.evidence.length).toBeGreaterThan(0)
    }
  }
  expect(new Set(manifest.features.map((feature: { id: string }) => feature.id)).size).toBe(manifest.features.length)
})

test('Markdown topic links resolve to HTML topics and preserve fragment targets', () => {
  const { html } = renderMarkdown('# Links\n\n[Functions](/a7-py/docs/language/functions.md#parameters)\n\n[Types](types.md#numeric-types)\n', 'language/functions')
  expect(html).toContain('href="/a7-py/language/functions/#parameters"')
  expect(html).toContain('href="/a7-py/language/types/#numeric-types"')
})

test('local article links resolve to a documented route and section', async () => {
  const docs = await readRegistry()
  for (const doc of docs) {
    for (const match of doc.html.matchAll(/href="([^"\s]+)"/g)) {
      const url = new URL(match[1].replace(/&amp;/g, '&'), `${ORIGIN}/${doc.slug === 'index' ? '' : doc.slug + '/'}`)
      if (url.origin !== new URL(ORIGIN).origin || !url.pathname.startsWith(BASE + '/')) continue
      if (/\.[a-z0-9]+$/.test(url.pathname)) continue
      const slug = url.pathname.slice(BASE.length).replace(/^\/|\/$/g, '') || 'index'
      const target = docs.find(page => page.slug === slug)
      expect(target, `${doc.slug}: missing topic ${url.href}`).toBeDefined()
      if (url.hash) {
        const id = decodeURIComponent(url.hash.slice(1))
        expect(target!.headings.some(heading => heading.id === id) || target!.aliases.includes(id), `${doc.slug}: missing anchor ${url.href}`).toBe(true)
      }
    }
  }
})

test('full corpus leaves fenced examples untouched while converting prose links', async () => {
  const [sample] = await readRegistry()
  const fenced = '````markdown\n```text\n[Literal URL](/a7-py/language/)\n```\n````'
  const docs = [{ ...sample, markdown: '# Fixture\n\n[Reference](/a7-py/language/)\n\n' + fenced }]
  const full = exportsFor(docs)['llms-full.txt']
  expect(full).toContain('[Reference](/a7-py/docs/language.md)')
  expect(full).toContain(fenced)
})

test('full corpus resolves nested relative Markdown links from each source document', async () => {
  const [sample] = await readRegistry()
  const full = exportsFor([{...sample,slug:'language/functions',markdown:'# Functions\n\n[Types](types.md#primitive-types) and [status](../status.md) and [local](#functions).'}])['llms-full.txt']
  expect(full).toContain('](/a7-py/docs/language/types.md#primitive-types)')
  expect(full).toContain('](/a7-py/docs/status.md)')
  expect(full).toContain('](/a7-py/docs/language/functions.md#functions)')
})

test('search excerpts preserve identifiers and ignore Markdown links and fenced headings', async () => {
  const { searchEntries } = await import('./search')
  const [sample] = await readRegistry()
  const markdown = '# Guide\n\nRead [the types](types.md).\n\n## Code\n\n```a7\n# not a heading\nvalue := thing.len\n```\n\nText after code.'
  const rendered = renderMarkdown(markdown)
  const entries = searchEntries([{...sample,...rendered,markdown}])
  expect(entries.map(entry => entry.section)).toEqual(['Guide','Code'])
  expect(entries[0].text).toContain('Read the types.')
  expect(entries[0].text).not.toContain('types.md')
  expect(entries[1].text).toContain('thing.len')
  expect(entries[1].text).toContain('Text after code.')
  expect(entries[1].href).toEndWith('#code')
})

test('agent export preserves inline and indented code that looks like links', async () => {
  const [sample] = await readRegistry()
  const inline = '`[literal](/a7-py/start/)`'
  const nested = '``[literal ` tick](/a7-py/start/)``'
  const indented = '    [literal](/a7-py/start/)'
  const markdown = `# Fixture\n\n${inline}\n\n${nested}\n\n${indented}\n\n[Real link](/a7-py/start/)`
  const full = exportsFor([{...sample,markdown}])['llms-full.txt']
  expect(full).toContain(inline)
  expect(full).toContain(nested)
  expect(full).toContain(indented)
  expect(full).toContain('[Real link](/a7-py/docs/start.md)')
})

test('workbench data matches live repository example sources and valid struct layouts', async () => {
  const { readFile } = await import('node:fs/promises')
  const path = await import('node:path')
  const wbPath = path.resolve(import.meta.dir, '../content/workbench.json')
  const wb = JSON.parse(await readFile(wbPath, 'utf8'))
  for (const key of ['a7_to_zig', 'memory_layout', 'explicit_safety']) {
    const sample = wb[key]
    expect(sample).toBeDefined()
    const repoSource = (await readFile(path.resolve(import.meta.dir, '../..', sample.source_path), 'utf8')).trim()
    expect(sample.a7_source.trim()).toBe(repoSource)
    expect(sample.zig_code).toContain('fn __a7_user_main()')
    expect(sample.layout.line_bytes).toBe(64)
    expect(sample.layout.structs.length).toBeGreaterThan(0)
    for (const s of sample.layout.structs) {
      expect(typeof s.size).toBe('number')
      expect(s.fields.length).toBeGreaterThan(0)
    }
  }
})

test('overview exports its security note, public contract and direct Markdown twin', async () => {
  const docs = await readRegistry()
  const overview = docs.find(doc => doc.slug === 'index')!
  expect(overview.markdown).toStartWith('# A7\n')
  expect(overview.markdown).toContain('A7 is not a sandbox.')
  expect(overview.headings.map(heading => heading.id)).toContain('public-contract')
  const artifacts = exportsFor(docs)
  expect(artifacts['llms.txt']).toContain(`(${ORIGIN}/docs/index.md)`)
  expect(artifacts['llms-full.txt']).toContain(overview.markdown)
})

test('status figure recomputes chart widths and topic totals from its input', async () => {
  const { renderStatusBreakdownSvg } = await import('./visuals')
  const docs = await readRegistry()
  const example = docs.flatMap(doc => doc.features)[0]
  const html = renderStatusBreakdownSvg([
    { ...example, topic: 'compiler', status: 'limited' },
    { ...example, topic: 'language/types', status: 'limited' },
    { ...example, topic: 'language/functions', status: 'supported' },
  ])
  expect(html).toContain('3 records')
  expect(html).toContain('data-status="limited" data-records="2" x="1" width="2"')
  expect(html).toContain('language/*')
  expect(html).toContain('data-total="2">2')
})
