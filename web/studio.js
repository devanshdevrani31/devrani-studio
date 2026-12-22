const $ = id => document.getElementById(id)
const labels = ['Hook', 'Build', 'Reveal']
const starts = [0, 2, 8]
const fields = ['title', 'cat', 'place', 'post', 'mood', 'voice']
const video = $('video')
const demo = 'just-a-tap'
let reel, story, items, ready, busy = false
let undo = [], redo = [], lastEdit = 0, lastTarget
let playing = false, position = 0, lastTick, raf
let storageOK = true

function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  const use = document.createElementNS(svg.namespaceURI, 'use')
  use.setAttribute('href', '/icons.svg#' + name)
  svg.classList.add('glyph')
  svg.setAttribute('aria-hidden', 'true')
  svg.append(use)
  return svg
}
document.querySelectorAll('[data-icon]').forEach(i => i.replaceWith(icon(i.dataset.icon)))

function picture(node, url, i = 0) {
  node.replaceChildren()
  node.dataset.shot = i
  if (url) {
    const img = new Image()
    img.src = url
    img.alt = ''
    node.append(img)
  }
}
function message(text) { $('info').textContent = text }
function storageError() {
  storageOK = false
  $('saved').replaceChildren('Unsaved · export JSON')
}
function load(key, fallback = null) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback }
  catch { storageError(); return fallback }
}
function save(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)) }
  catch { storageError() }
}
async function request(path, data) {
  const response = await fetch('/api/' + path, data === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
  })
  if (!response.headers.get('Content-Type')?.includes('application/json')) throw Error('Studio is unavailable. Restart studio.py.')
  const result = await response.json()
  if (!response.ok || result.error) throw Error(result.error || 'Studio request failed.')
  return result
}
function key(item) {
  return item.id.startsWith('ep-') ? 'rio-v1-' + (Number(item.id.slice(3))-1) : 'studio-' + item.id
}
function saveCurrent() {
  reel.edit = structuredClone(story)
  save(key(reel), story)
  if (storageOK) $('saved').querySelector('span').textContent = 'Saved locally'
}
function portable() {
  const {title, cat, place, post, mood, shots, voice} = story
  return {title, cat, place, post, mood, shots, voice}
}

const cards = labels.map((label, i) => {
  const card = $('shot').content.firstElementChild.cloneNode(true)
  card.querySelector('strong').textContent = '0' + (i+1)
  card.querySelector('b').textContent = label
  card.querySelector('small').textContent = i === 2 ? 'Realistic' : '3D cartoon'
  card.querySelector('time').textContent = ['0:00 – 0:02', '0:02 – 0:08', '0:08 – 0:10'][i]
  const thumb = card.querySelector('button')
  thumb.setAttribute('aria-label', 'Preview ' + label)
  card.querySelector('input').setAttribute('aria-label', label + ' caption')
  card.querySelector('textarea').setAttribute('aria-label', label + ' direction')
  card.onclick = () => { if (!card.classList.contains('active')) seek(starts[i] + .24) }
  thumb.onclick = event => {
    event.stopPropagation()
    seek(starts[i] + .24)
  }
  $('shots').append(card)
  return card
})

function library() {
  const list = $('library')
  list.replaceChildren()
  const query = $('query').value.trim().toLowerCase()
  let group = ''
  for (const item of items) {
    const title = (item.edit || item.story).title || 'Untitled reel'
    if (!title.toLowerCase().includes(query)) continue
    const episode = item.id.startsWith('ep-')
    const section = episode ? 'Rio · Season 1' : item.id === demo || item.id === 'finish-line' ? 'Studio originals' : 'My drafts'
    if (group !== section) {
      group = section
      const heading = document.createElement('div')
      heading.className = 'group'
      heading.textContent = group
      list.append(heading)
    }
    const button = document.createElement('button')
    button.className = 'entry'
    if (item === reel) button.setAttribute('aria-current', 'true')
    const img = document.createElement('div')
    img.className = 'picture'
    picture(img, item.art)
    const name = document.createElement('span')
    name.textContent = title
    const desc = document.createElement('em')
    desc.textContent = episode ? 'Episode 0' + item.id.slice(3) :
      item.motion ? '3D animation' : item.art ? 'Storyboard' : 'Caption cards'
    name.append(desc)
    button.append(img,name)
    button.onclick = () => openReel(item)
    button.disabled = busy
    list.append(button)
  }
  if (!list.children.length) list.textContent = 'No matching reels'
}

