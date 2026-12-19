const $ = id => document.getElementById(id)
const stories = await (await fetch('/episodes.json')).json()
const api = await (await fetch('/api/status')).json()
const labels = ['Hook','Build','Reveal']
const durations = [2,6,2]
const character = 'Rio, a fictional 26-year-old man with warm brown skin, wavy black hair, a black tee and thin silver chain'
const style = ['Expressive high-end 3D cartoon, cinematic lighting, tactile fur. Start mid-action.',
  'Expressive high-end 3D cartoon, cinematic lighting, tactile fur. Follow the subject at eye level.',
  'Photorealistic candid phone footage, natural proportions and light, slight handheld motion, authentic fur. No CGI look.']
let index=0, busy=false, story
const key=()=> 'rio-v1-'+index
const cards = labels.map((label,i)=>{
  const card=$('shot').content.firstElementChild.cloneNode(true)
  card.querySelector('b').textContent=label
  card.querySelector('small').textContent=i===2?'Photoreal':'3D cartoon'
  card.querySelector('time').textContent=['0–2s','2–8s','8–10s'][i]
  $('shots').append(card)
  return card
})

function read(){
  for(const name of ['title','place','cat','post','mood']) story[name]=$(name).value
  story.reference=index===0 && $('ref').checked
  story.shots=cards.map(c=>[c.querySelector('input').value,c.querySelector('textarea').value])
  localStorage.setItem(key(),JSON.stringify(story))
  return story
}
function showReference(){
  $('refBox').hidden=index!==0
  $('render').hidden=!story.reference
  $('shots').classList.toggle('plain',!story.reference)
  cards.forEach((card,i)=>card.querySelector('.still').textContent=story.reference?'':'0'+(i+1))
  $('characterLabel').textContent=story.cat.split(',')[0].slice(0,20)
}
function watch(url,label,message){
  $('preview').textContent=label
  $('info').textContent=message
  $('video').src=url
  $('download').href=url
  $('download').download='devrani-day-'+(index+1)+'.mp4'
  $('download').hidden=false
}
function openDay(i){
  index=i
  const [title,place,...shots]=stories[i]
  story=JSON.parse(localStorage.getItem(key())) || {title,place,shots,cat:character,reference:i===0,mood:'bounce',
    post:shots[0][0]+' 🎬\nRio • Episode '+(i+1)+'\nAn original AI story, including the realistic ending.'}
  for(const name of ['title','place','cat','post','mood']) $(name).value=story[name]
  $('day').textContent='Rio  /  Day 0'+(i+1)+' of 07'
  $('ref').checked=story.reference
  cards.forEach((card,j)=>{
    card.querySelector('input').value=story.shots[j][0]
    card.querySelector('textarea').value=story.shots[j][1]
  })
  showReference()
  if(story.result) watch(story.result.url,story.result.name,story.result.status)
  else {
    watch('/pilot.mp4','Pilot example',i===0?'Still frames with timed captions and music':'Day 1 sample · Generate motion for this story')
    $('download').hidden=i!==0
  }
  $('modal').close()
}
document.querySelector('section').oninput=e=>{
  if(e.target.id!=='post' && e.target.id!=='title'){
    delete story.result
    $('info').textContent='Edits saved · Video shows the previous version'
    $('download').hidden=true
  }
  read()
  showReference()
}
function dialog(title,description){
  $('modalTitle').textContent=title
  const p=document.createElement('p')
  p.textContent=description
  $('body').replaceChildren(p)
  $('modal').showModal()
}
function action(text,fn){
  const button=document.createElement('button')
  button.className='option'
  button.textContent=text
  button.onclick=fn
  $('body').append(button)
}
$('close').onclick=()=>$('modal').close()
$('week').onclick=()=>{
  dialog('Rio · Season one','Choose a story to edit. Each day saves separately in this browser.')
  stories.forEach((s,i)=>action('0'+(i+1)+'   /   '+(JSON.parse(localStorage.getItem('rio-v1-'+i))?.title || s[0]),()=>openDay(i)))
}
function plan(){
  read()
  return {captions:story.shots.map(s=>s[0]),mood:story.mood,reference:story.reference,
    prompts:story.shots.map((s,i)=>[style[i],i===2?'Avoid recognizable faces. Show the result of the action.':story.cat+'.',story.place+'.',s[1],'Vertical 9:16. One continuous shot, no lettering or watermarks.'].join(' '))}
}
$('pack').onclick=()=>{
  const data=plan()
  const file=[story.title,...data.prompts.map((p,i)=>labels[i]+' · '+durations[i]+'s\n'+p+'\nCaption — '+data.captions[i]),'Score — '+story.mood,story.post]
  const link=document.createElement('a')
  link.download='devrani-day-'+(index+1)+'.txt'
  link.href=URL.createObjectURL(new Blob([file.join('\n\n')],{type:'text/plain'}))
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
$('copy').onclick=async()=>{
  await navigator.clipboard.writeText($('post').value)
  $('copy').textContent='Copied'
  setTimeout(()=>$('copy').textContent='Copy caption',1500)
}
async function render(mode){
  if(busy)return
  $('modal').close()
  const data={...plan(),mode,approve:mode==='motion'}
  busy=true
  const controls=document.querySelectorAll('input,textarea,select,button')
  controls.forEach(c=>c.disabled=true)
  $('info').textContent='Starting render…'
  try{
    const reply=await fetch('/api/render',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
    const job=await reply.json()
    if(job.error)throw new Error(job.error)
    while(true){
      await new Promise(resolve=>setTimeout(resolve,1400))
      const state=await (await fetch('/api/jobs/'+job.key)).json()
      if(state.error)throw new Error(state.error)
      if(state.url){
        const name=mode==='motion'?'AI motion':'Still preview'
        story.result={url:state.url,name,status:'Ready to save · 10 seconds'}
        read()
        watch(state.url,name,story.result.status)
        break
      }
      $('info').textContent=state.status+'…'
    }
  }catch(e){$('info').textContent=e.message}
  finally{busy=false;controls.forEach(c=>c.disabled=false)}
}
$('render').onclick=()=>render('preview')
$('animate').onclick=()=>{
  if(!api.ready){
    dialog('Connect a video model','Set FAL_KEY in the server environment and restart Studio. No key goes in this page. You can export prompts now or rebuild the pilot with still frames for free.')
    action('View fal setup and pricing ↗',()=>window.open('https://fal.ai/models/minimax/h3-max-turbo/image-to-video/api','_blank','noopener'))
    return
  }
  dialog('Generate three clips?', 'Send your prompts'+(story.reference?' and the three pilot frames':'')+' to fal for MiniMax H3 Max Turbo at 768p. Estimated cost $0.40 for 10 seconds. Actual billed duration may vary. Each new run incurs charges. Stay on this page until the edit finishes.')
  action('Confirm paid render',()=>render('motion'))
}
openDay(0)


