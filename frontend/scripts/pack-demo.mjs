import fs from "node:fs";
import path from "node:path";
const dist="dist";
let html=fs.readFileSync(path.join(dist,"index.html"),"utf8");
html=html.replace(/<script type="module" crossorigin src="\.\/([^"]+)"><\/script>/,(_,file)=>{
  const js=fs.readFileSync(path.join(dist,file),"utf8").replace(/<\/script/gi,"<\\/script");
  return '<script type="module">if(!location.hash)location.hash="/demo";\n'+js+"</script>";
});
html=html.replace(/<link rel="stylesheet" crossorigin href="\.\/([^"]+)">/,(_,file)=>
  "<style>"+fs.readFileSync(path.join(dist,file),"utf8")+"</style>");
if (html.includes('src="./assets/')||!html.includes("<style>"))throw Error("Збірка містить зовнішні файли.");
fs.writeFileSync(process.argv[2]||"VolunteerRoute-demo.html",html);
