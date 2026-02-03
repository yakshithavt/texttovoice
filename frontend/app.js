async function ask(){

 let q = document.getElementById("q").value;

 let res = await fetch("/ask", {
    method:"POST",
    body: JSON.stringify({question:q})
 });

 let data = await res.json();

 document.getElementById("answer").innerText =
      data.text_answer;

 window.video = data.video_url;

 document.getElementById("btn").style.display="block";
}

function showVideo(){
 let p = document.getElementById("player");
 p.src = window.video;
 p.style.display="block";
}
