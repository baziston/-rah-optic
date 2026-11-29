(function(){
  const pages=[...document.querySelectorAll('.site-page')];
  const links=[...document.querySelectorAll('[data-page]')];
  function showPage(name){
    if(!pages.some(p=>p.dataset.route===name)) name='home';
    pages.forEach(p=>p.classList.toggle('active',p.dataset.route===name));
    document.querySelectorAll('#mainNav a').forEach(a=>a.classList.toggle('active',a.dataset.page===name));
    document.getElementById('mainNav').classList.remove('open');
    window.scrollTo({top:0,behavior:'smooth'});
    if(history.replaceState) history.replaceState(null,'','#'+name);
  }
  links.forEach(a=>a.addEventListener('click',e=>{
    const page=a.dataset.page;
    if(page){e.preventDefault();showPage(page);}
  }));
  const initial=location.hash.replace('#','');
  showPage(initial||'home');
  window.addEventListener('hashchange',()=>showPage(location.hash.replace('#','')||'home'));
})();
