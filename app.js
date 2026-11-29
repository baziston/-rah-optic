const products = [
 {id:1,name:"فریم کلاسیک شماره ۰۱",desc:"فریم طبی · طراحی روزمره",kind:"glasses",discount:true},
 {id:2,name:"فریم مینیمال شماره ۰۲",desc:"فریم طبی · سبک و ساده",kind:"glasses",discount:true},
 {id:3,name:"فریم مدرن شماره ۰۳",desc:"فریم طبی · طراحی ویژه",kind:"glasses",discount:false},
 {id:4,name:"فریم کودک شماره ۰۴",desc:"فریم کودک · راحت و سبک",kind:"glasses",discount:false},
 {id:5,name:"عدسی تک‌دید",desc:"عدسی طبی تک‌دید",kind:"lens",discount:false},
 {id:6,name:"عدسی آنتی‌رفلکس",desc:"کاهش بازتاب نور",kind:"lens",discount:true},
 {id:7,name:"عدسی فتوکرومیک",desc:"تغییر تیرگی متناسب با نور",kind:"lens",discount:false},
 {id:8,name:"عدسی بلوکنترل",desc:"دارای پوشش کنترل نور آبی",kind:"lens",discount:false},
 {id:11,name:"اسپری تمیزکننده عینک",desc:"برای پاکیزگی روزمره لنز و فریم",kind:"accessory",discount:false},
 {id:12,name:"دستمال میکروفایبر",desc:"تمیزکاری ملایم و بدون پرز",kind:"accessory",discount:true},
 {id:13,name:"قاب نگهداری عینک",desc:"محافظت از فریم در زمان حمل",kind:"accessory",discount:false},
 {id:14,name:"بند نگهدارنده عینک",desc:"کاربردی برای استفاده روزمره",kind:"accessory",discount:false}
];
let cart = [];
const fa = n => new Intl.NumberFormat('fa-IR').format(n);
function card(p){return `<article class="product-card"><div class="product-image"><span class="glasses-art"></span>${p.discount?'<span class="product-tag">تخفیف ویژه</span>':''}</div><h3>${p.name}</h3><p>${p.desc}</p><div class="product-foot"><span class="price-note">قیمت در زمان ثبت کالا درج می‌شود</span><button class="add-btn" onclick="addToCart(${p.id})">افزودن به سبد خرید</button></div></article>`}
document.getElementById('regularProducts').innerHTML=products.filter(p=>!p.discount&&p.kind==='glasses').map(card).join('');
document.getElementById('discountProducts').innerHTML=products.filter(p=>p.discount&&p.kind==='glasses').map(card).join('');
document.getElementById('lensProductGrid').innerHTML=products.filter(p=>p.kind==='lens').map(card).join('');
document.getElementById('accessoryProducts').innerHTML=products.filter(p=>p.kind==='accessory').map(card).join('');
document.getElementById('homeDiscountProducts').innerHTML=products.filter(p=>p.discount).slice(0,4).map(card).join('');
const homeRandom=[...products].sort(()=>Math.random()-.5).slice(0,4);
document.getElementById('homeRandomProducts').innerHTML=homeRandom.map(card).join('');
function toast(msg){const t=document.getElementById('toast');t.textContent=msg;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2200)}
function addToCart(id){const p=products.find(x=>x.id===id);const found=cart.find(x=>x.id===id);if(found)found.qty++;else cart.push({...p,qty:1});renderCart();toast('محصول به سبد خرید اضافه شد.')}
function removeFromCart(id){cart=cart.filter(x=>x.id!==id);renderCart()}
function renderCart(){document.getElementById('cartCount').textContent=fa(cart.reduce((s,p)=>s+p.qty,0));const box=document.getElementById('cartItems');box.innerHTML=cart.length?cart.map(p=>`<div class="cart-line"><span>${p.name}<br><small>تعداد: ${fa(p.qty)}</small></span><button onclick="removeFromCart(${p.id})">حذف</button></div>`).join(''):'<p class="empty-cart">سبد خرید شما هنوز خالی است.</p>';document.getElementById('cartTotal').textContent=cart.length?'قیمت پس از ثبت قیمت کالاها محاسبه می‌شود':'سبد خرید خالی است'}
const drawer=document.getElementById('cartDrawer'),backdrop=document.getElementById('drawerBackdrop');
function openCart(){drawer.classList.add('open');backdrop.classList.add('show')}
function closeCart(){drawer.classList.remove('open');backdrop.classList.remove('show')}
document.getElementById('cartOpen').addEventListener('click',openCart);document.getElementById('cartClose').addEventListener('click',closeCart);backdrop.addEventListener('click',closeCart);
document.getElementById('menuToggle').addEventListener('click',()=>document.getElementById('mainNav').classList.toggle('open'));
document.querySelectorAll('.nav-drop-trigger').forEach(btn=>btn.addEventListener('click',e=>{e.stopPropagation();const parent=btn.closest('.nav-dropdown');document.querySelectorAll('.nav-dropdown').forEach(item=>{if(item!==parent){item.classList.remove('open');item.querySelector('.nav-drop-trigger').setAttribute('aria-expanded','false')}});parent.classList.toggle('open');btn.setAttribute('aria-expanded',parent.classList.contains('open')?'true':'false')}));
document.addEventListener('click',e=>{if(!e.target.closest('.nav-dropdown'))document.querySelectorAll('.nav-dropdown').forEach(item=>{item.classList.remove('open');item.querySelector('.nav-drop-trigger').setAttribute('aria-expanded','false')})});
document.querySelectorAll('#mainNav a').forEach(a=>a.addEventListener('click',()=>{document.getElementById('mainNav').classList.remove('open');document.querySelectorAll('.nav-dropdown').forEach(item=>item.classList.remove('open'))}));
document.getElementById('searchToggle').addEventListener('click',()=>document.getElementById('searchPanel').classList.toggle('show'));
document.getElementById('searchBtn').addEventListener('click',()=>{const q=document.getElementById('searchInput').value.trim();if(!q)return toast('عبارت موردنظر را وارد کنید.');const found=products.filter(p=>(p.name+' '+p.desc).includes(q));toast(found.length?`${fa(found.length)} محصول پیدا شد؛ در نسخه فروشگاهی نتایج جست‌وجو کامل می‌شود.`:'محصولی با این عبارت پیدا نشد.')});
document.getElementById('checkoutBtn').addEventListener('click',()=>toast('اتصال ثبت سفارش و درگاه پرداخت در مرحله ووکامرس انجام می‌شود.'));