function tab(panel) {
  for (const button of $('tabs').children) {
    const show = button.dataset.panel === panel
    $(button.dataset.panel).hidden = !show
    button.setAttribute('aria-pressed', show)
  }
}
for (const button of $('tabs').children) button.onclick = () => tab(button.dataset.panel)
function drawer(open) {
  document.body.classList.toggle('open', open)
  $('shade').hidden = !open
}
$('menu').onclick = () => drawer(!document.body.classList.contains('open'))
$('shade').onclick = () => drawer(false)
$('search').onclick = () => {
  $('query').hidden = !$('query').hidden
  $('query').value = ''
  library()
  if (!$('query').hidden) $('query').focus()
}
$('query').oninput = library
$('rename').onclick = () => { $('title').focus(); $('title').select() }

function openReel(item) {
  if (busy) return
  drawer(false)
  $('modal').close()
  reel = item
  story = structuredClone(item.edit || item.story)
  story.reference = Boolean(item.art) && (story.reference ?? true)
  undo = []
  redo = []
  history.replaceState(null, '', '#' + item.id)
  tab('storyboard')
  library()
  populate()
  window.scrollTo(0,0)
}
function populate() {
  story.voice ??= 'off'
  for (const name of fields) $(name).value = story[name]
  $('refBox').hidden = !reel.art
  $('ref').checked = story.reference
  cards.forEach((card, i) => {
    card.querySelector('input').value = story.shots[i][0]
    card.querySelector('textarea').value = story.shots[i][1]
    const thumb = card.querySelector('button')
    picture(thumb, reel.art, i)
    const duration = document.createElement('span')
    duration.textContent = ['2s','6s','2s'][i]
    thumb.append(duration)
  })
  waveform()
  showPreview()
  historyButtons()
}
function historyButtons() {
  $('undo').disabled = busy || !undo.length
  $('redo').disabled = busy || !redo.length
}
function restore(from, to) {
  if (!from.length) return
  to.push(story)
  story = from.pop()
  lastEdit = 0
  saveCurrent()
  library()
  populate()
}
$('undo').onclick = () => restore(undo, redo)
$('redo').onclick = () => restore(redo, undo)
function waveform() {
  $('wave').replaceChildren()
  for (let i=0;i<60;i++) {
    const bar = document.createElement('span')
    bar.style.height = (story.mood === 'silent' ? 2 : 5 + Math.abs(23*Math.sin(i*.72)*Math.cos(i*.23)) + i%5) + 'px'
    $('wave').append(bar)
  }
}
$('editor').oninput = event => {
  const target = event.target
  if (Date.now()-lastEdit > 600 || target !== lastTarget || target.tagName === 'SELECT' || !undo.length) {
    undo.push(structuredClone(story))
    if (undo.length > 80) undo.shift()
  }
  lastTarget = target
  lastEdit = Date.now()
  redo = []
  for (const name of fields) story[name] = $(name).value
  story.reference = $('ref').checked
  story.shots = cards.map(c => [c.querySelector('input').value,c.querySelector('textarea').value])
  if (['mood','voice'].includes(target.id) || target.classList.contains('words') || story.result?.name?.startsWith('AI motion') && !['post','title'].includes(target.id)) {
    delete story.result
    showPreview()
    const index = cards.findIndex(c => c.contains(target))
    if (index >= 0) seek(starts[index]+.24)
  }
  saveCurrent()
  if (target.id === 'title') library()
  if (target.id === 'mood') waveform()
  historyButtons()
}

