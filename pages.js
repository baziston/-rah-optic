(function(){
  const pages=[...document.querySelectorAll('.site-page')];
  const links=[...document.querySelectorAll('[data-page]')];
  const navLinks=[...document.querySelectorAll('#mainNav a')];

  function syncNav(name){
    navLinks.forEach(a=>{
      const on=a.dataset.page===name;
      a.classList.toggle('active',on);
      if(on) a.setAttribute('aria-current','page'); else a.removeAttribute('aria-current');
    });
    document.querySelectorAll('.nav-dropdown').forEach(drop=>{
      const trigger=drop.querySelector('.nav-drop-trigger');
      drop.classList.toggle('has-active',!!drop.querySelector('a.active'));
      drop.classList.remove('open');
      if(trigger) trigger.setAttribute('aria-expanded','false');
    });
    document.querySelectorAll('.nav-dropdown-menu a').forEach(a=>{
      a.classList.toggle('is-active',a.dataset.page===name);
    });
  }

  function showPage(name){
    if(!pages.some(p=>p.dataset.route===name)) name='home';
    pages.forEach(p=>p.classList.toggle('active',p.dataset.route===name));
    syncNav(name);
    document.getElementById('mainNav').classList.remove('open');
    document.body.classList.remove('nav-open');
    if(history.replaceState) history.replaceState(null,'','#'+name);
    return name;
  }

  function scrollToBlock(id){
    const el=document.getElementById(id);
    if(!el) return;
    const top=el.getBoundingClientRect().top+window.pageYOffset-96;
    window.scrollTo({top:Math.max(0,top),behavior:'auto'});
  }

  links.forEach(a=>a.addEventListener('click',e=>{
    const page=a.dataset.page;
    if(!page) return;
    e.preventDefault();
    const current=document.querySelector('.site-page.active');
    const sameRoute=!!current&&current.dataset.route===page;
    showPage(page);
    if(a.dataset.category&&window.rahCatalog) window.rahCatalog.setCategory(a.dataset.category);
    if(a.dataset.lensFilter&&window.rahCatalog) window.rahCatalog.setLens(a.dataset.lensFilter);
    if(a.dataset.scroll){
      requestAnimationFrame(()=>scrollToBlock(a.dataset.scroll));
    }else if(sameRoute&&a.dataset.category){
      requestAnimationFrame(()=>scrollToBlock('products'));
    }else if(!sameRoute){
      window.scrollTo({top:0,behavior:'auto'});
    }
  }));

  const initial=location.hash.replace('#','');
  showPage(initial||'home');
  window.addEventListener('hashchange',()=>{
    const name=location.hash.replace('#','')||'home';
    const current=document.querySelector('.site-page.active');
    if(current&&current.dataset.route===name) return;
    showPage(name);
    window.scrollTo({top:0,behavior:'auto'});
  });

  document.addEventListener('keydown',e=>{
    if(e.key!=='Escape') return;
    document.getElementById('mainNav').classList.remove('open');
    document.body.classList.remove('nav-open');
    document.querySelectorAll('.nav-dropdown').forEach(drop=>{
      drop.classList.remove('open');
      const trigger=drop.querySelector('.nav-drop-trigger');
      if(trigger) trigger.setAttribute('aria-expanded','false');
    });
  });

  window.rahGoTo=function(name){
    showPage(name);
    window.scrollTo({top:0,behavior:'auto'});
  };
})();