// Basic local virtual try-on preview (manual frame sizing; not AI face tracking)
const faceUpload = document.getElementById('faceUpload');
const facePreview = document.getElementById('facePreview');
const tryonPlaceholder = document.getElementById('tryonPlaceholder');
const tryonGlasses = document.getElementById('tryonGlasses');
const frameSize = document.getElementById('frameSize');
const tryonFrame = document.getElementById('tryonFrame');
let faceObjectUrl = null;
faceUpload.addEventListener('change', (event) => {
  const file = event.target.files && event.target.files[0];
  if (!file) return;
  if (!file.type.startsWith('image/')) return toast('لطفاً یک تصویر معتبر انتخاب کنید.');
  if (faceObjectUrl) URL.revokeObjectURL(faceObjectUrl);
  faceObjectUrl = URL.createObjectURL(file);
  facePreview.src = faceObjectUrl;
  facePreview.hidden = false;
  tryonPlaceholder.hidden = true;
  tryonGlasses.hidden = false;
  toast('تصویر انتخاب شد؛ اندازه فریم را تنظیم کنید.');
});
frameSize.addEventListener('input', () => { tryonGlasses.style.width = `${Number(frameSize.value) * 1.2}px`; });
tryonFrame.addEventListener('change', () => {
  tryonGlasses.classList.remove('round','square');
  if (tryonFrame.value === 'round') tryonGlasses.classList.add('round');
  if (tryonFrame.value === 'square') tryonGlasses.classList.add('square');
});

