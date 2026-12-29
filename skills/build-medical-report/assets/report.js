const filters=document.querySelector('.filters')
filters.style.display='flex'
for(const b of filters.children)b.onclick=()=>{
  for(const item of filters.children)item.setAttribute('aria-pressed',String(item===b))
  for(const row of document.querySelectorAll('[data-status]'))row.hidden=!!b.value&&row.dataset.status!==b.value
}
function reveal(){
  const item=document.getElementById(location.hash.slice(1))
  if(item?.matches('details')){item.open=true;item.scrollIntoView()}
}
window.addEventListener('hashchange',reveal)
document.querySelectorAll('.context a').forEach(a=>a.onclick=()=>{document.getElementById(a.hash.slice(1)).open=true})
reveal()
const dialog=document.querySelector('dialog'), pair=dialog.querySelector('.pair')
for(const button of document.querySelectorAll('.zoom')){
  button.disabled=false
  button.onclick=()=>{
    const panel=button.closest('article')
    const tiles=[...panel.querySelectorAll('.zoom')]
    const idx=tiles.indexOf(button)
    dialog.querySelector('h3').textContent=panel.querySelector('h3').innerText
    dialog.querySelector('p').textContent=panel.querySelector('.limit').innerText
    dialog.querySelector('input').checked=true
    dialog.querySelector('label').hidden=!panel.querySelector('svg')
    pair.replaceChildren()
    for(const pos of tiles.length===1?[0]:idx?[idx-1,idx]:[0,1]){
      const fig=document.createElement('figure'), select=document.createElement('select')
      select.setAttribute('aria-label','Exam '+(pair.children.length+1))
      tiles.forEach((b,i)=>select.add(new Option(b.getAttribute('aria-label'),i)))
      select.selectedIndex=pos
      select.onchange=()=>{
        const tile=tiles[select.selectedIndex]
        const caption=tile.parentElement.querySelector('small').cloneNode(true)
        fig.replaceChildren(select,tile.firstElementChild.cloneNode(true),caption)
      }
      select.onchange()
      pair.append(fig)
    }
    dialog.showModal()
  }
}
