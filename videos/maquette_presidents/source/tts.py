import json,urllib.request,base64
T="Paul Biya. Président du Cameroun. 93 ans. Le plus vieux chef d'État du monde. 1982. Ahmadou Ahidjo démissionne. Son Premier ministre prend sa place : Paul Biya. Depuis, la France a eu cinq présidents. Les États-Unis, sept. Le Cameroun ? Un seul. 2008. La Constitution change. Plus de limite de mandats. 2025. Huitième mandat. Résultat contesté par l'opposition. Fin prévue : 2032. Il aura 99 ans. Alors, Paul Biya. Sagesse, ou trop longtemps ? Ton verdict en commentaire."
print(len(T))
for v in ["TTtB1x9U8PF0Vgf20IAP","onwK4e9ZLuTAKqWW03F9"]:
  r=urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{v}/with-timestamps",json.dumps(dict(text=T,model_id="eleven_multilingual_v2",voice_settings=dict(stability=.4,similarity_boost=.8,style=.35,speed=1.08))).encode(),{"xi-api-key":"dummy","Content-Type":"application/json"})
  try: d=json.load(urllib.request.urlopen(r,timeout=90))
  except urllib.error.HTTPError as e: print(v,e.code,e.read()[:300]);continue
  open("voice.mp3","wb").write(base64.b64decode(d["audio_base64"]))
  a=d["alignment"];s=a["character_start_times_seconds"];e=a["character_end_times_seconds"];c="".join(a["characters"])
  out=[];i=0
  for w in c.split(" "):
    if w: out.append((w,round(s[i],2),round(e[i+len(w)-1],2)))
    i+=len(w)+1
  json.dump(out,open("words.json","w"),ensure_ascii=False);print(v,out);break
