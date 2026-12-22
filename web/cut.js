const $ = id => document.getElementById(id)
const preview = $('preview')
const lines = ['first', 'middle', 'last']
const prefix = 'studio-video-'
const idPattern = /^[0-9a-f]{32}$/
let clip, title, result, busy = false, played = false
let hasVoice = false

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: 'POST',
    headers: {'Content-Type': body instanceof Blob ? 'application/octet-stream' : 'application/json'},
    body: body instanceof Blob ? body : JSON.stringify(body)
  }
  const response = await fetch('/api/' + path, options)
  if (!response.headers.get('Content-Type')?.includes('application/json')) throw Error('Restart Studio and try again.')
  const data = await response.json()
  if (!response.ok || data.error) throw Error(data.error || 'Studio request failed.')
  return data
}

async function job(path, body, status) {
  const {key} = await request(path, body)
  for (;;) {
    await new Promise(resolve => setTimeout(resolve, 750))
    const data = await request('jobs/' + key)
    if (data.clip || data.url) return data
    status.textContent = data.status + '…'
  }
}

function settings() {
  const ticks = id => $(id).validity.valid ? Math.round($(id).valueAsNumber * 10) : null
  return {
    source: clip.source, start: ticks('start'), end: ticks('end'),
    frame: $('frame').value, audio: $('audio').value, music: $('music').value,
    lines: lines.map(id => $(id).value.trim())
  }
}

function save() {
  const edit = settings()
  if (edit.start === null || edit.end === null) return
  const draft = {title, edit, post: $('post').value, result}
  try {
    localStorage.setItem(prefix + clip.source, JSON.stringify(draft))
    const ids = recent().filter(id => id !== clip.source)
    localStorage.setItem(prefix + 'recent', JSON.stringify([clip.source, ...ids].slice(0, 12)))
    $('savedNote').textContent = 'Edit saved in this browser · Approval is for this review only.'
  } catch {
    $('savedNote').textContent = 'Browser storage unavailable. Keep this page open until you download.'
  }
}

function recent() {
  try {
    const ids = JSON.parse(localStorage.getItem(prefix + 'recent'))
    return Array.isArray(ids) ? ids.filter(id => idPattern.test(id)) : []
  } catch { return [] }
}

function saved(id) {
  try { return JSON.parse(localStorage.getItem(prefix + id)) }
  catch { return null }
}

function listRecent() {
  for (const id of recent()) {
    const item = saved(id)
    if (!item) continue
    const link = document.createElement('a')
    link.href = '/cut#' + id
    link.onclick = event => {
      event.preventDefault()
      if (!busy) resume(id)
    }
    const label = document.createElement('span')
    label.textContent = item.title
    const open = document.createElement('small')
    open.textContent = 'Open edit →'
    link.append(label, open)
    $('recent').lastElementChild.append(link)
    $('recent').hidden = false
  }
}

function setBusy(state) {
  busy = state
  $('pick').disabled = $('sample').disabled = $('settings').disabled = state
}

function showTimes(start, end) {
  $('start').value = (start / 10).toFixed(1)
  $('end').value = (end / 10).toFixed(1)
}

function openClip(info, item) {
  clip = info
  title = item.title
  result = item.result
  history.replaceState(null, '', '/cut#' + clip.source)
  $('landing').hidden = true
  $('workspace').hidden = $('another').hidden = false
  $('name').textContent = title
  $('meta').textContent = (clip.duration / 10).toFixed(1) + ' s source · ' +
    (clip.audio ? 'Original audio detected' : 'No audio track') + ' · On device'
  $('frames').src = '/cuts/' + clip.source + '/strip.jpg'
  $('duration').textContent = Math.floor(clip.duration / 600) + ':' +
    String(Math.floor(clip.duration / 10) % 60).padStart(2, '0')
  $('start').max = (clip.duration - 10) / 10
  $('end').max = clip.duration / 10
  $('audio').options[0].disabled = !clip.audio
  $('voices').disabled = !hasVoice
  const edit = item.edit
  showTimes(edit.start, edit.end)
  for (const id of ['audio','music','frame']) $(id).value = edit[id]
  lines.forEach((id, i) => $(id).value = edit.lines[i])
  $('captions').open = edit.lines.some(Boolean)
  $('post').value = item.post
  refresh()
  window.scrollTo(0, 0)
}

async function resume(id) {
  setBusy(true)
  try {
    const item = saved(id)
    if (!item) throw Error('No saved edit in this browser. Choose your video again.')
    const info = await request('clips/' + id)
    setBusy(false)
    openClip({...info, source:id}, item)
  } catch (error) {
    $('progress').textContent = error.message
    setBusy(false)
  }
}

async function importVideo(file) {
  if (busy) return
  setBusy(true)
  try {
    if (!file) {
      const sample = await fetch('/just-a-tap.mp4')
      if (!sample.ok) throw Error('Studio sample unavailable.')
      file = new File([await sample.blob()], 'Just a tap.mp4')
    }
    if (!/\.(mp4|mov|m4v)$/i.test(file.name) || !file.size || file.size > 512 * 1024**2)
      throw Error('Choose a non-empty MP4 or MOV up to 512 MB.')
    $('progress').textContent = 'Reading your video on this device…'
    const {clip:info} = await job('import', file, $('progress'))
    const edit = {start:info.start, end:info.end, audio:info.audio ? 'original' : 'mute',
      music:'silent', frame:'fill', lines:['','','']}
    setBusy(false)
    openClip(info, {title:file.name.replace(/\.[^.]+$/, ''), edit, post:'A moment worth replaying. 🎬'})
    await build()
  } catch (error) {
    $('progress').textContent = error.message
  } finally { setBusy(false) }
}

