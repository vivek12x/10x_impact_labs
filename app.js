const $ = id => document.getElementById(id)
const tabs = document.querySelectorAll('nav button')
const labels = {unknown:'Unknown', unclear:'Unclear', working:'Working', out_of_work:'Out of work'}
let input, batch, decisions, dirty, suggestions = {}, revision = 0
function node(tag, text) {
  const el = document.createElement(tag)
  el.textContent = text
  return el
}
function show(index) {
  revision++
  document.querySelectorAll('section').forEach((s,i) => s.hidden = i !== index)
  tabs.forEach((t,i) => i === index ? t.setAttribute('aria-current','step') : t.removeAttribute('aria-current'))
  document.body.classList.toggle('printing', index === 2)
  $('message').textContent = ''
  document.querySelector('section:not([hidden]) h1').focus()
  window.scrollTo(0,0)
}
function warn(error) {
  $('message').textContent = error.message
  $('message').focus()
}
async function api(path, body) {
  const response = await fetch(path, body && {method:'POST',headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)})
  const data = await response.json()
  if (!response.ok) throw Error(data.error)
  return data
}
async function load(sample) {
  if (dirty && !confirm('Replace this review? Current decisions will be lost.')) return
  const version = ++revision
  try {
    const file = $('file').files[0]
    let source
    if (sample) source = await api('/sample')
    else {
      if (file?.size > 1000000) throw Error('Choose a CSV under 1 MB.')
      const csv = file ? new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer()) : input?.csv
      if (!csv) throw Error('Choose a CSV or try the sample.')
      source = {csv, notes:$('notes').value}
    }
    const result = await api('/prepare',source)
    if (version !== revision) return
    input = source
    batch = result
    dirty = false
    suggestions = {}
    $('ai').disabled = false
    $('mode').textContent = 'Review manually or ask Ollama for suggestions. Only your choices count.'
    $('filename').textContent = sample ? 'Sample register loaded' : file?.name || $('filename').textContent
    $('file').value = ''
    $('notes').value = source.notes
    $('filter').checked = false
    tabs[1].disabled = tabs[2].disabled = false
    $('dates').textContent = 'Follow-up · ' + batch.window
    $('excluded').textContent = batch.excluded.length + ' excluded or repeated updates'
    $('issues').replaceChildren(...batch.excluded.map(line => node('p',line)))
    decisions = Object.fromEntries(Object.entries(batch.cases).map(([id,notes]) =>
      [id,{status:'unknown',line:notes[0]?.line ?? null,theme:''}]))
    render()
    show(1)
  } catch(error) { warn(error) }
}
function unresolved(d) { return ['unknown','unclear'].includes(d.status) }
function progress() {
  const all = Object.values(decisions)
  const left = all.filter(unresolved).length
  $('summary').textContent = (all.length-left)+' clear responses · '+left+' need follow-up'
  $('progress').max = all.length
  $('progress').value = all.length-left
}
function render() {
  progress()
  const list = $('cases')
  list.replaceChildren()
  const entries = Object.entries(batch.cases).sort(([a],[b]) => unresolved(decisions[b])-unresolved(decisions[a]))
  for (const [id,notes] of entries) {
    const d = decisions[id]
    if ($('filter').checked && !unresolved(d)) continue
    const card = node('article','')
    list.append(card)
    card.append(node('h2',id))
    if (!notes.length) {
      card.append('Unknown · No eligible update. Arrange a follow-up.')
      continue
    }
    for (const n of notes) card.append(node('blockquote',n.date+' · Line '+n.line+' · '+n.text))
    let accept
    const controls = node('div','')
    controls.className = 'row'
    function select(title,options,value,change) {
      const label = node('label',title)
      const menu = node('select','')
      for (const [key,text] of options) menu.add(new Option(text,key))
      menu.value = value
      menu.onchange = () => {
        revision++
        dirty = true
        change(menu.value)
        if (accept) accept.textContent = 'Apply suggestion'
        progress()
        if ($('filter').checked && !unresolved(d)) render()
      }
      label.append(menu)
      controls.append(label)
      return menu
    }
    const source = select('Evidence',notes.map(n=>[n.line,'Line '+n.line]),d.line,v=>{
      d.line = Number(v)
      status.value = d.status = 'unknown'
      theme.value = d.theme = ''
    })
    const status = select('Reviewed status',Object.entries(labels),d.status,v=>d.status=v)
    const theme = select('Approved barrier',[['','None'],...batch.themes.map(t=>[t,t])],d.theme,v=>d.theme=v)
    const match = notes.find(n=>suggestions[n.line])
    if (match) {
      const s = suggestions[match.line]
      const box = node('div','')
      box.className = 'suggestion'
      box.append(node('b','AI suggestion · Line '+match.line+' · '+labels[s.status]+(s.theme?' · '+s.theme:'')),
                 node('p',s.question))
      accept = node('button','Apply suggestion')
      accept.onclick = () => {
        revision++
        dirty = true
        d.line = match.line
        source.value = match.line
        status.value = d.status = s.status
        theme.value = d.theme = s.theme
        progress()
        accept.textContent = 'Applied'
        if ($('filter').checked && !unresolved(d)) render()
      }
      box.append(accept)
      card.append(box)
    }
    card.append(controls)
  }
  if (!list.children.length) list.append('No unresolved cases.')
}
$('ai').onclick = async () => {
  const current = batch
  $('ai').disabled = true
  $('mode').textContent = 'Checking notes locally… You can continue reviewing.'
  try {
    const result = await api('/suggest',input)
    if (current !== batch || tabs[1].disabled) return
    suggestions = result
    $('mode').textContent = Object.keys(result).length+' suggestions. Check each source before applying.'
    render()
  } catch(error) {
    if (current === batch) $('mode').textContent = 'AI unavailable or invalid response. Continue manually.'
  } finally { if (current === batch) $('ai').disabled = false }
}
async function preview() {
  const current = ++revision
  try {
    const r = await api('/report',{...input,decisions})
    if (current !== revision) return
    $('period').textContent = 'Graduated '+batch.cohort+' · Follow-up '+batch.window
    $('share').replaceChildren(node('strong',r.working+' / '+r.total),r.share+'% of cohort reported paid work')
    $('coverage').replaceChildren(node('strong',r.known+' / '+r.total),r.coverage+'% gave clear responses')
    $('rate').replaceChildren(node('strong',r.known?r.working+' / '+r.known:'N/A'),r.known?r.rate+'% of respondents with clear answers reported paid work':'No clear responses')
    $('counts').textContent = r.working+' reported paid work and '+r.out+' reported being out of work. '+r.unknown+' unknown, '+r.unclear+' unclear. '+batch.starts+' job starts recorded. These records cannot establish continuous employment.'+(r.known<r.total?' The full cohort employment rate remains unknown.':'')
    $('themes').textContent = r.themes.length?r.themes.join(', ')+'. Frequency is unknown.':'No barriers approved for reporting.'
    $('next').textContent = [r.unknown?'Follow up on '+r.unknown+' graduates with unknown status.':'',r.unclear?'Clarify employment status for '+r.unclear+(r.unclear===1?' graduate.':' graduates.'):''].join(' ').trim() || 'All statuses reviewed. Schedule the next check-in.'
    show(2)
  } catch(error) { warn(error) }
}
$('sample').onclick = () => load(true)
$('prepare').onclick = () => batch && !tabs[1].disabled ? show(1) : load(false)
$('notes').oninput = $('file').onchange = () => {
  revision++
  tabs[1].disabled = tabs[2].disabled = true
  if (dirty) $('message').textContent = 'Reviewing new inputs will replace your current decisions.'
}
$('filter').onchange = render
tabs[0].onclick = () => show(0)
tabs[1].onclick = $('back').onclick = () => show(1)
tabs[2].onclick = $('preview').onclick = $('finish').onclick = preview
$('print').onclick = () => window.print()
