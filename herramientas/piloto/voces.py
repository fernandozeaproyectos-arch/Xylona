import subprocess, json, soundfile as sf
L=[('L1','celoh','Ya casi es mi Ratificación. Hoy lo arruiné.'),
('L2','celoh','En Shilona, a los dieciséis aceptas el oficio que te tocó de bebé.'),
('L3','ferran','Celój Félide se ratificará como barrendero, tal como lo dictó su estornudo.'),
('L4','celoh','Gracias. Oye, pa... ¿y si no quiero barrer?'),
('L5','aryeh','Celój...'),
('L6','ferran','Nadie ha dicho que no... ¡Nunca!'),
('L7','celoh','¿Nadie? ¿Ni una vez?'),
('L8','ferran','Esa pregunta nos va a costar.'),
('L9','celoh','Yo solo pregunto.')]
GEN={'celoh':('es_MX-claude-high',['--length-scale','0.95']),'aryeh':('es_MX-claude-high',['--length-scale','1.2']),'ferran':('es_MX-ald-medium',['--length-scale','1.1','--noise-scale','0.5'])}
FX={'celoh':'rubberband=pitch=1.22:tempo=1.04:formant=preserved,highpass=f=90,equalizer=f=3000:t=q:w=1:g=3',
    'ferran':'rubberband=pitch=0.93:formant=preserved,equalizer=f=140:t=q:w=1:g=3',
    'aryeh':'rubberband=pitch=1.05:formant=preserved,lowpass=f=4500,volume=0.6'}
out={}
for k,who,t in L:
    m,args=GEN[who]
    subprocess.run(['python3','-m','piper','-m',f'vits-piper-{m}/{m}.onnx',*args,'-f',f'lines/{k}_raw.wav'],input=t.encode(),check=True,capture_output=True)
    fx=FX[who]+(',atempo=1.08' if k=='L3' else '')
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'lines/{k}_raw.wav','-af',fx+',silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=48000','-ac','1',f'lines/{k}.wav'],check=True)
    a,sr=sf.read(f'lines/{k}.wav'); out[k]=round(len(a)/sr,3); print(k,who,out[k])
json.dump({'lines':L,'dur':out},open('lines/final.json','w'),ensure_ascii=False)
