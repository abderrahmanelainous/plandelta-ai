"""A manually invoked, one-attempt synthetic connectivity check."""
import argparse
from PIL import Image,ImageDraw
from backend import provider,store

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--allow-one-cloud-request',action='store_true',required=True)
    p.parse_args()
    provider.CAP=min(provider.CAP,1)
    store.DATA.mkdir(exist_ok=True,parents=True)
    im=Image.new('RGB',(160,120),'white')
    draw=ImageDraw.Draw(im)
    draw.rectangle((50,30,110,90),outline='black',width=3)
    draw.text((70,52),'C1',fill='black')
    answer=provider.Provider(store.DATA,True).request('Smoke',{'S1':'Square C1','S2':'Circle D2'},im)
    print({k:answer.get(k) for k in ['mode','model','status','tokens','evidence']})
    if answer.get('evidence')!=['S1']:raise SystemExit(1)

if __name__=='__main__':main()
