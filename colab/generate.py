"""Generate the AnimeForge source takes in a hosted T4 notebook."""
import torch, gc, requests, cv2, os
import numpy as np
from pathlib import Path
from PIL import Image
from diffusers import LTXImageToVideoPipeline
from diffusers.utils import export_to_video
from transformers import T5EncoderModel,T5TokenizerFast

def fetch(url,path):
    r=requests.get(url,timeout=50)
    r.raise_for_status()
    Path(path).write_bytes(r.content)

def pose(take,second):
    fetch(f'https://majumdarcu.github.io/AnimeForge/duel-v1/{take:02}.mp4','pose.mp4')
    v=cv2.VideoCapture('pose.mp4')
    v.set(cv2.CAP_PROP_POS_MSEC,second*1000)
    ok,f=v.read()
    v.release()
    assert ok
    return Image.fromarray(f[:,:,::-1]).resize((512,288))

assert torch.cuda.is_available(), "Select a hosted T4 GPU before running"
model='Lightricks/LTX-Video'
tok=T5TokenizerFast.from_pretrained('google-t5/t5-base')
enc=T5EncoderModel.from_pretrained(model,subfolder='text_encoder',torch_dtype=torch.float16,device_map={'':'cuda'})
actions=['The woman springs off the ground and swings her right leg into a high roundhouse kick. The man leans backwards under her foot. She lands in a low stance.','The man thrusts both palms forward and fires a crackling blue lightning beam. The woman crosses her arms and blocks with a swirling orange fire shield. Sparks burst between them.','The woman dives low and slides forward, sweeping the man off his feet. He vaults over her in a high somersault and lands behind her.']
texts=['A dynamic hand drawn anime martial arts fight. '+a+' The same short red haired adult woman wears an orange jacket on the left. The same man with a long black ponytail wears teal robes on the right. Wide full body side view in a ruined stone arena at sunset. Fast fluid action, static camera, continuous shot.' for a in actions]+['static, still image, blurry, slow motion, bad anatomy, extra limbs, duplicate, morphing, subtitles, watermark, costume change']
inputs=tok(texts,max_length=128,padding='max_length',truncation=True,return_tensors='pt').to('cuda')
with torch.no_grad():emb=enc(**inputs).last_hidden_state
assert torch.isfinite(emb).all()
del enc
gc.collect()
torch.cuda.empty_cache()
pipe=LTXImageToVideoPipeline.from_pretrained(model,tokenizer=tok,text_encoder=None,torch_dtype=torch.float16).to('cuda')
pipe.vae.enable_tiling()
anchors=[(None,0,0),(None,0,1),(None,0,2),(4,1.95,0),(8,1.27,1),(3,.67,2),(1,.68,0),(2,2.18,2),(4,1.14,0),(5,.26,2),(6,1.72,1),(7,.94,0),(9,1.45,1),(10,1.78,1),(11,.87,2),(12,1.74,1)]
ref=Image.open('opening.png').convert('RGB').resize((512,288))
for j,(take,time,i) in enumerate(anchors,1):
    name=Path(f'AnimeForge-{j}.mp4')
    if name.exists() and cv2.VideoCapture(str(name)).get(cv2.CAP_PROP_FRAME_COUNT)==65:continue
    key=ref if take is None else pose(take,time)
    seed=814+j if j<=3 else 98+j if j<=6 else 526+j
    mask=inputs.attention_mask
    frames=pipe(image=key,width=512,height=288,num_frames=65,num_inference_steps=30,guidance_scale=3.0 if j<=6 else 3.5,prompt_embeds=emb[i:i+1],negative_prompt_embeds=emb[-1:],prompt_attention_mask=mask[i:i+1],negative_prompt_attention_mask=mask[-1:],generator=torch.Generator('cuda').manual_seed(seed)).frames[0]
    export_to_video(frames,str(name),fps=22)
    print('Rendered',name,flush=True)
