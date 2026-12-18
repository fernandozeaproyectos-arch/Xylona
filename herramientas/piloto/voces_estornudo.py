# Voces del piloto simple «El estornudo» (Kokoro, sin conexión)
import subprocess, json, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro('/tmp/claude-0/s/368799766077/scratchpad/kokoro/kokoro-v1.0.onnx', '/tmp/claude-0/s/368799766077/scratchpad/kokoro/voices-v1.0.bin')
L=[('L1','celoh','En mi pueblo, tu carrera la decide tu primer estornudo.'),
('L2','celoh','Teco estornudó hacia una almohada.'),
('L2b','celoh','Le pagan por dormir.'),
('L3','celoh','Mi primo, hacia un acantilado.'),
('L4','celoh','Carrera cortísima.'),
('L5','celoh','A mí me tocó la escoba. Pregunté si podía cambiar.'),
('L6','ahogado','Yo solo pregunto.'),
('B1','bebe','¡Aaah... chú!'),
('B2','bebe','¡Aaah... chú!')]
VOICE={'celoh':('em_alex',1.0),'ahogado':('em_alex',0.95),'bebe':('ef_dora',1.0)}
FX={'celoh':'rubberband=pitch=1.12:formant=preserved,highpass=f=80',
    'ahogado':'rubberband=pitch=1.12:formant=preserved,lowpass=f=700,aecho=0.8:0.6:25:0.3,volume=0.9',
    'bebe':'rubberband=pitch=1.55,highpass=f=200,volume=0.9'}
out={}
for k,who,t in L:
    v,sp=VOICE[who]
    a,sr=K.create(t,voice=v,speed=sp,lang='es'); sf.write(f'lines/{k}_raw.wav',a,sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'lines/{k}_raw.wav','-af',FX[who]+',silenceremove=start_periods=1:start_threshold=-60dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,adelay=60,aresample=48000','-ac','1',f'lines/{k}.wav'],check=True)
    b,sr2=sf.read(f'lines/{k}.wav'); out[k]=round(len(b)/sr2,3); print(k,who,out[k])
json.dump({'lines':L,'dur':out},open('lines/final.json','w'),ensure_ascii=False)