// Smart style advisor: catalog-tag matching prototype.
// Face-shape selection is user-entered in this build; automated image analysis is a later integration.
const advisorCatalog = [
 {id:1,name:"فریم کلاسیک شماره ۰۱",kind:"optical",style:["classic","minimal"],shapes:["oval","round","heart"],type:"فریم طبی"},
 {id:2,name:"فریم مینیمال شماره ۰۲",kind:"optical",style:["minimal","classic"],shapes:["oval","square","long"],type:"فریم طبی"},
 {id:3,name:"فریم مدرن شماره ۰۳",kind:"optical",style:["bold","sport"],shapes:["round","oval","long"],type:"فریم طبی"},
 {id:4,name:"فریم کودک شماره ۰۴",kind:"optical",style:["sport"],shapes:["oval","round"],type:"فریم کودک"},
 {id:9,name:"فریم آفتابی کلاسیک ۰۵",kind:"sun",style:["classic","bold"],shapes:["round","heart","oval"],type:"عینک آفتابی"},
 {id:10,name:"فریم آفتابی مینیمال ۰۶",kind:"sun",style:["minimal","sport"],shapes:["square","long","oval"],type:"عینک آفتابی"}
];
const shapeLabels={oval:"بیضی",round:"گرد",square:"مربعی",heart:"قلبی",long:"کشیده",unsure:"نامشخص"};
const styleLabels={all:"متنوع",classic:"کلاسیک و رسمی",minimal:"ظریف و مینیمال",sport:"اسپرت و روزمره",bold:"خاص و جسورانه"};
const advisorPhoto=document.getElementById('advisorPhoto');
advisorPhoto.addEventListener('change',e=>{
 const file=e.target.files&&e.target.files[0];
 if(!file)return;
 if(!file.type.startsWith('image/'))return toast('لطفاً تصویر معتبر انتخاب کنید.');
 const old=document.getElementById('advisorPhotoStatus');
 if(old)old.remove();
 const note=document.createElement('span');note.id='advisorPhotoStatus';note.className='advisor-photo-ready';note.textContent='تصویر انتخاب شد؛ در این نسخه تحلیل خودکار تصویر هنوز فعال نیست.';
 advisorPhoto.parentElement.appendChild(note);
});
document.getElementById('getRecommendations').addEventListener('click',()=>{
 const shape=document.getElementById('faceShape').value;
 const style=document.getElementById('stylePreference').value;
 const kind=document.getElementById('productPreference').value;
 let candidates=advisorCatalog.filter(p=>(kind==='all'||p.kind===kind));
 if(shape!=='unsure') candidates=candidates.filter(p=>p.shapes.includes(shape));
 if(style!=='all') candidates=candidates.filter(p=>p.style.includes(style));
 if(!candidates.length)candidates=advisorCatalog.filter(p=>(kind==='all'||p.kind===kind));
 const results=document.getElementById('advisorResults');
 const reason=shape==='unsure'?'بر اساس سبک انتخابی شما':`هماهنگ با فرم صورت ${shapeLabels[shape]}`;
 results.innerHTML=`<div class="advisor-results-head"><strong>پیشنهادهای راه اپتیک برای شما</strong><span>${reason}</span></div><div class="advisor-match-list">${candidates.slice(0,4).map(p=>`<article class="advisor-match"><div class="advisor-match-art"><span class="glasses-art"></span></div><h4>${p.name}</h4><p>${p.type} · ${styleLabels[style]}</p><button onclick="toast('برای نمایش جزئیات این کالا باید به فهرست محصولات واقعی متصل شویم.')">مشاهده پیشنهاد</button></article>`).join('')}</div><p class="advisor-disclaimer">این پیشنهادها بر اساس برچسب‌های نمونه کاتالوگ و انتخاب‌های شما ساخته شده‌اند. تناسب فریم به سلیقه، اندازه واقعی فریم و اندازه صورت نیز بستگی دارد.</p>`;
});


// Rotating homepage campaign banners: change every ten seconds.
const heroSlides=[...document.querySelectorAll('.hero-slide')];
const heroDots=[...document.querySelectorAll('.hero-dots button')];
let heroIndex=0;
function showHeroSlide(index){heroIndex=index;heroSlides.forEach((el,i)=>el.classList.toggle('active',i===index));heroDots.forEach((el,i)=>el.classList.toggle('active',i===index));}
if(heroSlides.length){setInterval(()=>showHeroSlide((heroIndex+1)%heroSlides.length),10000);heroDots.forEach((dot,i)=>dot.addEventListener('click',()=>showHeroSlide(i)));}

// Repair request form is a local UI demonstration only; no data is transmitted.
const repairPhoto=document.getElementById('repairPhoto');
if(repairPhoto){repairPhoto.addEventListener('change',()=>{
 const files=[...repairPhoto.files];
 const invalid=files.find(f=>!f.type.startsWith('image/')||f.size>5*1024*1024);
 const status=document.getElementById('repairPhotoNames');
 if(invalid){repairPhoto.value='';status.textContent='فایل نامعتبر است؛ فقط تصویر تا حجم ۵ مگابایت انتخاب کنید.';return;}
 status.textContent=files.length?files.map(f=>f.name).join('، '):'هنوز تصویری انتخاب نشده است.';
});
 document.getElementById('repairForm').addEventListener('submit',e=>{
  e.preventDefault();
  const phone=document.getElementById('repairPhone').value.trim();
  if(!/^[+0-9۰-۹٠-٩\s-]{8,16}$/.test(phone)){document.getElementById('repairFormStatus').textContent='لطفاً شماره تماس معتبر وارد کنید.';return;}
  document.getElementById('repairFormStatus').textContent='فرم از نظر ظاهری کامل شد. در نسخه واقعی، پس از اتصال سامانه سفارش، درخواست برای تیم راه اپتیک ارسال می‌شود؛ در این پیش‌نمایش هیچ اطلاعاتی ارسال یا ذخیره نشده است.';
 });
}