function showPreview() {
  pause()
  const original = reel.story
  const unchanged = story.voice === 'off' && original.mood === story.mood && original.shots.every(([c], i) => story.shots[i][0] === c)
  let url = reel.id === demo && unchanged ? '/just-a-tap.mp4' : reel.id === 'ep-1' && unchanged ? '/pilot.mp4' : ''
  if (/^\/renders\/[0-9a-f]{32}\/reel\.mp4$/.test(story.result?.url)) url = story.result.url
  $('download').hidden = !url
  $('render').hidden = !!url
  if (url) {
    $('download').href = url
    $('download').download = reel.id + '.mp4'
    video.poster = reel.id === demo ? '/cover.jpg' : ''
    video.src = url
    video.hidden = false
    $('still').hidden = true
    message(story.result?.name || (reel.id === demo ? '3D animation · Realistic cut at 0:08' : 'Still frames with captions and music'))
  } else {
    video.hidden = true
    video.removeAttribute('src')
    video.load()
    $('still').hidden = false
    message(story.voice !== 'off' ? 'Build to read your captions aloud over the soundtrack.' : reel.motion ? 'Build to apply captions and music to the animation.' :
      reel.art ? 'Still storyboard · Build to include the soundtrack.' : 'Caption cards · Build to include the soundtrack.')
  }
  $('sound').disabled = video.hidden
  seek(0)
}
video.onerror = () => {
  if (video.hidden) return
  pause()
  video.hidden = true
  $('still').hidden = false
  $('sound').disabled = true
  $('download').hidden = true
  $('render').hidden = false
  seek(0)
  message('Video unavailable. Rebuild the local edit.')
}
function paint() {
  $('seek').value = position
  $('seek').style.setProperty('--pos', position * 10 + '%')
  $('elapsed').textContent = '0:' + String(Math.floor(position)).padStart(2,'0')
  const index = position < 2 ? 0 : position < 8 ? 1 : 2
  cards.forEach((card,i) => card.classList.toggle('active', index === i))
  if (video.hidden) {
    const node = $('still').firstElementChild
    if (node.dataset.shot !== String(index) || node.dataset.source !== reel.id) {
      picture(node, reel.art, index)
      node.dataset.source = reel.id
    }
    $('still').lastElementChild.textContent = story.shots[index][0]
  }
}
function seek(t) {
  position = t
  if (!video.hidden) video.currentTime = t
  paint()
}
function tick(now) {
  if (!playing) return
  position = video.hidden ? Math.min(10,position + (now-lastTick)/1000) : video.currentTime
  lastTick = now
  paint()
  if (position >= 10) pause()
  else raf = requestAnimationFrame(tick)
}
function pause() {
  playing = false
  cancelAnimationFrame(raf)
  video.pause()
  $('screen').classList.remove('playing')
  $('play').replaceChildren(icon('play'))
  $('play').setAttribute('aria-label','Play')
  $('overlay').setAttribute('aria-label','Play preview')
}
async function toggle() {
  if (playing) return pause()
  if (position >= 9.99) seek(0)
  playing = true
  $('screen').classList.add('playing')
  $('play').replaceChildren(icon('pause'))
  $('play').setAttribute('aria-label','Pause')
  $('overlay').setAttribute('aria-label','Pause preview')
  lastTick = performance.now()
  raf = requestAnimationFrame(tick)
  if (!video.hidden) {
    try { await video.play() }
    catch (e) { if (e.name !== 'AbortError') { pause(); message('Playback failed. Try the MP4 download.') } }
  }
}
video.onended = () => { position=10; paint(); pause() }
$('play').onclick = $('overlay').onclick = toggle
$('seek').oninput = e => seek(Number(e.target.value))
$('sound').onclick = () => {
  video.muted = !video.muted
  $('sound').replaceChildren(icon(video.muted?'mute':'sound'))
  $('sound').setAttribute('aria-label',video.muted?'Unmute':'Mute')
}
$('expand').onclick = () => {
  if (document.fullscreenElement) document.exitFullscreen()
  else if ($('player').requestFullscreen) $('player').requestFullscreen()
  else if (!video.hidden) video.webkitEnterFullscreen?.()
}
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') drawer(false)
  if (e.code === 'Space' && e.target === document.body && !busy && reel) {
    e.preventDefault()
    toggle()
  }
})

