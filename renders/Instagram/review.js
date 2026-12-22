const $ = query => document.querySelector(query)
const videos = [...document.querySelectorAll('.item')]
let current = 0
if (location.protocol !== 'file:') $('#editor').hidden = false

function select(index) {
  const item = videos[index]
  if (!item) return
  current = index
  const {slug, title, caption, kind} = item.dataset
  videos.forEach(v => v.removeAttribute('aria-current'))
  item.setAttribute('aria-current','true')
  if (innerWidth <= 930) {
    $('nav').scrollLeft = item.offsetLeft - $('nav').offsetLeft
  }
  $('video').pause()
  $('video').poster = slug+'.jpg'
  $('video').src = slug+'.mp4'
  $('#counter').textContent = 'Reel ' + (index+1) + ' of ' + videos.length
  $('h2').textContent = title
  $('#type').textContent = kind + ' · 10 seconds · 9:16'
  $('#text').textContent = caption
  $('#copy').textContent = 'Copy caption'
  $('#save').href = slug+'.mp4'
  $('#save').download = slug+'.mp4'
  $('#prev').disabled = index === 0
  $('#next').disabled = index === videos.length-1
  history.replaceState(null, '', '#' + slug)
}
videos.forEach((v,i) => v.onclick = e => { e.preventDefault(); select(i) })
$('#prev').onclick = () => select(current-1)
$('#next').onclick = () => select(current+1)
$('#copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText($('#text').textContent)
    $('#copy').textContent = 'Copied'
  } catch {
    const selection = getSelection()
    selection.selectAllChildren($('#text'))
    $('#copy').textContent = 'Selected · use Copy'
  }
}
select(Math.max(0, videos.findIndex(v => v.dataset.slug === location.hash.slice(1))))