$('pick').onclick = () => $('file').click()
$('file').onchange = e => {
  if (e.target.files.length) importVideo(e.target.files[0])
  e.target.value = ''
}
$('sample').onclick = () => importVideo()
$('drop').ondragover = e => { e.preventDefault(); $('drop').classList.add('over') }
$('drop').ondragleave = () => $('drop').classList.remove('over')
$('drop').ondrop = e => {
  e.preventDefault()
  $('drop').classList.remove('over')
  if (e.dataTransfer.files.length === 1) importVideo(e.dataTransfer.files[0])
  else $('progress').textContent = 'Choose one video at a time.'
}

function review() {
  $('approved').disabled = !played
  $('actions').hidden = !played || !$('approved').checked
  $('copy').disabled = !$('post').value.trim()
}

function updateTimeline({start, end}) {
  const width = end - start
  const valid = start !== null && end !== null && width >= 10 && width <= 300
  $('length').textContent = valid ? (width / 10).toFixed(1) + ' s' : ''
  $('selection').hidden = !valid
  $('slide').disabled = !valid || width === clip.duration
  $('trimNote').classList.toggle('warning', !valid)
  $('trimNote').textContent = !valid ? 'Choose 1–30 seconds within the source video.' :
    (start === clip.start && end === clip.end ? 'Suggested from motion' + (clip.audio ? ' and sound. ' : '. ') : '') +
    (width === clip.duration ? 'Adjust the start or end to shorten it.' : 'Drag across the strip to move the cut.')
  if (!valid) return false
  $('selection').style.left = start / clip.duration * 100 + '%'
  $('selection').style.width = width / clip.duration * 100 + '%'
  $('slide').max = clip.duration - width
  $('slide').value = start
  return true
}

function updateAudio(edit) {
  const voiced = !['original', 'mute'].includes(edit.audio)
  let text = ''
  if (voiced) {
    text = 'Kokoro replaces the original sound. Use a 10-second cut with all three captions.'
    $('captions').open = true
  } else if (edit.audio === 'original') {
    text = edit.music === 'silent' ? 'Keeps speech and background sound.' : 'Music plays quietly under your original audio.'
  } else {
    text = (clip.audio ? 'Original audio removed. ' : 'No audio track. ') +
      (edit.music === 'silent' ? 'The cut will be silent.' : 'Only music will play.')
  }
  if (!hasVoice) text += ' Kokoro is unavailable on this device.'
  $('audioNote').textContent = text
  return !voiced || (hasVoice && edit.end - edit.start === 100 && edit.lines.every(Boolean))
}

function refresh() {
  const edit = settings()
  const valid = updateTimeline(edit)
  const audioOK = updateAudio(edit)
  const current = result?.signature === JSON.stringify(edit) && /^\/cuts\/[a-f0-9]{32}\/reel\.mp4$/.test(result.url)
  $('approved').checked = false
  $('reviewCheck').hidden = preview.hidden = !current
  $('placeholder').hidden = $('build').hidden = current
  $('build').disabled = busy || !valid || !audioOK
  if (current) {
    if (preview.getAttribute('src') !== result.url) {
      played = false
      preview.src = result.url
    }
    $('get').href = result.url
    $('get').download = title + '-reel.mp4'
    $('info').textContent = 'Play and check the cut and caption before approving.'
  } else {
    played = false
    preview.pause()
    preview.removeAttribute('src')
    preview.load()
    $('get').removeAttribute('href')
    $('placeholder').lastElementChild.textContent = busy ? 'Building your cut…' : 'Preview your changes'
    $('info').textContent = !valid ? 'Check your trim points.' : !audioOK ?
      'Check the voiceover requirements.' : 'Build to review this version.'
  }
  review()
  save()
}

async function build() {
  if (busy || $('build').disabled) return
  const edit = settings()
  setBusy(true)
  $('build').hidden = true
  $('placeholder').lastElementChild.textContent = 'Building your cut…'
  $('info').textContent = 'Starting local render…'
  try {
    const {url} = await job('cut', edit, $('info'))
    result = {url, signature: JSON.stringify(edit)}
    setBusy(false)
    refresh()
  } catch (error) {
    setBusy(false)
    refresh()
    $('info').textContent = error.message
  }
}

$('settings').oninput = e => {
  if (e.target.id === 'slide') {
    const {start, end} = settings()
    const pos = $('slide').valueAsNumber
    showTimes(pos, pos + end - start)
  }
  refresh()
}
$('reset').onclick = () => { showTimes(clip.start, clip.end); refresh() }
$('post').oninput = () => { $('approved').checked = false; review(); save() }
$('build').onclick = build
preview.onplaying = () => {
  if (preview.hidden) return
  played = true
  $('info').textContent = 'Check framing, sound and the post caption.'
  review()
}
preview.onerror = () => {
  if (preview.hidden) return
  result = null
  refresh()
  $('info').textContent = 'Preview unavailable. Build again or use a browser with H.264 playback.'
}
$('approved').onchange = review
$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText($('post').value)
    $('copy').textContent = 'Copied'
    setTimeout(() => $('copy').textContent = 'Copy caption', 1500)
  } catch {
    $('post').focus()
    $('post').select()
    $('info').textContent = 'Caption selected. Use your keyboard to copy.'
  }
}

try {
  hasVoice = (await request('status')).voice
  listRecent()
  const id = location.hash.slice(1)
  if (idPattern.test(id)) await resume(id)
} catch { $('progress').textContent = 'Studio unavailable. Restart studio.py.' }