function dialog(title, text) {
  pause()
  $('modalTitle').textContent = title
  const p = document.createElement('p')
  p.textContent = text
  $('body').replaceChildren(p)
  if (!$('modal').open) $('modal').showModal()
}
function action(text, fn, primary=false) {
  const button = document.createElement('button')
  if (primary) button.className = 'primary'
  button.textContent = text
  button.onclick = async () => {
    try { await fn() }
    catch (e) { $('body').querySelector('p').textContent = e.message }
  }
  $('body').append(button)
}
$('close').onclick = () => $('modal').close()
function download(text, suffix) {
  const link = document.createElement('a')
  link.download = reel.id + suffix
  link.href = URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}))
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href),3000)
  $('modal').close()
}
async function clipboard(text, button) {
  try {
    await navigator.clipboard.writeText(text)
    const previous = button.textContent
    button.textContent = 'Copied'
    setTimeout(() => button.textContent = previous,1600)
  } catch {
    dialog('Copy text','Select the text and copy it to your clipboard.')
    const box = document.createElement('textarea')
    box.value = text
    $('body').append(box)
    box.select()
  }
}
$('copy').onclick = () => clipboard(story.post,$('copy'))
$('export').onclick = () => {
  dialog('Export reel','Keep a backup of your editable draft or take the shot directions to a video model.')
  if (!$('download').hidden) action('Download MP4', () => { $('download').click(); $('modal').close() }, true)
  else action('Build local MP4', () => render('preview'),true)
  action('Export prompts (.txt)', async () => download((await request('pack',portable())).text,'-prompts.txt'))
  action('Save editable draft (.json)', () => download(JSON.stringify(portable(),null,2),'.json'))
  action('Save post caption (.txt)', () => download(story.post,'-caption.txt'))
  if (!reel.id.startsWith('local-') && reel.edit) {
    action('Restore original draft', () => {
      undo.push(structuredClone(story))
      redo = []
      story = {...structuredClone(reel.story), reference:Boolean(reel.art)}
      saveCurrent()
      library()
      populate()
      $('modal').close()
    })
  }
}
function create(draft) {
  const id = 'local-' + crypto.randomUUID()
  const item = {id,story:draft,art:''}
  save(key(item),draft)
  save('local-reels',[id,...items.filter(i => i.id.startsWith('local-')).map(i => i.id)])
  items.unshift(item)
  openReel(item)
}
function guide() {
  dialog('Create with Codex','Copy this brief into Codex with the repository open. After Codex saves your draft, refresh Studio and look under My drafts.')
  const brief = document.createElement('textarea')
  brief.setAttribute('aria-label','Reel brief')
  brief.value = 'Use $devrani-reel in this repo to make an original Reel about a busker who stops just before the chorus. Create three illustrated shots, cut to a realistic ending at 8 seconds, and render a local preview. Keep everything local for review.'
  $('body').append(brief)
  action('Copy brief', () => clipboard(brief.value,$('body').lastElementChild),true)
}
$('guide').onclick = guide
$('new').onclick = () => {
  dialog('New reel','Cut your footage or create a ten-second storyboard. Drafts stay on this device.')
  action('Edit my video', () => $('importVideo').click(),true)
  action('Write a brief for Codex', guide)
  action('Start with a blank storyboard', () => {
    create({title:'Untitled reel',cat:'',place:'',shots:[['',''],['',''],['','']],mood:'groove',post:'An original AI story, including the realistic ending.'})
    $('rename').click()
  })
  action('Import a draft (.json)', () => {
    const file = document.createElement('input')
    file.type = 'file'
    file.accept = '.json'
    file.onchange = async () => {
      try {
        const input = file.files[0]
        if (!input || input.size > 64000) throw Error('Use a JSON file under 64 KB.')
        create(await request('check',JSON.parse(await input.text())))
      } catch(e) { $('body').querySelector('p').textContent = e.message }
    }
    file.click()
  })
}
async function render(mode) {
  if (busy) return
  const motion = mode === 'motion'
  $('modal').close()
  pause()
  busy = true
  const controls = document.querySelectorAll('header button,nav button,#editor input,#editor textarea,#editor button,select,#render')
  controls.forEach(node => node.disabled = true)
  message('Starting render…')
  try {
    const job = await request('render',{story:portable(),mode,source:reel.id,reference:story.reference,approve:motion})
    for (;;) {
      await new Promise(resolve => setTimeout(resolve,1300))
      const state = await request('jobs/' + job.key)
      if (state.url) {
        const name = motion ? 'AI motion' : reel.motion ? '3D animation' : reel.art ? 'Still frames' : 'Caption cards'
        story.result = {url:state.url,name:name + (story.voice !== 'off' ? ' · Voiced' : '') + ' · Ready to download'}
        saveCurrent()
        showPreview()
        break
      }
      message(state.status + '…')
    }
  } catch (e) {
    message(e.message + (motion ? ' Check fal history before retrying.' : ''))
  } finally {
    busy = false
    controls.forEach(node => node.disabled = false)
    historyButtons()
  }
}
$('render').onclick = () => render('preview')
$('animate').onclick = () => {
  if (!ready) {
    dialog('Generate new motion','New AI footage uses a separate fal account. Set FAL_KEY in the server environment and restart Studio. You can play Just a tap or build a local edit without credentials.')
    action('Build local MP4', () => render('preview'),true)
    action('Export prompts', async () => download((await request('pack',portable())).text,'-prompts.txt'))
    action('View model pricing ↗', () => window.open('https://fal.ai/models/minimax/h3-max-turbo/image-to-video/api','_blank','noopener'))
    return
  }
  dialog('Confirm paid motion','Send three prompts' + (story.reference ? ' and their reference frames' : '') +
    ' to fal for MiniMax H3 Max Turbo. Two cartoon shots (8s) and one realistic shot (2s). Review current rates before continuing. Each submission can incur charges.')
  action('Check model pricing ↗', () => window.open('https://fal.ai/models/minimax/h3-max-turbo/' + (story.reference?'image-to-video':'text-to-video') + '/api','_blank','noopener'))
  action('Confirm paid render', () => render('motion'),true)
}

