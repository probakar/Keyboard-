#!/usr/bin/env python3
"""Create a small original ambient score, then mix it with selected narration."""
import argparse, math, os, subprocess, wave
import numpy as np
import imageio_ffmpeg

RATE = 48000
DURATION = 23.0

def musical_bed(path):
    n=int(RATE*DURATION)
    t=np.arange(n,dtype=np.float64)/RATE
    # Warm fourth/fifth voicings with slow crossfades; intentionally airy under VO.
    chords=[(98.00,146.83,196.00,246.94),(87.31,130.81,174.61,220.00),
            (110.00,164.81,220.00,261.63),(98.00,146.83,196.00,293.66)]
    pad=np.zeros(n,dtype=np.float64)
    span=DURATION/len(chords)
    for ci,tones in enumerate(chords):
        local=t-ci*span
        window=np.clip(local/.9,0,1)*np.clip((span-local)/.9,0,1)
        for j,f in enumerate(tones):
            detune=np.sin(2*np.pi*(f*1.0017)*t+.3)
            pad += window*(np.sin(2*np.pi*f*t)+.17*detune)*(.012/(1+j*.28))
    # A rounded sub-pulse, lightly following the cadence rather than a rigid beat.
    beat_phase=np.mod(t,1.55)
    pulse_env=np.exp(-beat_phase*4.7)
    bass=(np.sin(2*np.pi*49*t)+.25*np.sin(2*np.pi*73.4*t))*pulse_env*.012
    # Sparse tonal glints on the visual reveals; fast decay avoids competing with speech.
    chimes=np.zeros(n,dtype=np.float64)
    notes=[(.34,587.33),(2.24,783.99),(6.28,880.00),(10.68,698.46),(15.17,659.25),(19.9,880.00),(21.25,1046.5)]
    for onset,f in notes:
        start=int(onset*RATE); length=min(int(.95*RATE),n-start)
        q=np.arange(length,dtype=np.float64)/RATE
        env=(1-np.exp(-q*40))*np.exp(-q*4.2)
        chimes[start:start+length] += .012*env*(np.sin(2*np.pi*f*q)+.18*np.sin(2*np.pi*f*2.01*q))
    # Very low-level moving air tone to keep transitions from feeling empty.
    air=(np.sin(2*np.pi*311*t+1.2*np.sin(2*np.pi*.13*t)) + .4*np.sin(2*np.pi*415*t+.6))*0.0018
    bed=pad+bass+chimes+air
    fade=np.minimum(np.clip(t/.55,0,1),np.clip((DURATION-t)/1.1,0,1))
    bed*=fade
    # Tiny stereo spread, no loudness tricks; narration remains comfortably forward.
    left=bed
    right=bed*.94+np.sin(2*np.pi*293.66*t+.18)*.0024*fade
    stereo=np.column_stack([left,right])
    pcm=np.clip(stereo*32767,-32768,32767).astype('<i2')
    with wave.open(path,'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm.tobytes())

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--video',required=True)
    ap.add_argument('--voice',required=True)
    ap.add_argument('--output',required=True)
    args=ap.parse_args()
    bed=os.path.join(os.path.dirname(args.output),'astra_v2_music.wav')
    musical_bed(bed)
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    filt=('[1:a]aresample=48000,volume=1.18,adelay=120:all=1,acompressor=threshold=0.08:ratio=2.0:attack=8:release=140:makeup=1.12[voice];'
          '[2:a]volume=1.65[bed];[voice][bed]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.94,afade=t=out:st=22:d=1[a]')
    cmd=[ffmpeg,'-y','-hide_banner','-loglevel','error','-i',args.video,'-i',args.voice,'-i',bed,
         '-filter_complex',filt,'-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(DURATION),'-movflags','+faststart',args.output]
    subprocess.run(cmd,check=True)
    print(f'Mixed 23 s narration and original ambient score into {args.output}')

if __name__=='__main__': main()
