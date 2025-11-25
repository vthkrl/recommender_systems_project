
// main.js
function submitOnboard(){
  const selects = document.querySelectorAll(".rating-select");
  let data = {};
  selects.forEach(s => {
    const val = s.value;
    if(val && val !== "0"){
      data[s.dataset.mid] = val;
    }
  });
  axios.post('/onboard', data)
    .then(res => window.location = '/swipe');
}

// Swipe logic
let current = null;
function loadNext(){
  axios.get('/swipe/next').then(resp => {
    if(resp.data.done){
      alert("No more recommendations for now!");
      return;
    }
    current = resp.data;
    document.getElementById('poster').src = current.poster_url || 'https://via.placeholder.com/300x450?text=No+Image';
    document.getElementById('title').innerText = current.title;
    document.getElementById('genres').innerText = current.genres || '';
    document.getElementById('movie-card').style.display = 'block';
    document.getElementById('rate-select').value = "0";
  });
}

document.addEventListener('DOMContentLoaded', ()=>{
  if(window.location.pathname === '/swipe'){
    loadNext();
    document.getElementById('interested').onclick = ()=>{
      axios.post('/swipe/action',{movie_id: current.id, action: 'interested'}).then(()=>loadNext());
    };
    document.getElementById('not-int').onclick = ()=>{
      axios.post('/swipe/action',{movie_id: current.id, action: 'not_interested'}).then(()=>loadNext());
    };
    document.getElementById('rate-btn').onclick = ()=>{
      const rating = document.getElementById('rate-select').value;
      if(rating === "0"){ alert("Select a rating 1-5 or use Interested/Not interested."); return; }
      axios.post('/swipe/action',{movie_id: current.id, action: 'rate', rating: rating}).then(()=>loadNext());
    };
  }
});