try {
  const data = await request('library')
  if (!data.localCut) $('importVideo').onclick = event => {
    event.preventDefault()
    dialog('Open the video editor','This window is connected to an older Studio server. Double-click Open Video Editor.cmd in the Studio folder to edit your video separately, or restart studio.py.')
    action('Open editor on port 8789', () => location.assign('http://127.0.0.1:8789/cut'),true)
  }
  ready = data.ready
  $('review').hidden = !data.review
  for (const option of $('voice').options) option.disabled = !data.voice && option.value !== 'off'
  if (!data.voice) $('voiceBox').title = 'Install the optional voice engine in README.md'
  const local = load('local-reels',[])
  items = [...(Array.isArray(local)?local:[]).filter(id => /^local-[a-f0-9-]+$/.test(id))
    .map(id => ({id,story:load('studio-'+id),art:''})).filter(item => item.story),
    ...data.items.filter(i => i.id.startsWith('draft-')), ...data.items.filter(i => !i.id.startsWith('draft-'))]
  for (const item of items) {
    const saved = load(key(item))
    if (saved && Array.isArray(saved.shots) && saved.shots.length === 3 && saved.shots.every(s => Array.isArray(s) && s.length === 2)) item.edit = saved
  }
  openReel(items.find(item => item.id === location.hash.slice(1)) || items.find(i=>i.id===demo))
  if (data.issues.length) dialog('Some drafts need attention', data.issues.join(' · '))
} catch (e) { message('Could not load Studio. ' + e.message) }
