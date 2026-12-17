# Voces del piloto con Kokoro (voces em_alex y em_santa), con cambios de tono mínimos
import subprocess, json, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro('/tmp/claude-0/s/368799766077/scratchpad/kokoro/kokoro-v1.0.onnx', '/tmp/claude-0/s/368799766077/scratchpad/kokoro/voices-v1.0.bin')
L=[('L1','celoh','Ya casi es mi Ratificación. ¡Hoy lo arruiné!'),
('L2','celoh','En Shilona, a los dieciséis aceptas el oficio que te tocó de bebé.'),
('L3','ferran','Celój se ratificará como barrendero, tal como lo dictó su estornudo.'),
('L4','celoh','Gracias. Oye, pa... ¿y si no quiero barrer?'),
('L5','aryeh','Celój...'),
('L6','ferran','Nadie ha dicho que no. ¡Nunca!'),
('L7','celoh','¿Nadie?... ¿Ni una sola vez?'),
('L8','ferran','Esa pregunta nos va a costar.'),
('L9','celoh','Yo solo pregunto.')]
VOICE={'celoh':('em_alex',1.05),'ferran':('em_santa',0.92),'aryeh':('em_alex',0.85)}
FX={'celoh':'rubberband=pitch=1.12:formant=preserved,highpass=f=80',
    'ferran':'rubberband=pitch=0.94:formant=preserved,equalizer=f=140:t=q:w=1:g=2',
    'aryeh':'rubberband=pitch=1.04:formant=preserved,lowpass=f=5000,volume=0.6'}
out={}
for k,who,t in L:
    v,sp=VOICE[who]
    a,sr=K.create(t,voice=v,speed=sp,lang='es'); sf.write(f'lines/{k}_raw.wav',a,sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'lines/{k}_raw.wav','-af',FX[who]+',silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=48000','-ac','1',f'lines/{k}.wav'],check=True)
    b,sr2=sf.read(f'lines/{k}.wav'); out[k]=round(len(b)/sr2,3); print(k,who,out[k])
json.dump({'lines':L,'dur':out},open('lines/final.json','w'),ensure_ascii=False)
