# Voces de «Orejas largas» (Kokoro, sin conexión)
import subprocess, json, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro('/tmp/claude-0/s/368799766077/scratchpad/kokoro/kokoro-v1.0.onnx', '/tmp/claude-0/s/368799766077/scratchpad/kokoro/voices-v1.0.bin')
L=[('L1','celoh','En mi pueblo, si preguntas cuatro veces por qué, te crecen las orejas. Lo voy a probar.'),
('Q1','celoh','Pa, ¿por qué barro?'),
('A1','ferran','Pues porque te tocó.'),
('Q2','celoh','¿Por qué me tocó?'),
('A2','ferran','Pues porque estornudaste.'),
('Q3','celoh','¿Y por qué decide el estornudo?'),
('A3','ferran','Porque así ha sido siempre.'),
('Q4','celoh','¿Y por qué así ha sido siempre?'),
('A4','ferran','Tú no viste nada.'),
('L9','celoh','Ahora entiendo los sombreros.')]
VOICE={'celoh':('em_alex',1.0),'ferran':('em_santa',0.92)}
FX={'celoh':'rubberband=pitch=1.12:formant=preserved,highpass=f=80',
    'ferran':'rubberband=pitch=0.94:formant=preserved,equalizer=f=140:t=q:w=1:g=2'}
out={}
for k,who,t in L:
    v,sp=VOICE[who]
    a,sr=K.create(t,voice=v,speed=sp,lang='es'); sf.write(f'lines/{k}_raw.wav',a,sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'lines/{k}_raw.wav','-af',FX[who]+',silenceremove=start_periods=1:start_threshold=-60dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,adelay=60,aresample=48000','-ac','1',f'lines/{k}.wav'],check=True)
    b,sr2=sf.read(f'lines/{k}.wav'); out[k]=round(len(b)/sr2,3); print(k,who,out[k])
json.dump({'lines':L,'dur':out},open('lines/final.json','w'),ensure_ascii=False)
